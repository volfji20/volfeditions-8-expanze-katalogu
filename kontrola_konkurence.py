#!/usr/bin/env python3
"""Druhá kontrola konkurence PODLE NÁZVU díla (ne podle autora) v obchodě trhu.

Doplňuje vyber.py (ten bere nabídku autora z analyza_trhu.py). Chytí vydání pod jinou podobou jména autora
a u sbírek skládaných z více textů (wsmulti) i samostatně prodávané povídky.
Výstup: logy/kontrola-konkurence-<trh>.tsv a souhrn na stdout.

  python3 kontrola_konkurence.py --trh ro [--slugy a b c]
"""
from __future__ import annotations
import argparse, json, time, urllib.parse, urllib.request, tomllib
from pathlib import Path
import katalog as K

ZDE = Path(__file__).resolve().parent
ZEME = {"ca": "es"}

def hledej(term: str, country: str) -> list[dict]:
    url = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": term, "country": country, "media": "ebook", "entity": "ebook", "limit": 50})
    for pokus in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pd-catalog-check/1.0"}), timeout=30) as r:
                return json.load(r).get("results", [])
        except Exception:
            time.sleep(20 * (pokus + 1))
    return []

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trh", required=True)
    ap.add_argument("--slugy", nargs="*")
    a = ap.parse_args()
    cfg = tomllib.loads((ZDE / "trhy.toml").read_text(encoding="utf-8"))["trhy"][a.trh]
    dno = float(cfg["price_tiers"][str(cfg["min_tier"])])
    country = ZEME.get(a.trh, cfg.get("country", a.trh))
    vlastni = set()
    try:
        import vyber
        vlastni = vyber.vlastni_apple_id()
    except Exception:
        pass
    kat = [e for e in json.load(open(ZDE / "data" / "katalog.json", encoding="utf-8"))
           if e.get("trh") == a.trh and e["status"] == "OK" and (not a.slugy or e["slug"] in a.slugy)]
    out = ["slug\tverdikt\tvydani\tzdarma\tmin\tnalezy"]
    for e in kat:
        terms = [e["title"]]
        su = e.get("source_url") or ""
        if su.startswith("wsmulti:"):
            terms += [p.split(" (")[0] for p in su.split(":", 2)[2].split("|")]
        nalezy = {}
        for t in terms:
            for r in hledej(t, country):
                if str(r.get("trackId")) in vlastni:
                    continue
                ent = dict(e, title=t)
                if K.match_competitor(ent, r) == "presne":
                    nalezy[r["trackId"]] = (t, r.get("trackName"), r.get("artistName"), r.get("price"))
            time.sleep(3.2)
        ceny = [v[3] for v in nalezy.values() if v[3] is not None]
        zdarma = sum(1 for c in ceny if c == 0)
        placene = [c for c in ceny if c > 0]
        mn = min(placene) if placene else None
        if zdarma:
            ver = "ZDARMA"
        elif mn is not None and mn < dno:
            ver = "LEVNA"
        elif len(nalezy) >= 5:
            ver = "MNOHO_VYDANI"
        else:
            ver = "OK"
        popis = "; ".join(f"{v[1]} ({v[2]}, {v[3]})" for v in list(nalezy.values())[:6])
        out.append(f"{e['slug']}\t{ver}\t{len(nalezy)}\t{zdarma}\t{mn if mn is not None else ''}\t{popis}")
        if ver != "OK":
            print(f"{ver:13} {e['slug']:45} vydání {len(nalezy)}, zdarma {zdarma}, min {mn} | {popis[:200]}", flush=True)
    (ZDE / "logy" / f"kontrola-konkurence-{a.trh}.tsv").write_text("\n".join(out) + "\n", encoding="utf-8")
    from collections import Counter
    print(a.trh, Counter(l.split("\t")[1] for l in out[1:]))

if __name__ == "__main__":
    main()

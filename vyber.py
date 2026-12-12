#!/usr/bin/env python3
"""Aplikace strategie trhu: kurátorovaní kandidáti → katalog.json (status, cena, zdroj textu).

Vstup:  analyza-trhu/<trh>/kandidati.toml  (díla podle STRATEGIE.md)
        analyza-trhu/<trh>/raw/*.json       (nabídka autorů v obchodě z analyza_trhu.py, bez nových dotazů)
Výstup: data/katalog.json (nové položky LP_<KÓD>_####), analyza-trhu/<trh>/vyber.tsv (rozhodnutí a důvod)

Pravidla (shodná pro všechny trhy, parametry v trhy.toml):
  - vydání zdarma ve stejném jazyce            → ZDARMA_VYNECHAT
  - nejlevnější placené vydání < cena min_tier → LEVNA_KONKURENCE (nelze podlézt, nevydávat)
  - jinak OK, cena = o úroveň pod nejlevnějším, strop podle délky, dno min_tier (katalog.recommend_price)
  - stejné dílo ve stejném jazyce v jiném našem katalogu → DUPLICITA
  - bez dohledatelného volného zdroje textu    → BEZ_ZDROJE
  - ručně vyřazené (pole `vynechat` s důvodem) → ODLOZENO

  python3 vyber.py --trh nb [--bez-zdroju] [--znovu]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import tomllib
from pathlib import Path

import analyza_trhu as A
import katalog as K

ZDE = Path(__file__).resolve().parent


def klic(text: str) -> str:
    t = re.sub(r"\([^)]*\)", "", text or "")
    t = K.norm(t.replace("aa", "å").replace("Aa", "Å"))
    t = t.replace("ae", "e").replace("aa", "a")
    # pravopisné varianty (dánsko-norský vs. moderní pravopis): nd/nn, dt/t, zdvojené hlásky, ph/f
    t = t.replace("nd", "n").replace("dt", "t").replace("ph", "f").replace("ck", "k").replace("q", "k")
    t = re.sub(r"(\w)\1+", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


def shoda_nazvu(nas: str, jejich: str) -> bool:
    k = klic(nas)
    j = klic(jejich)
    if not k or not j:
        return False
    if j == k or j.startswith(k + " ") or j.endswith(" " + k):
        return True
    return len(k) >= 8 and k in j


_VLASTNI_ID: set[str] | None = None


def vlastni_apple_id() -> set[str]:
    """Apple ID našich knih na ostatních účtech (report jiujirka2) – nejsou konkurence."""
    global _VLASTNI_ID
    if _VLASTNI_ID is None:
        _VLASTNI_ID = set()
        for rep in (ZDE.parent / "4.5-automatize-nahravani-knih" / "jiujirka2" / "reporty" / "book").glob("*.txt"):
            for i, line in enumerate(rep.read_text(encoding="utf-8", errors="ignore").splitlines()):
                cols = line.split("\t")
                if i and len(cols) > 4 and cols[4].isdigit():
                    _VLASTNI_ID.add(cols[4])
    return _VLASTNI_ID


def konkurence(trh: str, dilo: dict, cache: dict) -> dict:
    autor = dilo["autor"]
    slug = K.make_slug(autor, "x")[:-2] or "autor"
    if slug not in cache:
        p = ZDE / "analyza-trhu" / trh / "raw" / f"{slug}.json"
        cache[slug] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    res = cache[slug]
    if res is None:
        return {"chyba": "autor není v analýze trhu (pusť analyza_trhu.py)"}
    nazvy = [dilo.get("hledat") or "", dilo["nazev"], dilo["nazev"].split(":")[-1]]
    zdarma, ceny, shody = 0, [], []
    for r in res:
        artist = K.norm(r.get("artistName") or "")
        if any(v in artist for v in K.VLASTNI_VYDAVATELE) or not A.shoda_autora(autor, artist):
            continue
        if not A.je_v_jazyce(trh, r):
            continue
        if str(r.get("trackId")) in vlastni_apple_id():
            continue
        if not any(n and shoda_nazvu(n, r.get("trackName") or "") for n in nazvy):
            continue
        p = r.get("price")
        if p is None:
            continue
        if float(p) <= 0:
            zdarma += 1
        else:
            ceny.append(float(p))
        shody.append(f"{r.get('trackName')} ({p})")
    return {"zdarma": zdarma, "ceny": ceny, "shody": shody}


def najdi_zdroj(trh: str, dilo: dict) -> tuple[str | None, str]:
    if dilo.get("zdroj"):
        return dilo["zdroj"], "ručně"
    if trh in ("nb",):
        import nbno
        for nazev in [dilo.get("hledat"), dilo["nazev"], dilo["nazev"].split(":")[-1].strip()]:
            if not nazev:
                continue
            k = nbno.najdi(dilo["autor"], nazev, dilo.get("rok"))
            if k:
                return "nbno:" + "+".join(k["ids"]), f"nb.no {k['year']} „{k['title']}“ {k.get('poznamka', '')}".strip()
    if trh == "hu":
        import mek
        k = mek.najdi(dilo["autor"], dilo["nazev"])
        if k:
            return k["htm"], f"MEK {k['id']} „{k['nazev']}“"
        pg = _pg_hledej(dilo["autor"], dilo["nazev"], "hu")
        if pg and "+" in pg:
            return f"pgmulti:{pg}", f"PG {pg}"
        if pg:
            return f"https://gutenberg.pglaf.org/cache/epub/{pg}/pg{pg}-images.html", f"PG {pg}"
    return None, "nenalezeno"


_PG: list[dict] | None = None


def _pg_hledej(autor: str, nazev: str, jazyk: str) -> str | None:
    global _PG
    if _PG is None:
        _PG = list(csv.DictReader(open(ZDE.parent / "2-stazeni-titulu" / "data" / "pg_catalog.csv", encoding="utf-8")))
    prijmeni = autor.split()[-1].lower()
    k = klic(nazev)
    svazky = []
    for r in _PG:
        if r["Language"] == jazyk and prijmeni in r["Authors"].lower() and klic(r["Title"].split(":")[0].split("\n")[0]) == k:
            m = re.search(r"\((\d+|[IVX]+)\.\s*(kötet|rész|resz|osa|del|part)", r["Title"], re.I)
            poradi = m.group(1) if m else "0"
            poradi = int(poradi) if poradi.isdigit() else {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}.get(poradi.upper(), 9)
            svazky.append((poradi, int(r["Text#"])))
    if not svazky:
        return None
    svazky.sort()
    return "+".join(str(i) for _, i in svazky)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trh", required=True)
    ap.add_argument("--bez-zdroju", action="store_true", help="nehledat zdroje (jen konkurence a cena)")
    ap.add_argument("--znovu", action="store_true", help="přepočítat i díla, která už v katalogu jsou")
    a = ap.parse_args()
    trh = a.trh

    cfg = K.load_trhy()
    m_cfg = cfg["trhy"][trh]
    prefix = cfg["ucet"]["vendor_prefix"]
    tiers = {int(k): float(v) for k, v in m_cfg["price_tiers"].items()}
    dno = tiers[int(m_cfg["min_tier"])]

    kandidati = tomllib.loads((ZDE / "analyza-trhu" / trh / "kandidati.toml").read_text(encoding="utf-8"))["dilo"]
    entries = K.load_existing_katalog()
    existujici = {(e["trh"], *K.dedup_key(e["author"], e["title"])): e for e in entries}
    dedup = K.WorkspaceDedupIndex()
    dedup.load_all()
    dalsi = K.next_vendor_num(entries, prefix, m_cfg["vendor_code"])
    slugy = {e["slug"] for e in entries if e["trh"] == trh}
    cache: dict = {}
    radky = []

    for d in kandidati:
        kl = (trh, *K.dedup_key(d["autor"], d["nazev"]))
        e = existujici.get(kl)
        if e and not a.znovu:
            radky.append([d["autor"], d["nazev"], d.get("skupina"), e.get("status"), "už v katalogu", "", "", e.get("source_url") or ""])
            continue
        birth, death, _ = K.KANON_AUTORI.get(d["autor"], (None, None, None))
        if d.get("zemrel"):  # data autora přímo v kandidati.toml (autor mimo kánon a autori.tsv)
            birth, death = d.get("narozen"), int(d["zemrel"])
        if death is None:
            for a_, b_, d_ in A.nacti_autory(trh):
                if a_ == d["autor"]:
                    birth, death = b_, d_
        if death is None or death > K.MAX_DEATH_YEAR:
            radky.append([d["autor"], d["nazev"], d.get("skupina"), "CHRANENO", f"úmrtí {death}", "", "", ""])
            continue

        if d.get("vynechat"):
            radky.append([d["autor"], d["nazev"], d.get("skupina"), "ODLOZENO", d["vynechat"], "", "", ""])
            print(f"ODLOZENO          {d['autor'][:20]:<20} {d['nazev'][:40]:<40} {d['vynechat']}", flush=True)
            if e:
                e["status"] = "ODLOZENO"
                e["poznamka"] = d["vynechat"]
            continue

        k = konkurence(trh, d, cache)
        if "chyba" in k:
            raise SystemExit(f"{d['autor']}: {k['chyba']}")
        min_paid = min(k["ceny"]) if k["ceny"] else None
        if k["zdarma"]:
            status, duvod = "ZDARMA_VYNECHAT", f"{k['zdarma']}× zdarma"
        elif min_paid is not None and min_paid < dno:
            status, duvod = "LEVNA_KONKURENCE", f"nejlevnější {min_paid:g} < dno {dno:g}"
        elif dedup.is_same_lang_duplicate(trh, d["autor"], d["nazev"]) and not d.get("povolit_duplicitu"):
            status, duvod = "DUPLICITA", "už v jiném našem katalogu"
        else:
            status, duvod = "OK", (f"placená {len(k['ceny'])}, min {min_paid:g}" if k["ceny"] else "bez konkurence")
        tier, cena = (None, None)
        if status == "OK":
            tier, cena = K.recommend_price(m_cfg, 0, min_paid, None, int(d.get("slova") or 40000))

        zdroj, zdroj_info = (None, "")
        if status == "OK" and not a.bez_zdroju:
            zdroj, zdroj_info = najdi_zdroj(trh, d)
            if not zdroj:
                status, duvod = "BEZ_ZDROJE", zdroj_info

        radky.append([d["autor"], d["nazev"], d.get("skupina"), status, duvod,
                      f"T{tier} {cena:g}" if tier else "", "; ".join(k["shody"])[:300], zdroj_info])
        print(f"{status:<17} {d['autor'][:20]:<20} {d['nazev'][:40]:<40} {duvod:<28} "
              f"{('T%s %g' % (tier, cena)) if tier else '':<9} {zdroj_info}", flush=True)

        if e:
            e.update({"status": status, "price_tier": tier, "price_local": cena,
                      "free_count": k["zdarma"], "paid_count": len(k["ceny"]), "min_paid": min_paid})
            if zdroj:
                e["source_url"] = zdroj
            continue
        if status not in ("OK",):
            continue
        slug = K.make_slug(d["autor"], d["nazev"])
        if slug in slugy:  # E 11. 12.: stejné dílo s jiným zápisem názvu (dedup_key ho nechytil) → nepřidávat znovu
            print(f"  ! {slug}: slug už v katalogu trhu, nepřidávám", flush=True)
            continue
        s, n = slug, 2
        while s in slugy:
            s, n = f"{slug}-{n}", n + 1
        slugy.add(s)
        vid = f"{prefix}_{m_cfg['vendor_code']}_{dalsi:04d}"
        while vid in dedup.existing_vendor_ids:
            dalsi += 1
            vid = f"{prefix}_{m_cfg['vendor_code']}_{dalsi:04d}"
        dalsi += 1
        entries.append({
            "vendor_id": vid, "trh": trh, "slug": s, "author": d["autor"], "author_birth": birth,
            "author_death": death, "title": d["nazev"], "pub_year": d.get("rok"), "genre": d.get("zanr") or "roman",
            "estimated_words": int(d.get("slova") or 40000), "sources": ["kurator", "nbno" if zdroj and zdroj.startswith("nbno:") else ("mek" if zdroj and "mek.oszk.hu" in zdroj else "jiny")],
            "pg_id": None, "runeberg_url": None, "source_url": zdroj, "skupina": d.get("skupina"),
            "cross_lang_overlap": dedup.get_cross_lang_overlap(trh, d["autor"]),
            "status": status, "free_count": k["zdarma"], "paid_count": len(k["ceny"]), "min_paid": min_paid,
            "median_paid": None, "price_tier": tier, "price_local": cena, "currency": m_cfg["currency"],
        })

    K.save_katalog(entries)
    out = ZDE / "analyza-trhu" / trh / "vyber.tsv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["autor", "nazev", "skupina", "status", "duvod", "cena", "konkurence", "zdroj"])
        w.writerows(radky)
    from collections import Counter
    print(Counter(r[3] for r in radky))
    return 0


if __name__ == "__main__":
    sys.exit(main())

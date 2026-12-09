#!/usr/bin/env python3
"""Analýza jednoho trhu Apple Books před výběrem knih (konkurence po autorech).

Pro každého autora trhu stáhne z iTunes Search API celou nabídku e-knih v obchodě
daného trhu (attribute=authorTerm, limit 200), ponechá jen vydání v jazyce trhu a
seskupí je podle díla. Výstup:

  analyza-trhu/<trh>/raw/<autor>.json   surová odpověď (keš, běh pokračuje, kde skončil)
  analyza-trhu/<trh>/dila.tsv           dílo → vydání, zdarma, placená, min/medián ceny, hodnocení
  analyza-trhu/<trh>/autori.tsv         autor → vydání, podíl zdarma, ceny, hodnocení
  analyza-trhu/<trh>/souhrn.json        celkový profil trhu (pro návrh strategie)

Autoři: KANON_AUTORI z katalog.py pro daný trh, nebo soubor analyza-trhu/<trh>/autori.txt
(řádek „Jméno Příjmení|narození|úmrtí“, přidává se ke kánonu). Žádná placená API, jen veřejné iTunes Search.

  python3 analyza_trhu.py --trh nb [--country no] [--refresh]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

import katalog as K

ZDE = Path(__file__).resolve().parent
PAUZA = 4.5


def nacti_autory(trh: str) -> list[tuple[str, int | None, int | None]]:
    soubor = ZDE / "analyza-trhu" / trh / "autori.txt"
    out = [(a, b, d) for a, (b, d, t) in K.KANON_AUTORI.items() if t == trh]
    if soubor.exists():
        for line in soubor.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            p = [x.strip() for x in line.split("|")]
            if p[0] not in {o[0] for o in out}:
                out.append((p[0], int(p[1]) if len(p) > 1 and p[1] else None, int(p[2]) if len(p) > 2 and p[2] else None))
    return out


def stahni(autor: str, country: str, cil: Path, refresh: bool) -> list[dict]:
    if cil.exists() and not refresh:
        return json.loads(cil.read_text(encoding="utf-8"))
    hledat = re.sub(r"\s+d\.[ey]\.$", "", autor)
    url = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": hledat, "country": country, "media": "ebook", "attribute": "authorTerm", "limit": 200}
    )
    req = urllib.request.Request(url, headers={"User-Agent": "LibriPerennesMarket/1.0"})
    for pokus, cekat in enumerate((0, 60, 120, 180)):
        if cekat:
            print(f"  čekám {cekat}s ({autor})", file=sys.stderr, flush=True)
            time.sleep(cekat)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.loads(r.read().decode("utf-8")).get("results", [])
            cil.parent.mkdir(parents=True, exist_ok=True)
            cil.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
            time.sleep(PAUZA)
            return res
        except Exception as exc:  # noqa: BLE001
            print(f"  chyba {exc} ({autor})", file=sys.stderr, flush=True)
    raise SystemExit(f"iTunes API nedostupné pro {autor}, běh přerušen (keš zachována).")


STOP = {
    "nb": "og det den er som på til med av ikke har fra han hun var ble men seg sin sitt sine også etter over boka bok norsk roman fortelling når hvor dette denne",
    "da": "og det den er som på til med af ikke har fra han hun var blev men sig sin sit sine også efter over bogen bog dansk roman fortælling når hvor dette denne",
    "sv": "och att det som för med den är ett av på till inte har från han hon var blev men sig sin sitt också efter över boken bok svensk roman när",
    "fi": "ja on ei se että hän oli kun mutta niin kuin myös tämä joka sekä kirja romaani suomeksi kirjan",
    "de": "der die das und ein eine nicht auch sich oder über mit von für ist wird roman buch",
    "en": "the and that with from this which their about novel story is was his her book",
    "fr": "les des une dans pour avec plus cette est qui sur roman livre son elle",
    "es": "los las una del por con para como más esta novela libro que sus",
    "pt": "que não uma para com por mais como seu sua dos das pelo livro romance",
    "it": "il della che non una per con sono gli nel romanzo libro",
    "nl": "het een van met voor niet ook maar zijn haar werd door naar boek roman",
    "pl": "się nie jest jak już tak jego jej oraz przez który która książka powieść",
    "hu": "és a az hogy nem egy is meg volt mint már regény könyv",
    "ro": "și în nu cu pe care este mai din pentru sau roman cartea",
    "cs": "se na je že to ve jako jeho ale byl kniha román",
    "sk": "sa na je že to vo ako jeho ale bol kniha román",
    "ca": "els les una amb per més aquesta seva però també llibre novel·la",
    "et": "ja on ei see et oli kui aga ka mis raamat romaan",
}
STOP_RE = {k: re.compile(r"\b(?:" + "|".join(map(re.escape, v.split())) + r")\b", re.I) for k, v in STOP.items()}
PRIBUZNE = {"nb": {"nb", "da"}, "da": {"da", "nb"}}


def jazyk_vydani(r: dict) -> str | None:
    """Převládající jazyk podle běžných slov v názvu a popisu; None = nelze určit."""
    text = (r.get("trackName") or "") + " " + re.sub(r"<[^>]+>", " ", r.get("description") or "")
    skore = {k: len(rx.findall(text)) for k, rx in STOP_RE.items()}
    # nb/da rozliš podle pravopisu (af/blev/bog vs av/ble/bok) až v rámci PRIBUZNE
    nej = max(skore, key=skore.get)
    return nej if skore[nej] >= 3 else None


def je_v_jazyce(trh: str, r: dict) -> bool:
    j = jazyk_vydani(r)
    if j is None:  # krátký/žádný popis: rozhodne původní heuristika katalog.py
        return K.is_result_in_language(trh, r) if trh in K.LANG_WORDS else True
    return j in PRIBUZNE.get(trh, {trh})


def shoda_autora(autor: str, artist_norm: str) -> bool:
    """Příjmení celé + křestní jméno (nebo iniciála) v artistName; sběratelé pohádek i ve dvojici."""
    tok = K.norm(re.sub(r"\s+d\.[ey]\.$", "", autor)).split()
    if not tok:
        return False
    a_tok = artist_norm.split()
    if tok[-1] not in a_tok and not any(t.startswith(tok[-1]) for t in a_tok):
        return False
    if len(tok) == 1:
        return True
    prvni = tok[0]
    return prvni in a_tok or any(t == prvni[0] for t in a_tok)


def jadro_nazvu(nazev: str) -> str:
    n = re.sub(r"\s*[\[(].*?[\])]", "", nazev or "")
    n = re.split(r"\s*[:;]\s*|\s+[–—-]\s+|\s*/\s*", n, maxsplit=1)[0]
    return K.norm(n)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trh", required=True)
    ap.add_argument("--country", help="storefront (výchozí country z trhy.toml)")
    ap.add_argument("--jazyk-detekce", help="kód pro K.is_result_in_language (výchozí = trh)")
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()

    trh = a.trh
    cfg = K.load_trhy()["trhy"].get(trh, {})
    country = a.country or cfg.get("country")
    if not country:
        raise SystemExit("Chybí --country (trh není v trhy.toml).")
    det = a.jazyk_detekce or trh
    out_dir = ZDE / "analyza-trhu" / trh
    autori = nacti_autory(trh)
    print(f"[{trh}] obchod {country}, autorů {len(autori)}", flush=True)

    dila: dict[tuple[str, str], dict] = {}
    autori_stat = []
    for i, (autor, nar, umr) in enumerate(autori, 1):
        slug = K.make_slug(autor, "x")[:-2] or "autor"
        res = stahni(autor, country, out_dir / "raw" / f"{slug}.json", a.refresh)
        sur = K.extract_surname(autor)
        vlastni = cizi_jazyk = 0
        jeho = []
        for r in res:
            artist = K.norm(r.get("artistName") or "")
            if not shoda_autora(autor, artist):
                continue
            if any(v in artist for v in K.VLASTNI_VYDAVATELE):
                vlastni += 1
                continue
            if not je_v_jazyce(det, r):
                cizi_jazyk += 1
                continue
            jeho.append(r)
        ceny = [float(r["price"]) for r in jeho if r.get("price") is not None]
        placene = [c for c in ceny if c > 0]
        hodn = sum(int(r.get("userRatingCount") or 0) for r in jeho)
        autori_stat.append({
            "autor": autor, "umrti": umr, "vydani": len(jeho), "zdarma": sum(1 for c in ceny if c <= 0),
            "placena": len(placene), "min": min(placene) if placene else None,
            "median": statistics.median(placene) if placene else None, "hodnoceni": hodn,
            "cizi_jazyk": cizi_jazyk, "nase": vlastni, "vysledku_api": len(res),
        })
        for r in jeho:
            klic = (autor, jadro_nazvu(r.get("trackName") or ""))
            d = dila.setdefault(klic, {"autor": autor, "umrti": umr, "nazev": r.get("trackName"), "vydani": 0,
                                       "zdarma": 0, "ceny": [], "hodnoceni": 0, "max_hodn_vydani": 0,
                                       "nejstarsi": None, "ukazka_url": r.get("trackViewUrl")})
            d["vydani"] += 1
            p = r.get("price")
            if p is not None and float(p) <= 0:
                d["zdarma"] += 1
            elif p is not None:
                d["ceny"].append(float(p))
            rc = int(r.get("userRatingCount") or 0)
            d["hodnoceni"] += rc
            d["max_hodn_vydani"] = max(d["max_hodn_vydani"], rc)
            rd = (r.get("releaseDate") or "")[:4]
            if rd and (d["nejstarsi"] is None or rd < d["nejstarsi"]):
                d["nejstarsi"] = rd
        print(f"  {i:>3}/{len(autori)} {autor}: {len(jeho)} vyd. v jazyce, zdarma "
              f"{autori_stat[-1]['zdarma']}, hodn. {hodn}", flush=True)

    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "dila.tsv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["autor", "umrti", "jadro", "nazev", "vydani", "zdarma", "placena", "min", "median",
                    "hodnoceni", "max_hodn_vydani", "nejstarsi_vydani", "url"])
        for (autor, jadro), d in sorted(dila.items(), key=lambda kv: (-kv[1]["hodnoceni"], -kv[1]["vydani"])):
            c = d["ceny"]
            w.writerow([autor, d["umrti"], jadro, d["nazev"], d["vydani"], d["zdarma"], len(c),
                        min(c) if c else "", statistics.median(c) if c else "", d["hodnoceni"],
                        d["max_hodn_vydani"], d["nejstarsi"], d["ukazka_url"]])
    with (out_dir / "autori.tsv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, delimiter="\t", fieldnames=list(autori_stat[0].keys()))
        w.writeheader()
        for s in sorted(autori_stat, key=lambda s: -s["hodnoceni"]):
            w.writerow(s)

    vsechny = [d for d in dila.values()]
    placene = [p for d in vsechny for p in d["ceny"]]
    souhrn = {
        "trh": trh, "country": country, "autoru": len(autori),
        "autoru_s_nabidkou": sum(1 for s in autori_stat if s["vydani"]),
        "del_s_nabidkou": len(vsechny),
        "del_blokovanych_zdarma": sum(1 for d in vsechny if d["zdarma"]),
        "vydani": sum(d["vydani"] for d in vsechny),
        "vydani_zdarma": sum(d["zdarma"] for d in vsechny),
        "placenych_vydani": len(placene),
        "cena_min": min(placene) if placene else None,
        "cena_kvartil1": statistics.quantiles(placene, n=4)[0] if len(placene) >= 4 else None,
        "cena_median": statistics.median(placene) if placene else None,
        "cena_kvartil3": statistics.quantiles(placene, n=4)[2] if len(placene) >= 4 else None,
        "hodnoceni_celkem": sum(d["hodnoceni"] for d in vsechny),
        "del_s_hodnocenim": sum(1 for d in vsechny if d["hodnoceni"]),
    }
    (out_dir / "souhrn.json").write_text(json.dumps(souhrn, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(souhrn, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Tvrdá kontrola překryvů nových knih (agent E, 10. 12. 2026) – doplněk k `vylouceni.py kontrola`.

Pravidlo uživatele: převzatá kniha nesmí být na účtech jiujirka/jiujirka2 ani v plánech (překlady, převzetí)
ve stejném jazyce. `vylouceni.py` porovnává autor + název; slabé místo jsou překlady (názvy v různých jazycích),
jiný zápis jména (Sophocles/Sofokles) a díla obsažená v jiné knize (výbory, sbírky, části celku).

Výstup pro ruční kontrolu:
  1. AUTOR: pro každou novou knihu (status OK, nenahraná) všechny záznamy plánu a účtů stejného jazyka
     se stejným autorem (i jen shodné příjmení) – přečíst a porovnat podle originálního názvu.
  2. OBSAH: nová kniha je kapitolou jiné knihy téhož autora a jazyka (nahrané nebo nové), nebo ji obsahuje.
  2b. SPOLEČNÝ TEXT: kapitola (≥ 250 slov) se stejným začátkem textu v nové a jiné knize téhož jazyka (sbírky, výbory).
  3. KLÍČOVÁ SLOVA: `--hledat REGEX` prohledá názvy všech záznamů indexu (všechny zdroje).

  python3 kontrola_prekryvu.py [--trh de,nl] [--hledat 'oedip|prometh']
Rozhodnutí zapsat do `vylouceni-rucne.toml` (+ status `VYLOUCENO` v katalogu přes katalog.save_katalog).
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path

import vylouceni as V

ZDE = Path(__file__).resolve().parent


def n(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trh", default="de,nl,pt,es,da")
    ap.add_argument("--hledat", help="regex nad názvy a autory celého indexu")
    a = ap.parse_args()
    trhy = a.trh.split(",")
    ix = V.Index()
    up = {r.split("\t")[0] for r in (ZDE / "logy" / "upload.tsv").read_text().splitlines() if "\tOK\t" in r}
    kat = json.loads((ZDE / "data" / "katalog.json").read_text(encoding="utf-8"))
    nove = [e for e in kat if e["status"] == "OK" and e["vendor_id"] not in up and e["trh"] in trhy]

    print("# 1. AUTOR – záznamy stejného autora ve stejném jazyce (mimo vlastní katalog)")
    for e in nove:
        j = V.jazyk(e["trh"])
        tk = V.tokeny_autora(e["author"])
        kand = {}
        for t in set(tk[2]):
            kand.update({id(x): x for x in ix.podle_autora.get((j, t[:4]), [])})
        hits = [x for x in kand.values() if x["zdroj"] != "ucet:jiujirka"
                and (V.shoda_autora(tk, x["tokeny"]) or (tk[1] and tk[1] == x["tokeny"][1]))]
        if not hits:
            continue
        r = ix.rucne.get(e["vendor_id"])
        print(f"== {e['trh']} {e['vendor_id']} {e['author']} | {e['title']}" + (f" | ručně: {r['verdikt']}" if r else ""))
        videno = set()
        for x in hits:
            k = (x["zdroj"], tuple(x["nazvy"][:2]))
            if k not in videno:
                videno.add(k)
                print(f"     {x['zdroj']:16} {x['druh'][:28]:28} {x['autor'][:22]:22} {' / '.join(x['nazvy'][:3])[:110]}")

    print("\n# 2. OBSAH – kniha je kapitolou jiné knihy téhož autora a jazyka, nebo ji obsahuje")
    akt = [e for e in kat if (e["status"] == "OK" or e["vendor_id"] in up) and e["trh"] in trhy]
    kap = {}
    for e in akt:
        p = ZDE / "zdroje" / f"{e['slug']}.json"
        if p.exists():
            kap[e["vendor_id"]] = [n(c["title"]) for c in json.loads(p.read_text(encoding="utf-8"))["chapters"]]
    prijmeni = lambda s: n(s).split()[-1] if n(s) else ""
    for e in nove:
        tn = n(re.split(r"[:;.(]", e["title"])[0])
        for f in akt:
            if f is e or f["trh"] != e["trh"] or prijmeni(f["author"]) != prijmeni(e["author"]):
                continue
            fn = n(re.split(r"[:;.(]", f["title"])[0])
            stav = "NAHRÁNO" if f["vendor_id"] in up else "nová"
            if len(tn) >= 6 and any(t == tn or t.startswith(tn + " ") or t.endswith(" " + tn) for t in kap.get(f["vendor_id"], [])):
                print(f"  {e['vendor_id']} {e['title'][:45]!r} je kapitolou {f['vendor_id']} {f['title'][:45]!r} ({stav})")
            if len(fn) >= 6 and fn != tn and any(t == fn or t.startswith(fn + " ") for t in kap.get(e["vendor_id"], [])):
                print(f"  {e['vendor_id']} {e['title'][:45]!r} obsahuje {f['vendor_id']} {f['title'][:45]!r} ({stav})")

    print("\n# 2b. SPOLEČNÝ TEXT – stejná kapitola/povídka (podle začátku textu) v nové a jiné knize téhož jazyka")
    def fold(s: str) -> str:
        s = n((s or "").replace("ß", "ss")).replace("th", "t").replace("ss", "s")
        return re.sub(r"(.)\1", r"\1", s)  # zdvojené hlásky (Grethe/Grete, Thür/Tür)
    otisky: dict[tuple, list] = {}
    for e in akt:
        p = ZDE / "zdroje" / f"{e['slug']}.json"
        if not p.exists():
            continue
        for c in json.loads(p.read_text(encoding="utf-8"))["chapters"]:
            if sum(len(x.split()) for x in c["paragraphs"]) < 250:
                continue
            prvni = next((x for x in c["paragraphs"] if len(x.split()) >= 15), None)
            if prvni:
                klic = (e["trh"], " ".join(fold(prvni).split()[:14]))
                otisky.setdefault(klic, []).append((e, c["title"]))
    nove_id = {e["vendor_id"] for e in nove}
    hlaseno = set()
    for (trh, _), vyskyty in otisky.items():
        knihy = {e["vendor_id"] for e, _ in vyskyty}
        if len(knihy) < 2 or not knihy & nove_id:
            continue
        pary = tuple(sorted(knihy))
        popis = "; ".join(f"{e['vendor_id']} {'NAHRÁNO' if e['vendor_id'] in up else 'nová'} {e['title'][:30]!r} › {tit[:40]!r}"
                          for e, tit in vyskyty)
        if (pary, popis) not in hlaseno:
            hlaseno.add((pary, popis))
            print(f"  {trh}: {popis}")

    if a.hledat:
        print(f"\n# 3. KLÍČOVÁ SLOVA {a.hledat!r}")
        rx = re.compile(a.hledat, re.I)
        for x in ix.zaznamy:
            s = x["autor"] + " | " + " / ".join(x["nazvy"][:3])
            if rx.search(s):
                print(f"  {x['jazyk']} {x['zdroj']:16} {x['druh'][:25]:25} {s[:120]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

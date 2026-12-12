"""Obálky Libri Perennes: kreslení, kontrola a sazba v jednom balíčku (spouštět z 8-expanze-katalogu).

    PY=../3-obalka/.venv/bin/python        # Pillow, numpy, google-genai
    $PY -m obalky_lp stav                   # co chybí: motiv, kresba, kontrola, obálka; kolik zbývá ze stropu
    $PY -m obalky_lp kresli --nanecisto     # co by se kreslilo a kolik obrázků (zdarma)
    $PY -m obalky_lp kresli [--limit N]     # placené: jeden pokus pro každou knihu, dávka Gemini (poloviční cena)
    $PY -m obalky_lp vyzvedni               # vyzvedne přerušené dávky (nikdy neplatí znovu)
    $PY -m obalky_lp nahled                 # archy nezkontrolovaných kreseb → obalky-podklady/nahledy/
    $PY -m obalky_lp schval                 # verdikty z kontrola.jsonl: ok → kresby-lp/<slug>.png
    $PY -m obalky_lp sazej [--force]        # obálky obalky/<slug>.jpg ze schválených kreseb
    $PY -m obalky_lp nahled --obalky        # archy hotových obálek ke kontrole sazby

Verdikt kontroly (píše Claude v session, jeden řádek JSON na kresbu do obalky-podklady/kontrola.jsonl):
    {"slug": "...", "kresba": "kresba-1.png", "verdikt": "ok" | "znovu" | "motiv", "duvod": "..."}
„znovu“ = nakreslit znovu se stejným motivem, „motiv“ = nejdřív přepsat motiv v motivy.jsonl.
Ruční úprava názvu, autora, podtitulu nebo palety na obálce: obalky-podklady/upravy-obalek.toml, sekce [slug].
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections import Counter

from obalky_lp import kresba as K
from obalky_lp import nastaveni as N
from obalky_lp.arch import archy
from obalky_lp.knihy import Kniha, knihy, nacti_jsonl, uloz_stav
from obalky_lp.upravy import kontroly


def verdikty() -> dict[tuple[str, str], dict]:
    out = {}
    if N.KONTROLA.exists():
        for r in N.KONTROLA.read_text(encoding="utf-8").splitlines():
            if r.strip():
                v = json.loads(r)
                out[(v["slug"], v["kresba"])] = v  # pozdější verdikt přepíše dřívější
    return out


def posledni(k: Kniha) -> dict | None:
    pokusy = [p for p in k.stav.get("pokusy", []) if p.get("soubor")]
    return pokusy[-1] if pokusy else None


def v_davkach() -> set[str]:
    """Knihy v zaplacených, ještě nevyzvednutých dávkách: nikdy je neposílat znovu."""
    return {klic.rsplit("#", 1)[0] for d in K._davky() for klic in d["klice"]}


def faze(k: Kniha, v: dict, cekajici: set[str] | None = None) -> str:
    """Kde kniha je: obalka, schvalena, ke-kontrole, v-davce, kreslit, prepsat-motiv, vycerpano, bez-motivu."""
    if cekajici is None:
        cekajici = v_davkach()
    if k.slug in cekajici:
        return "v-davce"
    if k.schvalena.exists():
        return "obalka" if k.obalka.exists() and k.obalka.stat().st_mtime >= k.schvalena.stat().st_mtime else "schvalena"
    if not k.motiv:
        return "bez-motivu"
    p = posledni(k)
    if p is None:
        return "kreslit" if len(k.stav.get("pokusy", [])) < N.MAX_POKUSU else "vycerpano"
    verdikt = v.get((k.slug, p["soubor"]))
    if verdikt is None:
        return "ke-kontrole"
    if verdikt["verdikt"] == "ok":
        return "schvalit"
    if verdikt["verdikt"] == "motiv" and p.get("motiv") == k.motiv:
        return "prepsat-motiv"
    return "kreslit" if len(k.stav.get("pokusy", [])) < N.MAX_POKUSU else "vycerpano"


def _vyber(a) -> list[Kniha]:
    slugy = {s.strip() for t in (a.slugy or []) for s in t.split(",") if s.strip()} or None
    return knihy(vsechny=bool(slugy), slugy=slugy, trh=a.trh)


def cmd_stav(a) -> None:
    v = verdikty()
    seznam = _vyber(a)
    cek = v_davkach()
    c = Counter(faze(k, v, cek) for k in seznam)
    print(f"knih {len(seznam)}: " + ", ".join(f"{f} {c[f]}" for f in
          ("obalka", "schvalena", "schvalit", "ke-kontrole", "v-davce", "kreslit", "prepsat-motiv", "vycerpano", "bez-motivu") if c[f]))
    print(f"strop: použito {K.utraceno()} z {N.STROP_OBRAZKU} obrázků (od 8. 12., s agentem C), zbývá {K.zbyva()}")
    if N.DAVKY_GEMINI.exists():
        print("POZOR: jsou rozpracované dávky, spusť `vyzvedni`")
    if a.vypis:
        for k in seznam:
            if faze(k, v, cek) == a.vypis:
                print(f"  {k.slug}")


def cmd_kresli(a) -> None:
    v = verdikty()
    cek = v_davkach()
    seznam = [k for k in _vyber(a) if faze(k, v, cek) == "kreslit"]
    if a.limit is not None:
        seznam = seznam[:a.limit]
    zbyva = K.zbyva()
    if len(seznam) > zbyva:
        print(f"strop: zbývá {zbyva} obrázků, kreslím jen prvních {zbyva} z {len(seznam)}")
        seznam = seznam[:zbyva]
    print(f"ke kreslení {len(seznam)} knih, použito {K.utraceno()}/{N.STROP_OBRAZKU}")
    if a.nanecisto:
        for k in seznam:
            print(f"  {k.slug} (pokus {K.dalsi_pokus(k)}): {k.motiv}")
        return
    ok, chyby = K.kresli(seznam, "po-jednom" if a.po_jednom else "davka")
    print(f"hotovo: {ok} kreseb, {chyby} chyb; použito {K.utraceno()}/{N.STROP_OBRAZKU}")


def cmd_vyzvedni(a) -> None:
    ok, chyby = K.vyzvedni({k.slug: k for k in knihy(vsechny=True)})
    print(f"vyzvednuto: {ok} kreseb, {chyby} chyb")


def cmd_nahled(a) -> None:
    seznam = _vyber(a)
    if a.obalky:
        polozky = [(k.slug, k.obalka, k.nazev) for k in seznam if k.obalka.exists() and k.schvalena.exists()]
        cesty = archy(polozky, "obalky", pomer=1.5)
    else:
        v = verdikty()
        polozky, index = [], []
        for k in seznam:
            if faze(k, v) != "ke-kontrole":
                continue
            p = posledni(k)
            soubor = k.slozka / p["soubor"]
            var = kontroly(soubor)
            polozky.append((k.slug, soubor, ("! " + "; ".join(var) + " | " if var else "") + k.motiv))
            index.append({"cislo": len(index) + 1, "slug": k.slug, "kresba": p["soubor"], "motiv": k.motiv,
                          "soubor": str(soubor), "varovani": var})
        cesty = archy(polozky, "kresby")
        (N.NAHLEDY / "kresby-index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(polozky)} položek na {len(cesty)} arších:")
    for c in cesty:
        print(f"  {c}")


def cmd_schval(a) -> None:
    v = verdikty()
    n = 0
    N.SCHVALENE.mkdir(exist_ok=True)
    for k in knihy(vsechny=True):
        if faze(k, v) != "schvalit":
            continue
        p = posledni(k)
        shutil.copyfile(k.slozka / p["soubor"], k.schvalena)
        k.stav["schvalena"] = p["soubor"]
        uloz_stav(k.slozka, k.stav)
        n += 1
    print(f"schváleno a zkopírováno do {N.SCHVALENE.name}/: {n}")


def cmd_sazej(a) -> None:
    from obalky_lp.sazba import obalka, uloz
    cil_dir = N.OBALKY if a.vystup is None else a.vystup
    n = preskoceno = 0
    for k in _vyber(a):
        kresba = k.schvalena if k.schvalena.exists() else None
        if kresba is None and not a.bez_kresby:
            continue
        cil = cil_dir / f"{k.slug}.jpg"
        if cil.exists() and not a.force and (kresba is None or cil.stat().st_mtime >= kresba.stat().st_mtime):
            preskoceno += 1
            continue
        uloz(obalka(autor=k.autor, nazev=k.nazev, podnazev=k.podnazev, podtitul=k.podtitul, paleta=k.paleta,
                    kresba=kresba), cil)
        n += 1
        print(f"  {k.slug} ({k.paleta})", flush=True)
    print(f"vysázeno {n} obálek do {cil_dir}, přeskočeno {preskoceno} hotových")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="obalky_lp", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="prikaz", required=True)
    for jmeno in ("stav", "kresli", "vyzvedni", "nahled", "schval", "sazej"):
        p = sub.add_parser(jmeno)
        p.add_argument("--slugy", nargs="+")
        p.add_argument("--trh")
        if jmeno == "stav":
            p.add_argument("--vypis", help="vypsat knihy v dané fázi (např. bez-motivu, ke-kontrole)")
        if jmeno == "kresli":
            p.add_argument("--limit", type=int)
            p.add_argument("--nanecisto", action="store_true")
            p.add_argument("--po-jednom", action="store_true", help="bez dávky (dvojnásobná cena, jen pro pár knih)")
        if jmeno == "nahled":
            p.add_argument("--obalky", action="store_true")
        if jmeno == "sazej":
            p.add_argument("--force", action="store_true")
            p.add_argument("--bez-kresby", action="store_true", help="vysázet i knihy bez kresby (typograficky)")
            p.add_argument("--vystup", type=lambda s: __import__("pathlib").Path(s), help="jiná složka (zkouška)")
    a = ap.parse_args(argv)
    {"stav": cmd_stav, "kresli": cmd_kresli, "vyzvedni": cmd_vyzvedni, "nahled": cmd_nahled,
     "schval": cmd_schval, "sazej": cmd_sazej}[a.prikaz](a)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Podklady pro kreslené obálky nových knih expanze (rozhodnutí uživatele 10. 12. 2026).

Od 11. 12. 2026 kreslí, kontroluje a sází balíček obalky_lp (`python -m obalky_lp`), tento skript už jen připraví dila.json.
Každá nová kniha (status OK, nenahraná) dostane originální perokresbu: motiv píše Claude v session
(obalky-podklady/motivy.jsonl), kreslí `3-obalka` (pdobalka.dila --jen-kresby, placené jen kreslení,
strop 30 USD společný s agentem C), kresbu kontroluje Claude v session (obalky-podklady/kontrola.jsonl).
Schválená kresba se zkopíruje do kresby-lp/<slug>.png a obalky.py ji vysází (režim „kresba“).

  python3 obalky_podklady.py dila            # obalky-podklady/dila.json + obalky.jsonl (knihy s redakcí)
  python3 obalky_podklady.py prevzit         # kresby stejného díla z 3-obalka (0 USD), viz PREVZIT
  python3 obalky_podklady.py schvalene       # schválené kresby z obalky-podklady/kresby → kresby-lp
  python3 obalky_podklady.py stav            # kolik knih má kresbu, motiv, nic
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ZDE = Path(__file__).resolve().parent
POD = ZDE / "obalky-podklady"
KRESBY_LP = ZDE / "kresby-lp"
OBALKA = ZDE.parent / "3-obalka"
KRESBY_PD = POD / "kresby"  # výstup pdobalka.dila --out

# Stejné dílo už má schválenou kresbu v 3-obalka (náš překlad do jiného jazyka) → převzít, 0 USD.
PREVZIT = {
    "mann-tonio-kroger-erstausgabe": "mann-tonio-kroger",
    "mann-der-zauberberg-erster-band": "mann-der-zauberberg",
    "mann-der-zauberberg-zweiter-band": "mann-der-zauberberg",
    "verne-het-stoomhuis": "verne-das-dampfhaus",
    "verne-robur-o-conquistador": "verne-robur-le-conquerant",
    "verne-da-terra-a-lua-viagem-directa-em-97-horas-e-20-minutos": "verne-de-la-terre-a-la-lune",
    "shakespeare-de-koopman-van-venetie": "shakespeare-the-merchant-of-venice",
    "sophocles-koning-oedipus-van-sophocles": "sophocles-οιδιπους-τυραννος",
}


def nove_knihy() -> list[dict]:
    k = json.loads((ZDE / "data" / "katalog.json").read_text(encoding="utf-8"))
    up = ZDE / "logy" / "upload.tsv"
    nahrano = {r.split("\t")[0] for r in up.read_text().splitlines() if "\tOK\t" in r} if up.exists() else set()
    return [e for e in k if e.get("status") == "OK" and e["vendor_id"] not in nahrano]


def schvalena(slozka: Path) -> Path | None:
    st = slozka / "stav.json"
    if not st.exists():
        return None
    d = json.loads(st.read_text(encoding="utf-8"))
    acc = d.get("accepted")
    return slozka / acc if acc and (slozka / acc).exists() else None


def dila() -> None:
    POD.mkdir(exist_ok=True)
    out, specs = [], []
    for i, e in enumerate(nove_knihy(), 1):
        if e["slug"] in PREVZIT:
            continue
        r = ZDE / "redakce" / f"{e['slug']}.json"
        if not r.exists():
            continue
        red = json.loads(r.read_text(encoding="utf-8"))
        out.append({
            "id": e["slug"], "poradi": i, "autor": e["author"], "puvodni_nazev": e["title"],
            "jazyk_originalu": e["trh"], "zanr": e.get("genre") or "", "ton": "", "forma": "",
            "popis_jazyk": e["trh"], "popis": red.get("store_description") or red.get("description") or "",
            "vydani": [{"jazyk": e["trh"], "kniha": e["slug"], "nazev": e["title"], "autor": e["author"]}],
        })
        specs.append({"id": e["slug"], "rezim": "kresba", "rozvrzeni": "B", "paleta": "ostatní",
                      "tmave": False, "ilustrace": "", "duvod": "expanze LP"})
    (POD / "dila.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (POD / "obalky.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in specs), encoding="utf-8")
    print(f"dila.json: {len(out)} děl s redakcí (bez {len(PREVZIT)} převzatých kreseb)")


def _kopiruj(src: Path, slug: str) -> bool:
    KRESBY_LP.mkdir(exist_ok=True)
    cil = KRESBY_LP / f"{slug}.png"
    if cil.exists() and cil.read_bytes() == src.read_bytes():
        return False
    shutil.copyfile(src, cil)
    trasa = src.with_name(src.stem + ".trasa2.json")  # vektorizace trvá minuty, cache jde s kresbou
    if trasa.exists():
        shutil.copyfile(trasa, KRESBY_LP / f"{slug}.trasa2.json")
    return True


def prevzit() -> None:
    n = 0
    for slug, dilo in PREVZIT.items():
        src = schvalena(OBALKA / "obalky" / "perokresba" / dilo)
        if src is None:
            print(f"  {slug}: {dilo} nemá schválenou kresbu")
            continue
        n += _kopiruj(src, slug)
    print(f"převzato {n} kreseb")


def schvalene() -> None:
    n = 0
    for slozka in sorted(KRESBY_PD.glob("*/")):
        src = schvalena(slozka)
        if src is not None:
            n += _kopiruj(src, slozka.name)
    print(f"nových schválených kreseb v kresby-lp: {n}")


def stav() -> None:
    nove = nove_knihy()
    motivy = set()
    if (POD / "motivy.jsonl").exists():
        motivy = {json.loads(r)["id"] for r in (POD / "motivy.jsonl").read_text(encoding="utf-8").splitlines() if r.strip()}
    s = {"kresba": 0, "motiv": 0, "redakce": 0, "nic": 0}
    for e in nove:
        if (KRESBY_LP / f"{e['slug']}.png").exists():
            s["kresba"] += 1
        elif e["slug"] in motivy:
            s["motiv"] += 1
        elif (ZDE / "redakce" / f"{e['slug']}.json").exists():
            s["redakce"] += 1
        else:
            s["nic"] += 1
    print(f"nových knih {len(nove)}: kresba {s['kresba']}, motiv bez kresby {s['motiv']}, "
          f"redakce bez motivu {s['redakce']}, bez redakce {s['nic']}")


if __name__ == "__main__":
    {"dila": dila, "prevzit": prevzit, "schvalene": schvalene, "stav": stav}[sys.argv[1] if len(sys.argv) > 1 else "stav"]()

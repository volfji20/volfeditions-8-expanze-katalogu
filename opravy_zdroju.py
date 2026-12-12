#!/usr/bin/env python3
"""Čištění stažených zdrojů (OCR z nb.no apod.) po `stahni.py`: titulní listy, reklamy nakladatele, výpůjční
lístky, errata, moderní recenze a úvody na začátku a na konci knihy + ruční opravy z `analyza-trhu/<trh>/opravy.toml`.

  python3 opravy_zdroju.py --trh nb [--slug …] [--nahled]

opravy.toml (klíč = slug):
  [hamsun-victoria]
  zacatek = "Møllerens sønn gikk"      # text knihy začíná tímto řetězcem (vše před ním pryč)
  konec = "lyste så blankt fra alle Hjem."  # text končí tímto řetězcem (vše za ním pryč)
  vyhodit = ["OPLYSNINGER"]            # kapitoly s tímto názvem pryč (editorské poznámky)
  nazvy = {"Glahns Død Et Papir Fra 1861 – I" = "Glahns død – I"}
  vlozit_nadpis = [["GLAHNS DØD ET PAPIR FRA 1861", "Glahns død. Et papir fra 1861"]]  # odstavec → nová kapitola

Idempotentní: pracuje nad `zdroje/<slug>.json`, původní stažení si uloží jednou do `data/cache/zdroje-surove/`.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

ZDE = Path(__file__).resolve().parent
SUROVE = ZDE / "data" / "cache" / "zdroje-surove"

SMETI_RE = re.compile(
    r"nasjonalbiblioteket|depotbiblioteket|folkebibliote|bibliotek\b|ex libris|hittil utkommet|copyright|"
    r"bogtrykkeri|boktrykkeri|\bkr\.\s*[0-9]|\boplag\b|\butsolgt\b|\bfaaes\b|\bfåes\b|bøkene kan|låntager|"
    r"forfallsdag|beholdes i uker|art\. nr|samlede verker|i samarbeid med|fontenebøker|\blæs\s*:|^rettelse|"
    r"\btusen\.\s*1[89]|\binnb\.|\bheftet\b|published|privilege of copyright|oversættelsesretten|"
    r"overdagspenger|eftertryk forbudt|alle rettigheter",
    re.I,
)
# recenze a anotace z novin (moderní, chráněné) – jen v krátkých odstavcích na okrajích knihy
RECENZE_RE = re.compile(r"aftenposten|dagbladet|morgenbladet|tidende|verdens gang|«aftenposten»|bergens tidende|"
                        r"ved harald beyer|i denne sin siste bok|bokens dramatiske|er en selvbiografisk", re.I)
ZNAK_SUM = re.compile(r"[a-zæøåäöü][0-9|^]|[0-9][a-zæøåäöü]|[^\w.,;:!?¡¿'\"()«»„“”‘’\-–—]")
KONEC_VETY = tuple(".!?»\"”…)—–")
VYPIS = "--nahled" in sys.argv


def sum_podil(t: str) -> float:
    w = t.split()
    if not w:
        return 1.0
    return sum(1 for x in w if ZNAK_SUM.search(x.lower())) / len(w)


def je_smeti_odstavec(t: str, okraj: bool) -> bool:
    w = t.split()
    if not w:
        return True
    ma_slovo = re.search(r"[A-Za-zæøåÆØÅäöüÄÖÜ]{2,}", t) is not None
    if not ma_slovo or (len(w) >= 4 and sum_podil(t) > 0.4):
        return True
    if okraj and len(w) >= 3 and sum_podil(t) > 0.3:
        return True
    if okraj and len(w) < 150 and (SMETI_RE.search(t) or RECENZE_RE.search(t)):
        return True
    if len(w) < 40 and re.search(r"nasjonalbiblioteket|depotbiblioteket|folkebibliote|ex libris", t, re.I):
        return True
    return False


def orez_konec_odstavce(t: str) -> str:
    """„… alle Hjem. f/i © m © o o“ → „… alle Hjem.“ (smetí za poslední větou)."""
    m = list(re.finditer(r"[.!?»”…]", t))
    if not m:
        return t
    zbytek = t[m[-1].end():].strip()
    if zbytek and len(zbytek.split()) <= 8 and (sum_podil(zbytek) > 0.2 or not re.search(r"[a-zæøå]{3}", zbytek)):
        return t[:m[-1].end()].rstrip()
    return t


def _vzor_nazvu(t: str) -> str:
    """Název pro regex tolerantní k OCR: znaky mimo ASCII = libovolný znak, mezery pružně."""
    t = re.sub(r"\([^)]*\)", "", t).strip(" .")
    out = []
    for ch in t:
        if ch.isspace():
            out.append(r"\s*")
        elif ch.isascii() and ch.isalnum():
            out.append(re.escape(ch))
        elif ch in "-–&":
            out.append(r"\s*.?\s*")
        else:
            out.append(".")
    return "".join(out)


def zahlavi_vzory(e: dict) -> list[re.Pattern]:
    """Živá záhlaví a archové značky slepené do textu: „6 — Hamsun: Benoni.“, „Krohg: Albertine. 1“,
    „Amtmandens Døttre. 11. 17“, „5. Under høststjærnen 65“, „— Knut Hamsun : Den sidste Glæde“, „9 — F. Skj.“."""
    tit = e.get("title") or ""
    nazvy = {tit, tit.split(":")[-1].strip()}
    nazvy = [n for n in nazvy if len(n) >= 4]
    autor = (e.get("author") or "").split()[-1]
    T = "(?:" + "|".join(_vzor_nazvu(n) for n in nazvy) + ")"
    A = _vzor_nazvu(autor)
    vicesl = any(len(n.split()) >= 2 for n in nazvy)
    v = [
        # archová značka: číslo — název/autor/zkratka.
        rf"(?<!\S)\d{{1,3}}\s?\*?\s*[—–]\s*(?:(?:Knut\s+)?{A}\s*[:.]?\s*)?(?:{T}|{A}|(?:[A-ZÆØÅ][a-zæøå]{{0,4}}\.\s?){{1,3}})\.?(?=\s|$)",
        # „— Knut Hamsun : Den sidste Glæde“
        rf"—\s*(?:Knut\s+)?{A}\s*:\s*{T}\.?",
        # „Krohg: Albertine. 1“
        rf"(?<!\S){A}\s*:\s*{T}\.?\s*\d{{1,3}}\b",
    ]
    if vicesl:
        v += [
            # „Amtmandens Døttre. 11. 17“, „Fra Kristiania-Bohemen. 14“, „Redaktør Lynge 1“ (jen víceslovné názvy)
            rf"(?<!\S){T}\.?\s*(?:[IVX0-9]{{1,4}}\.\s*)?\d{{1,3}}\b(?!\s*(?:år|aar|dager|Dage|kroner|Kroner|Mand|mann))",
            # „5. Under høststjærnen 65“, „36 Siste Kapitel.“
            rf"(?<!\S)\d{{1,3}}\.?\s+{T}(?:\s+\d{{1,3}}\b|\.(?=\s))",
        ]
    return [re.compile(x, re.I if False else 0) for x in v]


# technické patičky digitálních knihoven (PG, DBNL, Runeberg): pryč vždy; obsah jen krátký
PATICKY_RE = re.compile(
    r"(?i)^(?:[^–]{0,40}– )?(in dezelfde reeks.*|nieuwe romans\.?|bij denzelfden uitgever.*|verlagsanzeigen?|anzeigen|"
    r"correcties|corrections|notes|anmerkungen \(wikisource\)|opmerkingen van de bewerker|overzicht aangebrachte correcties|documentgeschiedenis|externe referenties|verbeteringen|codering|colofon\b.*|metadata|"
    r"afskriverens rettelser|lista de erros corrigidos|transcriber.?s? notes?:?|anmerkungen zur transkription|hinweise zur transkription|"
    r"notas? del transcriptor.*|notas? do transcritor.*|errata|end of (the )?project gutenberg.*)[.:]?$")
PREPIS_RE = re.compile(r"(?i)^(anmerkungen zur transkription|hinweise zur transkription|afskriverens (bemærkninger|rettelser)|"
                       r"notas? del transcriptor|notas? do transcritor|nota de transcrição|notas de transcrição|"
                       r"correcties gemaakt door|opmerkingen van de bewerker|transcriber.?s? notes?|errata corrigida)")
PREPIS_OBSAH_RE = re.compile(r"(?i)transcriptor|presente transcripci|transcrição|transcritor|transkription|transkribiert|"
                             r"afskriver|bewerker|libro electrónico|livro electrónico|e-book|ebook|project gutenberg|"
                             r"dominio público|domínio público|public domain|publiek domein|gemeinfrei|offentlig ejendom")
OBSAH_RE = re.compile(r"(?i)^([íi]ndice|inhalt|inhaltsverzeichni(s|ß|ss)|inhalt des \w+ (bandes|theil(e)?s|teil(e)?s)|inhoud|inhoudsopgave|indholds?(fortegnelse)?|innhold|in vorbereitung:?|"
                      r"(obras )?do mesmo au(c)?tor|obras de .*)\.?$")


CISLO_STRANY_RE = re.compile(r"\s?\{\d{1,4}\.?\}")


def pryc_cisla_stran(z: dict) -> list[str]:
    """Čísla stran PG (<span class="pn">{12}</span>) vlepená do textu; odstavec jen s číslem pryč."""
    n, n_ini = 0, [0]
    for c in z.get("chapters") or []:
        nove = []
        for odst in c.get("paragraphs") or []:
            o2 = CISLO_STRANY_RE.sub("", odst)
            if o2 != odst:
                n += 1
                if not o2.strip():
                    continue
            nove.append(o2)
        # iniciála jako samostatný odstavec („H“ + „et was…“) → spojit
        spoj = []
        for odst in nove:
            if spoj and len(spoj[-1]) == 1 and spoj[-1].isupper() and odst[:1].islower():
                spoj[-1] += odst
                n_ini[0] += 1
            else:
                spoj.append(odst)
        c["paragraphs"] = spoj
    return ([f"čísla stran {{n}}: {n} odstavců"] if n else []) + ([f"iniciály spojeny: {n_ini[0]}"] if n_ini[0] else [])


# úvodní/závěrečná kapitola, která začíná poznámkou přepisovatele (es/pt PG: titulní list, seznamy nakladatele, cizí medailon)
TRANSKRIPCE_KAP_RE = re.compile(r"(?i)^\s*(notas? de(l)? transcrip|notas? del? transcriptor|notas? do transcritor|nota de transcrição|"
                                r"transcriber.?s note|anmerkungen zur transkription|opmerkingen van de bewerker)")


def pryc_paticky(z: dict) -> list[str]:
    ch = z.get("chapters") or []
    nove, pryc = [], []
    for i_c, c in enumerate(ch):
        par0 = (c.get("paragraphs") or [""])[0] if c.get("paragraphs") else ""
        if (i_c == 0 or i_c == len(ch) - 1) and len(ch) > 2 and TRANSKRIPCE_KAP_RE.match(par0) \
                and sum(len(p.split()) for p in c["paragraphs"]) < 700:
            pryc.append(f"{(c.get('title') or '')[:30]} (poznámka přepisovatele + titulní list)")
            continue
        t = (c.get("title") or "").strip()
        w = sum(len(p.split()) for p in c.get("paragraphs") or [])
        if (PATICKY_RE.match(t) and w < 3000) or (OBSAH_RE.match(t) and w < 1000 and len(ch) > 1):
            pryc.append(t)
        else:
            nove.append(c)
    z["chapters"] = nove
    zmeny = [f"patičky/obsah pryč: {', '.join(pryc)}"] if pryc else []
    # poznámky přepisovatele uvnitř odstavců: na konci knihy vše od nich dál, na začátku jen ony (+ text hned za nadpisem)
    if nove:
        # v každé kapitole (spojené díly mají poznámky přepisovatele na konci každého dílu): od nadpisu poznámek do konce kapitoly
        for ci, c in enumerate(nove):
            par = c["paragraphs"]
            for j in range(max(0, len(par) - 80), len(par)):
                if PREPIS_RE.match(par[j].strip()) and not (j < 3 and len(par) > 15):  # poznámka na začátku dlouhé kapitoly: řeší se níže
                    zmeny.append(f"{'konec' if ci == len(nove) - 1 else f'kap. {ci}'}: poznámky přepisovatele pryč ({len(par) - j} odst.)")
                    del par[j:]
                    break
        par = nove[0]["paragraphs"]
        pred = len(par)
        par[:] = [x for i_, x in enumerate(par) if i_ >= 10 or not PREPIS_OBSAH_RE.search(x)]
        if len(par) != pred:
            zmeny.append(f"začátek: věty přepisovatele pryč ({pred - len(par)} odst.)")
        for j in range(min(10, len(par)) - 1, -1, -1):
            if PREPIS_RE.match(par[j].strip()):
                konec = j + 2 if len(par[j].split()) <= 5 and j + 1 < len(par) else j + 1
                zmeny.append(f"začátek: poznámka přepisovatele pryč ({konec - j} odst.)")
                del par[j:konec]
        z["chapters"] = [c for c in nove if c["paragraphs"]]
    return zmeny


def cisti_knihu(z: dict, opr: dict, e: dict | None = None) -> list[str]:
    zmeny: list[str] = []
    ch = [c for c in z.get("chapters") or [] if c.get("paragraphs")]

    # chybné kódování (Mac Roman přečtené jako cp1252): „‰“ = ä, „ˆ“ = ö
    if opr.get("kodovani_mac"):
        tab = {"‰": "ä", "ˆ": "ö", "ƒ": "Ä", "÷": "Ö"}
        for c in ch:
            c["title"] = "".join(tab.get(x, x) for x in c["title"])
            c["paragraphs"] = ["".join(tab.get(x, x) for x in p) for p in c["paragraphs"]]
        zmeny.append("oprava kódování ‰→ä, ˆ→ö")
    # obsah (SISÄLLYS) jako samostatná krátká kapitola pryč
    ch = [c for c in ch if not (re.match(r"(?i)^(sisällys|sisällysluettelo)\b", c["title"].strip())
                                and sum(len(p.split()) for p in c["paragraphs"]) < 300 and len(ch) > 1)]
    if opr.get("spojit_zalomene"):  # natvrdo zalomené řádky prózy → mezera; krátké řádky (verše) zůstávají
        rx_z = re.compile(r"(?<=[^\n]{%d})\n(?=\S)" % int(opr["spojit_zalomene"]))
        n_z = 0
        for c in ch:
            nove_p = [rx_z.sub(" ", p) for p in c["paragraphs"]]
            n_z += sum(a != b for a, b in zip(nove_p, c["paragraphs"]))
            c["paragraphs"] = nove_p
        zmeny.append(f"zalomené řádky spojeny v {n_z} odst.")
    for vz, repl in opr.get("nahradit_vzor", []):
        rx = re.compile(vz)
        for c in ch:
            c["paragraphs"] = [re.sub(r"\s+", " ", rx.sub(repl, p)).strip() for p in c["paragraphs"]]
    if opr.get("vyhodit_kapitoly"):  # ruční výběr z opravy.toml: bez limitu délky
        rx = re.compile(opr["vyhodit_kapitoly"])
        pred = len(ch)
        ch = [c for c in ch if not rx.match(c["title"].strip())]
        zmeny.append(f"ručně pryč {pred - len(ch)} kapitol")
    if opr.get("vyhodit_vzor_nazvu"):
        rx = re.compile(opr["vyhodit_vzor_nazvu"])
        pred = len(ch)
        ch = [c for c in ch if not (rx.match(c["title"].strip()) and sum(len(p.split()) for p in c["paragraphs"]) < 2000)]
        if len(ch) != pred:
            zmeny.append(f"pryč {pred - len(ch)} kapitol (obsah/poznámky/opravy)")
    # dělení podle nadpisů ve verzálkách a čísel kapitol („KUN BÉLA ELREPÜL“, „ELSŐ FEJEZET“, „I.“, „12.“)
    if opr.get("rozdelit_verzalky"):
        vse = [p for c in ch for p in c["paragraphs"]]
        def je_nadpis(p: str) -> bool:
            q = p.strip().rstrip(",.")
            if q == "§§ODDIL§§":
                return False
            if re.fullmatch(r"[IVXLC]{1,7}|[0-9]{1,3}", q):
                return True
            pis = re.sub(r"[^A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüűÄÖÜäöüß]", "", q)
            return (len(pis) >= 3 and pis.upper() == pis and len(q.split()) <= 10 and not q.endswith(":")
                    and not re.match(r"^[-–—]", q))
        # obsah na začátku („TARTALOM“, „ELSŐ RÉSZ MÁSODIK RÉSZ …“) pryč, jinak se slije s 1. kapitolou a zmizí s ní
        vse = [p for p in vse[:12] if not (len(re.findall(r"(?i)\b(rész|könyv|kötet|fejezet)\b", p)) >= 2 and je_nadpis(p))] + vse[12:]
        nove: list[dict] = []
        uvod: list[str] = []
        for p in vse:
            if je_nadpis(p):
                q = p.strip().rstrip(",")
                if nove and not nove[-1]["paragraphs"] and not re.match(r"(?i)tartalom\b", nove[-1]["title"]):
                    nove[-1]["title"] += " – " + q  # „ELSŐ RÉSZ“ + „1“
                else:
                    nove.append({"title": q, "paragraphs": []})
                continue
            (nove[-1]["paragraphs"] if nove else uvod).append(p)
        # krátké úvodní kapitoly (jméno autora, název, TARTALOM, podtitul) pryč
        while nove and sum(len(x.split()) for x in nove[0]["paragraphs"]) < 40:
            nove.pop(0)
        if len(nove) >= 3:
            ch = [c for c in nove if c["paragraphs"]]
            zmeny.append(f"rozděleno podle verzálek/čísel na {len(ch)} kapitol")
            if opr.get("vyhodit_vzor_nazvu"):
                rx = re.compile(opr["vyhodit_vzor_nazvu"])
                ch = [c for c in ch if not (rx.match(c["title"].strip()) and sum(len(p.split()) for p in c["paragraphs"]) < 2000)]
    for vz in opr.get("smazat_vzor", []):
        rx = re.compile(vz)
        for c in ch:
            pred = len(c["paragraphs"])
            c["paragraphs"] = [p for p in c["paragraphs"] if not rx.search(p)]
            if len(c["paragraphs"]) != pred:
                zmeny.append(f"smazáno podle vzoru {pred - len(c['paragraphs'])}× „{vz[:25]}“")
    # rozdělení jednolité kapitoly: podle obsahu v 1. odstavci („Onnen tähti. Satu … Matin ulkomaanmatka.“)
    # nebo podle vzoru nadpisu („Ensimmäinen luku“, „Toinen näytös.“)
    if opr.get("rozdelit_obsah") or opr.get("rozdelit_vzor"):
        vse = [p for c in ch for p in c["paragraphs"]]
        nadpisy: set[str] = set()
        if opr.get("rozdelit_obsah"):
            toc = vse.pop(0)
            nadpisy = {re.sub(r"\s+", " ", t).strip(" .") for t in re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÅ0-9»\"])", toc) if t.strip()}
        rx = re.compile(opr["rozdelit_vzor"]) if opr.get("rozdelit_vzor") else None
        nove: list[dict] = []
        uvod: list[str] = []
        for p in vse:
            q = p.strip().strip(" .")
            if (q in nadpisy and len(q) < 120) or (rx and rx.match(p.strip())):
                nove.append({"title": q, "paragraphs": []})
                continue
            (nove[-1]["paragraphs"] if nove else uvod).append(p)
        if uvod and nove:
            nove[0]["paragraphs"] = uvod + nove[0]["paragraphs"] if not opr.get("uvod_pryc") else nove[0]["paragraphs"]
        for i_ in range(len(nove) - 2, -1, -1):  # prázdný nadpis („Zweites Buch“) → předpona dalšího („Zweites Buch – 1“)
            if not nove[i_]["paragraphs"]:
                nove[i_ + 1]["title"] = f"{nove[i_]['title']} – {nove[i_ + 1]['title']}"
        nove = [c for c in nove if c["paragraphs"]]
        zmeny.append(f"rozděleno na {len(nove)} kapitol")
        ch = nove
    # nadpis, který je ve skutečnosti věta z textu („M-am dus cu toată timiditatea mea…“) → zpět do textu,
    # oddíly očíslovat římsky
    if opr.get("veta_nadpis_do_textu"):
        rim = ["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII","XIV","XV","XVI","XVII","XVIII","XIX","XX"]
        n = 0
        for c in ch:
            t = c["title"].strip()
            if len(t.split()) >= 5 or t.endswith((":", ".", "!", "?", "…")):
                c["paragraphs"] = [t] + c["paragraphs"]
                n += 1
                c["title"] = rim[min(n, 20) - 1]
            elif n == 0 and c is ch[0]:
                n = 1
                c["title"] = "I"
        zmeny.append("věty z nadpisů vráceny do textu")
    # ruční výběr kapitol (svazek obsahuje víc děl): [od, do) podle pořadí ve staženém zdroji
    if opr.get("ponechat_kapitoly"):
        a_, b_ = opr["ponechat_kapitoly"]
        ch = ch[a_:b_]
        zmeny.append(f"ponechány kapitoly {a_}–{b_ - 1}")
    # odstavec „ELSŐ FEJEZET amelyben …“ = nadpis kapitoly s obsahem: nadpis z regexu (skupina 1), zbytek jako 1. odstavec;
    # následující číslovaný oddíl se k němu připojí („Első fejezet – 1“), prázdný nadpis knihy/části se předřadí
    if opr.get("vzor_nadpisu_odstavce"):
        rx = re.compile(opr["vzor_nadpisu_odstavce"])
        nove_ch: list[dict] = []
        for c in ch:
            akt = {"title": c["title"], "paragraphs": []}
            nove_ch.append(akt)
            for p in c["paragraphs"]:
                m = rx.match(p.strip())
                if m:
                    zbytek = p.strip()[m.end():].strip()
                    akt = {"title": m.group(1).strip().capitalize(), "paragraphs": [zbytek] if zbytek else [], "_hl": True}
                    nove_ch.append(akt)
                else:
                    akt["paragraphs"].append(p)
        out_: list[dict] = []
        prefix = ""
        for c in nove_ch:
            if not c["paragraphs"] and not c.get("_hl"):
                prefix = c["title"].strip().rstrip(".").capitalize() + " – "
                continue
            if out_ and out_[-1].get("_hl") and len(out_[-1]["paragraphs"]) <= 1 and not c.get("_hl"):
                prev = out_.pop()
                c = {"title": f"{prev['title']} – {c['title']}", "paragraphs": prev["paragraphs"] + c["paragraphs"]}
            if prefix:
                c = dict(c, title=prefix + c["title"])
                prefix = ""
            out_.append(c)
        ch = [{k: v for k, v in c.items() if k != "_hl"} for c in out_ if c["paragraphs"]]
        zmeny.append(f"nadpisy kapitol z odstavců → {len(ch)} kapitol")
    # ruční začátek a konec
    if opr.get("zacatek"):
        zac = opr["zacatek"]
        for i, c in enumerate(ch):
            for j, p in enumerate(c["paragraphs"]):
                k = p.find(zac)
                if k >= 0:
                    c["paragraphs"] = [p[k:]] + c["paragraphs"][j + 1:]
                    ch = ch[i:]
                    zmeny.append(f"začátek „{zac[:30]}“")
                    break
            else:
                continue
            break
        else:
            raise SystemExit(f"zacatek nenalezen: {zac}")
    if opr.get("konec"):
        kon = opr["konec"]
        for i in range(len(ch) - 1, -1, -1):
            c = ch[i]
            for j in range(len(c["paragraphs"]) - 1, -1, -1):
                p = c["paragraphs"][j]
                k = p.rfind(kon)
                if k >= 0:
                    c["paragraphs"] = c["paragraphs"][:j] + [p[:k + len(kon)]]
                    ch = ch[:i + 1]
                    zmeny.append(f"konec „{kon[:30]}“")
                    break
            else:
                continue
            break
        else:
            raise SystemExit(f"konec nenalezen: {kon}")
    if opr.get("konec_doplnit") and ch and ch[-1]["paragraphs"]:
        ch[-1]["paragraphs"][-1] = ch[-1]["paragraphs"][-1].rstrip() + opr["konec_doplnit"]
    for stare, nove in opr.get("nahradit", []):
        n = 0
        for c in ch:
            for j, p in enumerate(c["paragraphs"]):
                if stare in p:
                    c["paragraphs"][j] = p.replace(stare, nove)
                    n += 1
        if not n:
            raise SystemExit(f"nahradit: nenalezeno „{stare}“")
        zmeny.append(f"náhrada „{stare[:25]}“ ×{n}")
    for za, nove in opr.get("vlozit_odstavce", []):
        for c in ch:
            j = next((j for j, p in enumerate(c["paragraphs"]) if p.rstrip().endswith(za)), None)
            if j is not None:
                c["paragraphs"][j + 1:j + 1] = nove
                zmeny.append(f"vloženo {len(nove)} odst. za „{za[:25]}“")
                break
        else:
            raise SystemExit(f"vlozit_odstavce: nenalezeno „{za}“")
    for t in opr.get("vyhodit", []):
        pred = len(ch)
        ch = [c for c in ch if c["title"] != t]
        if len(ch) != pred:
            zmeny.append(f"pryč kapitola {t}")
    for stary, novy in (opr.get("nazvy") or {}).items():
        for c in ch:
            if c["title"] == stary:
                c["title"] = novy
                zmeny.append(f"název {stary} → {novy}")
    smaz = set(opr.get("smazat_odstavce", []))
    if smaz:
        for c in ch:
            c["paragraphs"] = [p for p in c["paragraphs"] if p.strip() not in smaz]
    # přejmenování a sloučení podle pořadí (indexy po výběru, začátku, konci a vyhození)
    for idx, novy in (opr.get("nazvy_poradi") or {}).items():
        ch[int(idx)]["title"] = novy
        zmeny.append(f"název [{idx}] → {novy}")
    for idx in sorted(opr.get("sloucit", []), reverse=True):
        ch[idx - 1]["paragraphs"].extend(ch[idx]["paragraphs"])
        del ch[idx]
        zmeny.append(f"sloučena [{idx}]")
    # odstavce, které jsou ve skutečnosti nadpisy (název povídky na konci předchozí kapitoly)
    if opr.get("nadpis_odstavce"):
        cile = {t.strip().rstrip("."): t for t in opr["nadpis_odstavce"]}
        nove_ch: list[dict] = []
        for c in ch:
            akt = {"title": c["title"], "paragraphs": []}
            nove_ch.append(akt)
            for p in c["paragraphs"]:
                q = p.strip().rstrip(".")
                if q in cile:
                    akt = {"title": cile[q].strip(), "paragraphs": []}
                    nove_ch.append(akt)
                    zmeny.append(f"nadpis z odstavce „{q[:30]}“")
                else:
                    akt["paragraphs"].append(p)
        for i, c in enumerate(nove_ch[:-1]):  # prázdný nadpis povídky před „I.“ → „Název – I.“
            if not c["paragraphs"] and c["title"].rstrip(".") in cile:
                nove_ch[i + 1]["title"] = f"{c['title']} – {nove_ch[i + 1]['title']}"
        ch = [c for c in nove_ch if c["paragraphs"]]
    if opr.get("precislovat"):  # římské číslování kapitol po pořadí (zdroj má zdvojená čísla)
        rim = ["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII","XIV","XV","XVI","XVII","XVIII","XIX","XX",
               "XXI","XXII","XXIII","XXIV","XXV","XXVI","XXVII","XXVIII","XXIX","XXX"]
        for i, c in enumerate(ch):
            c["title"] = rim[i] + "."
        zmeny.append(f"přečíslováno {len(ch)} kapitol")
    for hledat, nadpis in opr.get("vlozit_nadpis", []):
        for i, c in enumerate(ch):
            for j, p in enumerate(c["paragraphs"]):
                k = p.find(hledat)
                if k >= 0:
                    pred, po = p[:k].strip(), p[k + len(hledat):].strip()
                    nova = {"title": nadpis, "paragraphs": ([po] if po else []) + c["paragraphs"][j + 1:]}
                    c["paragraphs"] = c["paragraphs"][:j] + ([pred] if pred else [])
                    ch.insert(i + 1, nova)
                    zmeny.append(f"nadpis {nadpis}")
                    break
            else:
                continue
            break

    # obsah ve verzálkách / „TARTALOM …“ v prvních kapitolách (hu)
    if opr.get("toc_pryc"):
        for c in ch[:2]:
            pred = len(c["paragraphs"])
            def je_toc(p: str) -> bool:
                pis = re.sub(r"[^A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű]", "", p)
                return (bool(re.match(r"(?i)^(tartalom|fejezetek)\b", p.strip())) or
                        (len(p.split()) >= 6 and pis and sum(ch_.isupper() for ch_ in pis) / len(pis) > 0.7))
            c["paragraphs"] = [p for p in c["paragraphs"] if not je_toc(p)]
            if len(c["paragraphs"]) != pred:
                zmeny.append(f"pryč obsah ({pred - len(c['paragraphs'])} odst.)")
        ch = [c for c in ch if c["paragraphs"]]
    # dramata: scény do jednání (název scény zůstane jako mezititulek „SCENA I“); restart „SCENA I“ bez nadpisu
    # jednání = nové jednání; samotná římská čísla uvnitř scén = mezititulky
    if opr.get("sceny_do_jednani"):
        rx = re.compile(r"(?i)^(\w+\s+)?(scena|scène|scene|kohtaus|jelenet)\b")
        rx1 = re.compile(r"(?i)^((scena|scène|scene|kohtaus|jelenet)\s+(i|1)\.?|első jelenet\.?)$")
        rxakt = re.compile(r"(?i)^(actul|akt|act|näytös|felvonás)\b|\b(näytös|felvonás)\b")
        nove_ch: list[dict] = []
        akt = None
        sceny = 0
        n_akt = 0
        for c in ch:
            t = c["title"].strip()
            if rx.match(t):
                if akt is None or (rx1.match(t) and sceny > 0):
                    n_akt += 1
                    akt = {"title": f"ACTUL {['I','II','III','IV','V','VI'][min(n_akt, 6) - 1]}", "paragraphs": []}
                    nove_ch.append(akt)
                    sceny = 0
                akt["paragraphs"].extend([t.upper()] + c["paragraphs"])
                sceny += 1
            elif akt is not None and re.fullmatch(r"[IVX]{1,4}\.?", t):
                akt["paragraphs"].extend([t] + c["paragraphs"])
            else:
                nove_ch.append(c)
                if rxakt.search(t):
                    akt = c
                    sceny = 0
                    n_akt += 1
                else:
                    akt = None
        ch = nove_ch
        zmeny.append(f"scény sloučeny do jednání → {len(ch)} kapitol")
    # titulní list z Gutenbergu (fi): podtitul, „Kirj.“, AUTOR, „Helsingissä, … 1929.“ / „Julkaistu ensimmäisen kerran …“
    if ch and ch[0]["paragraphs"]:
        par = ch[0]["paragraphs"]
        kirj = next((i for i, p in enumerate(par[:6]) if re.match(r"(?i)^(kirj\.|kirjoittanut|kirjoitti|suomentanut|suom\.)", p.strip())), None)
        if kirj is not None:
            konec_tl = kirj
            for i, p in enumerate(par[:10]):
                if i > kirj and len(p.split()) < 40 and (re.search(r"(?i)julkaistu|kustan|helsing|porvoo|hämeenlinn|jyväskylä|tampere|turu|oulu|kuopio|viipuri|wsoy|otava|\b1[89][0-9]{2}\b", p) or p.strip().isupper()):
                    konec_tl = i
            zmeny.append(f"titulní list pryč ({konec_tl + 1} odst.)")
            del par[:konec_tl + 1]
    # automaticky: začátek (titulní listy, reklamy) – jen v prvních odstavcích knihy
    while ch:
        par = ch[0]["paragraphs"]
        while par and not opr.get("bez_smeti") and je_smeti_odstavec(par[0], okraj=True):
            zmeny.append(f"pryč úvodní „{par[0][:40]}“")
            par.pop(0)
        if par:
            break
        ch.pop(0)
    # konec (reklamy, lístky, recenze, errata, smetí za poslední větou)
    while ch:
        par = ch[-1]["paragraphs"]
        while par and not opr.get("bez_smeti") and je_smeti_odstavec(par[-1], okraj=True):
            # skutečný závěr knihy se slepenou reklamou / lístkem: uříznout jen od smetí
            m = SMETI_RE.search(par[-1]) or RECENZE_RE.search(par[-1])
            pred_t = par[-1][:m.start()].rstrip() if m else ""
            if m and pred_t and sum_podil(pred_t) < 0.15 and (len(pred_t.split()) >= 25 or
                                                                re.search(r"[.!?»”…]$", pred_t)):
                pred = par[-1][:m.start()]
                mm = list(re.finditer(r"[.!?»”…]", pred))
                par[-1] = pred[:mm[-1].end()].rstrip() if mm else pred.rstrip()
                zmeny.append(f"ořez koncového „…{par[-1][-40:]}“")
                break
            zmeny.append(f"pryč koncový „{par[-1][:40]}“")
            par.pop()
        if par and opr.get("bez_smeti"):  # PG/TEI texty: konec neořezávat (uřízlo by závěrečné „"“ nebo „)“)
            break
        if par:
            orez = orez_konec_odstavce(par[-1])
            if orez != par[-1]:
                zmeny.append(f"ořez konce „{par[-1][len(orez):][:30]}“")
                par[-1] = orez
            break
        ch.pop()
    # živá záhlaví a archové značky
    if e is not None and not opr.get("bez_zahlavi"):
        vz = zahlavi_vzory(e)
        nalez: list[str] = []
        for c in ch:
            for j, p in enumerate(c["paragraphs"]):
                p2 = p
                for rx in vz:
                    p2 = rx.sub(lambda m: (nalez.append(m.group(0)), " ")[1], p2)
                if p2 != p:
                    c["paragraphs"][j] = re.sub(r"\s+", " ", p2).strip()
        if nalez:
            zmeny.append(f"záhlaví ×{len(nalez)}: " + " | ".join(dict.fromkeys(nalez[:8])))
    # uvnitř knihy: razítka knihoven, krátké smetí; kapitoly se smetím v názvu sloučit s předchozí
    for c in ch:
        pred = len(c["paragraphs"])
        for j, p in enumerate(c["paragraphs"]):
            # razítko knihovny uprostřed odstavce: vyjmout jen razítko
            p2 = re.sub(r"(?:\S{1,4}\s+){0,2}\S*(?:nasjonalbibliotek|depotbibliotek|folkebibliotek)\S*(?:\s+\S{1,6}){0,2}", " ", p, flags=re.I)
            if p2 != p:
                zmeny.append(f"{c['title'][:15]}: razítko „{p[:0]}…“")
                p = c["paragraphs"][j] = re.sub(r"\s+", " ", p2).strip()
            m = re.search(r"\(utsolgt\)|\b[0-9]+\.\s*tusen\.\s*1[89][0-9]{2}|\bhittil utkommet\b", p, re.I)
            if m and len(p[:m.start()].split()) >= 3:
                mm = list(re.finditer(r"[.!?»”…]", p[:m.start()]))
                if mm:
                    c["paragraphs"][j] = p[:mm[-1].end()]
                    zmeny.append(f"{c['title'][:15]}: uříznuto „{p[mm[-1].end():][:40]}“")
        vse = list(c["paragraphs"])
        if not opr.get("bez_smeti"):
            c["paragraphs"] = [p for p in c["paragraphs"] if not je_smeti_odstavec(p, okraj=False)]
        if len(c["paragraphs"]) != pred:
            zmeny.append(f"{c['title'][:15]}: pryč {pred - len(c['paragraphs'])} odst.")
            if VYPIS:
                for x in [p for p in vse if je_smeti_odstavec(p, okraj=False)]:
                    zmeny.append(f"      ✂ {x[:110]}")
    out: list[dict] = []
    predpona = ""  # kapitola jen s nadpisem (název povídky před „I.“): nadpis přejde do další kapitoly
    for i_c, c in enumerate(ch):
        if predpona:
            c["title"] = f"{predpona} – {c['title']}" if c["title"].strip() else predpona
            predpona = ""
        kratka = sum(len(p.split()) for p in c["paragraphs"]) < 5
        if (kratka and opr.get("bez_smeti") and i_c + 1 < len(ch) and c["title"].strip()
                and not re.search(r"bibliote|trykkeri|forlag", c["title"], re.I) and sum_podil(c["title"]) <= 0.3):
            predpona = (c["title"].strip() + (" " + " ".join(c["paragraphs"]) if c["paragraphs"] else "")).strip()
            zmeny.append(f"nadpis „{c['title'][:20]}“ připojen k další kapitole")
            continue
        if out and (re.search(r"bibliote|trykkeri|forlag", c["title"], re.I)
                    or (sum_podil(c["title"]) > 0.3 and sum(len(p.split()) for p in c["paragraphs"]) < 300)
                    or (sum(len(p.split()) for p in c["paragraphs"]) < 5
                        and not re.match(r"(?i)^(acto|akt|aufzug|bedrijf|handling|ato|act)\b", c["title"].strip()))):
            prev = out[-1]["paragraphs"]
            par = c["paragraphs"]
            if prev and par and not prev[-1].rstrip().endswith(KONEC_VETY):
                prev[-1] = f"{prev[-1]} {par[0]}"
                par = par[1:]
            prev.extend(par)
            zmeny.append(f"sloučena kapitola „{c['title'][:20]}“")
        elif c["paragraphs"]:
            out.append(c)
    # první kapitola s nadpisem „Autor – Název – …“ (titulní list z MEK)
    if out and e is not None:
        prijmeni = (e.get("author") or "").split()[-1].lower() if e.get("author") else ""
        t0 = out[0]["title"]
        if prijmeni and prijmeni[:5] in t0.lower():
            if sum(len(p.split()) for p in out[0]["paragraphs"]) < 300 and len(out) > 1:
                zmeny.append(f"pryč titulní kapitola „{t0[:30]}“")
                out.pop(0)
            else:
                casti = [x.strip() for x in t0.split(" – ") if x.strip() and prijmeni[:5] not in x.lower()
                         and x.strip().lower() != (e.get("title") or "").lower()]
                out[0]["title"] = casti[-1] if casti else "I"
                zmeny.append(f"titulní nadpis → „{out[0]['title']}“")
                if re.match(r"(?i)^(tartalom|fejezetek)\b", out[0]["title"]) and len(out) > 1:
                    out.pop(0)
                    zmeny.append("pryč obsah")
                elif out[0]["title"].islower():
                    out[0]["title"] = out[0]["title"][:1].upper() + out[0]["title"][1:]
    for t in opr.get("sloucit_nazvy", []):
        for i in range(len(out) - 1, 0, -1):
            if out[i]["title"].strip().lower().startswith(t.lower()):
                out[i - 1]["paragraphs"].extend(out[i]["paragraphs"])
                del out[i]
                zmeny.append(f"sloučena „{t[:25]}“")
    # MEK: zlomy oddílů bez nadpisu (§§ODDIL§§ ze stahni.py) → u knih bez kapitol číslované oddíly, jinak pryč
    if any(p == "§§ODDIL§§" for c in out for p in c["paragraphs"]):
        rim = ["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII","XIV","XV","XVI","XVII","XVIII",
               "XIX","XX","XXI","XXII","XXIII","XXIV","XXV","XXVI","XXVII","XXVIII","XXIX","XXX"]
        if len(out) == 1:
            casti: list[list[str]] = [[]]
            for p in out[0]["paragraphs"]:
                if p == "§§ODDIL§§":
                    if casti[-1]:
                        casti.append([])
                else:
                    casti[-1].append(p)
            casti = [x for x in casti if x]
            if 2 <= len(casti):
                def rimske(n: int) -> str:
                    r = ""
                    for h, z_ in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
                        while n >= h:
                            r += z_; n -= h
                    return r
                out = [{"title": rimske(i + 1), "paragraphs": x} for i, x in enumerate(casti)]
                zmeny.append(f"rozděleno podle zlomů MEK na {len(out)} oddílů")
        for c in out:
            c["paragraphs"] = [p for p in c["paragraphs"] if p != "§§ODDIL§§"]
    # kapitola, která je jen obsahem („ELSŐ FEJEZET Szerző mentegeti magát…“, „MÁSODIK FEJEZET …“)
    pred = len(out)
    out = [c for c in out if not (len(c["paragraphs"]) >= 3 and sum(len(p.split()) for p in c["paragraphs"]) < 2000 and
                                  sum(1 for p in c["paragraphs"] if re.match(r"^\w+ FEJEZET\b", p.strip())) >= 0.8 * len(c["paragraphs"]))]
    if len(out) != pred:
        zmeny.append("pryč kapitola s obsahem (seznam FEJEZET)")
    # „III. FEJEZET.“ / „II“ + 1. odstavec „AZ ÉN MESTERSÉGEM…“ / „ISÄLLINEN PÄÄTÖS.“ (verzálky) → název kapitoly
    for c in out:
        c["title"] = re.sub(r"^(.+?)\.? – \1\.?$", r"\1", c["title"].strip())
        if (re.fullmatch(r"([IVXLC]+|\d{1,3})\.?( FEJEZET\.?)?", c["title"].strip()) and len(c["paragraphs"]) > 1):
            p0 = c["paragraphs"][0].strip()
            pis = re.sub(r"[^A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüűÄÖÅäöåÕõŠšŽž]", "", p0)
            if len(pis) >= 3 and pis.upper() == pis and len(p0.split()) <= 12:
                c["title"] = f"{c['title'].strip()} {p0}"
                c["paragraphs"] = c["paragraphs"][1:]
                zmeny.append(f"název kapitoly z 1. odstavce „{p0[:25]}“")
    # slité repliky („… acasă. — Ce să faci? …“) v dlouhých odstavcích → odstavec na každou repliku
    if opr.get("rozdelit_dialogy"):
        lim = int(opr["rozdelit_dialogy"])
        n_ = 0
        for c in out:
            nove_p: list[str] = []
            for p in c["paragraphs"]:
                if len(p.split()) > lim and p.count(" — ") >= 3:
                    casti = re.split(r"(?<=[.!?…»”])\s+(?=— )", p)
                    n_ += len(casti) - 1
                    nove_p.extend(x.strip() for x in casti if x.strip())
                else:
                    nove_p.append(p)
            c["paragraphs"] = nove_p
        if n_:
            zmeny.append(f"repliky rozděleny (+{n_} odstavců)")
    # zdvojený blok odstavců (Viquitexts: přechod stran) – odstavec shodný s některým z předchozích 40 pryč
    if opr.get("deduplikovat"):
        n_ = 0
        for c in out:
            nove_p: list[str] = []
            for p in c["paragraphs"]:
                if len(p) > 40 and p in nove_p[-40:]:
                    n_ += 1
                    continue
                nove_p.append(p)
            c["paragraphs"] = nove_p
        if n_:
            zmeny.append(f"pryč {n_} zdvojených odstavců")
    # 1. odstavec kapitoly = její název („CAPÍTOL I. L'ALEIX…“) pryč; „Capítol II – II“ → „Capítol II“
    if opr.get("nadpis_z_prvniho_pryc"):
        for c in out:
            c["title"] = re.sub(r"^(.*\b([IVXLC]+))\.? – \2\.?$", r"\1", c["title"].strip())
            m_ = re.match(r"^(.+?)\.? – (.+?)\.?$", c["title"])
            if m_ and m_.group(1).strip().lower() == m_.group(2).strip().lower():
                c["title"] = m_.group(2).strip()
            if c["paragraphs"]:
                t0 = re.sub(r"\W+", " ", c["title"]).strip().lower()
                p0 = re.sub(r"\W+", " ", c["paragraphs"][0]).strip().lower()
                if p0 and len(p0.split()) <= 14 and (p0 == t0 or (len(t0) > 3 and (t0 in p0 or p0 in t0))):
                    c["paragraphs"] = c["paragraphs"][1:]
    # hlavička Wikiviru / Wikisource v textu („Izdano / Viri / Dovoljenje / To delo je v javni domeni… / Stopnja obdelave“)
    KLIC = re.compile(r"(?i)^(izdano|viri|dovoljenje|stopnja obdelave|članek v wikipediji|izvor|vir)\s*:?$")
    for c in out:
        par = c["paragraphs"]
        idx = [i for i, p in enumerate(par[:16]) if KLIC.match(p.strip())]
        if idx and any(re.match(r"(?i)^(dovoljenje|stopnja obdelave)", par[i].strip()) for i in idx):
            konec = max(idx) + 2
            del par[:konec]
            zmeny.append(f"pryč hlavička Wikisource ({konec} odst.)")
        c["paragraphs"] = [p for p in par if not re.match(r"(?i)^(pretipkal|v elektronsko obliko|v html-obliko|objavljeno pod psevdonimom)", p.strip())
                           and not re.search(r"(?i)to delo je v sloveniji v javni domeni", p)]
    # vždy smetí: errata nakladatele, licence Gutenbergu, reklamy a obsah na konci knihy
    pred = len(out)
    out = [c for c in out if not re.match(r"(?i)^(javítások|section \d+\.|a könyv tartalma|a könyv megrendel|tartalomjegyzék|értelemzavaró sajtóhibák|\*\*\* ?start: full licen|móricz zsigmond könyvei)",
                                           c["title"].strip())]
    if len(out) != pred:
        zmeny.append(f"pryč {pred - len(out)} kapitol (errata/licence/reklama)")
    if out and e is not None and len(out) > 1:
        nazev = (e.get("title") or "").strip().lower()
        for i in range(len(out) - 2, -1, -1):  # titulní list každého svazku
            if out[i]["title"].strip().rstrip(".").lower() == nazev and sum(len(p.split()) for p in out[i]["paragraphs"]) < 300:
                zmeny.append("pryč titulní kapitola (název knihy)")
                del out[i]
        if (out[-1]["title"].strip().lower() == nazev and opr.get("posledni_jako_poznamky", True)
                and sum(len(p.split()) for p in out[-1]["paragraphs"]) < 5000):
            out[-1]["title"] = opr.get("nazev_poznamek", "Jegyzetek")
            zmeny.append("poslední kapitola → poznámky autora")
    z["chapters"] = out
    z["word_count"] = sum(len(p.split()) for c in out for p in c["paragraphs"])
    return zmeny



POZN_RE = re.compile(r"^(\d{1,3})\s+(.+?)\s*↑((?:\s*[a-z])*)\s*$", re.S)
POZN_START = re.compile(r"^(\d{1,3})\s+(\S.*)$", re.S)
POZN_KONEC = re.compile(r"\s*↑((?:\s*[a-z])*)\s*$")


def poznamky_pg(chapters: list[dict], bez_sipky: bool = False) -> tuple[int, int]:
    """E 11. 12.: poznámky pod čarou z PG („1 Text. ↑“ na konci kapitoly, značka „slovo1“ v textu)
    → odstavec „[1] Text.“ a značka „slovo[1]“. Poznámka přes víc odstavců: začátek „N …“, šipka až v posledním.
    „↑ a b“ = víc odkazů na tutéž poznámku. `bez_sipky`: poznámky bez ↑ = souvislý blok „N text“ na konci kapitoly.
    Značka se hledá v kapitole poznámky, pak v kapitolách před ní (poznámky na konci dílu);
    bere se první dosud nepoužitý výskyt čísla přilepeného ke slovu nebo interpunkci."""
    n = n_bez = 0
    pouzito: set[tuple[int, int, int]] = set()
    jsou_pozn: set[tuple[int, int]] = set()
    for ci, c in enumerate(chapters):
        pars = c.get("paragraphs") or []
        nalezene: list[tuple[str, int]] = []
        for i, t in enumerate(pars):
            mk_ = POZN_KONEC.search(t)
            if not mk_ or "↑" not in t:
                continue
            odkazu = max(1, len(re.findall(r"[a-z]", mk_.group(1))))
            for j in range(i, max(-1, i - 6), -1):
                if (ci, j) in jsou_pozn:
                    break
                ms = POZN_START.match(pars[j])
                if ms:
                    pars[j] = f"[{ms.group(1)}] {ms.group(2)}"
                    if j == i:
                        pars[i] = POZN_KONEC.sub("", pars[i])
                    else:
                        pars[i] = POZN_KONEC.sub("", pars[i])
                    for q in range(j, i + 1):
                        jsou_pozn.add((ci, q))
                    nalezene.append((ms.group(1), odkazu))
                    break
        if bez_sipky and not nalezene:
            k = len(pars)
            while k > 0 and POZN_START.match(pars[k - 1]) and len(pars[k - 1]) < 600:
                k -= 1
            for i in range(k, len(pars)):
                ms = POZN_START.match(pars[i])
                pars[i] = f"[{ms.group(1)}] {ms.group(2)}"
                jsou_pozn.add((ci, i))
                nalezene.append((ms.group(1), 1))
        for num, odkazu in nalezene:
            n += 1
            mk = re.compile(r"(?<=[^\W\d_]|[”’»«“\"'!?.,;:)…\]])" + num + r"(?![\d\]])")
            for _ in range(odkazu):
                nalez = False
                for cj in range(ci, -1, -1):
                    pp = chapters[cj].get("paragraphs") or []
                    for k2, t in enumerate(pp):
                        if (cj, k2) in jsou_pozn:
                            continue
                        for mm in mk.finditer(t):
                            if (cj, k2, mm.start()) in pouzito:
                                continue
                            pp[k2] = t[:mm.start()] + f"[{num}]" + t[mm.end():]
                            pouzito.add((cj, k2, mm.start()))
                            nalez = True
                            break
                        if nalez:
                            break
                    if nalez:
                        break
                if not nalez:
                    n_bez += 1
    return n, n_bez



def presun_poznamky(chapters: list[dict]) -> int:
    """E 11. 12.: poznámka „[N] …“ (i víceodstavcová: pokračuje až k další poznámce nebo konci kapitoly) na konci
    kapitoly, jejíž značka [N] je v textu nebo názvu dřívější kapitoly (po rozdělení velké kapitoly nebo kapitola
    NOTAS na konci knihy) → přesunout na konec té kapitoly (nejbližší dřívější se značkou a bez vlastní poznámky [N])."""
    poz = re.compile(r"^\[(\d{1,3})\](?: |$)")
    n = 0
    for ci in range(len(chapters) - 1, -1, -1):
        pars = chapters[ci].get("paragraphs") or []
        idx = [i for i, t in enumerate(pars) if poz.match(t)]
        if not idx:
            continue
        bloky = [(i, (idx[k + 1] if k + 1 < len(idx) else len(pars))) for k, i in enumerate(idx)]
        text_ci = chapters[ci].get("title", "") + " " + " ".join(t for i, t in enumerate(pars) if not any(a <= i < b for a, b in bloky))
        presunout: list[tuple[int, int, int]] = []
        for a, b in bloky:
            num = poz.match(pars[a]).group(1)
            if f"[{num}]" in text_ci:
                continue
            for cj in range(ci - 1, -1, -1):
                pj = chapters[cj].get("paragraphs") or []
                vlastni = any(poz.match(x) and poz.match(x).group(1) == num for x in pj)
                if not vlastni and (f"[{num}]" in chapters[cj].get("title", "") or any(f"[{num}]" in x for x in pj if not poz.match(x))):
                    presunout.append((a, b, cj))
                    break
        kam: dict[int, list[str]] = {}
        for a, b, cj in sorted(presunout):
            blok = pars[a:b]
            if re.fullmatch(r"\[\d{1,3}\]", blok[0].strip()) and len(blok) > 1:
                blok = [blok[0].strip() + " " + blok[1]] + blok[2:]
            kam.setdefault(cj, []).extend(blok)
            n += 1
        for a, b, cj in sorted(presunout, reverse=True):
            del pars[a:b]
        for cj, bl in kam.items():
            chapters[cj].setdefault("paragraphs", []).extend(bl)
    prazdne = [i for i, c in enumerate(chapters) if not (c.get("paragraphs") or [])]
    for i in reversed(prazdne):
        del chapters[i]
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trh", required=True)
    ap.add_argument("--slug", action="append")
    ap.add_argument("--nahled", action="store_true", help="jen vypsat změny, nic neukládat")
    a = ap.parse_args()
    opr_p = ZDE / "analyza-trhu" / a.trh / "opravy.toml"
    opravy = tomllib.loads(opr_p.read_text(encoding="utf-8")) if opr_p.exists() else {}
    kat = [e for e in json.load(open(ZDE / "data" / "katalog.json", encoding="utf-8"))
           if e["trh"] == a.trh and e["status"] == "OK"]
    SUROVE.mkdir(parents=True, exist_ok=True)
    for e in kat:
        slug = e["slug"]
        if a.slug and slug not in a.slug:
            continue
        p = ZDE / "zdroje" / f"{slug}.json"
        if not p.exists():
            print(f"CHYBÍ {slug}")
            continue
        if json.loads(p.read_text(encoding="utf-8")).get("source_kind") == "ocr-korektura":
            print(f"{slug}: ručně korigovaný text (OCR + korektura) – beze změn")
            continue
        sur = SUROVE / f"{slug}.json"
        # surová kopie: nový stažený soubor (bez značky „opraveno“) přepíše starou kopii
        z_akt = json.loads(p.read_text(encoding="utf-8"))
        if not z_akt.get("opraveno") or not sur.exists():
            shutil.copy(p, sur)
        z = json.loads(sur.read_text(encoding="utf-8"))
        if a.trh == "hu":  # MEK: ő/ű uložené jako õ/û (Latin-1)
            tab = str.maketrans({"õ": "ő", "Õ": "Ő", "û": "ű", "Û": "Ű"})
            for c in z.get("chapters") or []:
                c["title"] = c["title"].translate(tab)
                c["paragraphs"] = [p.translate(tab) for p in c["paragraphs"]]
        opr = dict(opravy.get(slug, {}))
        if a.trh == "ro":  # výchozí pravidla RO (ro.wikisource)
            opr["nahradit_vzor"] = list(opr.get("nahradit_vzor", [])) + [[r"\[\d{1,3}\]", ""], [r"\s+([,.;:!?])", r"\1"]]
            opr["smazat_vzor"] = list(opr.get("smazat_vzor", [])) + [r"^\s*↑", r"sursa: (NODEX|DEX|MDA)", r"^\s*Note\s*$", r"^\s*▲\s*Începutul paginii\.?\s*$"]
            opr["nahradit_vzor"] = list(opr["nahradit_vzor"]) + [[r"▲\s*Începutul paginii\.?", ""], ["¬", ""], [r"\s*↑.*$", ""],
                                                                 [r"(?<=[a-zăâîșț])[0-9]{1,2}\b", ""], [r"==<<|>>==", ""]]
            opr["smazat_vzor"] = list(opr["smazat_vzor"]) + [r"(?i)această lucrare se află în domeniul public",
                                                            r"(?i)^domeniu public", r"(?i)este posibil ca această lucrare să necesite"]
            opr["nahradit_vzor"] = list(opr["nahradit_vzor"]) + [[r"(?<=[.!?…] )î", "Î"], [r"\bIui\b", "lui"], [r"\bde Ia\b", "de la"],
                                                                 [r"\bIa\b(?= [a-zăâîșț])", "la"], [r"\s*(Domeniu public)+(fals)*\s*$", ""],
                                                                 [r"==+ ?([^=]+?) ?==+", r"\1"]]
            opr.setdefault("rozdelit_dialogy", 300)
            opr.setdefault("vyhodit_vzor_nazvu", r"(?i)^(note|notă|note de subsol)\.?$")
            if e.get("genre") == "drama":
                opr.setdefault("sceny_do_jednani", True)
        if a.trh == "sl":
            opr["nahradit_vzor"] = list(opr.get("nahradit_vzor", [])) + [
                [r"(?<=[a-zčšž])\.(?=[A-ZČŠŽ][a-zčšž])", ". "], [r"\bIj(?=[a-zčšž])", "lj"], [r"(?<=\d)\.(?=[a-zčšž])", ". "],
                [r"(?:(?<=^)|(?<=[.!?] ))l(?=[znsdk][a-zčšž])", "I"], [r"(?<=\w)- (?=[a-zčšž])", ""]]
        if a.trh == "et":
            opr["nahradit_vzor"] = list(opr.get("nahradit_vzor", [])) + [[r"(?<=[a-zäöüõ])\.(?=[A-ZÄÖÜÕ][a-zäöüõ])", ". "]]
            opr["smazat_vzor"] = list(opr.get("smazat_vzor", [])) + [r"^\[PILT \d+\]$"]
        if a.trh in ("et", "sl", "lt"):  # výchozí pravidla pro Wikisource malých trhů
            opr.setdefault("deduplikovat", True)
            opr.setdefault("nadpis_z_prvniho_pryc", True)
            opr["smazat_vzor"] = list(opr.get("smazat_vzor", [])) + [r"^\s*↑"]
            opr.setdefault("vyhodit_vzor_nazvu", r"(?i)^(opombe|märkused|pastabos|viited|sisukord|kazalo|turinys)\.?$")
        if a.trh == "ca":  # výchozí pravidla CA (Viquitexts)
            opr["smazat_vzor"] = list(opr.get("smazat_vzor", [])) + [r"^\s*↑"]
            opr.setdefault("deduplikovat", True)
            opr.setdefault("nadpis_z_prvniho_pryc", True)
        if a.trh == "hu":  # výchozí pravidla HU (MEK + PG)
            opr["smazat_vzor"] = list(opr.get("smazat_vzor", [])) + [r"\[VISSZA\]", r"[-–] A szerk\.\s*$"]
            opr["nahradit_vzor"] = list(opr.get("nahradit_vzor", [])) + [[r"\[\d{1,3}\]", ""], [r"\s*\bJegyzetek?\s*$", ""],
                                                                          [r"(?<=[a-záéíóöőúüű!?.,;:»“])\d{1,2}\)", ""]]
            if "mek.oszk.hu" in (z.get("source_url") or ""):
                opr.setdefault("vyhodit_vzor_nazvu", r"(?i)^(tartalom|javítások|képjegyzék|lábjegyzetek|jegyzetek?|megjegyzések|fejezetek|függelék|török szavak)\b")
            else:
                opr.setdefault("vyhodit_vzor_nazvu", r"(?i)^(tartalom|javítások|képjegyzék|lábjegyzetek|fejezetek|[ivx]+\. kötet)\b")
            opr.setdefault("toc_pryc", True)
            if e.get("genre") == "drama":
                opr.setdefault("sceny_do_jednani", True)
            su = z.get("source_url") or ""
            kap = [c for c in z.get("chapters") or [] if c.get("paragraphs")]
            spatne = sum(1 for c in kap if re.match(r"^\*$|^[0-9]{1,3}\.\s+\S.*[a-záéíóöőúüű]", c["title"].strip()))
            if len(kap) <= 3 or (su.startswith("https://mek.oszk.hu/") and (su.endswith("/") or spatne > 0.2 * len(kap))):
                opr.setdefault("rozdelit_verzalky", True)
        zmeny = pryc_cisla_stran(z)
        zmeny += [] if opr.get("ponechat_paticky") else pryc_paticky(z)
        # PG/Runeberg trhy první vlny: obecné čištění OCR (pro nb.no) by mazalo repliky („—Sí.“); jen patičky,
        # zbytek jen podle ručního záznamu v opravy.toml
        if a.trh in ("de", "nl", "pt", "es", "da"):
            opr.setdefault("bez_smeti", True)
        if a.trh not in ("de", "nl", "pt", "es", "da") or slug in opravy:
            zmeny += cisti_knihu(z, opr, e)
        if a.trh in ("de", "nl", "pt", "es", "da"):  # E 10. 12.: interpunkce v kódování cp1252 (C1 znaky)
            tab_c1 = str.maketrans({"\x91": "‘", "\x92": "’", "\x93": "“", "\x94": "”", "\x96": "–", "\x97": "—"})
            for c in z.get("chapters") or []:
                c["title"] = c["title"].translate(tab_c1)
                c["paragraphs"] = [p_.translate(tab_c1) for p_ in c["paragraphs"]]
        if a.trh in ("de", "nl", "pt", "es", "da"):  # E 10. 12.: zdvojený název „I – I“ (Wikizdroje: podstránka + nadpis)
            n_dv = 0
            for c in z.get("chapters") or []:
                cast = c["title"].split(" – ")
                while len(cast) >= 2 and cast[0].strip().rstrip(".").lower() == cast[1].strip().rstrip(".").lower():
                    del cast[0]
                    n_dv += 1
                c["title"] = " – ".join(cast)
            if n_dv:
                zmeny.append(f"zdvojené názvy: {n_dv}")
        if opr.get("na_zacatek"):  # E 10. 12.: úvod, který stažení zařadilo za kap. I („Introdução“)
            ch_ = z.get("chapters") or []
            for t in reversed(opr["na_zacatek"]):
                i = next((i for i, c in enumerate(ch_) if c["title"] == t), None)
                if i is None:
                    raise SystemExit(f"na_zacatek: nenalezeno „{t}“")
                ch_.insert(0, ch_.pop(i))
                zmeny.append(f"na začátek: {t}")
        if a.trh in ("de", "nl", "pt", "es", "da") and not opr.get("bez_poznamek_pg"):
            n_pozn, n_bez = poznamky_pg(z.get("chapters") or [], bool(opr.get("poznamky_bez_sipky")))
            if n_pozn:
                zmeny.append(f"poznámky PG: {n_pozn} (značka nenalezena u {n_bez})")
            n_pres = presun_poznamky(z.get("chapters") or [])
            if n_pres:
                zmeny.append(f"poznámky přesunuty ke značce: {n_pres}")
        if a.trh == "hu":  # osiřelé značky poznámek i v nadpisech („ELSŐ RÉSZ.1) CYTHERE…“)
            for c in z.get("chapters") or []:
                c["title"] = re.sub(r"(?<=[^\s\d])\d{1,2}\)", "", c["title"]).strip()
        z["opraveno"] = True
        print(f"{slug}: {len(zmeny)} změn" + ("".join(f"\n    {x}" for x in zmeny[:40]) if zmeny else ""))
        if not a.nahled:
            p.write_text(json.dumps(z, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

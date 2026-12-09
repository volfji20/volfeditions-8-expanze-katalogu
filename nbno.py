#!/usr/bin/env python3
"""Zdroj textu: Národní knihovna Norska (nb.no), otevřené API zdarma.

Volná díla mají `accessInfo.accessAllowedFrom = EVERYWHERE` a ke každé straně ALTO XML s OCR.
Tento modul:
  - hledá nejvhodnější digitalizované vydání díla (`najdi`),
  - stáhne ALTO všech stran a složí kapitoly a odstavce (`stahni_kapitoly`):
    spojí dělená slova (SUBS_CONTENT), vyhodí čísla stran a živá záhlaví, pozná odstavce podle odsazení
    prvního řádku, nadpisy podle velikosti písma / římských číslic, odřízne titulní listy, obsah a reklamy.

  python3 nbno.py hledej "Sigrid Undset" "Kransen"
  python3 nbno.py stahni <item_id> [--vystup soubor.json]
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

API = "https://api.nb.no/catalog/v1"
UA = {"User-Agent": "LibriPerennes/1.0 (public-domain e-book research)"}
CACHE = Path(__file__).resolve().parent / "data" / "cache" / "nbno"
PAUZA = 0.15

ROMAN_RE = re.compile(r"^(?:[IVXLC]{1,7})[.)]?$")
ROMAN_OCR_RE = re.compile(r"^[IVXLClH1|!]{1,7}[.)]?$")  # OCR podoby: Ill, HI, 1V, l|
NUM_RE = re.compile(r"^[1-9][0-9]{0,2}[.)]?$")
HEADWORD_RE = re.compile(
    r"^(?:(?:første|annen|anden|andre|tredje|fjerde|femte|sjette|syvende|sjuende|ottende|åttende|niende|tiende)"
    r"\s+(?:del|bok|bog|akt|handling)|kapitel\s+\w+|kapittel\s+\w+|(?:første|anden|annen|tredje|fjerde|femte)\s+akt"
    r"|epilog|prolog|forord|efterskrift|etterskrift)\.?$",
    re.I,
)
# „Første Kapitel.“ s OCR chybami („Forste Rapitel.“, „Indet apitel.“, „djerde Rapitel.“)
KAPITEL_OCR_RE = re.compile(r"^(?!siste\b|sidste\b)[\wæøåÆØÅ]{0,10}\s*[KkRrHh]?[aä]pit(?:t)?el\.?$", re.I)
END_PUNCT = tuple(".!?»\"”:…—–;)")


def _get(url: str, binary: bool = False, cache_key: str | None = None, timeout: int = 40):
    if cache_key:
        p = CACHE / cache_key
        if p.exists():
            data = p.read_bytes()
            return data if binary else data.decode("utf-8")
    req = urllib.request.Request(url, headers=UA)
    last = None
    for wait in (0, 5, 20, 60):
        if wait:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if cache_key:
                p = CACHE / cache_key
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
            time.sleep(PAUZA)
            return data if binary else data.decode("utf-8")
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code in (403, 404, 410):
                break
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise RuntimeError(f"nb.no nedostupné: {url} ({last})")


def _norm(s: str) -> str:
    s = (s or "").lower()
    for a, b in (("æ", "ae"), ("ø", "o"), ("å", "a"), ("aa", "a"), ("ö", "o"), ("ä", "a")):
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------
# Vyhledání vydání
# ---------------------------------------------------------------------------

JAZYKY_OK = {"nob", "nor", "dan", "nno"}
VOL_RE = re.compile(r"(?:[.:,]\s*|\s)(?:d|b|bd|bind|del|roman)?\.?\s*([0-9])\s*$", re.I)


def hledej(author: str, title: str, size: int = 100) -> list[dict]:
    sur = _norm(author.split()[-1])
    t_core = _norm(re.split(r"[:;(]", title)[0])
    out, videno = [], set()
    for q in (f"{title} {author.split()[-1]}", f"{re.split(r'[:;(]', title)[0]} {author.split()[-1]}"):
        url = f"{API}/items?" + urllib.parse.urlencode(
            [("q", q), ("filter", "mediatype:bøker"), ("filter", "contentClasses:public"), ("size", size)]
        )
        data = json.loads(_get(url))
        for it in data.get("_embedded", {}).get("items", []):
            if it["id"] in videno:
                continue
            videno.add(it["id"])
            m = it.get("metadata", {})
            if it.get("accessInfo", {}).get("accessAllowedFrom") != "EVERYWHERE":
                continue
            creators = " ".join(m.get("creators") or [])
            if sur not in _norm(creators):
                continue
            langs = {(l.get("code") if isinstance(l, dict) else l) for l in (m.get("languages") or [])}
            if langs and not (langs & JAZYKY_OK):
                continue
            tit = m.get("title") or ""
            tn = _norm(tit)
            if t_core not in tn:
                continue
            iss = str((m.get("originInfo") or {}).get("issued") or "")
            year = int(iss[:4]) if re.match(r"[0-9]{4}", iss) else None
            zaklad = _norm(re.split(r"\s:\s|;", tit)[0])
            pod = _norm(tit.split(" : ", 1)[1]) if " : " in tit else ""
            vol = VOL_RE.search(tit) or (VOL_RE.search(re.split(r"\s:\s", tit)[0]) if not pod == t_core else None)
            souborne = bool(re.search(r"samlede|utvalgte|udvalgte|verker|værker|skrifter|romaner|i udvalg|i utvalg", tn))
            kombinace = ";" in tit or bool(re.match(rf"^{re.escape(t_core)} og ", zaklad)) or bool(re.search(rf" og {re.escape(t_core)}$", zaklad))
            out.append({
                "id": it["id"], "title": tit, "creators": m.get("creators"), "year": year, "langs": sorted(langs),
                "exact": (zaklad == t_core or zaklad.startswith(t_core + " og andre")
                          or bool(re.fullmatch(rf"{re.escape(t_core)} (?:roman|fortaelling|fortelling|digte|dikt|skuespil|drama|noveller|historier|skildringer)", zaklad)))
                         and not kombinace,
                "pod_presne": pod == t_core, "vol": int(vol.group(1)) if vol else None,
                "souborne": souborne, "kombinace": kombinace,
            })
    return out


def pristupne(item_id: str) -> bool:
    """Manifest se stranami = text je opravdu volně ke stažení (některá „EVERYWHERE“ vydání jsou chráněná
    kvůli ilustracím nebo komentářům a manifest pak strany nemá)."""
    try:
        man = json.loads(_get(f"{API}/iiif/{item_id}/manifest", cache_key=f"{item_id}/manifest.json"))
    except RuntimeError:
        return False
    try:
        canv = man["sequences"][0]["canvases"]
    except (KeyError, IndexError):
        return False
    if len(canv) < 8:
        return False
    # některá vydání mají strany jen jako obrázky bez OCR (ALTO 404)
    c = canv[len(canv) // 2]
    url = (c.get("@seeAlso") or c.get("seeAlso") or {}).get("@id")
    if not url:
        return False
    try:
        _get(url, cache_key=f"{item_id}/{len(canv) // 2:04d}.xml")
    except RuntimeError:
        return False
    return True


def kandidati_vydani(author: str, title: str) -> list[dict]:
    """Seřazená vydání k vyzkoušení: samostatná → vícesvazková → svazek sebraných spisů."""
    kand = [k for k in hledej(author, title) if (k["year"] or 0) <= 1975]

    def ok_rok(k):
        return 1 if (k["year"] or 0) >= 1885 else 0

    poradi: list[dict] = []
    cele = [k for k in kand if k["exact"] and not k["kombinace"] and not k["souborne"] and k["vol"] is None]
    cele.sort(key=lambda k: (ok_rok(k), k["year"] or 0), reverse=True)
    for k in cele:
        poradi.append({**k, "ids": [k["id"]]})
    svazky = [k for k in kand if k["exact"] and k["vol"] is not None and not k["souborne"]]
    po_roce: dict = {}
    for k in svazky:
        po_roce.setdefault(k["year"], {})[k["vol"]] = k
    for rok, vols in sorted(po_roce.items(), key=lambda kv: (len(kv[1]), kv[0] or 0), reverse=True):
        cisla = sorted(vols)
        if len(cisla) >= 2 and cisla == list(range(1, len(cisla) + 1)):
            k = dict(vols[cisla[0]])
            k["ids"] = [vols[c]["id"] for c in cisla]
            k["title"] = re.sub(VOL_RE, "", re.split(r"\s:\s", k["title"])[0]).strip() + f" ({len(cisla)} sv.)"
            poradi.append(k)
    sv = [k for k in kand if k["pod_presne"] and not k["kombinace"]]
    sv.sort(key=lambda k: (ok_rok(k), k["year"] or 0), reverse=True)
    for k in sv:
        poradi.append({**k, "ids": [k["id"]], "poznamka": "svazek sebraných spisů"})
    return poradi


def najdi(author: str, title: str, pub_year: int | None = None) -> dict | None:
    """První vydání z kandidati_vydani(), jehož všechny svazky jsou opravdu ke stažení."""
    for k in kandidati_vydani(author, title):
        if all(pristupne(i) for i in k["ids"]):
            return k
    return None


# ---------------------------------------------------------------------------
# ALTO → text
# ---------------------------------------------------------------------------

def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _parse_alto(xml: str) -> dict:
    root = ET.fromstring(xml)
    styles = {}
    for el in root.iter():
        if _strip_ns(el.tag) == "TextStyle":
            try:
                styles[el.get("ID")] = float(el.get("FONTSIZE") or 0)
            except ValueError:
                styles[el.get("ID")] = 0.0
    page = next((el for el in root.iter() if _strip_ns(el.tag) == "Page"), None)
    ph = float(page.get("HEIGHT") or 1) if page is not None else 1.0
    pw = float(page.get("WIDTH") or 1) if page is not None else 1.0
    blocks = []
    for tb in root.iter():
        if _strip_ns(tb.tag) != "TextBlock":
            continue
        fs = 0.0
        for ref in (tb.get("STYLEREFS") or "").split():
            if ref in styles:
                fs = styles[ref]
        lines = []
        for tl in tb:
            if _strip_ns(tl.tag) != "TextLine":
                continue
            words = []
            for w in tl:
                tag = _strip_ns(w.tag)
                if tag != "String":
                    continue
                st = w.get("SUBS_TYPE")
                if st == "HypPart2":
                    continue
                if st == "HypPart1":
                    words.append(w.get("SUBS_CONTENT") or w.get("CONTENT") or "")
                else:
                    words.append(w.get("CONTENT") or "")
            txt = " ".join(x for x in words if x)
            if txt.strip():
                lines.append({
                    "text": txt.strip(), "x": float(tl.get("HPOS") or 0), "y": float(tl.get("VPOS") or 0),
                    "w": float(tl.get("WIDTH") or 0), "h": float(tl.get("HEIGHT") or 0),
                })
        if lines:
            blocks.append({"fs": fs, "lines": lines})
    return {"h": ph, "w": pw, "blocks": blocks}


def _is_heading_text(t: str) -> bool:
    t = t.strip()
    return bool(ROMAN_RE.match(t) or NUM_RE.match(t) or HEADWORD_RE.match(t) or KAPITEL_OCR_RE.match(t)
                or (ROMAN_OCR_RE.match(t) and re.search(r"[IVXLH]", t)))


def stahni_strany(item_id: str) -> tuple[dict, list[dict]]:
    man = json.loads(_get(f"{API}/iiif/{item_id}/manifest", cache_key=f"{item_id}/manifest.json"))
    canvases = man["sequences"][0]["canvases"]

    def jedna(i_c):
        i, c = i_c
        alto_url = (c.get("@seeAlso") or c.get("seeAlso") or {}).get("@id")
        if not alto_url:
            return None
        try:
            xml = _get(alto_url, cache_key=f"{item_id}/{i:04d}.xml")
            p = _parse_alto(xml)
        except (RuntimeError, ET.ParseError):
            return None
        p["label"] = str(c.get("label") or "")
        p["idx"] = i
        return p

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as ex:
        strany = [p for p in ex.map(jedna, enumerate(canvases)) if p]
    return man, strany


def _zahlavi(strany: list[dict]) -> set[str]:
    """Živá záhlaví: krátký horní řádek, který se opakuje na ≥ 3 stranách."""
    c = Counter()
    for p in strany:
        for b in p["blocks"]:
            for ln in b["lines"]:
                if ln["y"] < p["h"] * 0.09 and len(ln["text"].split()) <= 7:
                    c[_norm(re.sub(r"[0-9]+", "", ln["text"]))] += 1
    return {k for k, v in c.items() if v >= 3 and k}


def strany_na_kapitoly(strany: list[dict], default_title: str) -> list[dict]:
    zahl = _zahlavi(strany)
    vsechny_fs = [b["fs"] for p in strany for b in p["blocks"] for _ in b["lines"] if b["fs"]]
    body_fs = statistics.mode(vsechny_fs) if vsechny_fs else 0
    vysky = [ln["h"] for p in strany for b in p["blocks"] for ln in b["lines"]]
    body_h = statistics.median(vysky) if vysky else 0

    # čísla stran: hodnota ≈ pořadí strany + stálý posun (nadpis „111“ na začátku kapitoly posun nemá)
    posuny = Counter()
    for p in strany:
        for b in p["blocks"]:
            for ln in b["lines"]:
                t = ln["text"].strip(" .-—–*")
                if t.isdecimal() and len(t) <= 4:
                    posuny[int(t) - p["idx"]] += 1
    posun = posuny.most_common(1)[0][0] if posuny else None

    # lokální posun: obrazové přílohy bez čísla mění posun během knihy (Sydpolen)
    krajni: dict[int, list[int]] = {}
    for p in strany:
        for b in p["blocks"]:
            for ln in b["lines"]:
                t = ln["text"].strip(" .-—–*")
                if t.isdecimal() and len(t) <= 4 and (ln["y"] < p["h"] * 0.14 or ln["y"] > p["h"] * 0.86):
                    krajni.setdefault(p["idx"], []).append(int(t) - p["idx"])
    lok: dict[int, int] = {}
    klice = sorted(krajni)
    for p in strany:
        okno = [o for i in klice if abs(i - p["idx"]) <= 12 for o in krajni[i]]
        if len(okno) >= 3:
            lok[p["idx"]] = Counter(okno).most_common(1)[0][0]

    def je_cislo_strany(t: str, p: dict, ln: dict | None = None) -> bool:
        t = t.strip(" .-—–*")
        if not t.isdecimal():
            return False
        if posun is not None and abs(int(t) - p["idx"] - posun) <= 2:
            return True
        if ln is not None and p["idx"] in lok and (ln["y"] < p["h"] * 0.14 or ln["y"] > p["h"] * 0.86):
            return abs(int(t) - p["idx"] - lok[p["idx"]]) <= 2
        return False

    # typická výška čísla strany (podíl výšky strany) → špatně přečtené číslo („191“ místo 131) v té výšce
    # na prvním řádku strany je taky číslo strany, ne nadpis
    ys = [ln["y"] / p["h"] for p in strany for b in p["blocks"] for ln in b["lines"]
          if p["h"] and je_cislo_strany(ln["text"], p)]
    typ_y = statistics.median(ys) if len(ys) >= 10 else None

    def je_spatne_cislo_strany(ln: dict, p: dict, prvni_y: float) -> bool:
        t = ln["text"].strip()
        if typ_y is None or not p["h"] or len(t) > 5 or ln["y"] > prvni_y + 1:
            return False
        if abs(ln["y"] / p["h"] - typ_y) > 0.03:
            return False
        return bool(re.fullmatch(r"[0-9IlTtOoSsZz⁰¹²³⁴⁵⁶⁷⁸⁹)(*.:;'\"]+", t)) and bool(re.search(r"[0-9⁰-⁹¹²³]", t))

    # 1a) čísla stran a záhlaví pryč
    filtr: list[list[list[dict]]] = []
    for p in strany:
        prvni_y = min((ln["y"] for b in p["blocks"] for ln in b["lines"]), default=0)
        posl_y = max((ln["y"] for b in p["blocks"] for ln in b["lines"]), default=0)
        bl = []
        for b in p["blocks"]:
            lines = [ln for ln in b["lines"] if not (
                je_cislo_strany(ln["text"], p, ln)
                or je_spatne_cislo_strany(ln, p, prvni_y)
                # archová značka („24“, „3*“, „2:1*“) jako poslední řádek strany
                or (ln["y"] >= posl_y - 1 and ln["y"] > p["h"] * 0.82 and len(ln["text"].strip()) <= 5
                    and re.fullmatch(r"[0-9*:.,'\"zZ]+", ln["text"].strip()) is not None)
                or (ln["y"] > p["h"] * 0.93 and len(ln["text"].strip()) <= 3)   # značky archů, šum skenu
                or (re.fullmatch(r"[0-9\s\-—–.*]+", ln["text"]) and ln["y"] > p["h"] * 0.88 and len(ln["text"].strip()) <= 4
                    and not _is_heading_text(ln["text"]) and False)
                or (ln["y"] < p["h"] * 0.09 and _norm(re.sub(r"[0-9]+", "", ln["text"])) in zahl and not _is_heading_text(ln["text"]))
            )]
            bl.append(lines)
        filtr.append(bl)
    # typický horní okraj textu; strana, kde text začíná výrazně níž, je začátek kapitoly
    horni = [min(ln["y"] for lines in bl for ln in lines) / p["h"]
             for p, bl in zip(strany, filtr) if p["h"] and any(bl)]
    top_typ = statistics.median(horni) if len(horni) >= 10 else None

    # 1b) proud prvků: ("H", text, pozicni) nadpis, ("P", text, novy_odstavec, ln) řádek
    proud: list[tuple] = []
    for p, bl in zip(strany, filtr):
        prvky_strany = []
        prvni_blok = True
        zacatek_kap = bool(top_typ is not None and p["h"] and any(bl)
                           and min(ln["y"] for lines in bl for ln in lines) / p["h"] > top_typ + 0.12)
        for b, lines in zip(p["blocks"], bl):
            if not lines:
                continue
            byl_prvni, prvni_blok = prvni_blok, False
            txt = " ".join(ln["text"] for ln in lines)
            nwords = len(txt.split())
            vetsi = bool(body_fs and b["fs"] >= body_fs * 1.3)
            nadpisovy = (txt[:1].isupper() and not re.search(r"[,;]|[-—–?!.]$", txt.strip()) and nwords <= 8
                         and len(re.sub(r"\W", "", txt)) >= 3)
            # číslo kapitoly s chybou OCR („1V,“, „IN,“, „X[V“, „XUII.“, „¹“) poznané podle polohy
            pozicni = (byl_prvni and zacatek_kap and len(lines) <= 2 and len(txt.strip()) <= 8
                       and bool(re.search(r"[IVXLCUNHl1-9⁰-⁹¹²³]", txt))
                       and bool(re.fullmatch(r"[IVXLCUNHl1|!\[\]0-9⁰¹²³⁴⁵⁶⁷⁸⁹.,:;)( ]+", txt.strip())))
            if pozicni:
                prvky_strany.append(("H", txt, True))
                continue
            # sešitová vydání: „4. Hefte Pris 60 Øre“, tiráž nakladatele na obálce sešitu
            if re.search(r"(?i)\bhefte\b.*\bpris\b|\bpris\s+[0-9]+\s*øre|\bforlag\b.*$", txt) and nwords <= 8:
                continue
            caps = (txt.upper() == txt and re.search(r"[A-ZÆØÅ]{3}", txt) is not None and nwords >= 2)
            # „III. FARVEL TIL NORGE“: kapitola s názvem ve verzálkách
            if caps and len(lines) <= 3 and nwords <= 12 and re.match(r"^[IVXLC1l]{1,6}[.:,]\s+\S", txt):
                cislo, _, nazev = txt.partition(" ")
                prvky_strany.append(("H", f"{cislo.rstrip('.:,')}. {nazev.strip().capitalize()}", False))
                continue
            # název části na začátku kapitoly („DET MODNER“, „ANDEN DEL“)
            if (caps and byl_prvni and zacatek_kap and len(lines) <= 2 and nwords <= 4 and not _smeti(txt)
                    and not re.search(r"[0-9()]", txt)
                    and not re.search(r"(?i)trykkeri|forlag|bokhandel|boghandel|copyright|kristiania|kjøbenhavn|oslo", txt)):
                prvky_strany.append(("H", txt if HEADWORD_RE.match(txt.strip()) else txt.title(), False))
                continue
            # popisky obrázků (verzálky, krátké) v ilustrovaných knihách
            if caps and nwords <= 20 and not _is_heading_text(txt) and not HEADWORD_RE.match(txt.strip()):
                continue
            if (len(lines) <= 2 and _is_heading_text(txt)) or (vetsi and nadpisovy):
                if _is_heading_text(txt) or not _smeti(txt):
                    prvky_strany.append(("H", txt, False))
                continue  # nadpisové smetí z OCR (ozdoby, iniciály) zahodit
            left = min(ln["x"] for ln in lines)
            sirka = max(ln["x"] + ln["w"] for ln in lines) - left
            for j, ln in enumerate(lines):
                odsaz = ln["x"] - left > max(8.0, sirka * 0.025)
                prvky_strany.append(("P", ln["text"], odsaz or j == 0 and len(lines) > 1 and False, ln))
        # začátek kapitoly bez rozpoznaného nadpisu (ozdobné písmo) → zástupný nadpis „§“ (použije se jen
        # v knihách, kde se jinak nadpisy nenašly; jinak se v orez() vrátí zpět do textu)
        if zacatek_kap and prvky_strany and not any(x[0] == "H" for x in prvky_strany):
            prvky_strany.insert(0, ("H", "§", True))
        proud.append(prvky_strany)

    # 2) skládání odstavců (i přes hranice stran)
    kapitoly: list[dict] = []
    akt = {"title": default_title, "paragraphs": []}
    buf = ""

    def flush():
        nonlocal buf
        t = _cisti(buf)
        if t:
            akt["paragraphs"].append(t)
        buf = ""

    for prvky in proud:
        for pr in prvky:
            if pr[0] == "H":
                flush()
                if akt["paragraphs"]:
                    kapitoly.append(akt)
                    akt = {"title": pr[1], "paragraphs": [], "poz": pr[2]}
                elif akt["title"] != default_title and not _smeti(akt["title"]):
                    akt["title"] = f"{akt['title']} – {pr[1]}"  # „Lavrans Bjørgulfssøn“ + „I“
                    akt["poz"] = akt.get("poz") or pr[2]
                else:
                    akt = {"title": pr[1], "paragraphs": [], "poz": pr[2]}
                continue
            _, text, novy, _ln = pr
            if novy and buf.strip().endswith(END_PUNCT):
                flush()
            elif novy and buf and text[:1] in "«\"–—-":
                flush()
            if buf.endswith("-") and not buf.endswith(" -"):
                buf = buf[:-1] + text
            elif re.search(r"[a-zæøåA-ZÆØÅ][*¬]$", buf) and text[:1].islower():
                buf = buf[:-1] + text  # OCR: dělicí znaménko čtené jako „*“
            else:
                buf = f"{buf} {text}" if buf else text
    flush()
    if akt["paragraphs"]:
        kapitoly.append(akt)
    return kapitoly


def _cisti(t: str) -> str:
    """Typické chyby OCR: pomlčka „~“, uvozovky „< >“, samostatné ozdoby a šum (■ • * |)."""
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"(^|\s)~\s*(?=\w)", r"\1– ", t)
    t = t.replace("~", "")
    t = re.sub(r"(^|[\s(])<(?=\w)", r"\1«", t)
    t = re.sub(r"(?<=[\w.,!?])\s?>(?=[\s.,;:!?)]|$)", "»", t)
    t = re.sub(r"(?:(?<=\s)|^)[■•*|<>^=_\\{}]+(?=\s|$)", "", t)
    t = t.replace("■", "")
    return re.sub(r"\s+", " ", t).strip()


def _je_obsah_nebo_reklama(kap: dict) -> bool:
    par = kap["paragraphs"]
    if not par:
        return True
    text = " ".join(par)
    cisla_na_konci = len(re.findall(r"\b[0-9]{1,3}\b", text))
    slov = len(text.split())
    if slov and cisla_na_konci / slov > 0.12:
        return True
    if re.search(r"\b(innhold|indhold|av samme forfatter|af samme forfatter|trykt|bogtrykkeri|boktrykkeri|forlag|kr\.\s*[0-9])", text, re.I) and slov < 250:
        return True
    # seznam děl nakladatele („SULT. Roman. (1890.) 37. Tusen. 1921.“)
    rekl = len(re.findall(r"\(1[89][0-9]{2}\.?\)|\boplag\b|\btusen\b|\butsolgt\b|\bkr\.\s*[0-9]|\bpris\b|\bhittil utkommet\b", text, re.I))
    if slov < 600 and rekl >= 4:
        return True
    return False


TAIL_RE = re.compile(
    r"^(?:tillegg|forklaringer|ordforklaringer|arbeidsoppgaver|litteratur|kart og skisser|oversikt over|"
    r"etterord|efterord|kommentarer|noter til|historisk bakgrunn|om forfatteren|innhold|indhold|"
    r"av samme forfatter|af samme forfatter)\b",
    re.I,
)


def _smeti(text: str) -> bool:
    tok = text.split()
    if not tok:
        return True
    spatne = sum(1 for t in tok if not re.search(r"[A-Za-zÆØÅæøåÄÖäöÜüÉé]{2,}", t) or not re.search(r"[aeiouyæøåäöéAEIOUYÆØÅ]", t))
    return spatne / len(tok) > 0.4


def _oprav_roman(t: str) -> str:
    return (t.replace("|", "I").replace("!", "I").replace("l", "I").replace("1", "I")
             .replace("H", "II"))


def _oprav_nadpis(t: str, rimske: bool = True) -> str:
    """Opraví OCR římských číslic v nadpisu (i v části za pomlčkou: „Lavrans – 111“)."""
    casti = [c.strip().rstrip(" .") for c in t.split(" – ")]
    out = []
    for c in casti:
        if ROMAN_OCR_RE.match(c) and (rimske or not c.isdecimal()):
            c = _oprav_roman(c.rstrip(".)"))
        out.append(c)
    return " – ".join(out)


ROM = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


_RIMSKE = True  # nastavuje orez(): převažují-li v knize římské nadpisy, je „11“ OCR podoba „II“


def _hodnota(t: str) -> int | None:
    t = t.split(" – ")[-1].strip().rstrip(".)")
    if t.isdecimal() and (not _RIMSKE or not re.fullmatch(r"1{2,4}", t)):
        return int(t)
    if not ROMAN_OCR_RE.match(t):
        return None
    t = _oprav_roman(t)
    if not re.fullmatch(r"[IVXLC]+", t):
        return None
    tot = 0
    for i, ch in enumerate(t):
        v = ROM[ch]
        tot += -v if i + 1 < len(t) and ROM[t[i + 1]] > v else v
    return tot


def _kontrola_poradi(k: list[dict]) -> list[dict]:
    """Číslo kapitoly, které nesedí do řady (OCR šum „I“, „V“ uprostřed textu), sloučí s předchozí kapitolou."""
    out: list[dict] = []
    prev = None
    for i, c in enumerate(k):
        v = _hodnota(c["title"])
        if c.get("poz") and out:
            out.append(c)
            prev = v if v is not None else (prev + 1 if prev is not None else None)
            continue
        if v is None or not out:
            out.append(c)
            prev = v if v is not None else prev
            continue
        nxt = next((_hodnota(x["title"]) for x in k[i + 1:i + 3] if _hodnota(x["title"]) is not None), None)
        sedi = (prev is None or v in (prev + 1, prev + 2) or (v == 1 and nxt == 2) or " – " in c["title"]
                or (prev < v <= prev + 6 and nxt is not None and v < nxt <= v + 2))  # vynechané nadpisy, řada pokračuje
        if not sedi and nxt is not None and prev is not None and nxt == prev + 2:
            c["title"] = str(prev + 1) if c["title"].strip().rstrip(".)").isdecimal() else _na_rimske(prev + 1)  # OCR „V“ místo „III“
            sedi = True
        if sedi:
            out.append(c)
            prev = v if c["title"] == k[i]["title"] and _hodnota(c["title"]) == v else _hodnota(c["title"])
        else:
            out[-1]["paragraphs"].extend(c["paragraphs"])
    return out


def _na_rimske(n: int) -> str:
    tab = [(100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, r in tab:
        while n >= v:
            out += r
            n -= v
    return out


def _zastupne_nadpisy(kapitoly: list[dict]) -> list[dict]:
    """„§“ = strana, kde text začíná níž. Má-li kniha ≥ 3 skutečné nadpisy, „§“ se sloučí zpět (i rozdělený
    odstavec), jinak se z nich stanou kapitoly."""
    skutecne = sum(1 for c in kapitoly if c["title"] != "§" and (
        _hodnota(c["title"].split(" – ")[-1]) is not None or KAPITEL_OCR_RE.match(c["title"].strip())
        or re.match(r"^[IVXLC1l]{1,6}\. \S", c["title"])))
    zast = sum(1 for c in kapitoly if c["title"] == "§")
    out: list[dict] = []
    def slova(c: dict) -> int:
        return sum(len(p.split()) for p in c["paragraphs"])

    def hodn(c: dict) -> int | None:
        return None if c["title"] == "§" else _hodnota(c["title"].split(" – ")[-1])

    if skutecne >= 3 or zast < 3:
        for i, c in enumerate(kapitoly):
            # chybějící nadpis mezi čísly (2. svazek začíná „X“, OCR ho nepřečetlo): doplnit číslo
            if c["title"] == "§" and slova(c) >= 300:
                nxt = next((hodn(x) for x in kapitoly[i + 1:] if hodn(x) is not None), None)
                prv = next((hodn(x) for x in reversed(out) if hodn(x) is not None and slova(x) >= 120), None)
                if nxt is not None and nxt >= 2 and (prv is None or nxt - prv == 2):
                    dalsi = next(x for x in kapitoly[i + 1:] if hodn(x) is not None)["title"].split(" – ")[-1]
                    out.append({**c, "title": str(nxt - 1) if dalsi.strip().rstrip(".").isdecimal() else _na_rimske(nxt - 1),
                                "poz": True})
                    continue
            if c["title"] == "§" and out:
                prev = out[-1]["paragraphs"]
                par = list(c["paragraphs"])
                if prev and par and not prev[-1].rstrip().endswith(END_PUNCT):
                    prev[-1] = (prev[-1][:-1] + par.pop(0)) if prev[-1].endswith("-") else f"{prev[-1]} {par.pop(0)}"
                prev.extend(par)
            else:
                out.append(c if c["title"] != "§" else {**c, "title": "I"})
        return out
    n = 0
    for c in kapitoly:
        if c["title"] == "§":
            n += 1
            out.append({**c, "title": _na_rimske(n), "poz": True})
        else:
            out.append(c)
    return out


def orez(kapitoly: list[dict], pokracovani: bool = False) -> list[dict]:
    """Odřízne titulní listy na začátku a obsah/reklamy/školní přílohy/smetí na konci."""
    kapitoly = _zastupne_nadpisy(kapitoly)
    k = []
    for c in kapitoly:
        if TAIL_RE.match(c["title"].strip()) and sum(len(p.split()) for x in k for p in x["paragraphs"]) >= 3000:
            break
        par = [p for p in c["paragraphs"] if not _smeti(p)]
        if _smeti(c["title"]) and not par:
            continue
        k.append({"title": c["title"], "paragraphs": par, "poz": c.get("poz", False)})
    # „Første Kapitel.“ atd. (často s chybami OCR) → římské číslo v pořadí; má-li kniha takové nadpisy,
    # ostatní „nadpisy“ (čísla, šum) se sloučí do předchozí kapitoly
    je_kap = lambda t: bool(KAPITEL_OCR_RE.match(t.strip()) and not HEADWORD_RE.match(t.strip())) \
        or bool(re.match(r"(?i)^kapit+el\s+(\w+)\.?$", t.strip()))
    if sum(1 for c in k if je_kap(c["title"])) >= 3:
        k2: list[dict] = []
        for c in k:
            if je_kap(c["title"]):
                k2.append({"title": c["title"], "paragraphs": c["paragraphs"], "poz": False})
            elif k2:
                k2[-1]["paragraphs"].extend(c["paragraphs"])
            else:
                k2.append(c)
        k = k2
    n_kap = 0
    for c in k:
        if KAPITEL_OCR_RE.match(c["title"].strip()) and not HEADWORD_RE.match(c["title"].strip()):
            n_kap += 1
            c["title"] = _na_rimske(n_kap)
        elif re.match(r"(?i)^kapit+el\s+(\w+)\.?$", c["title"].strip()):
            n_kap += 1
            c["title"] = _na_rimske(n_kap)
    # číslování knihy: převažují-li římské nadpisy, jsou „11“, „111“ OCR „II“, „III“ a „3“ se převede na „III“
    posl = [c["title"].split(" – ")[-1].strip().rstrip(".") for c in k]
    rimske = sum(1 for t in posl if ROMAN_OCR_RE.match(t) and not t.isdecimal()) >= sum(1 for t in posl if t.isdecimal())
    global _RIMSKE
    _RIMSKE = rimske
    for c in k:
        c["title"] = _oprav_nadpis(c["title"], rimske)
        if rimske:
            casti = c["title"].split(" – ")
            if casti[-1].isdecimal() and int(casti[-1]) < 200:
                casti[-1] = _na_rimske(int(casti[-1]))
                c["title"] = " – ".join(casti)
    while k and (_je_obsah_nebo_reklama(k[0]) or sum(len(p.split()) for p in k[0]["paragraphs"]) < 120):
        k.pop(0)
    while k and _je_obsah_nebo_reklama(k[-1]):
        k.pop()
    # nečíslované krátké listy na konci číslované knihy (reklamy nakladatele, „Aschehougs Fontenebøker“)
    cislovane = sum(1 for c in k if _hodnota(c["title"]) is not None)
    while len(k) > 3 and cislovane >= 0.6 * len(k) and _hodnota(k[-1]["title"]) is None \
            and sum(len(p.split()) for p in k[-1]["paragraphs"]) < 500:
        k.pop()
    # literatura faktu s pojmenovanými kapitolami („III. Farvel til norge“): dělit jen podle nich,
    # ostatní „nadpisy“ (čísla u obrázků, sešitů) sloučit do předchozí kapitoly
    pojm = re.compile(r"^([IVXLC1l]{1,6})\. (\S.*)$")
    if sum(1 for c in k if pojm.match(c["title"])) >= 5:
        k2: list[dict] = []
        cislo = 0
        for c in k:
            m = pojm.match(c["title"])
            if m:
                v = _hodnota(m.group(1).replace("l", "I").replace("1", "I"))
                cislo = 1 if (v == 1 and (cislo == 0 or cislo >= 3)) else cislo + 1
                k2.append({"title": f"{_na_rimske(cislo)}. {m.group(2)[:1].upper()}{m.group(2)[1:]}",
                           "paragraphs": c["paragraphs"], "nazev": True})
            elif k2:
                k2[-1]["paragraphs"].extend(c["paragraphs"])
            elif sum(len(p.split()) for p in c["paragraphs"]) >= 300 and re.match(r"(?i)forord|indledning|innledning", c["title"]):
                k2.append(c)
        return [{"title": c["title"], "paragraphs": c["paragraphs"]} for c in k2]
    # smetí před číslem první kapitoly („IMIS – I“ z ozdobného titulu)
    if k and " – " in k[0]["title"]:
        pred, _, za = k[0]["title"].rpartition(" – ")
        if len(pred.split()) == 1 and len(pred) <= 5 and _hodnota(za) is not None:
            k[0]["title"] = za
    k = _kontrola_poradi(k)
    if len(k) >= 2 and _hodnota(k[0]["title"]) is None and _hodnota(k[1]["title"]) == 2:
        k[0]["title"] = "I" if rimske else "1"
    # souvislé číslování v každé části (nová část = nadpis s předponou „Část – I“ nebo návrat na 1)
    cislo = 0
    for c in k:
        casti = c["title"].split(" – ")
        v = _hodnota(casti[-1])
        if v is None and c.get("poz"):
            v = -1
        if v is None:
            continue
        if len(casti) > 1 or (v == 1 and (cislo == 0 or cislo >= 3)):
            cislo = 1
        elif cislo == 0 and v >= 5 and pokracovani:
            cislo = v  # další svazek začíná uprostřed číslování
        else:
            cislo += 1
        casti[-1] = _na_rimske(cislo) if rimske else str(cislo)
        c["title"] = " – ".join(casti)
    return k


def stahni_kapitoly(item_id: str, default_title: str) -> tuple[list[dict], dict]:
    """item_id může být víc svazků spojených „+“ (vícesvazkové vydání)."""
    kap, pages = [], 0
    for i, iid in enumerate(item_id.split("+")):
        man, strany = stahni_strany(iid)
        pages += len(strany)
        k = orez(strany_na_kapitoly(strany, default_title), pokracovani=i > 0)
        # další svazek pokračuje v číslování (2. svazek začíná „X“) → navázat na předchozí svazek
        if kap and k and " – " not in k[0]["title"] and (_hodnota(k[0]["title"]) or 0) > 1:
            posl = next((_hodnota(c["title"].split(" – ")[-1]) for c in reversed(kap)
                         if _hodnota(c["title"].split(" – ")[-1]) is not None), None)
            if posl is not None:
                rim = not k[0]["title"].strip().isdecimal()
                n = posl
                for c in k:
                    if " – " in c["title"]:
                        break
                    if _hodnota(c["title"]) is not None:
                        n += 1
                        c["title"] = _na_rimske(n) if rim else str(n)
        kap.extend(k)
    info = {"item_id": item_id, "pages": pages}
    return kap, info


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("hledej")
    h.add_argument("autor")
    h.add_argument("nazev")
    s = sub.add_parser("stahni")
    s.add_argument("item_id")
    s.add_argument("--nazev", default="Tekst")
    s.add_argument("--vystup")
    a = ap.parse_args()
    if a.cmd == "hledej":
        for k in hledej(a.autor, a.nazev):
            print(k)
        print("NEJLEPŠÍ:", najdi(a.autor, a.nazev))
        return 0
    kap, info = stahni_kapitoly(a.item_id, a.nazev)
    words = sum(len(p.split()) for c in kap for p in c["paragraphs"])
    print(info, "kapitol", len(kap), "slov", words)
    for c in kap[:60]:
        print(f"  [{c['title'][:40]}] {len(c['paragraphs'])} odst. | {(c['paragraphs'][0] if c['paragraphs'] else '')[:90]}")
    if a.vystup:
        Path(a.vystup).write_text(json.dumps(kap, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

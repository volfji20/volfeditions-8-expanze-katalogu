#!/usr/bin/env python3
"""Reusable Apple Books Book Package 5.2 (.itmsp) builder for Nordia Press (da / sv / nb).

Targets account jiujirka@seznam.cz (provider JiriVolf105181411221, Keychain volf-itms-jiujirka).

Usage:
    python3 balicky.py [--trh da|sv|nb] [--slugs SLUG ...] [--limit N]

Inputs (relative to expanze-katalog/):
    trhy.toml              Market, account, territory, and pricing configuration
    zdroje/<slug>.json     Source text & bibliographic metadata
    redakce/<slug>.json    Optional editorial metadata (description/blurb, subtitle, BISAC)
    epub/<slug>.epub       Built EPUB 3.0 file
    obalky/<slug>.jpg      Cover image

Outputs:
    balicky/<VENDOR_ID>.itmsp/
        metadata.xml
        <VENDOR_ID>.epub
        <VENDOR_ID>.jpg
    data/vendor_ids.json   Persistent slug -> VENDOR_ID registry (immutable once assigned)
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ZDE = Path(__file__).resolve().parent
TRHY_TOML = ZDE / "trhy.toml"
ZDROJE_DIR = ZDE / "zdroje"
REDAKCE_DIR = ZDE / "redakce"
EPUB_DIR = ZDE / "epub"
OBALKY_DIR = ZDE / "obalky"
BALICKY_DIR = ZDE / "balicky"
DATA_DIR = ZDE / "data"
VENDOR_IDS_FILE = DATA_DIR / "vendor_ids.json"

ROK = 2026
MORT_POUR_LA_FRANCE = ("saintexupery", "saint-exupery", "saint_exupery")

# ISO 639-1 -> ISO 639-2/B (Apple Books)
JAZYKY: dict[str, str] = {
    "cs": "cze", "en": "eng", "fr": "fre", "ru": "rus", "de": "ger", "it": "ita",
    "la": "lat", "grc": "grc", "es": "spa", "pl": "pol", "da": "dan", "no": "nor",
    "nb": "nob", "nn": "nno", "sv": "swe", "fi": "fin", "is": "ice", "nl": "dut",
    "pt": "por", "el": "gre", "hu": "hun", "sk": "slo", "hr": "hrv", "ro": "rum", "ca": "cat", "et": "est", "sl": "slv", "lt": "lit",
    "zh": "chi", "ja": "jpn", "sa": "san",
}

BISAC_KLASIKA = "FIC004000"

GENRE_TO_BISAC: dict[str, str] = {
    "classics": "FIC004000",
    "classic": "FIC004000",
    "novel": "FIC004000",
    "fiction": "FIC004000",
    "romany": "FIC004000",
    "short-stories": "FIC029000",
    "short_stories": "FIC029000",
    "povidky": "FIC029000",
    "adventure": "FIC002000",
    "dobrodruzne": "FIC002000",
    "mystery": "FIC022000",
    "detective": "FIC022000",
    "horror": "FIC015000",
    "gothic": "FIC015000",
    "fantasy": "FIC009000",
    "scifi": "FIC028000",
    "science-fiction": "FIC028000",
    "drama": "DRA000000",
    "play": "DRA000000",
    "plays": "DRA000000",
    "poetry": "POE000000",
    "poezie": "POE000000",
    "children": "JUV007000",
    "juvenile": "JUV007000",
    "fairy-tales": "JUV012000",
    "fairy_tales": "JUV012000",
    "pro-deti": "JUV007000",
    "philosophy": "PHI000000",
    "history": "HIS000000",
    "biography": "BIO000000",
    "religion": "REL000000",
    "essays": "LCO010000",
    "travel": "TRV000000",
}

FALLBACK_DESC: dict[str, tuple[str, str]] = {
    "de": (
        "Klassische Ausgabe von {title} von {authors}.",
        "Diese digitale Ausgabe von {imprint} enthält eine Einleitung, ein Nachwort, ein Autorenporträt, eine Zeittafel sowie einen Leseleitfaden mit Glossar.",
    ),
    "pt": (
        "Edição clássica de {title}, de {authors}.",
        "Esta edição digital da {imprint} inclui introdução, posfácio, retrato do autor, cronologia, guia de leitura e glossário.",
    ),
    "da": (
        "Klassisk udgave af {title} af {authors}.",
        "Denne digitale udgave fra {imprint} indeholder indledning, efterskrift, forfatterportræt, tidstavle samt læsevejledning og ordliste.",
    ),
    "nl": (
        "Klassieke uitgave van {title} door {authors}.",
        "Deze digitale uitgave van {imprint} bevat een inleiding, nawoord, auteursportret, tijdlijn, leeswijzer en woordenlijst.",
    ),
    "es": (
        "Edición clásica de {title}, de {authors}.",
        "Esta edición digital de {imprint} incluye introducción, epílogo, retrato del autor, cronología, guía de lectura y glosario.",
    ),
    "sv": (
        "Klassisk utgåva av {title} av {authors}.",
        "Denna digitala utgåva från {imprint} innehåller inledning, efterord, författarporträtt, tidslinje samt läsguide och ordlista.",
    ),
    "nb": (
        "Klassisk utgave av {title} av {authors}.",
        "Denne digitale utgaven fra {imprint} inneholder innledning, etterord, forfatterportrett, tidslinje samt leseguide og ordliste.",
    ),
    "fi": (
        "Klassikkoteos {title}, kirjoittanut {authors}.",
        "Tämä {imprint}-kustantamon digitaalinen laitos sisältää johdannon, jälkisanat, kirjailijan muotokuvan, aikajanan sekä lukijan oppaan ja sanaston.",
    ),
    "hu": (
        "{authors}: {title} – klasszikus kiadás.",
        "A {imprint} digitális kiadása bevezetőt, utószót, írói arcképet, kronológiát, valamint olvasói kalauzt és szójegyzéket tartalmaz.",
    ),
    "ro": (
        "Ediție clasică: {title} de {authors}.",
        "Această ediție digitală {imprint} conține introducere, postfață, portretul autorului, cronologie, precum și ghid de lectură și glosar.",
    ),
    "et": (
        "Klassikaline väljaanne: {authors} „{title}“.",
        "See {imprint} digitaalne väljaanne sisaldab sissejuhatust, järelsõna, autori portreed, kronoloogiat ning lugemisjuhendit ja sõnastikku.",
    ),
    "sl": (
        "Klasična izdaja: {authors}, {title}.",
        "Ta digitalna izdaja založbe {imprint} vsebuje uvod, spremno besedo, portret avtorja, kronologijo ter bralni vodnik s slovarčkom.",
    ),
    "lt": (
        "Klasikinis leidimas: {authors} „{title}“.",
        "Šiame {imprint} skaitmeniniame leidime yra įvadas, pabaigos žodis, autoriaus portretas, chronologija, skaitymo gidas ir žodynėlis.",
    ),
    "ca": (
        "Edició clàssica: {title}, de {authors}.",
        "Aquesta edició digital de {imprint} inclou introducció, epíleg, retrat de l'autor, cronologia i una guia de lectura amb glossari.",
    ),
}


def first_present(d: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return default


def parse_int(val: Any) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    m = re.search(r"-?\d+", str(val))
    return int(m.group(0)) if m else None


def infer_trh(src: dict[str, Any], slug: str) -> str:
    trh = first_present(src, "trh", "lang", "language", "bcp47", "jazyk")
    if isinstance(trh, str):
        t = trh.strip().lower()
        if t in ("de", "ger", "deu", "at", "ch"):
            return "de"
        if t in ("pt", "por", "br"):
            return "pt"
        if t in ("da", "dan", "dk"):
            return "da"
        if t in ("nl", "dut", "nld", "be"):
            return "nl"
        if t in ("es", "spa", "mx", "ar"):
            return "es"
        if t in ("sv", "swe", "se"):
            return "sv"
        if t in ("nb", "nob", "no", "nor"):
            return "nb"
        if t in ("fi", "fin"):
            return "fi"
        if t in ("hu", "hun"):
            return "hu"
        if t in ("ro", "rum", "ron"):
            return "ro"
        if t in ("ca", "cat"):
            return "ca"
        if t in ("sk", "slo", "slk"):
            return "sk"
        if t in ("et", "est"):
            return "et"
        if t in ("sl", "slv"):
            return "sl"
        if t in ("lt", "lit"):
            return "lt"
    for prefix in ("de", "pt", "da", "nl", "es", "sv", "nb", "fi", "hu", "ro", "ca", "sk", "et", "sl", "lt"):
        if slug.startswith(f"{prefix}-") or slug.startswith(f"{prefix}_"):
            return prefix
    raise ValueError(f"Cannot determine market (de|pt|da) for slug '{slug}'")


def normalize_authors(src: dict[str, Any]) -> list[str]:
    raw = first_present(src, "authors", "autori", "author", "autor")
    if isinstance(raw, list):
        out = [str(a).strip() for a in raw if str(a).strip()]
        if out:
            return out
    elif isinstance(raw, str) and raw.strip():
        return [raw.strip()]
    return ["Ukendt forfatter"]


def sort_name(jmeno: str) -> str:
    casti = jmeno.split()
    return jmeno if len(casti) < 2 else f"{casti[-1]}, {' '.join(casti[:-1])}"


def md5(p: Path) -> str:
    h = hashlib.md5()
    with p.open("rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def chranene_uzemi(src: dict[str, Any], slug: str = "") -> set[str]:
    """Territories where the work is still under copyright (not cleared_for_sale).

    Rules (ROK = 2026):
      - US: published > 1930 (ROK - 96) or unknown publication year
      - MX: author death > ROK - 101 (< 100 years)
      - CO: author death > ROK - 81 (< 80 years)
      - GT, HN: author death > ROK - 76 (< 75 years)
      - FR: 'mort pour la France' authors (e.g. Saint-Exupéry)
    """
    rok = parse_int(first_present(src, "original_year", "pub_year", "rok_originalu", "rokOriginalu", "year", "published_year"))
    smrt = parse_int(first_present(src, "death_year", "author_death", "umrti", "zemrel"))
    if smrt is None:
        smrt = rok  # ancient / anonymous authors without death year: author did not die before publication
    zeme: set[str] = set()
    if rok is not None:
        if rok > ROK - 96:
            zeme.add("US")
    elif smrt is None or smrt > 1925:
        zeme.add("US")
    for z, let in (("MX", 100), ("CO", 80), ("GT", 75), ("HN", 75)):
        if smrt is None or smrt > ROK - let - 1:
            zeme.add(z)
    haystack = " ".join(
        [slug, str(first_present(src, "dilo", "author", "authors", default=""))]
    ).lower()
    if any(a in haystack for a in MORT_POUR_LA_FRANCE):
        zeme.add("FR")
    return zeme


def bisac_codes(src: dict[str, Any], redakce: dict[str, Any] | None) -> list[str]:
    explicit = first_present(redakce or {}, "bisac") or first_present(src, "bisac")
    if isinstance(explicit, list) and explicit:
        return [str(c).strip() for c in explicit if str(c).strip()]
    if isinstance(explicit, str) and explicit.strip():
        return [explicit.strip()]

    raw_genres = first_present(src, "genres", "zanry", "genre", "zanr", default=[])
    if isinstance(raw_genres, str):
        raw_genres = [raw_genres]
    kody: list[str] = []
    for g in raw_genres:
        code = GENRE_TO_BISAC.get(str(g).strip().lower())
        if code and code not in kody:
            kody.append(code)
    if not kody:
        return [BISAC_KLASIKA]
    if any(c.startswith("FIC") for c in kody) and BISAC_KLASIKA not in kody:
        kody.insert(0, BISAC_KLASIKA)
    return kody


def estimate_word_count(src: dict[str, Any]) -> int:
    explicit = parse_int(first_present(src, "word_count", "slova", "words"))
    if explicit is not None and explicit > 0:
        return explicit
    count = 0
    chapters = first_present(src, "chapters", "kapitoly", "sections")
    if isinstance(chapters, list):
        for ch in chapters:
            if isinstance(ch, str):
                count += len(ch.split())
            elif isinstance(ch, dict):
                for key in ("paragraphs", "odstavce", "blocks"):
                    if isinstance(ch.get(key), list):
                        for item in ch[key]:
                            if isinstance(item, str):
                                count += len(item.split())
                            elif isinstance(item, dict):
                                count += len(str(item.get("text", "")).split())
                if isinstance(ch.get("text"), str):
                    count += len(ch["text"].split())
    elif isinstance(first_present(src, "text"), str):
        count = len(src["text"].split())
    elif isinstance(first_present(src, "paragraphs", "odstavce"), list):
        for p in first_present(src, "paragraphs", "odstavce"):
            count += len(str(p).split())
    return count


def price_tier_for(src: dict[str, Any], market: dict[str, Any]) -> int:
    min_t = max(1, int(market.get("min_tier", 1)))
    explicit = parse_int(first_present(src, "price_tier", "tier"))
    if explicit is not None and explicit > 0:
        return max(min_t, explicit)
    words = estimate_word_count(src)
    tbw = market["tiers_by_words"]
    if words <= 5_000:
        return max(min_t, int(tbw["do_5000"]))
    if words <= 25_000:
        return max(min_t, int(tbw["do_25000"]))
    if words <= 60_000:
        return max(min_t, int(tbw["do_60000"]))
    if words <= 110_000:
        return max(min_t, int(tbw["do_110000"]))
    return max(min_t, int(tbw["vic"]))


def sanitize_vendor_id(raw: str) -> str:
    return re.sub(r"[^A-Z0-9_]", "_", raw.strip().upper())


def load_vendor_registry() -> dict[str, str]:
    if VENDOR_IDS_FILE.is_file():
        return json.loads(VENDOR_IDS_FILE.read_text(encoding="utf-8"))
    return {}


def save_vendor_registry(reg: dict[str, str]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = VENDOR_IDS_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(dict(sorted(reg.items())), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(VENDOR_IDS_FILE)


def resolve_vendor_id(slug: str, trh: str, src: dict[str, Any], cfg: dict[str, Any], reg: dict[str, str]) -> str:
    explicit = first_present(src, "vendor_id", "kod")
    if explicit:
        vid = sanitize_vendor_id(str(explicit))
        reg[slug] = vid
        return vid
    if slug in reg:
        return reg[slug]
    prefix = str(cfg["ucet"].get("vendor_prefix", "NP")).upper()
    vcode = str(cfg["trhy"][trh]["vendor_code"]).upper()
    pattern = re.compile(rf"^{re.escape(prefix)}_{re.escape(vcode)}_(\d+)$")
    max_num = 0
    for existing in reg.values():
        m = pattern.match(existing)
        if m:
            max_num = max(max_num, int(m.group(1)))
    vid = f"{prefix}_{vcode}_{max_num + 1:04d}"
    reg[slug] = vid
    return vid


def build_description_html(
    src: dict[str, Any],
    redakce: dict[str, Any] | None,
    trh: str,
    title: str,
    authors: list[str],
    imprint: str,
) -> str:
    raw = first_present(redakce or {}, "description", "blurb", "anotace", "synopsis") or first_present(
        src, "description", "blurb", "anotace", "summary"
    )
    if isinstance(raw, list):
        paras = [str(p).strip() for p in raw if str(p).strip()]
    elif isinstance(raw, str) and raw.strip():
        paras = [p.strip() for p in re.split(r"\n\s*\n", raw.strip()) if p.strip()]
    else:
        base, ed = FALLBACK_DESC[trh]
        paras = [base.format(title=title, authors=", ".join(authors))]
        if redakce:
            paras.append(ed.format(imprint=imprint))
    # Prevent closing CDATA sequence inside text
    html_parts = [f"<p>{html.escape(p).replace(']]>', ']]&gt;')}</p>" for p in paras]
    joined = "".join(html_parts)
    return joined[:4000]


def asset_xml(typ: str, p: Path) -> str:
    return (
        f'      <asset type="{typ}">\n'
        f"        <data_file>\n"
        f"          <file_name>{escape(p.name)}</file_name>\n"
        f"          <size>{p.stat().st_size}</size>\n"
        f'          <checksum type="md5">{md5(p)}</checksum>\n'
        f"        </data_file>\n"
        f"      </asset>\n"
    )


def metadata_xml(
    slug: str,
    vid: str,
    trh: str,
    src: dict[str, Any],
    redakce: dict[str, Any] | None,
    cfg: dict[str, Any],
    tier: int,
    epub: Path,
    obalka: Path,
) -> str:
    ucet = cfg["ucet"]
    market = cfg["trhy"][trh]
    imprint = str(ucet.get("imprint", "Nordia Press"))
    pub_date = str(ucet["datum_vydani"])
    drm_free = "true" if ucet.get("drm_free", False) else "false"
    chranene = chranene_uzemi(src, slug)

    title = str(first_present(src, "title", "nazev", default=slug)).strip()
    subtitle = str(
        first_present(redakce or {}, "subtitle", "podtitul")
        or first_present(src, "subtitle", "podtitul")
        or ""
    ).strip()
    authors = normalize_authors(src)
    translator = str(first_present(src, "translator", "prekladatel", default="") or "").strip()

    contributors = "".join(
        f"        <contributor>\n"
        f"          <primary>{'true' if i == 0 else 'false'}</primary>\n"
        f"          <name>{escape(a)}</name>\n"
        f"          <sort_name>{escape(sort_name(a))}</sort_name>\n"
        f"          <roles>\n            <role>Author</role>\n          </roles>\n"
        f"        </contributor>\n"
        for i, a in enumerate(authors)
    )
    if translator:
        contributors += (
            f"        <contributor>\n"
            f"          <primary>false</primary>\n"
            f"          <name>{escape(translator)}</name>\n"
            f"          <sort_name>{escape(sort_name(translator))}</sort_name>\n"
            f"          <roles>\n            <role>Translated by</role>\n          </roles>\n"
            f"        </contributor>\n"
        )

    main_lang = market["apple_lang"]
    languages = f'        <language type="main">{escape(main_lang)}</language>\n'
    orig_lang = str(first_present(src, "original_language", "jazykOriginalu", default="") or "").strip().lower()
    if orig_lang in JAZYKY and JAZYKY[orig_lang] != main_lang:
        languages += f'        <language type="translated-from">{JAZYKY[orig_lang]}</language>\n'

    kody = bisac_codes(src, redakce)
    subjects = "".join(
        f'        <subject{" primary=\"true\"" if i == 0 else ""} scheme="bisac">{escape(kod)}</subject>\n'
        for i, kod in enumerate(kody)
    )
    keywords_xml = ""
    try:
        _meta_dir = str(ZDE.parent / "4.5-automatize-nahravani-knih")
        if _meta_dir not in sys.path:
            sys.path.insert(0, _meta_dir)
        from metadata_obohat import keywords_for_book, thema_codes, xml_keywords, xml_subjects_thema
        _meta_k = {
            "nazev": title,
            "puvodni_nazev": str(first_present(src, "original_title", "puvodni_nazev", default="") or ""),
            "autori": authors,
            "zanry": first_present(src, "genres", "zanry", "genre", "zanr", default=[]) or [],
            "rokOriginalu": parse_int(first_present(src, "original_year", "pub_year", "rok_originalu", "year")),
            "bisac": kody,
            "thema": first_present(redakce or {}, "thema") or first_present(src, "thema"),
            "keywords": first_present(redakce or {}, "keywords") or first_present(src, "keywords"),
        }
        subjects += xml_subjects_thema(thema_codes(_meta_k, kody), indent="        ", primary_first=True)
        keywords_xml = xml_keywords(keywords_for_book(_meta_k, trh, kody), indent="      ")
    except Exception:
        pass

    audience_xml = ""
    if any(kod.startswith(("JUV", "JNF")) for kod in kody):
        min_age = 5 if any("012000" in kod for kod in kody) else 8
        audience_xml = (
            '      <audience_info>\n        <audience scheme="interest-age-years">\n'
            f"          <range>\n            <min_value>{min_age}</min_value>\n          </range>\n"
            "        </audience>\n      </audience_info>\n"
        )

    desc_html = build_description_html(src, redakce, trh, title, authors, imprint)
    subtitle_xml = f"      <subtitle>{escape(subtitle)}</subtitle>\n" if subtitle else ""

    uzemi = cfg.get("uzemi") or cfg.get("nastroje", {}).get("uzemi") or cfg.get("ucet", {}).get("uzemi")
    if not uzemi:
        raise ValueError("Missing 'uzemi' territory list in trhy.toml")

    products = "".join(
        f"        <product>\n"
        f"          <territory>{u}</territory>\n"
        f"          <sales_start_date>{pub_date}</sales_start_date>\n"
        f"          <cleared_for_sale>{'false' if u in chranene else 'true'}</cleared_for_sale>\n"
        f"          <release_type>digital-only</release_type>\n"
        f"          <price_tier>{tier}</price_tier>\n"
        f"          <drm_free>{drm_free}</drm_free>\n"
        f"        </product>\n"
        for u in uzemi
    )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<package xmlns="http://apple.com/itunes/importer/publication" version="publication5.2">\n'
        f"  <provider>{escape(ucet['provider'])}</provider>\n"
        f"  <book>\n"
        f"    <vendor_id>{escape(vid)}</vendor_id>\n"
        f"    <metadata>\n"
        f"      <publication_type>book</publication_type>\n"
        f"      <title>{escape(title)}</title>\n"
        f"{subtitle_xml}"
        f"      <contributors>\n{contributors}      </contributors>\n"
        f"      <languages>\n{languages}      </languages>\n"
        f"      <subjects>\n{subjects}      </subjects>\n"
        f"{audience_xml}"
        f'      <description format="html"><![CDATA[{desc_html}]]></description>\n'
        f"      <publisher>{escape(imprint)}</publisher>\n"
        f"      <publication_date>{pub_date}</publication_date>\n"
        f"      <products>\n{products}      </products>\n"
        f"{keywords_xml}"
        f"    </metadata>\n"
        f"    <assets>\n{asset_xml('full', epub)}{asset_xml('artwork', obalka)}    </assets>\n"
        f"  </book>\n"
        "</package>\n"
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Build Apple Books Book Package 5.2 (.itmsp) bundles for Nordia Press.",
    )
    ap.add_argument("--trh", choices=["de", "pt", "da", "nl", "es", "sv", "nb", "fi", "hu", "ro", "ca", "sk", "et", "sl", "lt"], help="Filter books by market (de, pt, da, nl, es).")
    ap.add_argument("--slugs", nargs="+", action="extend", help="Specific book slugs to package.")
    ap.add_argument("--limit", type=int, help="Maximum number of books to package.")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not TRHY_TOML.is_file():
        sys.exit(f"Missing configuration file: {TRHY_TOML}")
    cfg = tomllib.loads(TRHY_TOML.read_text(encoding="utf-8"))
    if not cfg.get("ucet", {}).get("provider"):
        sys.exit("Missing [ucet].provider in trhy.toml")

    if not ZDROJE_DIR.is_dir():
        print(f"No source directory found at {ZDROJE_DIR}; nothing to package.")
        return 0

    if args.slugs:
        source_files = [ZDROJE_DIR / f"{s}.json" for s in args.slugs]
    else:
        source_files = sorted(ZDROJE_DIR.glob("*.json"))

    katalog_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    katalog_by_slug: dict[str, dict[str, Any]] = {}
    katalog_file = DATA_DIR / "katalog.json"
    if katalog_file.is_file():
        kdata = json.loads(katalog_file.read_text(encoding="utf-8"))
        kbooks = kdata.get("books", kdata) if isinstance(kdata, dict) else kdata
        if isinstance(kbooks, list):
            for kb in kbooks:
                if isinstance(kb, dict) and kb.get("slug"):
                    s_key = str(kb["slug"])
                    t_key = str(kb.get("trh") or "").strip().lower()
                    if t_key:
                        katalog_by_key[(t_key, s_key)] = kb
                    if s_key not in katalog_by_slug or kb.get("status") == "OK":
                        katalog_by_slug[s_key] = kb

    selected: list[tuple[str, str, dict[str, Any]]] = []
    for path in source_files:
        if not path.is_file():
            print(f"MISSING source: {path}", file=sys.stderr)
            continue
        slug = path.stem
        src = json.loads(path.read_text(encoding="utf-8"))
        try:
            trh = infer_trh(src, slug)
        except ValueError as exc:
            print(f"SKIP {slug}: {exc}", file=sys.stderr)
            continue
        kb = katalog_by_key.get((trh, slug)) or katalog_by_slug.get(slug)
        if kb:
            if kb.get("vendor_id"):
                src["vendor_id"] = kb["vendor_id"]
            if kb.get("author_death") is not None:
                src["author_death"] = kb["author_death"]
            if kb.get("pub_year") is not None and not src.get("pub_year"):
                src["pub_year"] = kb["pub_year"]
            if kb.get("price_tier"):
                src["price_tier"] = kb["price_tier"]
        if args.trh and trh != args.trh:
            continue
        if trh not in cfg.get("trhy", {}):
            continue
        if not args.slugs:
            if not kb or kb.get("status") != "OK":
                continue
            if not (REDAKCE_DIR / f"{slug}.json").is_file():
                continue
        selected.append((slug, trh, src))

    if args.limit is not None:
        selected = selected[: args.limit]

    reg = load_vendor_registry()
    BALICKY_DIR.mkdir(parents=True, exist_ok=True)
    ok = 0
    errors: list[str] = []

    for slug, trh, src in selected:
        epub = EPUB_DIR / f"{slug}.epub"
        obalka = OBALKY_DIR / f"{slug}.jpg"
        if not epub.is_file():
            if not args.slugs:
                print(f"PENDING {slug}: EPUB not yet built, skipping")
                continue
            errors.append(f"{slug}: missing EPUB {epub}")
            continue
        if not obalka.is_file():
            if not args.slugs:
                print(f"PENDING {slug}: cover not yet built, skipping")
                continue
            errors.append(f"{slug}: missing cover {obalka}")
            continue
        redakce_path = REDAKCE_DIR / f"{slug}.json"
        redakce = json.loads(redakce_path.read_text(encoding="utf-8")) if redakce_path.is_file() else None

        vid = resolve_vendor_id(slug, trh, src, cfg, reg)
        market = cfg["trhy"][trh]
        tier = price_tier_for(src, market)
        price = market["price_tiers"].get(str(tier), "?")
        currency = market["currency"]

        bal = BALICKY_DIR / f"{vid}.itmsp"
        bal.mkdir(parents=True, exist_ok=True)
        cil_epub = bal / f"{vid}.epub"
        cil_obalka = bal / f"{vid}.jpg"
        for src_file, dst_file in ((epub, cil_epub), (obalka, cil_obalka)):
            if not dst_file.exists() or dst_file.stat().st_size != src_file.stat().st_size or md5(dst_file) != md5(src_file):
                shutil.copyfile(src_file, dst_file)

        xml = metadata_xml(slug, vid, trh, src, redakce, cfg, tier, cil_epub, cil_obalka)
        (bal / "metadata.xml").write_text(xml, encoding="utf-8")
        ok += 1
        blocked = sorted(chranene_uzemi(src, slug))
        blocked_str = f" [blocked: {','.join(blocked)}]" if blocked else ""
        print(f"{vid}  [{trh}]  tier {tier:>2} ({price} {currency})  {first_present(src, 'title', 'nazev', default=slug)}{blocked_str}")

    if ok:
        save_vendor_registry(reg)

    print(f"\nPackages built: {ok}, errors: {len(errors)}")
    for err in errors:
        print("  " + err, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

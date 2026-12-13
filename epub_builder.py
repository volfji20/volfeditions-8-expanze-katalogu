#!/usr/bin/env python3
"""Reusable EPUB 3.0 builder and batch EPUBCheck 5.4.0 validator for Nordia Press (da / sv / nb).

Usage:
    python3 epub_builder.py [--trh da|sv|nb] [--slugs SLUG ...] [--limit N] [--force] [--check | --no-check]

Inputs (relative to expanze-katalog/):
    trhy.toml              Market & tool configuration
    zdroje/<slug>.json     Source text & bibliographic metadata
    redakce/<slug>.json    Optional editorial apparatus (intro, afterword, bio, chronology, reading guide)
    obalky/<slug>.jpg      Cover image

Outputs:
    epub/<slug>.epub       Apple-Books-compliant EPUB 3.0
    data/epubcheck.tsv     EPUBCheck 5.4.0 pass/fail log
"""

from __future__ import annotations

import argparse
import csv
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
import uuid
import zipfile
from pathlib import Path
from typing import Any

ZDE = Path(__file__).resolve().parent
TRHY_TOML = ZDE / "trhy.toml"
ZDROJE_DIR = ZDE / "zdroje"
REDAKCE_DIR = ZDE / "redakce"
OBALKY_DIR = ZDE / "obalky"
EPUB_DIR = ZDE / "epub"
DATA_DIR = ZDE / "data"
EPUBCHECK_TSV = DATA_DIR / "epubcheck.tsv"

DEFAULT_JAVA = "/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin/java"
DEFAULT_EPUBCHECK = (
    "/Users/jirivolfy/Documents/volfEditions.com/books-ownership/"
    "4-formatovani-knihy/nastroje/epubcheck-5.4.0/epubcheck.jar"
)

BAD_XML_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
MAX_FILE_BYTES = 200_000

# Localized UI strings not covered directly by [trhy.<lang>.labels]
EXTRA_LABELS: dict[str, dict[str, str]] = {
    "de": {
        "cover": "Umschlag",
        "start_of_text": "Textbeginn",
        "landmarks": "Orientierungspunkte",
        "published_by": "Herausgegeben von",
        "edition_note": "Digitale Ausgabe mit redaktionellem Apparat.",
        "public_domain_note": "Der Originaltext dieses Werkes ist gemeinfrei.",
        "editorial_rights": "Redaktioneller Apparat und typografische Gestaltung",
        "source_label": "Textquelle",
        "first_published": "Erstveröffentlichung",
        "translated_by": "Übersetzt von",
        "glossary": "Glossar",
        "questions": "Gesprächs- und Reflexionsfragen",
        "themes": "Zentrale Themen",
        "a11y_summary": "Dieses E-Book entspricht EPUB Accessibility 1.1 (WCAG 2.1 AA) mit vollständiger Struktur- und Textnavigation.",
    },
    "pt": {
        "cover": "Capa",
        "start_of_text": "Início do texto",
        "landmarks": "Pontos de referência",
        "published_by": "Publicado por",
        "edition_note": "Edição digital com aparato editorial.",
        "public_domain_note": "O texto original desta obra encontra-se em domínio público.",
        "editorial_rights": "Aparato editorial e projeto tipográfico",
        "source_label": "Fonte do texto",
        "first_published": "Primeira publicação",
        "translated_by": "Traduzido por",
        "glossary": "Glossário",
        "questions": "Questões para reflexão e debate",
        "themes": "Temas centrais",
        "a11y_summary": "Este e-book cumpre EPUB Accessibility 1.1 (WCAG 2.1 AA) com navegação estrutural e textual completa.",
    },
    "da": {
        "cover": "Omslag",
        "start_of_text": "Tekstbegyndelse",
        "landmarks": "Landemærker",
        "published_by": "Udgivet af",
        "edition_note": "Digital udgave med redaktionelt apparat.",
        "public_domain_note": "Værkets originaltekst er offentlig ejendom.",
        "editorial_rights": "Redaktionelt apparat og typografisk tilrettelæggelse",
        "source_label": "Tekstkilde",
        "first_published": "Først udgivet",
        "translated_by": "Oversat af",
        "glossary": "Ordliste",
        "questions": "Samtalespørgsmål",
        "themes": "Centrale temaer",
        "a11y_summary": "Denne e-bog overholder EPUB Accessibility 1.1 (WCAG 2.1 AA) med fuld struktur- og tekstnavigation.",
    },
    "nl": {
        "cover": "Omslag",
        "start_of_text": "Begin van de tekst",
        "landmarks": "Oriëntatiepunten",
        "published_by": "Uitgegeven door",
        "edition_note": "Digitale uitgave met redactioneel apparaat.",
        "public_domain_note": "De oorspronkelijke tekst van dit werk bevindt zich in het publieke domein.",
        "editorial_rights": "Redactioneel apparaat en typografische verzorging",
        "source_label": "Tekstbron",
        "first_published": "Eerste uitgave",
        "translated_by": "Vertaald door",
        "glossary": "Woordenlijst",
        "questions": "Gespreks- en reflectievragen",
        "themes": "Centrale thema’s",
        "a11y_summary": "Dit e-book voldoet aan EPUB Accessibility 1.1 (WCAG 2.1 AA) met volledige structuur- en tekstnavigatie.",
    },
    "es": {
        "cover": "Cubierta",
        "start_of_text": "Inicio del texto",
        "landmarks": "Puntos de referencia",
        "published_by": "Publicado por",
        "edition_note": "Edición digital con aparato editorial.",
        "public_domain_note": "El texto original de esta obra pertenece al dominio público.",
        "editorial_rights": "Aparato editorial y diseño tipográfico",
        "source_label": "Fuente del texto",
        "first_published": "Primera publicación",
        "translated_by": "Traducido por",
        "glossary": "Glosario",
        "questions": "Preguntas para la reflexión y el debate",
        "themes": "Temas centrales",
        "a11y_summary": "Este libro electrónico cumple con EPUB Accessibility 1.1 (WCAG 2.1 AA) con navegación estructural y textual completa.",
    },
    "sv": {
        "cover": "Omslag",
        "start_of_text": "Textens början",
        "landmarks": "Landmärken",
        "published_by": "Utgiven av",
        "edition_note": "Digital utgåva med redaktionell apparat.",
        "public_domain_note": "Verkets originaltext är allmän egendom.",
        "editorial_rights": "Redaktionell apparat och typografisk formgivning",
        "source_label": "Textkälla",
        "first_published": "Först utgiven",
        "translated_by": "Översatt av",
        "glossary": "Ordlista",
        "questions": "Diskussionsfrågor",
        "themes": "Centrala teman",
        "a11y_summary": "Denna e-bok uppfyller EPUB Accessibility 1.1 (WCAG 2.1 AA) med fullständig struktur- och textnavigering.",
    },
    "nb": {
        "cover": "Omslag",
        "start_of_text": "Tekstens begynnelse",
        "landmarks": "Landemerker",
        "published_by": "Utgitt av",
        "edition_note": "Digital utgave med redaksjonelt apparat.",
        "public_domain_note": "Verkets originaltekst er i det fri.",
        "editorial_rights": "Redaksjonelt apparat og typografisk tilrettelegging",
        "source_label": "Tekstkilde",
        "first_published": "Først utgitt",
        "translated_by": "Oversatt av",
        "glossary": "Ordliste",
        "questions": "Samtalespørsmål",
        "themes": "Sentrale temaer",
        "a11y_summary": "Denne e-boken oppfyller EPUB Accessibility 1.1 (WCAG 2.1 AA) med full struktur- og tekstnavigasjon.",
    },
    "fi": {
        "cover": "Kansi",
        "start_of_text": "Tekstin alku",
        "landmarks": "Maamerkit",
        "published_by": "Kustantaja",
        "edition_note": "Digitaalinen laitos toimituksellisin liittein.",
        "public_domain_note": "Teoksen alkuperäinen teksti on vapaasti käytettävissä.",
        "editorial_rights": "Toimitukselliset liitteet ja typografinen asu",
        "source_label": "Tekstin lähde",
        "first_published": "Ensimmäinen painos",
        "translated_by": "Suomentanut",
        "glossary": "Sanasto",
        "questions": "Keskustelukysymyksiä",
        "themes": "Keskeiset teemat",
        "a11y_summary": "Tämä e-kirja täyttää EPUB Accessibility 1.1 -vaatimukset (WCAG 2.1 AA) ja tarjoaa täyden rakenne- ja tekstinavigoinnin.",
    },
    "hu": {
        "cover": "Borító",
        "start_of_text": "A szöveg kezdete",
        "landmarks": "Tájékozódási pontok",
        "published_by": "Kiadó:",
        "edition_note": "Digitális kiadás szerkesztői kísérőszövegekkel.",
        "public_domain_note": "A mű eredeti szövege szabadon felhasználható.",
        "editorial_rights": "Szerkesztői kísérőszövegek és tipográfia",
        "source_label": "A szöveg forrása",
        "first_published": "Első megjelenés",
        "translated_by": "Fordította",
        "glossary": "Szójegyzék",
        "questions": "Beszélgetési kérdések",
        "themes": "Fő témák",
        "a11y_summary": "Ez az e-könyv megfelel az EPUB Accessibility 1.1 (WCAG 2.1 AA) követelményeinek, teljes szerkezeti és szöveges navigációval.",
    },
    "ro": {
        "cover": "Copertă",
        "start_of_text": "Începutul textului",
        "landmarks": "Repere",
        "published_by": "Publicat de",
        "edition_note": "Ediție digitală cu aparat editorial.",
        "public_domain_note": "Textul original al operei este liber de drepturi.",
        "editorial_rights": "Aparatul editorial și forma tipografică",
        "source_label": "Sursa textului",
        "first_published": "Prima apariție",
        "translated_by": "Traducere de",
        "glossary": "Glosar",
        "questions": "Întrebări pentru discuție",
        "themes": "Teme principale",
        "a11y_summary": "Această carte electronică îndeplinește cerințele EPUB Accessibility 1.1 (WCAG 2.1 AA), cu navigare completă prin structură și text.",
    },
    "et": {
        "cover": "Kaas", "start_of_text": "Teksti algus", "landmarks": "Orientiirid", "published_by": "Välja andnud",
        "edition_note": "Toimetajaaparaadiga digitaalne väljaanne.", "public_domain_note": "Teose originaaltekst on autoriõigusest vaba.",
        "editorial_rights": "Toimetajaaparaat ja kujundus", "source_label": "Teksti allikas", "first_published": "Esmatrükk",
        "translated_by": "Tõlkinud", "glossary": "Sõnastik", "questions": "Küsimused aruteluks", "themes": "Peamised teemad",
        "a11y_summary": "See e-raamat vastab EPUB Accessibility 1.1 (WCAG 2.1 AA) nõuetele ning võimaldab täielikku navigeerimist struktuuri ja teksti kaudu.",
    },
    "sl": {
        "cover": "Naslovnica", "start_of_text": "Začetek besedila", "landmarks": "Orientacijske točke", "published_by": "Izdala založba",
        "edition_note": "Digitalna izdaja z uredniškim aparatom.", "public_domain_note": "Izvirno besedilo dela ni več avtorsko zaščiteno.",
        "editorial_rights": "Uredniški aparat in oblikovanje", "source_label": "Vir besedila", "first_published": "Prva izdaja",
        "translated_by": "Prevedel", "glossary": "Slovarček", "questions": "Vprašanja za pogovor", "themes": "Glavne teme",
        "a11y_summary": "Ta e-knjiga izpolnjuje zahteve EPUB Accessibility 1.1 (WCAG 2.1 AA) in omogoča popolno navigacijo po strukturi in besedilu.",
    },
    "lt": {
        "cover": "Viršelis", "start_of_text": "Teksto pradžia", "landmarks": "Orientyrai", "published_by": "Išleido",
        "edition_note": "Skaitmeninis leidimas su redakciniu aparatu.", "public_domain_note": "Kūrinio originalus tekstas nebesaugomas autorių teisių.",
        "editorial_rights": "Redakcinis aparatas ir maketas", "source_label": "Teksto šaltinis", "first_published": "Pirmasis leidimas",
        "translated_by": "Vertė", "glossary": "Žodynėlis", "questions": "Klausimai aptarimui", "themes": "Pagrindinės temos",
        "a11y_summary": "Ši elektroninė knyga atitinka EPUB Accessibility 1.1 (WCAG 2.1 AA) reikalavimus ir leidžia visapusiškai naršyti pagal struktūrą ir tekstą.",
    },
    "ca": {
        "cover": "Coberta",
        "start_of_text": "Inici del text",
        "landmarks": "Punts de referència",
        "published_by": "Publicat per",
        "edition_note": "Edició digital amb aparat editorial.",
        "public_domain_note": "El text original de l'obra és lliure de drets.",
        "editorial_rights": "L'aparat editorial i la composició tipogràfica",
        "source_label": "Font del text",
        "first_published": "Primera edició",
        "translated_by": "Traducció de",
        "glossary": "Glossari",
        "questions": "Preguntes per al debat",
        "themes": "Temes principals",
        "a11y_summary": "Aquest llibre electrònic compleix els requisits d'EPUB Accessibility 1.1 (WCAG 2.1 AA), amb navegació completa per l'estructura i el text.",
    },
}

CSS = """\
@charset "UTF-8";
/* Reflowable EPUB 3.0 stylesheet without fixed body font sizes or colors. */
body {
  font-family: Georgia, "Times New Roman", serif;
  margin: 0 4%;
  line-height: 1.45;
}
p {
  margin: 0;
  text-indent: 1.25em;
  text-align: justify;
  -webkit-hyphens: auto;
  -epub-hyphens: auto;
  hyphens: auto;
  widows: 2;
  orphans: 2;
}
h1, h2, h3 {
  text-align: center;
  font-weight: bold;
  line-height: 1.25;
  page-break-after: avoid;
  break-after: avoid;
  -webkit-hyphens: none;
  -epub-hyphens: none;
  hyphens: none;
}
h1 { font-size: 1.5em; margin: 2.2em 0 1.2em; }
h2 { font-size: 1.25em; margin: 1.8em 0 0.9em; }
h3 { font-size: 1.08em; margin: 1.2em 0 0.6em; }
h1 + p, h2 + p, h3 + p, p.break + p, blockquote + p, p.first { text-indent: 0; }
p.verse {
  text-align: left;
  text-indent: 0;
  margin: 0 0 0.8em 1.5em;
  -webkit-hyphens: none;
  -epub-hyphens: none;
  hyphens: none;
}
blockquote {
  margin: 0.9em 1.5em;
  font-size: 0.95em;
  font-style: italic;
}
blockquote p { text-indent: 0; margin-bottom: 0.45em; }
p.break {
  text-align: center;
  text-indent: 0;
  margin: 1.2em 0;
  letter-spacing: 0.3em;
}
/* Cover */
body.cover { margin: 0; padding: 0; text-align: center; }
body.cover div.cover-wrap { text-align: center; margin: 0; padding: 0; }
body.cover img { max-width: 100%; max-height: 100vh; height: auto; }
/* Title page */
section.titlepage { text-align: center; margin-top: 16%; }
section.titlepage p { text-align: center; text-indent: 0; }
section.titlepage .author { font-size: 1.15em; margin-bottom: 1.4em; letter-spacing: 0.05em; }
section.titlepage h1 { margin: 0 0 0.6em; font-size: 1.85em; }
section.titlepage .subtitle { font-style: italic; font-size: 1.02em; margin-bottom: 1.2em; }
section.titlepage .translator { margin-top: 1.5em; font-size: 0.95em; }
section.titlepage .publisher { margin-top: 3.5em; letter-spacing: 0.16em; font-size: 0.9em; text-transform: uppercase; }
section.titlepage .year { margin-top: 0.4em; font-size: 0.88em; }
/* Colophon */
section.colophon { margin-top: 25%; font-size: 0.85em; }
section.colophon p { text-align: left; text-indent: 0; line-height: 1.4; margin-bottom: 0.65em; }
/* Table of contents */
nav#toc ol { list-style-type: none; padding-left: 0; margin-left: 0; }
nav#toc ol ol { padding-left: 1.4em; }
nav#toc li { margin: 0.35em 0; }
nav#toc a { text-decoration: none; }
nav#toc h1 { margin-top: 1em; }
/* Editorial apparatus */
section.editorial p { margin-bottom: 0.4em; }
section.editorial ul, section.editorial ol { margin: 0.6em 0 1em 1.4em; padding-left: 0.8em; }
section.editorial li { margin-bottom: 0.45em; text-align: left; }
dl.chronology, dl.glossary { margin: 1em 0; }
dl.chronology dt, dl.glossary dt {
  font-weight: bold;
  margin-top: 0.7em;
  page-break-after: avoid;
  break-after: avoid;
}
dl.chronology dd, dl.glossary dd { margin: 0.2em 0 0.5em 1.2em; text-align: left; }
"""


def clean_xml(text: str) -> str:
    return BAD_XML_CHARS.sub("", str(text))


def esc(text: str) -> str:
    return html.escape(clean_xml(text), quote=True)


def xhtml_page(lang: str, title: str, body: str, body_attrs: str = "") -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!DOCTYPE html>\n"
        f'<html xmlns="http://www.w3.org/1999/xhtml" '
        f'xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{esc(lang)}" lang="{esc(lang)}">\n'
        "<head>\n"
        '  <meta charset="UTF-8"/>\n'
        f"  <title>{esc(title)}</title>\n"
        '  <link rel="stylesheet" type="text/css" href="styl.css"/>\n'
        "</head>\n"
        f"<body{body_attrs}>\n"
        f"{body}\n"
        "</body>\n"
        "</html>\n"
    )


def first_present(d: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return default


def normalize_authors(src: dict[str, Any]) -> list[str]:
    raw = first_present(src, "authors", "autori", "author", "autor")
    if isinstance(raw, list):
        out = [str(a).strip() for a in raw if str(a).strip()]
        if out:
            return out
    elif isinstance(raw, str) and raw.strip():
        return [raw.strip()]
    return ["Ukendt forfatter"]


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
    raise ValueError(f"Cannot determine market (da|sv|nb) for slug '{slug}'")


def render_paragraphs(raw: Any) -> list[str]:
    """Convert string, list of strings, or list of block dicts into clean XHTML paragraphs."""
    blocks: list[str] = []
    if raw is None:
        return blocks
    if isinstance(raw, str):
        parts = [p.strip() for p in re.split(r"\n\s*\n", raw.strip()) if p.strip()]
        for i, p in enumerate(parts):
            cls = ' class="first"' if i == 0 else ""
            lines = [esc(ln.strip()) for ln in p.splitlines() if ln.strip()]
            blocks.append(f"<p{cls}>{'<br/>'.join(lines)}</p>")
        return blocks
    if isinstance(raw, list):
        first_p = True
        for item in raw:
            if isinstance(item, str):
                t = item.strip()
                if not t:
                    continue
                if t in ("*", "* * *", "***", "---", "—"):
                    blocks.append('<p class="break">* * *</p>')
                    first_p = True
                elif "\n" in t:
                    lines = "<br/>".join(esc(ln.strip()) for ln in t.splitlines() if ln.strip())
                    blocks.append(f'<p class="verse">{lines}</p>')
                    first_p = False
                else:
                    cls = ' class="first"' if first_p else ""
                    blocks.append(f"<p{cls}>{esc(t)}</p>")
                    first_p = False
            elif isinstance(item, dict):
                btype = str(item.get("type", "p")).lower()
                text = str(first_present(item, "text", "content", "value", default="")).strip()
                if btype in ("break", "scene_break", "hr"):
                    blocks.append('<p class="break">* * *</p>')
                    first_p = True
                elif btype in ("h2", "subheading"):
                    if text:
                        blocks.append(f"<h2>{esc(text)}</h2>")
                        first_p = True
                elif btype in ("h3", "subsubheading"):
                    if text:
                        blocks.append(f"<h3>{esc(text)}</h3>")
                        first_p = True
                elif btype in ("verse", "poem"):
                    if text:
                        lines = "<br/>".join(esc(ln) for ln in text.splitlines())
                        blocks.append(f'<p class="verse">{lines}</p>')
                        first_p = False
                elif btype in ("quote", "blockquote", "motto"):
                    if text:
                        inner = "".join(
                            f"<p>{esc(p.strip())}</p>"
                            for p in re.split(r"\n\s*\n", text)
                            if p.strip()
                        )
                        blocks.append(f"<blockquote>{inner}</blockquote>")
                        first_p = True
                else:
                    if text:
                        cls = ' class="first"' if first_p else ""
                        blocks.append(f"<p{cls}>{esc(text)}</p>")
                        first_p = False
    return blocks


def extract_chapters(src: dict[str, Any], book_title: str) -> list[dict[str, Any]]:
    """Normalize chapter list from zdroje/<slug>.json."""
    raw_chapters = first_present(src, "chapters", "kapitoly", "sections")
    chapters: list[dict[str, Any]] = []
    if isinstance(raw_chapters, list) and raw_chapters:
        for idx, ch in enumerate(raw_chapters, start=1):
            if isinstance(ch, str):
                blocks = render_paragraphs(ch)
                if blocks:
                    chapters.append({"title": f"{book_title} ({idx})", "level": 1, "blocks": blocks})
                continue
            if not isinstance(ch, dict):
                continue
            title = str(first_present(ch, "title", "heading", "nazev", default=f"{idx}")).strip()
            level = int(ch.get("level", 1))
            if "blocks" in ch:
                blocks = render_paragraphs(ch["blocks"])
            elif "paragraphs" in ch:
                blocks = render_paragraphs(ch["paragraphs"])
            elif "odstavce" in ch:
                blocks = render_paragraphs(ch["odstavce"])
            elif "text" in ch:
                blocks = render_paragraphs(ch["text"])
            else:
                blocks = []
            if blocks or title:
                chapters.append({"title": title, "level": max(1, min(level, 2)), "blocks": blocks})
    if not chapters:
        body = first_present(src, "paragraphs", "odstavce", "text")
        blocks = render_paragraphs(body)
        if not blocks:
            raise ValueError("Source JSON contains neither chapters nor text/paragraphs")
        chapters.append({"title": book_title, "level": 1, "blocks": blocks})
    return chapters


def split_blocks(blocks: list[str], max_bytes: int = MAX_FILE_BYTES) -> list[list[str]]:
    """Split a long list of XHTML blocks into chunks under max_bytes."""
    if not blocks:
        return [[]]
    chunks: list[list[str]] = []
    cur: list[str] = []
    cur_size = 0
    for b in blocks:
        b_size = len(b.encode("utf-8")) + 1
        if cur and cur_size + b_size > max_bytes:
            chunks.append(cur)
            cur = []
            cur_size = 0
        cur.append(b)
        cur_size += b_size
    if cur:
        chunks.append(cur)
    return chunks


def render_editorial_body(data: Any, lang: str, kind: str) -> str:
    """Render editorial section (intro, afterword, author_bio, chronology, reading_guide)."""
    extra = EXTRA_LABELS[lang]
    if kind == "chronology":
        if isinstance(data, list):
            if data and isinstance(data[0], dict):
                rows = []
                for item in data:
                    year = str(first_present(item, "year", "date", "rok", "period", default="")).strip()
                    event = str(first_present(item, "event", "text", "description", "udalost", default="")).strip()
                    if year or event:
                        rows.append(f"  <dt>{esc(year)}</dt>\n  <dd>{esc(event)}</dd>")
                if rows:
                    return '<dl class="chronology">\n' + "\n".join(rows) + "\n</dl>"
            else:
                items = [f"  <li>{esc(str(x).strip())}</li>" for x in data if str(x).strip()]
                if items:
                    return "<ul>\n" + "\n".join(items) + "\n</ul>"
        return "\n".join(render_paragraphs(data))

    if kind == "reading_guide":
        if isinstance(data, dict):
            parts: list[str] = []
            for key in ("intro", "overview", "text", "notes", "paragraphs"):
                if key in data and data[key]:
                    parts.extend(render_paragraphs(data[key]))
            for key, heading_key in (("themes", "themes"), ("questions", "questions"), ("discussion_questions", "questions")):
                val = data.get(key)
                if isinstance(val, list) and val:
                    parts.append(f"<h2>{esc(extra[heading_key])}</h2>")
                    parts.append("<ol>\n" + "\n".join(f"  <li>{esc(str(x).strip())}</li>" for x in val if str(x).strip()) + "\n</ol>")
                elif isinstance(val, str) and val.strip():
                    parts.append(f"<h2>{esc(extra[heading_key])}</h2>")
                    parts.extend(render_paragraphs(val))
            glossary = first_present(data, "glossary", "ordliste", "ordlista", "terms")
            if glossary:
                parts.append(f"<h2>{esc(extra['glossary'])}</h2>")
                parts.append(_render_glossary(glossary))
            return "\n".join(parts)
        return "\n".join(render_paragraphs(data))

    # Generic prose section (intro, afterword, author_bio)
    if isinstance(data, dict):
        inner = first_present(data, "paragraphs", "text", "content", "body")
        return "\n".join(render_paragraphs(inner))
    return "\n".join(render_paragraphs(data))


def _render_glossary(glossary: Any) -> str:
    if isinstance(glossary, dict):
        rows = [
            f"  <dt>{esc(str(term).strip())}</dt>\n  <dd>{esc(str(defn).strip())}</dd>"
            for term, defn in glossary.items()
            if str(term).strip()
        ]
        return '<dl class="glossary">\n' + "\n".join(rows) + "\n</dl>" if rows else ""
    if isinstance(glossary, list):
        rows = []
        for item in glossary:
            if isinstance(item, dict):
                term = str(first_present(item, "term", "word", "ord", "heslo", default="")).strip()
                defn = str(first_present(item, "definition", "meaning", "explanation", "vyznam", "text", default="")).strip()
                if term:
                    rows.append(f"  <dt>{esc(term)}</dt>\n  <dd>{esc(defn)}</dd>")
            elif isinstance(item, str) and item.strip():
                if ":" in item:
                    t, d = item.split(":", 1)
                    rows.append(f"  <dt>{esc(t.strip())}</dt>\n  <dd>{esc(d.strip())}</dd>")
                else:
                    rows.append(f"  <dt>{esc(item.strip())}</dt>\n  <dd></dd>")
        return '<dl class="glossary">\n' + "\n".join(rows) + "\n</dl>" if rows else ""
    return "\n".join(render_paragraphs(glossary))


def render_nav_ol(entries: list[tuple[int, str, str]], indent: str = "  ") -> str:
    """Build nested <ol> for EPUB 3 nav.xhtml."""
    lines = [f"{indent}<ol>"]
    i = 0
    while i < len(entries):
        level, title, href = entries[i]
        children: list[tuple[int, str, str]] = []
        j = i + 1
        while j < len(entries) and entries[j][0] > level:
            children.append(entries[j])
            j += 1
        if children:
            lines.append(f'{indent}  <li><a href="{esc(href)}">{esc(title)}</a>')
            lines.append(render_nav_ol(children, indent + "    "))
            lines.append(f"{indent}  </li>")
        else:
            lines.append(f'{indent}  <li><a href="{esc(href)}">{esc(title)}</a></li>')
        i = j
    lines.append(f"{indent}</ol>")
    return "\n".join(lines)


def render_ncx_points(entries: list[tuple[int, str, str]], counter: list[int], indent: str = "  ") -> str:
    """Build nested <navPoint> tree for EPUB 2 toc.ncx."""
    lines: list[str] = []
    i = 0
    while i < len(entries):
        level, title, href = entries[i]
        counter[0] += 1
        play = counter[0]
        children: list[tuple[int, str, str]] = []
        j = i + 1
        while j < len(entries) and entries[j][0] > level:
            children.append(entries[j])
            j += 1
        lines.append(f'{indent}<navPoint id="np-{play}" playOrder="{play}">')
        lines.append(f"{indent}  <navLabel><text>{esc(title)}</text></navLabel>")
        lines.append(f'{indent}  <content src="{esc(href)}"/>')
        if children:
            lines.append(render_ncx_points(children, counter, indent + "  "))
        lines.append(f"{indent}</navPoint>")
        i = j
    return "\n".join(lines)


def build_epub(
    slug: str,
    src: dict[str, Any],
    redakce: dict[str, Any] | None,
    cover_path: Path,
    cfg: dict[str, Any],
    out_path: Path,
) -> tuple[str, Path]:
    """Assemble an Apple-Books-compliant EPUB 3.0 file and return (trh, out_path)."""
    trh = infer_trh(src, slug)
    market = cfg["trhy"][trh]
    ucet = cfg["ucet"]
    lang = market["bcp47"]
    labels = market["labels"]
    extra = EXTRA_LABELS[trh]

    title = str(first_present(src, "title", "nazev", default=slug)).strip()
    authors = normalize_authors(src)
    translator = str(first_present(src, "translator", "prekladatel", default="") or "").strip()
    imprint = str(ucet.get("imprint", "Nordia Press"))
    pub_date = str(ucet.get("datum_vydani", datetime.date.today().isoformat()))
    pub_year = pub_date[:4]
    orig_year = first_present(src, "original_year", "rok_originalu", "rokOriginalu", "year")
    source_info = first_present(src, "source", "zdroj", "source_url")

    has_redakce = bool(redakce)
    subtitle = str(
        first_present(redakce or {}, "subtitle", "podtitul")
        or first_present(src, "subtitle", "podtitul")
        or (market.get("cover_subtitle", "") if has_redakce else "")
    ).strip()

    pub_uuid = f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, f'nordiapress/{trh}/{slug}')}"
    modified = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    pages: dict[str, str] = {}
    spine: list[str] = []
    toc_entries: list[tuple[int, str, str]] = []
    landmarks: list[tuple[str, str, str]] = []

    # 1. Cover page (obalka.xhtml)
    cover_alt = f"{extra['cover']}: {title} – {', '.join(authors)}"
    pages["obalka.xhtml"] = xhtml_page(
        lang,
        extra["cover"],
        f'<div class="cover-wrap"><img role="doc-cover" src="images/cover.jpg" alt="{esc(cover_alt)}"/></div>',
        ' class="cover" epub:type="cover"',
    )
    spine.append("obalka.xhtml")
    landmarks.append(("cover", extra["cover"], "obalka.xhtml"))

    # 2. Title page (titul.xhtml)
    tp_rows = [f'  <p class="author">{esc(", ".join(authors))}</p>', f'  <h1 class="title">{esc(title)}</h1>']
    if subtitle:
        tp_rows.append(f'  <p class="subtitle">{esc(subtitle)}</p>')
    if translator:
        tp_rows.append(f'  <p class="translator">{esc(extra["translated_by"])} {esc(translator)}</p>')
    tp_rows.append(f'  <p class="publisher">{esc(imprint)}</p>')
    tp_rows.append(f'  <p class="year">{esc(pub_year)}</p>')
    pages["titul.xhtml"] = xhtml_page(
        lang,
        labels["title_page"],
        '<section class="titlepage" epub:type="titlepage">\n' + "\n".join(tp_rows) + "\n</section>",
        ' epub:type="frontmatter"',
    )
    spine.append("titul.xhtml")
    landmarks.append(("titlepage", labels["title_page"], "titul.xhtml"))

    # 3. Colophon (kolofon.xhtml)
    col_rows = [
        f"  <p><strong>{esc(title)}</strong></p>",
        f"  <p>{esc(', '.join(authors))}</p>",
    ]
    if orig_year:
        col_rows.append(f"  <p>{esc(extra['first_published'])}: {esc(str(orig_year))}</p>")
    if translator:
        col_rows.append(f"  <p>{esc(extra['translated_by'])}: {esc(translator)}</p>")
    col_rows.append(f"  <p>{esc(extra['published_by'])} {esc(imprint)}, {esc(pub_year)}.</p>")
    if has_redakce:
        col_rows.append(f"  <p>{esc(extra['edition_note'])}</p>")
    col_rows.append(f"  <p>{esc(extra['public_domain_note'])}</p>")
    col_rows.append(f"  <p>{esc(extra['editorial_rights'])} © {esc(pub_year)} {esc(imprint)}.</p>")
    if source_info:
        col_rows.append(f"  <p>{esc(extra['source_label'])}: {esc(str(source_info))}</p>")
    pages["kolofon.xhtml"] = xhtml_page(
        lang,
        labels["colophon"],
        '<section class="colophon" epub:type="copyright-page">\n' + "\n".join(col_rows) + "\n</section>",
        ' epub:type="frontmatter"',
    )
    spine.append("kolofon.xhtml")
    landmarks.append(("copyright-page", labels["colophon"], "kolofon.xhtml"))

    # 4. Placeholder for nav.xhtml in spine (populated after all chapters & editorial sections are built)
    spine.append("nav.xhtml")
    landmarks.append(("toc", labels["toc"], "nav.xhtml"))

    # 5. Optional Editorial Intro (before main text)
    if redakce:
        intro_data = first_present(
            redakce, "editorial_intro", "intro", "indledning", "inledning", "innledning", "uvod"
        )
        if intro_data:
            intro_title = labels["editorial_intro"]
            intro_body = render_editorial_body(intro_data, trh, "editorial_intro")
            if intro_body.strip():
                pages["uvod.xhtml"] = xhtml_page(
                    lang,
                    intro_title,
                    f'<section class="editorial" epub:type="introduction" role="doc-introduction" aria-labelledby="h-intro">\n'
                    f'  <h1 id="h-intro">{esc(intro_title)}</h1>\n'
                    f"{intro_body}\n"
                    "</section>",
                    ' epub:type="frontmatter"',
                )
                spine.append("uvod.xhtml")
                toc_entries.append((1, intro_title, "uvod.xhtml#h-intro"))
                landmarks.append(("introduction", intro_title, "uvod.xhtml"))

    # 6. Main chapters
    chapters = extract_chapters(src, title)
    first_body_file: str | None = None
    file_idx = 0
    for ch_idx, ch in enumerate(chapters, start=1):
        ch_title = ch["title"]
        ch_level = ch["level"]
        chunks = split_blocks(ch["blocks"], MAX_FILE_BYTES)
        for part_idx, chunk in enumerate(chunks):
            file_idx += 1
            fname = f"kap{file_idx:03d}.xhtml"
            if first_body_file is None:
                first_body_file = fname
            if part_idx == 0:
                hid = f"ch-{ch_idx}"
                h_tag = "h1" if ch_level == 1 else "h2"
                inner = f'  <{h_tag} id="{hid}">{esc(ch_title)}</{h_tag}>\n' + "\n".join(chunk)
                section = (
                    f'<section epub:type="chapter" role="doc-chapter" aria-labelledby="{hid}">\n'
                    f"{inner}\n</section>"
                )
                toc_entries.append((ch_level, ch_title, f"{fname}#{hid}"))
            else:
                section = '<section epub:type="chapter">\n' + "\n".join(chunk) + "\n</section>"
            pages[fname] = xhtml_page(lang, ch_title, section, ' epub:type="bodymatter"')
            spine.append(fname)

    if first_body_file:
        landmarks.append(("bodymatter", extra["start_of_text"], first_body_file))

    # 7. Optional Editorial Backmatter (Afterword, Author Bio, Chronology, Reading Guide & Glossary)
    if redakce:
        back_specs = [
            (
                "afterword",
                "doslov.xhtml",
                "afterword",
                "doc-afterword",
                ("afterword", "efterskrift", "efterord", "etterord", "doslov"),
            ),
            (
                "author_bio",
                "autor.xhtml",
                "appendix",
                "doc-appendix",
                ("author_bio", "author_biography", "biography", "bio", "om_forfatteren"),
            ),
            (
                "chronology",
                "tidstavle.xhtml",
                "appendix",
                "doc-appendix",
                ("chronology", "timeline", "tidstavle", "tidslinje"),
            ),
        ]
        for label_key, fname, epub_type, aria_role, keys in back_specs:
            val = first_present(redakce, *keys)
            if not val:
                continue
            sec_title = labels[label_key]
            sec_body = render_editorial_body(val, trh, label_key)
            if not sec_body.strip():
                continue
            hid = f"h-{label_key}"
            pages[fname] = xhtml_page(
                lang,
                sec_title,
                f'<section class="editorial" epub:type="{epub_type}" role="{aria_role}" aria-labelledby="{hid}">\n'
                f'  <h1 id="{hid}">{esc(sec_title)}</h1>\n'
                f"{sec_body}\n"
                "</section>",
                ' epub:type="backmatter"',
            )
            spine.append(fname)
            toc_entries.append((1, sec_title, f"{fname}#{hid}"))
            if label_key == "afterword":
                landmarks.append(("afterword", sec_title, fname))

        # Reading guide & glossary (combined if provided as separate keys)
        rg_val = first_present(redakce, "reading_guide", "laesevejledning", "lasguide", "leseguide")
        gl_val = first_present(redakce, "glossary", "ordliste", "ordlista")
        if rg_val or gl_val:
            if isinstance(rg_val, dict):
                combined_rg: Any = dict(rg_val)
                if gl_val and not first_present(combined_rg, "glossary", "ordliste", "ordlista", "terms"):
                    combined_rg["glossary"] = gl_val
            elif rg_val and gl_val:
                combined_rg = {"text": rg_val, "glossary": gl_val}
            elif rg_val:
                combined_rg = rg_val
            else:
                combined_rg = {"glossary": gl_val}
            sec_title = labels["reading_guide"]
            sec_body = render_editorial_body(combined_rg, trh, "reading_guide")
            if sec_body.strip():
                hid = "h-reading_guide"
                pages["pruvodce.xhtml"] = xhtml_page(
                    lang,
                    sec_title,
                    f'<section class="editorial" epub:type="appendix" role="doc-appendix" aria-labelledby="{hid}">\n'
                    f'  <h1 id="{hid}">{esc(sec_title)}</h1>\n'
                    f"{sec_body}\n"
                    "</section>",
                    ' epub:type="backmatter"',
                )
                spine.append("pruvodce.xhtml")
                toc_entries.append((1, sec_title, f"pruvodce.xhtml#{hid}"))

    # 7b. Doporučení 4 dalších knih ve stejném jazyce (Apple Books odkazy)
    css_text = CSS
    try:
        import importlib.util
        _dop_path = ZDE.parent / "4.5-automatize-nahravani-knih" / "doporuceni.py"
        if _dop_path.is_file():
            _spec = importlib.util.spec_from_file_location("_volf_doporuceni_exp", _dop_path)
            if _spec and _spec.loader:
                _dop = importlib.util.module_from_spec(_spec)
                sys.modules[_spec.name] = _dop
                _spec.loader.exec_module(_dop)
                if _dop.SKLAD_DB.is_file():
                    _recs = _dop.vyber_doporuceni(
                        trh,
                        nazev=title,
                        autori=authors,
                        zanry=first_present(src, "genres", "zanry", default=[]) or [],
                        ucet="jiujirka",
                    )
                    if _recs:
                        _toc_lbl = _dop.TEXTY_DOPORUCENI.get(trh, _dop.TEXTY_DOPORUCENI["en"])["toc_label"]
                        pages["doporuceni.xhtml"] = _dop.render_doporuceni_xhtml(lang, _recs, css_href="styl.css")
                        spine.append("doporuceni.xhtml")
                        toc_entries.append((1, _toc_lbl, "doporuceni.xhtml#h-doporuceni"))
                        css_text = CSS + "\n" + _dop.DOPORUCENI_CSS
    except Exception:
        pass

    if not toc_entries:
        toc_entries = [(1, title, first_body_file or "titul.xhtml")]

    # 8. Build nav.xhtml
    nav_body = (
        f'<nav epub:type="toc" id="toc" role="doc-toc">\n'
        f"  <h1>{esc(labels['toc'])}</h1>\n"
        f"{render_nav_ol(toc_entries)}\n"
        "</nav>\n"
        f'<nav epub:type="landmarks" id="landmarks" hidden="hidden">\n'
        f"  <h2>{esc(extra['landmarks'])}</h2>\n"
        "  <ol>\n"
        + "\n".join(
            f'    <li><a epub:type="{esc(ltype)}" href="{esc(href)}">{esc(ltitle)}</a></li>'
            for ltype, ltitle, href in landmarks
        )
        + "\n  </ol>\n</nav>"
    )
    pages["nav.xhtml"] = xhtml_page(lang, labels["toc"], nav_body, ' epub:type="frontmatter"')

    # 9. Build toc.ncx
    ncx_depth = max(lvl for lvl, _, _ in toc_entries)
    ncx = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="{esc(lang)}">\n'
        "<head>\n"
        f'  <meta name="dtb:uid" content="{esc(pub_uuid)}"/>\n'
        f'  <meta name="dtb:depth" content="{ncx_depth}"/>\n'
        '  <meta name="dtb:totalPageCount" content="0"/>\n'
        '  <meta name="dtb:maxPageNumber" content="0"/>\n'
        "</head>\n"
        f"<docTitle><text>{esc(title)}</text></docTitle>\n"
        + "".join(f"<docAuthor><text>{esc(a)}</text></docAuthor>\n" for a in authors)
        + "<navMap>\n"
        + render_ncx_points(toc_entries, [0])
        + "\n</navMap>\n</ncx>\n"
    )

    # 10. Build package.opf
    meta_lines = [
        f'<dc:identifier id="pub-id">{esc(pub_uuid)}</dc:identifier>',
        f'<dc:title id="title">{esc(title)}</dc:title>',
        '<meta refines="#title" property="title-type">main</meta>',
    ]
    if subtitle:
        meta_lines += [
            f'<dc:title id="subtitle">{esc(subtitle)}</dc:title>',
            '<meta refines="#subtitle" property="title-type">subtitle</meta>',
        ]
    for idx, author in enumerate(authors, start=1):
        meta_lines += [
            f'<dc:creator id="aut{idx}">{esc(author)}</dc:creator>',
            f'<meta refines="#aut{idx}" property="role" scheme="marc:relators">aut</meta>',
        ]
    if translator:
        meta_lines += [
            f'<dc:contributor id="trl">{esc(translator)}</dc:contributor>',
            '<meta refines="#trl" property="role" scheme="marc:relators">trl</meta>',
        ]
    meta_lines += [
        f"<dc:language>{esc(lang)}</dc:language>",
        f"<dc:publisher>{esc(imprint)}</dc:publisher>",
        f"<dc:date>{esc(pub_date)}</dc:date>",
        f"<dc:rights>{esc(extra['editorial_rights'])} © {esc(pub_year)} {esc(imprint)}.</dc:rights>",
        f'<meta property="dcterms:modified">{modified}</meta>',
        '<meta property="schema:accessMode">textual</meta>',
        '<meta property="schema:accessMode">visual</meta>',
        '<meta property="schema:accessModeSufficient">textual</meta>',
        '<meta property="schema:accessibilityFeature">structuralNavigation</meta>',
        '<meta property="schema:accessibilityFeature">tableOfContents</meta>',
        '<meta property="schema:accessibilityFeature">readingOrder</meta>',
        '<meta property="schema:accessibilityFeature">alternativeText</meta>',
        '<meta property="schema:accessibilityFeature">displayTransformability</meta>',
        '<meta property="schema:accessibilityHazard">none</meta>',
        f'<meta property="schema:accessibilitySummary">{esc(extra["a11y_summary"])}</meta>',
        '<meta property="dcterms:conformsTo">EPUB Accessibility 1.1 - WCAG 2.1 Level AA</meta>',
        f'<meta property="a11y:certifiedBy">{esc(imprint)}</meta>',
        '<meta name="cover" content="cover-image"/>',
    ]

    manifest_lines = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="css" href="styl.css" media-type="text/css"/>',
        '<item id="cover-image" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>',
    ]
    id_map: dict[str, str] = {"nav.xhtml": "nav"}
    for idx, fname in enumerate(spine):
        if fname == "nav.xhtml":
            continue
        item_id = f"x{idx:03d}"
        id_map[fname] = item_id
        manifest_lines.append(f'<item id="{item_id}" href="{esc(fname)}" media-type="application/xhtml+xml"/>')

    spine_lines = [f'<itemref idref="{id_map[fname]}"/>' for fname in spine]
    guide_lines = [
        f'<reference type="cover" title="{esc(extra["cover"])}" href="obalka.xhtml"/>',
        f'<reference type="toc" title="{esc(labels["toc"])}" href="nav.xhtml"/>',
    ]
    if first_body_file:
        guide_lines.append(f'<reference type="text" title="{esc(extra["start_of_text"])}" href="{esc(first_body_file)}"/>')

    opf = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id" xml:lang="{esc(lang)}">\n'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n  '
        + "\n  ".join(meta_lines)
        + "\n</metadata>\n"
        "<manifest>\n  "
        + "\n  ".join(manifest_lines)
        + "\n</manifest>\n"
        '<spine toc="ncx">\n  '
        + "\n  ".join(spine_lines)
        + "\n</spine>\n"
        "<guide>\n  "
        + "\n  ".join(guide_lines)
        + "\n</guide>\n</package>\n"
    )

    container_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        "  <rootfiles>\n"
        '    <rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>\n'
        "  </rootfiles>\n"
        "</container>\n"
    )

    # 11. Write EPUB ZIP atomically (mimetype uncompressed & first)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(".epub.tmp")
    with zipfile.ZipFile(tmp_path, "w") as zf:
        mt = zipfile.ZipInfo("mimetype")
        mt.compress_type = zipfile.ZIP_STORED
        zf.writestr(mt, b"application/epub+zip")
        zf.writestr("META-INF/container.xml", container_xml.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("EPUB/package.opf", opf.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("EPUB/toc.ncx", ncx.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("EPUB/styl.css", css_text.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.write(cover_path, "EPUB/images/cover.jpg", compress_type=zipfile.ZIP_STORED)
        for fname in spine:
            zf.writestr(f"EPUB/{fname}", pages[fname].encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
    tmp_path.replace(out_path)
    return trh, out_path


def find_java(configured: str) -> str | None:
    candidates = [configured, DEFAULT_JAVA]
    if os.environ.get("JAVA_HOME"):
        candidates.append(str(Path(os.environ["JAVA_HOME"]) / "bin" / "java"))
    which_java = shutil.which("java")
    if which_java:
        candidates.append(which_java)
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def run_epubcheck(epub_path: Path, java_bin: str, jar_path: Path) -> tuple[bool, int, int, str]:
    """Run EPUBCheck 5.4.0. Returns (passed, error_count, warning_count, detail_summary)."""
    proc = subprocess.run(
        [java_bin, "-jar", str(jar_path), "-q", str(epub_path)],
        capture_output=True,
        text=True,
        timeout=600,
    )
    lines = [ln.strip() for ln in (proc.stdout + "\n" + proc.stderr).splitlines() if ln.strip()]
    errors = [ln for ln in lines if ln.startswith(("FATAL", "ERROR"))]
    warnings = [ln for ln in lines if ln.startswith("WARNING")]
    if proc.returncode != 0 and not errors:
        errors = [lines[0][:300] if lines else f"EPUBCheck exited with code {proc.returncode}"]
    passed = proc.returncode == 0 and not errors
    detail = " | ".join((errors + warnings)[:5]).replace("\t", " ")
    return passed, len(errors), len(warnings), detail


def update_epubcheck_tsv(records: dict[str, list[str]]) -> None:
    """Merge new EPUBCheck records into data/epubcheck.tsv."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    header = ["slug", "trh", "status", "errors", "warnings", "timestamp", "details"]
    existing: dict[str, list[str]] = {}
    if EPUBCHECK_TSV.exists():
        with EPUBCHECK_TSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f, delimiter="\t")
            for idx, row in enumerate(reader):
                if idx == 0 and row[:2] == ["slug", "trh"]:
                    continue
                if row:
                    existing[row[0]] = row
    existing.update(records)
    tmp = EPUBCHECK_TSV.with_suffix(".tsv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        for slug in sorted(existing):
            writer.writerow(existing[slug])
    tmp.replace(EPUBCHECK_TSV)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Build Apple-Books-compliant EPUB 3.0 files and validate with EPUBCheck 5.4.0.",
    )
    ap.add_argument("--trh", choices=["de", "pt", "da", "nl", "es", "sv", "nb", "fi", "hu", "ro", "ca", "sk", "et", "sl", "lt"], help="Filter books by market (de, pt, da, nl, es).")
    ap.add_argument("--slugs", nargs="+", action="extend", help="Specific book slugs to build.")
    ap.add_argument("--limit", type=int, help="Maximum number of books to process.")
    ap.add_argument("--force", action="store_true", help="Rebuild existing EPUB files.")
    ap.add_argument(
        "--check",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Run EPUBCheck 5.4.0 and log results to data/epubcheck.tsv (default: enabled).",
    )
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not TRHY_TOML.is_file():
        sys.exit(f"Missing configuration file: {TRHY_TOML}")
    cfg = tomllib.loads(TRHY_TOML.read_text(encoding="utf-8"))

    if not ZDROJE_DIR.is_dir():
        print(f"No source directory found at {ZDROJE_DIR}; nothing to build.")
        return 0

    if args.slugs:
        source_files = [ZDROJE_DIR / f"{s}.json" for s in args.slugs]
    else:
        source_files = sorted(ZDROJE_DIR.glob("*.json"))

    selected: list[tuple[str, dict[str, Any]]] = []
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
        if args.trh and trh != args.trh:
            continue
        if trh not in cfg.get("trhy", {}):
            continue
        if not args.slugs and not (REDAKCE_DIR / f"{slug}.json").is_file():
            continue
        selected.append((slug, src))

    if args.limit is not None:
        selected = selected[: args.limit]

    java_bin = find_java(cfg.get("nastroje", {}).get("java_bin", DEFAULT_JAVA)) if args.check else None
    jar_path = Path(cfg.get("nastroje", {}).get("epubcheck_jar", DEFAULT_EPUBCHECK))
    if args.check and (not java_bin or not jar_path.is_file()):
        print(
            f"WARNING: EPUBCheck disabled (java={java_bin}, jar_exists={jar_path.is_file()})",
            file=sys.stderr,
        )
        args.check = False

    built = skipped = failed = checked_ok = checked_fail = 0
    tsv_records: dict[str, list[str]] = {}
    already_passed: set[str] = set()
    if EPUBCHECK_TSV.is_file():
        for line in EPUBCHECK_TSV.read_text(encoding="utf-8").splitlines()[1:]:
            parts = line.split("\t")
            if len(parts) >= 3 and parts[2] == "PASS":
                already_passed.add(parts[0])

    for slug, src in selected:
        out_path = EPUB_DIR / f"{slug}.epub"
        cover_path = OBALKY_DIR / f"{slug}.jpg"
        redakce_path = REDAKCE_DIR / f"{slug}.json"
        trh = infer_trh(src, slug)

        was_skipped = False
        if out_path.is_file() and not args.force:
            skipped += 1
            was_skipped = True
            print(f"SKIP  {slug} (exists; use --force to rebuild)")
        else:
            if not cover_path.is_file():
                failed += 1
                print(f"FAIL  {slug}: missing cover {cover_path}", file=sys.stderr)
                continue
            redakce = json.loads(redakce_path.read_text(encoding="utf-8")) if redakce_path.is_file() else None
            try:
                build_epub(slug, src, redakce, cover_path, cfg, out_path)
                built += 1
                tag = "+redakce" if redakce else "text-only"
                print(f"BUILD {slug} [{trh}, {tag}] -> {out_path.name}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"FAIL  {slug}: {exc}", file=sys.stderr)
                continue

        if args.check and out_path.is_file() and java_bin:
            if was_skipped and slug in already_passed:
                checked_ok += 1
                continue
            passed, errs, warns, detail = run_epubcheck(out_path, java_bin, jar_path)
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            status = "PASS" if passed else "FAIL"
            tsv_records[slug] = [slug, trh, status, str(errs), str(warns), ts, detail]
            if passed:
                checked_ok += 1
                print(f"CHECK {slug}: PASS (warnings={warns})")
            else:
                checked_fail += 1
                print(f"CHECK {slug}: FAIL (errors={errs}, warnings={warns}) {detail}", file=sys.stderr)

    if tsv_records:
        update_epubcheck_tsv(tsv_records)

    print(
        f"\nSummary: built={built}, skipped={skipped}, failed={failed}"
        + (f", epubcheck_pass={checked_ok}, epubcheck_fail={checked_fail}" if args.check else "")
    )
    return 1 if (failed or checked_fail) else 0


if __name__ == "__main__":
    raise SystemExit(main())

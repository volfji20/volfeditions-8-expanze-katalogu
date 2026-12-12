#!/usr/bin/env python3
"""Multi-source public domain text downloader & cleaner for expanze-katalog.

Supports:
  1. Project Gutenberg (plain text & HTML, with PG boilerplate stripping)
  2. Project Runeberg (official txtzip archive with Articles.lst + HTML fallback)
  3. Wikisource (da/sv/no.wikisource.org via MediaWiki API action=parse, incl. subpages)
  4. Direct URL / local text fallback (tekster.kb.dk, bokselskap.no, litteraturbanken.se,
     generic HTML, TEI-XML, plain text, local files)

CLI:
  python3 stahni.py [--trh da|sv|nb] [--slugs ...] [--limit N] [--force]
"""

from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import time
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
TRHY_TOML = BASE_DIR / "trhy.toml"
DEFAULT_KATALOG = BASE_DIR / "data" / "katalog.json"
DEFAULT_OUT_DIR = BASE_DIR / "zdroje"

USER_AGENT = (
    "NordiaPress-ExpanzeKatalog/1.0 "
    "(+https://volfeditions.com; public-domain-downloader; Python-urllib)"
)

BR_MARK = "\u2063"  # <br> mimo poezii; v _flush_para se rozhodne, zda jde o verše
VALID_LANGS = ("de", "pt", "da", "nl", "es", "sv", "nb", "fi", "hu", "ro", "ca", "sk", "et", "sl", "lt")
DEFAULT_MIN_WORDS = 1500
SHORT_MIN_WORDS = 150
SHORT_GENRES = frozenset({
    "poetry", "poesi", "poem", "poems", "digte", "digt", "dikter", "dikt", "lyrik", "lyrikk",
    "short_story", "short-story", "short story", "short", "novelle", "noveller", "novell",
    "noveller", "eventyr", "saga", "sagor", "fortælling", "fortelling", "berättelse",
    "essay", "drama", "play", "skuespil", "skuespill", "skådespel",
})

# Regexes for text cleaning & word counting
WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
WORD_PAIR_RE = re.compile(r"([^\W\d_]+) (?=([^\W\d_]+))", re.UNICODE)
TAG_RE = re.compile(r"<[^>]+>")
BROKEN_ENTITY_RE = re.compile(r"&(?:#\d{1,7}|#x[0-9a-fA-F]{1,6}|[a-zA-Z][a-zA-Z0-9]{1,15});")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Gutenberg markers & mirrors
PG_BOOK_ID_RE = re.compile(r"/(?:ebooks|cache/epub|files|epub)/(\d+)")
PG_START_RE = re.compile(r"\*{3}\s*START OF[^\n]*\*{0,3}", re.IGNORECASE)
PG_END_RE = re.compile(r"\*{3}\s*END OF[^\n]*\*{0,3}", re.IGNORECASE)
PG_CREDITS_RE = re.compile(
    r"^(?:Produced by|E-?text prepared by|Transcribed from|This e-?(?:book|text) was|"
    r"Proofread by|Updated editions will replace|Note:|Transcriber'?s [Nn]ote)",
    re.IGNORECASE,
)
PG_OLD_NOTE_RE = re.compile(
    r"\*END\*|\be-?text(?:e|es|s)?\b|Proje[ck]t Gutenberg|gutenberg\.org|pgdp\.net",
    re.IGNORECASE,
)
PG_TXT_MIRRORS = (
    "https://www.gutenberg.org/cache/epub/{id}/pg{id}.txt",
    "https://gutenberg.pglaf.org/cache/epub/{id}/pg{id}.txt",
    "https://www.gutenberg.org/files/{id}/{id}-0.txt",
    "https://www.gutenberg.org/files/{id}/{id}.txt",
)
PG_HTML_MIRRORS = (
    "https://www.gutenberg.org/cache/epub/{id}/pg{id}-images.html",
    "https://gutenberg.pglaf.org/cache/epub/{id}/pg{id}-images.html",
    "https://www.gutenberg.org/files/{id}/{id}-h/{id}-h.htm",
)

# Runeberg constants (proven patterns from pdstahni/sources/runeberg.py)
RUNEBERG_DOWNLOAD = "https://runeberg.org/download.pl"
RUNEBERG_VOLUME_PATH = re.compile(r"^/([\w-]+(?:/[\w-]+)?)/?$")
RUNEBERG_PAGE_NUMBER = re.compile(r"^\s*\d{1,4}\s*$")
RUNEBERG_ITALIC = re.compile(r"</?(?:i|em)>", re.IGNORECASE)
RUNEBERG_NUMBER_LINE = re.compile(
    r"^[\s.,'|*]*[IVXLivxl1]{1,6}(?:\s[IVXLivxl1]{1,3})?[\s.,'|*]*$"
)

# Nordic chapter heading patterns (da, sv, nb + general Roman/Arabic)
NORDIC_ORDINALS = (
    r"Første|Andet|Anden|Tredje|Tredie|Fjerde|Femte|Sjette|Syvende|Ottende|Niende|Tiende|"
    r"Ellevte|Tolvte|Trettende|Fjortende|Femtende|Sekstende|Syttende|Attende|Nittende|Tyvende|"
    r"Första|Andra|Tredje|Fjärde|Femte|Sjätte|Sjunde|Åttonde|Nionde|Tionde|"
    r"Elfte|Tolfte|Trettonde|Fjortonde|Femtonde|Sextonde|Sjuttonde|Artonde|Nittonde|Tjugonde|"
    r"Første|Annet|Annen|Tredje|Fjerde|Femte|Sjette|Sjuende|Syvende|Åttende|Niende|Tiende|"
    r"Erstes|Zweites|Drittes|Viertes|Fünftes|Sechstes|Siebentes|Siebtes|Achtes|Neuntes|Zehntes|"
    r"Elftes|Zwölftes|Erster|Zweiter|Dritter|Vierter|Fünfter|Sechster|"
    r"Primeiro|Segundo|Terceiro|Quarto|Quinto|Sexto|Sétimo|Oitavo|Nono|Décimo"
)
CHAPTER_KEYWORD_RE = re.compile(
    r"^(?:"
    r"(?:KAPITEL|Kapitel|kapitel|KAPITTEL|Kapittel|kapittel|KAP\.|Kap\.|"
    r"CAPÍTULO|Capítulo|CAPITULO|Capitulo|CAP\.|Cap\.|PARTE|Parte|LIVRO|Livro|"
    r"BUCH|Buch|TEIL|Teil|THEIL|Theil|ABTEILUNG|Abteilung|ABSCHNITT|Abschnitt|AUFZUG|Aufzug|"
    r"CHAPTER|Chapter|DEL|Del|AFSNIT|Afsnit|AVSNITT|Avsnitt|BOG|Bog|BOK|Bok|"
    r"AKT|Akt|SCEN|Scen|SCENE|Scene|SANG|Sang|SÅNG|Sång|BREV|Brev)\s+"
    r"(?:[IVXLCDMivxlcdm]+|\d+)(?:\s*[.:–—-]\s*.{1,60}|\.?)"
    r"|(?:(?:" + NORDIC_ORDINALS + r")\s+"
    r"(?:kapitel|kapittel|kapitlet|kapittelet|capítulo|capitulo|buch|teil|theil|aufzug|parte|livro|del|bog|bok|afsnit|avsnitt|akt|sang|sång|brev)"
    r"(?:\s*[:–—-]\s*.{1,60}|\.?))"
    r"|(?:FORORD|Forord|FÖRORD|Förord|FORTALE|Fortale|INDLEDNING|Indledning|"
    r"VORWORT|Vorwort|EINLEITUNG|Einleitung|PREFÁCIO|Prefácio|PRÓLOGO|Prólogo|INTRODUÇÃO|Introdução|"
    r"INLEDNING|Inledning|INNLEDNING|Innledning|PROLOG|Prolog|EPILOG|Epilog|"
    r"EFTERSKRIFT|Efterskrift|EFTERORD|Efterord|ETTERORD|Etterord|"
    r"SLUTNING|Slutning|SLUTORD|Slutord|AFSLUTNING|Afslutning|AVSLUTNING|Avslutning|"
    r"TILEGNELSE|Tilegnelse|TILLÄGNAN|Tillägnan)\.?"
    r")$",
    re.IGNORECASE,
)
ROMAN_HEADING_RE = re.compile(
    r"^(?:[IVXLCDM]{1,7})\.?(?:\s*[-–—:.]\s*.{1,80})?$"
)
ARABIC_HEADING_RE = re.compile(
    r"^(?:\d{1,3})\.(?:\s+.{1,80})?$"
)

# HTML parser tag & noise sets
VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})
HIDDEN_TAGS = frozenset({
    "head", "nav", "script", "style", "noscript", "footer", "aside",
    "form", "button", "svg", "iframe", "template", "select", "option",
})
HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4"})
BLOCK_TAGS = frozenset({
    "p", "div", "blockquote", "li", "dd", "dt", "pre", "section",
    "article", "main", "tr", "td", "th", "figcaption", "address",
})
NOISE_CLASSES = frozenset({
    # Wikisource / MediaWiki
    "textinfo", "redakcniPoznamky", "interwiki-extra", "PageNumber", "pagenum", "pageNum", "pageno", "pagenumber", "pn",
    "ws-pagenum", "ws-noexport", "noprint", "mw-editsection", "ws-header",
    "wst-header", "headertemplate", "footertemplate", "navbox", "mw-jump-link",
    "printfooter", "catlinks", "mw-indicators", "mw-cite-backlink", "mw-empty-elt",
    "toc", "navigation", "nav", "navbar", "breadcrumb", "breadcrumbs",
    "sidebar", "menu", "site-header", "site-footer", "cookie-banner",
    # Project Gutenberg HTML
    "pg-boilerplate", "pgheader", "pgfooter", "pg-header", "pg-footer",
    # Runeberg / Nordic archives
    "runeberg-nav", "page-number", "pb", "fw", "facsimile",
})
NOISE_IDS = frozenset({
    "pg-header", "pg-footer", "pg-start-separator", "pg-end-separator",
    "toc", "siteSub", "contentSub", "jump-to-nav", "mw-navigation", "footer",
    "header", "nav", "navigation", "sidebar", "breadcrumbs",
})


# ---------------------------------------------------------------------------
# Exceptions & data structures
# ---------------------------------------------------------------------------

class DownloadError(Exception):
    """Raised when fetching, parsing, or validating a book fails."""


@dataclass
class Chapter:
    title: str
    paragraphs: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {"title": self.title, "paragraphs": self.paragraphs}


@dataclass
class ParsedBook:
    source_url: str
    chapters: list[Chapter]
    source_kind: str


# ---------------------------------------------------------------------------
# HTTP & encoding utilities
# ---------------------------------------------------------------------------

class HttpClient:
    """Polite stdlib HTTP client with retries and rate-limiting."""

    def __init__(self, timeout: int = 30, delay: float = 0.5, retries: int = 3):
        self.timeout = timeout
        self.delay = delay
        self.retries = retries
        self._last_request = 0.0

    def get_bytes(self, url: str, headers: dict[str, str] | None = None) -> tuple[bytes, str]:
        """Fetch URL and return (raw_bytes, final_url)."""
        wait = self.delay - (time.monotonic() - self._last_request)
        if wait > 0:
            time.sleep(wait)

        req_headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml,text/plain,application/json,*/*;q=0.8",
            "Accept-Language": "da,sv,nb,no,en;q=0.7",
        }
        if headers:
            req_headers.update(headers)

        last_err: Exception | None = None
        for attempt in range(1, self.retries + 1):
            req = urllib.request.Request(url, headers=req_headers)
            try:
                self._last_request = time.monotonic()
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = resp.read()
                    return data, resp.geturl()
            except urllib.error.HTTPError as exc:
                last_err = exc
                if exc.code in (404, 410, 403):
                    raise DownloadError(f"HTTP {exc.code} for {url}") from exc
                if attempt < self.retries:
                    time.sleep(min(2.0 * attempt, 6.0))
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_err = exc
                if attempt < self.retries:
                    time.sleep(min(2.0 * attempt, 6.0))

        raise DownloadError(f"Failed to fetch {url}: {last_err}") from last_err

    def get_text(self, url: str, headers: dict[str, str] | None = None) -> tuple[str, str]:
        data, final_url = self.get_bytes(url, headers=headers)
        return decode_bytes(data), final_url

    def get_json(self, url: str) -> dict[str, Any]:
        text, _ = self.get_text(url, headers={"Accept": "application/json"})
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise DownloadError(f"Invalid JSON from {url}: {exc}") from exc


def decode_bytes(data: bytes) -> str:
    """Decode bytes cleanly preserving Nordic UTF-8 diacritics (æ, ø, å, ä, ö)."""
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig", errors="replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    # Fallback for legacy ISO-8859-1 / Windows-1252 Nordic files (older PG/Runeberg)
    for enc in ("cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


# ---------------------------------------------------------------------------
# Text normalization & chapter detection
# ---------------------------------------------------------------------------

def clean_text_piece(text: str, preserve_newlines: bool = False) -> str:
    """Unescape HTML entities, normalize Unicode NFC, and tidy whitespace."""
    if not text:
        return ""
    # Unescape up to twice in case of double-encoded entities (&amp;nbsp;)
    s = html.unescape(text)
    if "&" in s:
        s = html.unescape(s)
    s = unicodedata.normalize("NFC", s)
    # Normalize special spaces & soft hyphens
    s = s.replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "").replace("\u00ad", "")
    s = CONTROL_CHARS_RE.sub("", s)
    if preserve_newlines:
        lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.replace("\r\n", "\n").split("\n")]
        return "\n".join(ln for ln in lines if ln).strip()
    return re.sub(r"\s+", " ", s).strip()


def count_words_in_chapters(chapters: list[Chapter]) -> int:
    total = 0
    for ch in chapters:
        for p in ch.paragraphs:
            total += len(WORD_RE.findall(p))
    return total


def is_chapter_heading(block: str) -> bool:
    """Heuristic for detecting a chapter heading in plain text."""
    line = block.strip()
    if not line or len(line) > 100 or "\n" in line:
        # Allow 2-line heading like "KAPITEL I.\nEn rejse"
        lines = [ln.strip() for ln in line.splitlines() if ln.strip()]
        if len(lines) == 2 and len(lines[0]) <= 40 and len(lines[1]) <= 80:
            if CHAPTER_KEYWORD_RE.match(lines[0]) or ROMAN_HEADING_RE.match(lines[0]):
                return True
        return False

    if CHAPTER_KEYWORD_RE.match(line):
        return True
    if ROMAN_HEADING_RE.match(line):
        # Avoid false positives on single letter "I" in English/Danish prose
        stripped = line.rstrip(".")
        if stripped == "I" and not line.endswith("."):
            return False
        # „D. Terezinha…“, „M. Dupont…“: zkratka Dom/Don/Dona/Monsieur, ne číslo kapitoly (E 10. 12.)
        if re.match(r"^[DMCL]\.\s+\S", line):
            return False
        return True
    if ARABIC_HEADING_RE.match(line) and len(line) <= 60:
        # Must not look like a full sentence
        if not line.endswith((".", "!", "?", "»", '"')) or len(line.split()) <= 5:
            return True
    return False


def unwrap_paragraph(block: str) -> str:
    """Unwrap hard-wrapped plain text lines into a single paragraph, preserving verse."""
    raw_lines = [ln.rstrip() for ln in block.splitlines()]
    non_empty = [ln.strip() for ln in raw_lines if ln.strip()]
    if not non_empty:
        return ""
    if len(non_empty) == 1:
        return clean_text_piece(non_empty[0])

    # Detect verse / poetry stanza: >= 3 short lines (avg < 52 chars)
    avg_len = sum(len(ln) for ln in non_empty) / len(non_empty)
    max_len = max(len(ln) for ln in non_empty)
    if len(non_empty) >= 3 and avg_len < 48 and max_len < 65:
        # Check if lines don't end with mid-sentence hyphens
        return clean_text_piece("\n".join(non_empty), preserve_newlines=True)

    # Rejoin hyphenated line breaks cleanly
    joined_parts: list[str] = []
    for ln in non_empty:
        if joined_parts and joined_parts[-1].endswith("-") and not joined_parts[-1].endswith(("--", " -")):
            if ln and ln[0].islower():
                joined_parts[-1] = joined_parts[-1][:-1] + ln
                continue
        joined_parts.append(ln)
    return clean_text_piece(" ".join(joined_parts))


def split_plain_text_into_chapters(text: str, default_title: str) -> list[Chapter]:
    """Split cleaned plain text into structured Chapter objects."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    raw_blocks = [b.strip() for b in re.split(r"\n\s*\n+", normalized) if b.strip()]

    chapters: list[Chapter] = []
    current_title: str | None = None
    current_paragraphs: list[str] = []

    for block in raw_blocks:
        # Skip decorative dividers like "* * *" or "-----"
        if re.fullmatch(r"[\s*\-–—=_~#•·.]+", block):
            continue
        if is_chapter_heading(block):
            if current_paragraphs:
                chapters.append(
                    Chapter(title=current_title or default_title, paragraphs=current_paragraphs)
                )
                current_paragraphs = []
            heading = " — ".join(clean_text_piece(ln) for ln in block.splitlines() if ln.strip())
            current_title = heading
        else:
            para = unwrap_paragraph(block)
            if para:
                current_paragraphs.append(para)

    if current_paragraphs:
        chapters.append(Chapter(title=current_title or default_title, paragraphs=current_paragraphs))

    # Merge tiny bogus leading/trailing title-only fragments if needed
    if not chapters:
        return []
    return chapters


# ---------------------------------------------------------------------------
# Structured HTML extractor (stdlib HTMLParser)
# ---------------------------------------------------------------------------

class StructuredHTMLParser(HTMLParser):
    """Extract headings and paragraphs from HTML while skipping navigation chrome."""

    def __init__(self, extra_skip_classes: frozenset[str] = frozenset()):
        super().__init__(convert_charrefs=True)
        self.skip_classes = NOISE_CLASSES | extra_skip_classes
        self.skipped_depth = 0
        self.hidden_depth = 0
        self.in_heading: str | None = None
        self.in_pre = 0
        self.in_poem = 0
        self.heading_buf: list[str] = []
        self.para_buf: list[str] = []
        self.events: list[tuple[str, str]] = []  # ("heading"|"para", text)
        # E 11. 12.: poznámky MediaWiki (<sup class="reference"> → „[N]“, <ol class="references"><li> → „[N] text“)
        self.ref_depth = 0
        self.ref_buf: list[str] = []
        self.refs_ol = 0
        self.refs_li = 0

    def _is_noise(self, tag: str, attrs: list[tuple[str, str | None]]) -> bool:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if attr_map.get("role", "").lower() in ("navigation", "banner", "contentinfo", "complementary"):
            return True
        if attr_map.get("id", "") in NOISE_IDS:
            return True
        classes = set(attr_map.get("class", "").split())
        if classes & self.skip_classes:
            return True
        style = attr_map.get("style", "").replace(" ", "").lower()
        if "display:none" in style or "visibility:hidden" in style:
            return True
        return False

    def _iniciala(self, attrs: list[tuple[str, str | None]]) -> None:
        """Iniciála jako obrázek (<img alt="W" …> na začátku odstavce): vložit písmeno z alt."""
        alt = (dict(attrs).get("alt") or "").strip()
        if len(alt) <= 2 and alt[:1].isalpha() and alt[:1].isupper() and not self.in_heading:
            if not "".join(self.para_buf).strip():
                self.para_buf.append(alt)

    def _flush_para(self) -> None:
        if not self.para_buf:
            return
        raw = "".join(self.para_buf)
        self.para_buf.clear()
        preserve = bool(self.in_pre or self.in_poem)
        cleaned = None
        if BR_MARK in raw and not preserve:
            # verše jen přes <br> v <p> (PG bez třídy „poem“): krátké řádky zachovat, jinak jako dřív
            radky = [clean_text_piece(x) for x in raw.split(BR_MARK)]
            radky = [x for x in radky if x]
            if len(radky) >= 3 and sum(map(len, radky)) / len(radky) < 52 and max(map(len, radky)) < 80:
                cleaned = "\n".join(radky)
            else:
                casti = re.split(BR_MARK + r"\s*" + BR_MARK + r"[\s" + BR_MARK + r"]*", raw)
                if len(casti) > 1:  # odstavce oddělené <br><br> uvnitř jednoho <p>
                    for c in casti:
                        cc = clean_text_piece(c.replace(BR_MARK, " "))
                        if cc and not re.fullmatch(r"[\s*\-–—=_~#•·]+", cc):
                            self.events.append(("para", cc))
                    return
                raw = raw.replace(BR_MARK, "\n")
        if cleaned is None:
            cleaned = clean_text_piece(raw, preserve_newlines=preserve)
        if cleaned and not re.fullmatch(r"[\s*\-–—=_~#•·]+", cleaned):
            self.events.append(("para", cleaned))

    def _flush_heading(self) -> None:
        if not self.heading_buf:
            return
        raw = "".join(self.heading_buf)
        self.heading_buf.clear()
        cleaned = clean_text_piece(raw)
        if cleaned:
            self.events.append(("heading", cleaned))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self.skipped_depth or self.hidden_depth:
            return
        if tag == "br":
            if self.in_heading:
                self.heading_buf.append(" ")
            else:
                self.para_buf.append("\n" if (self.in_pre or self.in_poem) else BR_MARK)
        elif tag == "img":
            self._iniciala(attrs)
        elif tag == "hr":
            self._predel(attrs)

    def _predel(self, attrs: list[tuple[str, str | None]]) -> None:
        """Předěl scén PG (<hr class="tb">) → odstavec „* * *“ (epub_builder ho sází jako předěl)."""
        tridy = (dict(attrs).get("class") or "").split()
        if "tb" in tridy and not self.in_heading:
            self._flush_para()
            if self.events and self.events[-1] != ("para", "* * *"):
                self.events.append(("para", "* * *"))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in VOID_TAGS:
            if not self.skipped_depth and not self.hidden_depth and tag == "br":
                if self.in_heading:
                    self.heading_buf.append(" ")
                else:
                    self.para_buf.append("\n" if (self.in_pre or self.in_poem) else BR_MARK)
            if not self.skipped_depth and not self.hidden_depth and tag == "img":
                self._iniciala(attrs)
            if not self.skipped_depth and not self.hidden_depth and tag == "hr":
                self._predel(attrs)
            return

        if self.skipped_depth:
            self.skipped_depth += 1
            return
        if self.ref_depth:
            self.ref_depth += 1
            return
        _cls = set((dict(attrs).get("class") or "").lower().split())
        if tag == "sup" and "reference" in _cls and not self.hidden_depth:
            self.ref_depth = 1
            self.ref_buf = []
            return
        if self._is_noise(tag, attrs):
            self.skipped_depth = 1
            return
        if tag in HIDDEN_TAGS:
            self.hidden_depth += 1
            return
        if self.hidden_depth:
            return

        attr_map = {k.lower(): (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").lower().split())
        if classes & {"poem", "verse", "stanza", "lg"}:
            self.in_poem += 1

        if tag == "ol" and "references" in classes:
            self._flush_para()
            self.refs_ol += 1
            self.refs_li = 0
            return
        if tag == "li" and self.refs_ol:
            self._flush_para()
            self.refs_li += 1
            self.para_buf.append(f"[{self.refs_li}] ")
            return
        if tag in HEADING_TAGS:
            self._flush_para()
            self.in_heading = tag
            self.heading_buf.clear()
        elif tag in BLOCK_TAGS:
            self._flush_para()
            if tag == "pre":
                self.in_pre += 1

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in VOID_TAGS:
            return
        if self.skipped_depth:
            self.skipped_depth -= 1
            return
        if self.ref_depth:
            self.ref_depth -= 1
            if not self.ref_depth:
                m = re.search(r"\d+", "".join(self.ref_buf))
                znacka = f"[{m.group(0)}]" if m else ""
                (self.heading_buf if self.in_heading else self.para_buf).append(znacka)
            return
        if tag in HIDDEN_TAGS:
            self.hidden_depth = max(0, self.hidden_depth - 1)
            return
        if self.hidden_depth:
            return

        if tag == "ol" and self.refs_ol:
            self._flush_para()
            self.refs_ol -= 1
            return
        if tag == "li" and self.refs_ol:
            self._flush_para()
            return
        if tag == self.in_heading:
            self._flush_heading()
            self.in_heading = None
        elif tag in BLOCK_TAGS:
            self._flush_para()
            if tag == "pre":
                self.in_pre = max(0, self.in_pre - 1)
            if self.in_poem and tag == "div":
                self.in_poem = max(0, self.in_poem - 1)

    def handle_data(self, data: str) -> None:
        if self.skipped_depth or self.hidden_depth:
            return
        if self.ref_depth:
            self.ref_buf.append(data)
            return
        if self.in_heading:
            self.heading_buf.append(data)
        else:
            self.para_buf.append(data)

    def finish(self) -> list[tuple[str, str]]:
        self._flush_heading()
        self._flush_para()
        return self.events


def events_to_chapters(events: list[tuple[str, str]], default_title: str) -> list[Chapter]:
    """Convert (heading|para, text) events into clean Chapter objects."""
    chapters: list[Chapter] = []
    current_title: str | None = None
    current_paras: list[str] = []

    for kind, text in events:
        if kind == "heading":
            if current_paras:
                chapters.append(Chapter(title=current_title or default_title, paragraphs=current_paras))
                current_paras = []
                current_title = text
            elif current_title and len(current_title) < 80 and text.strip() and text.strip() != current_title.strip():
                # nadřazený nadpis bez textu („A VARCHONITÁK.“ + „I.“) se nezahodí, předřadí se
                current_title = f"{current_title} – {text}"
            else:
                current_title = text
        else:
            # Split multi-line non-poem blocks that came from <br><br>
            if "\n\n" in text:
                for sub in text.split("\n\n"):
                    sub_clean = clean_text_piece(sub)
                    if sub_clean:
                        current_paras.append(sub_clean)
            else:
                current_paras.append(text)

    if current_paras:
        chapters.append(Chapter(title=current_title or default_title, paragraphs=current_paras))
    return chapters


def html_to_chapters(
    raw_html: str,
    default_title: str,
    extra_skip_classes: frozenset[str] = frozenset(),
) -> list[Chapter]:
    """Parse HTML into structured chapters."""
    # Prefer <main> or <article> if present and substantial
    body = raw_html
    for container in ("main", "article"):
        m = re.search(rf"<{container}\b[^>]*>(.*?)</{container}>", raw_html, re.IGNORECASE | re.DOTALL)
        if m and len(TAG_RE.sub(" ", m.group(1)).split()) >= 150:
            body = m.group(1)
            break

    parser = StructuredHTMLParser(extra_skip_classes=extra_skip_classes)
    parser.feed(body)
    parser.close()
    events = parser.finish()
    chapters = events_to_chapters(events, default_title)

    # If HTML had no heading tags (only <p>), try plain-text heading detection on paragraphs
    if len(chapters) == 1 and len(chapters[0].paragraphs) > 5:
        re_chapters: list[Chapter] = []
        cur_title = chapters[0].title
        cur_paras: list[str] = []
        found_heading = False
        for p in chapters[0].paragraphs:
            if is_chapter_heading(p):
                if cur_paras:
                    re_chapters.append(Chapter(title=cur_title, paragraphs=cur_paras))
                    cur_paras = []
                    cur_title = p
                elif found_heading:
                    # dva „nadpisy“ po sobě (výčet „I. …“, „II. …“): předchozí se nesmí ztratit (E 10. 12.)
                    cur_title = f"{cur_title} – {p}"
                else:
                    cur_title = p
                found_heading = True
            else:
                cur_paras.append(p)
        if found_heading and cur_paras:
            re_chapters.append(Chapter(title=cur_title, paragraphs=cur_paras))
            return re_chapters
        if found_heading and re_chapters:
            # „nadpis“ na samém konci stránky: text zůstane jako poslední odstavec (E 10. 12.)
            re_chapters[-1].paragraphs.append(cur_title)
            return re_chapters

    return chapters


# ---------------------------------------------------------------------------
# Source 1: Project Gutenberg
# ---------------------------------------------------------------------------

def strip_gutenberg_boilerplate(raw: str) -> tuple[str, bool]:
    """Strip Project Gutenberg header, footer, credits, and old e-text notes."""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    start = PG_START_RE.search(text)
    if not start:
        return text.strip(), False
    end = PG_END_RE.search(text, start.end())
    body = text[start.end() : end.start() if end else len(text)].strip()

    # Drop leading producer/transcriber credit paragraphs
    while PG_CREDITS_RE.match(body):
        head, sep, rest = body.partition("\n\n")
        if not sep:
            break
        body = rest.strip()

    # Drop old-style PG notes near the very start or very end
    kept: list[str] = []
    pos = 0
    for para in body.split("\n\n"):
        at_edge = pos < 3000 or pos > len(body) - 1500
        if not (at_edge and PG_OLD_NOTE_RE.search(para)):
            kept.append(para)
        pos += len(para) + 2

    return "\n\n".join(kept).strip(), True


def strip_gutenberg_html_boilerplate(raw_html: str) -> str:
    """Remove Project Gutenberg HTML header/footer boilerplate sections cleanly."""
    cleaned = re.sub(
        r'<section\b[^>]*class="[^"]*pg-boilerplate[^"]*"[^>]*>.*?</section>',
        "",
        raw_html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    cleaned = re.sub(
        r'<div\b[^>]*id="(?:pg-header|pg-footer)"[^>]*>.*?</div>',
        "",
        cleaned,
        flags=re.IGNORECASE | re.DOTALL,
    )
    return cleaned


def clean_pg_chapter_edges(chapters: list[Chapter]) -> list[Chapter]:
    """Drop residual Gutenberg credit/boilerplate paragraphs at start/end of chapters."""
    out: list[Chapter] = []
    for idx, ch in enumerate(chapters):
        paras = list(ch.paragraphs)
        if idx == 0:
            while paras and (PG_CREDITS_RE.match(paras[0]) or PG_OLD_NOTE_RE.search(paras[0])):
                paras.pop(0)
        if idx == len(chapters) - 1:
            while paras and PG_OLD_NOTE_RE.search(paras[-1]):
                paras.pop()
        if paras:
            out.append(Chapter(title=ch.title, paragraphs=paras))
    # poznámka přepisovatele a titulní list na začátku (krátké kapitoly před vlastním textem)
    def _uvodni(ch: Chapter) -> bool:
        prvni = (ch.paragraphs[0] if ch.paragraphs else "").lower()
        if re.search(r"transcriber|produced by|errata", (ch.title + " " + prvni).lower()):
            return True
        return sum(len(p.split()) for p in ch.paragraphs) < 60
    while len(out) > 1 and _uvodni(out[0]):
        out.pop(0)
    return out


def fetch_gutenberg(url: str, title: str, client: HttpClient) -> ParsedBook:
    """Download and clean a work from Project Gutenberg (HTML preferred for clean chapters, TXT fallback)."""
    match = PG_BOOK_ID_RE.search(url)
    prefer_txt = url.lower().endswith(".txt")

    if not match:
        raw, final_url = client.get_text(url)
        if not prefer_txt and "<html" in raw[:800].lower():
            chapters = clean_pg_chapter_edges(html_to_chapters(_nadpisy_z_obrazku(strip_gutenberg_html_boilerplate(raw)), title))
        else:
            cleaned, _ = strip_gutenberg_boilerplate(raw)
            chapters = split_plain_text_into_chapters(cleaned, title)
        return ParsedBook(source_url=final_url, chapters=chapters, source_kind="gutenberg")

    book_id = match.group(1)
    errors: list[str] = []
    best_html: ParsedBook | None = None

    # 1. Try HTML mirrors FIRST (preserves real <h2>/<h3> chapters for multi-chapter TOC!)
    html_candidates = [tpl.format(id=book_id) for tpl in PG_HTML_MIRRORS]
    if url.lower().endswith((".html", ".htm")) and url not in html_candidates:
        html_candidates.insert(0, url)
    for candidate in html_candidates:
        try:
            raw, final_url = client.get_text(candidate)
            chapters = clean_pg_chapter_edges(html_to_chapters(_nadpisy_z_obrazku(strip_gutenberg_html_boilerplate(raw)), title))
            if chapters and count_words_in_chapters(chapters) >= 50:
                best_html = ParsedBook(source_url=final_url, chapters=chapters, source_kind="gutenberg-html")
                if len(chapters) >= 2:
                    return best_html
                break
        except DownloadError as exc:
            errors.append(str(exc))

    # 2. Try TXT mirrors (fallback, or if HTML only had 1 chapter and TXT splits better)
    for tpl in PG_TXT_MIRRORS:
        candidate = tpl.format(id=book_id)
        try:
            raw, final_url = client.get_text(candidate)
            cleaned, _ = strip_gutenberg_boilerplate(raw)
            chapters = split_plain_text_into_chapters(cleaned, title)
            if chapters and count_words_in_chapters(chapters) >= 50:
                if best_html is not None and len(best_html.chapters) >= len(chapters):
                    return best_html
                return ParsedBook(source_url=final_url, chapters=chapters, source_kind="gutenberg-txt")
        except DownloadError as exc:
            errors.append(str(exc))

    if best_html is not None:
        return best_html

    raise DownloadError(f"Gutenberg download failed for ID {book_id}: {'; '.join(errors)}")


# ---------------------------------------------------------------------------
# Source 2: Project Runeberg
# ---------------------------------------------------------------------------

def _runeberg_pages(spec: str) -> list[str]:
    names: list[str] = []
    for part in spec.split():
        first, _, last = part.partition("-")
        if first.isdigit() and (not last or last.isdigit()):
            names.extend(f"{num:04d}" for num in range(int(first), int(last or first) + 1))
    return names


def _runeberg_key(text: str) -> str:
    return " ".join(WORD_RE.findall(text.casefold()))


def _runeberg_articles(listing: str, work_fragment: str = "") -> list[tuple[int, str, str, list[str]]]:
    """Parse Runeberg Articles.lst into (level, art_id, title, page_names)."""
    groups: list[list[tuple[int, str, str, list[str]]]] = [[]]
    for line in listing.splitlines():
        if line.startswith("#"):
            groups.append([])
            continue
        fields = line.split("|")
        if len(fields) >= 2 and fields[0].strip() and fields[0].strip() != "index":
            art_id = fields[0].strip()
            art_title = clean_text_piece(TAG_RE.sub("", fields[1])).strip(" —–-")
            pages = _runeberg_pages(fields[2]) if len(fields) >= 3 else []
            if pages or art_id:
                level = 1 if "<b>" in fields[1].lower() else 2
                groups[-1].append((level, art_id, art_title, pages))

    with_parts = [g for g in groups if any(lvl == 1 for lvl, _, _, _ in g)]
    if work_fragment:
        key = _runeberg_key(work_fragment)
        matched = [
            g for g in (with_parts or groups)
            if any(_runeberg_key(t).startswith(key) for _, _, t, _ in g)
        ]
        if matched:
            with_parts = matched

    selected = with_parts or [g for g in groups if g]
    return [article for group in selected for article in group]


def _runeberg_join_broken_words(lines: list[str]) -> list[str]:
    """Rejoin words broken at line end without hyphen (Runeberg OCR pattern)."""
    words = Counter(w.casefold() for ln in lines for w in WORD_RE.findall(ln))
    pairs = Counter((a.casefold(), b.casefold()) for ln in lines for a, b in WORD_PAIR_RE.findall(ln))
    out: list[str] = []
    for line in lines:
        if out and (last := WORD_RE.findall(out[-1])) and (first := WORD_RE.match(line.lstrip())):
            if out[-1].rstrip()[-1:].isalpha():
                head, tail = last[-1], first.group(0)
                if (
                    tail[:1].islower()
                    and words[(head + tail).casefold()]
                    and not pairs[(head.casefold(), tail.casefold())]
                ):
                    out[-1] = out[-1].rstrip() + line.lstrip()
                    continue
        out.append(line)
    return out


def _parse_runeberg_txtzip(archive_bytes: bytes, default_title: str, work_fragment: str = "") -> list[Chapter]:
    """Extract clean chapters from a Runeberg txtzip archive."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(archive_bytes))
    except zipfile.BadZipFile as exc:
        raise DownloadError(f"Runeberg txtzip is not a valid zip: {exc}") from exc

    names = set(zf.namelist())
    has_pages_dir = any(n.startswith("Pages/") and n.endswith(".txt") for n in names)

    articles = []
    if "Articles.lst" in names:
        articles = _runeberg_articles(decode_bytes(zf.read("Articles.lst")), work_fragment)
    if not articles and has_pages_dir:
        # Fallback: all Pages/*.txt in alphabetical order as one chapter
        all_pages = sorted(
            n.removeprefix("Pages/").removesuffix(".txt")
            for n in names
            if n.startswith("Pages/") and n.endswith(".txt")
        )
        articles = [(1, "", default_title, all_pages)]
    if not articles:
        # Fallback: standalone HTML/TXT chapter files in zip root (excluding index.html)
        html_files = sorted(
            n for n in names
            if "/" not in n
            and n.lower().endswith((".html", ".htm", ".txt"))
            and n.lower() not in ("index.html", "index.htm", "metadata", "articles.lst", "pages.lst")
        )
        articles = [(1, Path(n).stem, default_title, []) for n in html_files]

    if not articles:
        raise DownloadError("Runeberg archive contains no readable articles/pages")

    chapters: list[Chapter] = []
    seen_pages: set[str] = set()
    seen_files: set[str] = set()

    for _level, art_id, art_title, art_pages in articles:
        # 1. OCR-page mode: Pages/NNNN.txt
        page_lines: list[str] = []
        for page in art_pages:
            if page in seen_pages:
                continue
            path = f"Pages/{page}.txt"
            if path not in names:
                continue
            seen_pages.add(page)
            raw = decode_bytes(zf.read(path)).replace("\r\n", "\n").strip("\n")
            lines = [
                TAG_RE.sub("", RUNEBERG_ITALIC.sub("", ln))
                for ln in raw.split("\n")
            ]
            # Strip printed page number on first line
            if lines and RUNEBERG_PAGE_NUMBER.match(lines[0]):
                lines = lines[1:]
            # Strip isolated OCR scan number noise
            lines = [ln for ln in lines if not RUNEBERG_NUMBER_LINE.match(ln)]
            page_lines.extend(lines)
            page_lines.append("")

        if page_lines:
            joined = _runeberg_join_broken_words(page_lines)
            block_text = re.sub(r"\n{3,}", "\n\n", "\n".join(joined)).strip()
            if not block_text:
                continue

            paragraphs = [
                p for b in re.split(r"\n\s*\n+", block_text)
                if (p := unwrap_paragraph(b))
            ]
            # Remove leading line if it duplicates the article title
            if paragraphs and _runeberg_key(paragraphs[0]) == _runeberg_key(art_title):
                paragraphs = paragraphs[1:]

            if paragraphs:
                chapters.append(Chapter(title=art_title or default_title, paragraphs=paragraphs))
            continue

        # 2. Hand-transcribed HTML/TXT article mode: <art_id>.html / .htm / .txt in zip root
        if art_id:
            for ext in (".html", ".htm", ".txt"):
                candidate = f"{art_id}{ext}"
                if candidate in names and candidate not in seen_files:
                    seen_files.add(candidate)
                    raw_art = decode_bytes(zf.read(candidate))
                    if ext == ".txt":
                        sub_chapters = split_plain_text_into_chapters(raw_art, art_title or default_title)
                    else:
                        sub_chapters = html_to_chapters(raw_art, art_title or default_title)
                    chapters.extend(sub_chapters)
                    break

    return chapters


RUNEBERG_FOOTER_RE = re.compile(
    r"(?:<br\b[^>]*>\s*)?<hr\b[^>]*>\s*<tt>\s*Project Runeberg\b.*",
    re.IGNORECASE | re.DOTALL,
)


def _strip_runeberg_html_chrome(raw_html: str) -> str:
    """Strip Project Runeberg HTML footer boilerplate."""
    return RUNEBERG_FOOTER_RE.sub("", raw_html)


def fetch_runeberg(url: str, title: str, client: HttpClient) -> ParsedBook:
    """Download and clean a work from Project Runeberg (txtzip primary, HTML fallback)."""
    parts = urllib.parse.urlsplit(url)
    path = parts.path
    work_fragment = urllib.parse.unquote(parts.fragment)

    # Direct .txt file on Runeberg
    if path.lower().endswith(".txt"):
        raw, final_url = client.get_text(url)
        chapters = split_plain_text_into_chapters(raw, title)
        return ParsedBook(source_url=final_url, chapters=chapters, source_kind="runeberg-txt")

    vol_match = RUNEBERG_VOLUME_PATH.match(path)
    if vol_match:
        work_code = vol_match.group(1)
        zip_url = f"{RUNEBERG_DOWNLOAD}?{urllib.parse.urlencode({'mode': 'txtzip', 'work': work_code})}"
        try:
            archive_bytes, _ = client.get_bytes(zip_url)
            chapters = _parse_runeberg_txtzip(archive_bytes, title, work_fragment)
            if chapters and count_words_in_chapters(chapters) >= 50:
                return ParsedBook(source_url=url, chapters=chapters, source_kind="runeberg-txtzip")
        except DownloadError:
            pass  # Fall through to HTML TOC scraping

    # Fallback: fetch volume HTML TOC / direct HTML page
    raw_html, final_url = client.get_text(url)

    # Multi-volume Runeberg work (e.g. /lykkeper/ -> 1/, 2/, ... each with its own txtzip)
    if vol_match:
        work_code = vol_match.group(1)
        skip_dirs = {"admin", "wiki", "img", "authors", "katalog", "rc", "stats"}
        sub_matches = re.findall(
            r'<a\s+[^>]*href="([a-zA-Z0-9_-]+)/"[^>]*>(.*?)</a>',
            raw_html,
            re.IGNORECASE | re.DOTALL,
        )
        subvols: list[tuple[str, str]] = []
        seen_subs: set[str] = set()
        for sub_dir, sub_label in sub_matches:
            if sub_dir.lower() in skip_dirs or sub_dir in seen_subs:
                continue
            seen_subs.add(sub_dir)
            label_clean = clean_text_piece(TAG_RE.sub("", sub_label)) or f"{title} ({sub_dir})"
            subvols.append((sub_dir, label_clean))

        if 1 <= len(subvols) <= 20:
            collected_mv: list[Chapter] = []
            for sub_dir, sub_label in subvols:
                sub_zip_url = f"{RUNEBERG_DOWNLOAD}?{urllib.parse.urlencode({'mode': 'txtzip', 'work': f'{work_code}/{sub_dir}'})}"
                try:
                    sub_bytes, _ = client.get_bytes(sub_zip_url)
                    sub_chaps = _parse_runeberg_txtzip(sub_bytes, sub_label, work_fragment)
                    collected_mv.extend(sub_chaps)
                except DownloadError:
                    continue
            if collected_mv and count_words_in_chapters(collected_mv) >= 1500:
                return ParsedBook(
                    source_url=final_url,
                    chapters=collected_mv,
                    source_kind="runeberg-multivol-txtzip",
                )

    # Check if TOC links to a plain text file
    txt_match = re.search(r'href="([^"]+\.txt)"', raw_html, re.IGNORECASE)
    if txt_match:
        txt_url = urllib.parse.urljoin(final_url, txt_match.group(1))
        raw_txt, txt_final = client.get_text(txt_url)
        chapters = split_plain_text_into_chapters(raw_txt, title)
        if chapters:
            return ParsedBook(source_url=txt_final, chapters=chapters, source_kind="runeberg-txt")

    # Otherwise extract from HTML (or follow chapter HTML links if it's a TOC)
    chapters = html_to_chapters(_strip_runeberg_html_chrome(raw_html), title)
    if count_words_in_chapters(chapters) < 300:
        # Discover chapter/page links like 0005.html or kap01.html
        links = re.findall(r'<a\s+[^>]*href="([^"#]+\.html?)"[^>]*>(.*?)</a>', raw_html, re.IGNORECASE | re.DOTALL)
        chapter_links: list[tuple[str, str]] = []
        seen_hrefs: set[str] = set()
        for href, label in links:
            if href.startswith(("http://", "https://", "/", "..")) or href in ("index.html", "index.htm"):
                continue
            full = urllib.parse.urljoin(final_url, href)
            if full not in seen_hrefs:
                seen_hrefs.add(full)
                chapter_links.append((full, clean_text_piece(TAG_RE.sub("", label)) or href))

        if 1 <= len(chapter_links) <= 80:
            collected: list[Chapter] = []
            for ch_url, ch_label in chapter_links:
                try:
                    ch_html, _ = client.get_text(ch_url)
                    sub_chapters = html_to_chapters(_strip_runeberg_html_chrome(ch_html), ch_label)
                    collected.extend(sub_chapters)
                except DownloadError:
                    continue
            if collected:
                return ParsedBook(source_url=final_url, chapters=collected, source_kind="runeberg-html-toc")

    return ParsedBook(source_url=final_url, chapters=chapters, source_kind="runeberg-html")


# ---------------------------------------------------------------------------
# Source 3: Wikisource (MediaWiki API action=parse)
# ---------------------------------------------------------------------------

def _wikisource_page_title(url: str) -> tuple[str, str]:
    """Return (host, page_title) from a Wikisource URL."""
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc
    path = urllib.parse.unquote(parts.path)
    if "/wiki/" in path:
        page = path.split("/wiki/", 1)[1]
    else:
        qs = urllib.parse.parse_qs(parts.query)
        page = qs.get("title", [""])[0]
    page = page.strip("/")
    if not page:
        raise DownloadError(f"Could not determine Wikisource page title from {url}")
    return host, page


def _wikisource_parse(host: str, page: str, client: HttpClient) -> tuple[str, list[str]]:
    """Call MediaWiki action=parse and return (parsed_html, subpage_links)."""
    params = urllib.parse.urlencode({
        "action": "parse",
        "page": page,
        "prop": "text|links|displaytitle",
        "format": "json",
        "formatversion": "2",
        "redirects": "1",
    })
    api_url = f"https://{host}/w/api.php?{params}"
    data = client.get_json(api_url)
    if "error" in data:
        info = data["error"].get("info", str(data["error"]))
        raise DownloadError(f"Wikisource API error for {page}: {info}")

    parsed = data.get("parse", {})
    html_text = parsed.get("text", "")
    if isinstance(html_text, dict):
        html_text = html_text.get("*", "")

    # Collect existing subpages of this work (e.g. "Work/Kapitel 1")
    prefix = page.replace("_", " ") + "/"
    subpages: list[str] = []
    for link in parsed.get("links", []):
        if isinstance(link, dict) and link.get("exists", True):
            target = link.get("title") or link.get("*") or ""
            if target.startswith(prefix) and target not in subpages:
                subpages.append(target)

    # API vrací odkazy abecedně → seřadit podle prvního výskytu odkazu v textu hlavní stránky (pořadí obsahu)
    def _pozice(t: str) -> int:
        variants = {urllib.parse.quote(t.replace(" ", "_")), t.replace(" ", "_"), t, html.escape(t)}
        poz = [html_text.find(v) for v in variants]
        poz = [x for x in poz if x >= 0]
        return min(poz) if poz else 10**9
    subpages.sort(key=_pozice)

    return html_text, subpages


def fetch_wikisource(url: str, title: str, client: HttpClient) -> ParsedBook:
    """Download and clean a work from da/sv/no.wikisource.org via MediaWiki API."""
    host, page = _wikisource_page_title(url)
    main_html, subpages = _wikisource_parse(host, page, client)
    chapters = html_to_chapters(main_html, title)

    # If main page is a TOC/hub with subpages and little body text, fetch all subpages
    if subpages and count_words_in_chapters(chapters) < 1000:
        collected: list[Chapter] = []
        for sub in subpages:
            sub_label = sub.rsplit("/", 1)[-1].replace("_", " ").strip()
            try:
                sub_html, _ = _wikisource_parse(host, sub, client)
                sub_chapters = html_to_chapters(sub_html, sub_label or title)
                # název podstránky (část knihy) před krátký číselný nadpis 1. kapitoly: „Partea întâi – 1“
                if (sub_chapters and sub_label and len(subpages) > 1
                        and re.fullmatch(r"[IVXLC]+\.?|\d{1,3}\.?", sub_chapters[0].title.strip())):
                    sub_chapters[0].title = f"{sub_label} – {sub_chapters[0].title.strip()}"
                collected.extend(sub_chapters)
            except DownloadError:
                continue
        if count_words_in_chapters(collected) > count_words_in_chapters(chapters):
            chapters = collected

    return ParsedBook(source_url=url, chapters=chapters, source_kind="wikisource")


def fetch_wsmulti(url: str, title: str, client: HttpClient) -> ParsedBook:
    """Sbírka z více stránek Wikisource: wsmulti:ro:Strana A|Strana B|… (každá stránka = povídka/kapitola)."""
    _, rest = url.split(":", 1)
    lang, pages = rest.split(":", 1)
    chapters: list[Chapter] = []
    for page in [p_.strip() for p_ in pages.split("|") if p_.strip()]:
        label = re.sub(r"\s*\([^)]*\)\s*$", "", page).strip()
        sub = fetch_wikisource(f"https://{lang}.wikisource.org/wiki/{urllib.parse.quote(page.replace(' ', '_'))}", label, client)
        parts = [c for c in sub.chapters if c.paragraphs]
        if not parts:
            raise DownloadError(f"wsmulti: prázdná stránka {page}")
        if len(parts) == 1:
            parts[0].title = label
        else:
            if parts[0].title.strip() != label:
                parts[0].title = f"{label} – {parts[0].title}"
        chapters.extend(parts)
    return ParsedBook(source_url=url, chapters=chapters, source_kind="wikisource-multi")


# ---------------------------------------------------------------------------
# Source 4: Direct URL / TEI-XML / Local text fallback
# ---------------------------------------------------------------------------

def _tei_xml_to_chapters(raw_xml: str, default_title: str) -> list[Chapter]:
    """Parse TEI-XML (used by tekster.kb.dk, bokselskap.no, litteraturbanken.se)."""
    try:
        root = ET.fromstring(raw_xml)
    except ET.ParseError as exc:
        raise DownloadError(f"Invalid XML/TEI document: {exc}") from exc

    def local_name(tag: str) -> str:
        return tag.rsplit("}", 1)[-1].lower()

    # Locate <body> element
    body = None
    for elem in root.iter():
        if local_name(elem.tag) == "body":
            body = elem
            break
    if body is None:
        body = root

    def elem_text(el: ET.Element) -> str:
        parts: list[str] = []
        for node in el.iter():
            name = local_name(node.tag)
            if name in ("note", "pb", "fw"):
                if node.tail:
                    parts.append(node.tail)
                continue
            if node.text:
                parts.append(node.text)
            if node is not el and node.tail:
                parts.append(node.tail)
        return clean_text_piece(" ".join(parts))

    chapters: list[Chapter] = []

    def walk_div(div: ET.Element, fallback_title: str) -> None:
        ch_title = fallback_title
        paras: list[str] = []
        child_divs: list[ET.Element] = []

        for child in div:
            cname = local_name(child.tag)
            if cname == "head":
                t = elem_text(child)
                if t:
                    ch_title = t
            elif cname in ("p", "ab", "sp"):
                t = elem_text(child)
                if t:
                    paras.append(t)
            elif cname == "lg":
                lines = [elem_text(l) for l in child if local_name(l.tag) == "l"]
                stanza = "\n".join(ln for ln in lines if ln)
                if stanza:
                    paras.append(stanza)
            elif cname == "div" or cname.startswith("div"):
                child_divs.append(child)

        if paras:
            chapters.append(Chapter(title=ch_title, paragraphs=paras))
        for sub in child_divs:
            walk_div(sub, ch_title)

    walk_div(body, default_title)
    return chapters


def _mek_nadpisy(html_text: str) -> str:
    """MEK: kotva <a name=24></a> + vystředěný krátký odstavec = nadpis kapitoly → <h3>."""
    return re.sub(r'<a name=["\']?[\w.-]+["\']?>\s*</a>\s*(?:<FONT[^>]*>\s*)?<P ALIGN=["\']?CENTER["\']?>\s*([^<]{1,120}?)\s*</P>',
                  r"<h3>\1</h3>", html_text, flags=re.IGNORECASE)


def _pg_odsazene_nadpisy(html_text: str) -> str:
    """PG (starší převody): nadpis kapitoly = krátký odstavec s velkým horním okrajem (margin-top ≥ 3em) → <h3>."""
    def nahrad(m: "re.Match[str]") -> str:
        txt = m.group(2).strip()
        if "<" in txt or len(txt) > 90 or len(txt.split()) > 10:
            return m.group(0)
        return f"<h3>{txt}</h3>"
    return re.sub(r'<p\b[^>]*style="margin-top:\s*([3-9]|\d{2})(?:\.\d+)?em"[^>]*>([^<]*)</p>', nahrad, html_text,
                  flags=re.IGNORECASE)


def _nadpisy_z_obrazku(html_text: str) -> str:
    """PG: nadpis kapitoly jako obrázek (<h2><img alt="II. A Csere-leány."></h2>) → text z alt."""
    html_text = _pg_odsazene_nadpisy(html_text)
    return re.sub(r'(<h[1-6][^>]*>)\s*<img[^>]*?\balt="([^"]+)"[^>]*>\s*(</h[1-6]>)', r"\1\2\3", html_text,
                  flags=re.IGNORECASE)


def fetch_direct_or_local(url: str, title: str, client: HttpClient) -> ParsedBook:
    """Fetch from direct URL (tekster.kb.dk, bokselskap.no, litteraturbanken.se, etc.) or local file."""
    if url.startswith("file://"):
        local_path = Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
        if not local_path.is_file():
            raise DownloadError(f"Local file not found: {local_path}")
        raw = decode_bytes(local_path.read_bytes())
        final_url = str(local_path)
        source_kind = "local"
    elif not re.match(r"^https?://", url, re.IGNORECASE) and Path(url).is_file():
        local_path = Path(url).resolve()
        raw = decode_bytes(local_path.read_bytes())
        final_url = str(local_path)
        source_kind = "local"
    else:
        raw, final_url = client.get_text(url)
        source_kind = "direct"

    if "mek.oszk.hu" in final_url:
        raw = _mek_nadpisy(raw)
        # MEK: oddíl bez nadpisu = odstavec začínající <BR> → značka, opravy_zdroju.py z ní udělá oddíly
        raw = re.sub(r"(<P[^>]*>)\s*<BR>\s*(?=[^<\s])", r"<P>§§ODDIL§§</P>\1", raw, flags=re.IGNORECASE)

    stripped = raw.lstrip()
    lower_head = stripped[:500].lower()

    if stripped.startswith("<?xml") and "<tei" in lower_head:
        chapters = _tei_xml_to_chapters(raw, title)
    elif (
        final_url.lower().endswith((".html", ".htm", ".xhtml"))
        or "<html" in lower_head
        or "<!doctype html" in lower_head
        or "<body" in lower_head
    ):
        chapters = html_to_chapters(raw, title)
    else:
        chapters = split_plain_text_into_chapters(raw, title)

    return ParsedBook(source_url=final_url, chapters=chapters, source_kind=source_kind)


# ---------------------------------------------------------------------------
# Router & Quality Gate
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# TEI XML (ADL kb-dk/public-adl-text-sources, SKS kb-dk/SKS_tei): url#workidNNN nebo url#head=<text nadpisu>
TEI_NS = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
_TEI_NOTES: list[str] | None = None  # sběr autorových poznámek během tei_to_chapters
_TEI_NOTE_TEXT: dict[str, str] = {}  # xml:id poznámky → text
TEI_SKIP = {"pb", "note", "rdg", "figure", "gap", "lb_", "fw", "sic", "expan", "orig", "del", "bibl_", "teiHeader"}


def _tei_text(el) -> str:
    """Text elementu bez editorských částí (poznámky, varianty, opravy: bere corr/lem/abbr)."""
    out: list[str] = []

    def walk(e) -> None:
        tag = e.tag.replace(TEI_NS, "") if isinstance(e.tag, str) else ""
        if tag == "ptr" and e.get("type") == "author" and _TEI_NOTES is not None:
            # E 11. 12.: odkaz na autorovu poznámku (SKS <ptr type="author" target="#ps.1"/>) → [N], text na konec kapitoly
            txt = _TEI_NOTE_TEXT.get((e.get("target") or "").lstrip("#"), "")
            if txt:
                _TEI_NOTES.append(txt)
                out.append(f"[{len(_TEI_NOTES)}]")
            if e.tail:
                out.append(e.tail)
            return
        if tag in TEI_SKIP:
            if e.tail:
                out.append(e.tail)
            return
        if tag == "lb":
            out.append(" ")
        elif e.text:
            out.append(e.text)
        for c in e:
            walk(c)
        if e.tail:
            out.append(e.tail)

    if el.text:
        out.append(el.text)
    for c in el:
        walk(c)
    return re.sub(r"\s+", " ", "".join(out)).strip()


def tei_to_chapters(xml_text: str, fragment: str, default_title: str) -> list[Chapter]:
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    work = None
    if fragment.startswith("workid"):
        work = next((e for e in root.iter() if e.get(XML_ID) == fragment), None)
    elif fragment.startswith("head="):
        hledat = urllib.parse.unquote(fragment[5:]).lower()
        for e in root.iter(TEI_NS + "div"):
            h = e.find(TEI_NS + "head")
            if h is not None and hledat in (_tei_text(h) or h.get("n") or "").lower():
                work = e
                break
    if work is None:
        work = root.find(".//" + TEI_NS + "body")
    if work is None:
        raise DownloadError(f"TEI: dílo {fragment!r} nenalezeno")
    body = work.find(TEI_NS + "body") if work.tag == TEI_NS + "text" else work
    chapters: list[Chapter] = []
    cur = {"title": default_title, "paras": []}
    pending: list[str] = []

    global _TEI_NOTES
    _TEI_NOTE_TEXT.clear()
    for nt in root.iter(TEI_NS + "note"):
        if nt.get("type") == "author" and nt.get(XML_ID):
            _TEI_NOTE_TEXT[nt.get(XML_ID)] = _tei_text(nt)
    _TEI_NOTES = []

    def flush() -> None:
        if cur["paras"]:
            pozn = [f"[{i}] {t}" for i, t in enumerate(_TEI_NOTES or [], 1) if t]
            chapters.append(Chapter(title=cur["title"], paragraphs=cur["paras"] + pozn))
            if _TEI_NOTES is not None:
                _TEI_NOTES.clear()
        cur["paras"] = []

    def walk(e, top: bool) -> None:
        tag = e.tag.replace(TEI_NS, "") if isinstance(e.tag, str) else ""
        if tag in TEI_SKIP or tag in ("front", "back"):
            return
        if tag == "div":
            h = e.find(TEI_NS + "head")
            if h is not None and not (top and e is body):
                n0 = len(_TEI_NOTES or [])
                ht = _tei_text(h)
                if ht:
                    if _TEI_NOTES and len(_TEI_NOTES) > n0:  # poznámka v nadpisu patří do nové kapitoly
                        nove = _TEI_NOTES[n0:]
                        del _TEI_NOTES[n0:]
                        flush()
                        _TEI_NOTES.extend(nove)
                    else:
                        flush()
                    pending.append(ht)
            for c in e:
                if c is not h:
                    walk(c, False)
            return
        if tag in ("p", "stage", "speaker", "salute", "signed", "dateline", "opener", "closer", "trailer", "quote", "item", "head"):
            t = _tei_text(e)
            if t:
                if pending:
                    cur["title"] = " – ".join(pending)
                    pending.clear()
                cur["paras"].append(t)
            return
        if tag == "lg":
            radky = [_tei_text(l) for l in e.iter(TEI_NS + "l")]
            radky = [r for r in radky if r]
            if radky:
                if pending:
                    cur["title"] = " – ".join(pending)
                    pending.clear()
                cur["paras"].append("\n".join(radky))
            return
        if tag == "l":
            t = _tei_text(e)
            if t:
                cur["paras"].append(t)
            return
        for c in e:
            walk(c, False)

    try:
        walk(body, True)
        flush()
    finally:
        _TEI_NOTES = None
    if not chapters:
        raise DownloadError("TEI: žádný text")
    return chapters


def fetch_tei(url: str, title: str, client: HttpClient) -> ParsedBook:
    base, _, fragment = url.partition("#")
    raw, final = client.get_text(base)
    return ParsedBook(source_url=url, chapters=tei_to_chapters(raw, fragment, title), source_kind="tei")


def detect_source(url: str, explicit_type: str = "") -> str:
    if explicit_type:
        t = explicit_type.strip().lower()
        if t in ("gutenberg", "runeberg", "wikisource", "nbno", "mekzip", "direct", "local"):
            return t
    if url.startswith("wsmulti:"):
        return "wsmulti"
    if "public-adl-text-sources" in url or "SKS_tei" in url or url.split("#")[0].endswith(".xml") and "githubusercontent" in url:
        return "tei"
    host = urllib.parse.urlsplit(url).netloc.lower()
    if "gutenberg.org" in host or "pglaf.org" in host:
        return "gutenberg"
    if "runeberg.org" in host:
        return "runeberg"
    if "wikisource.org" in host:
        return "wikisource"
    if "api.nb.no" in host or url.startswith("nbno:"):
        return "nbno"
    if url.startswith("mekzip:"):
        return "mekzip"
    if url.startswith("pgmulti:"):
        return "pgmulti"
    if url.startswith("wsmulti:"):
        return "wsmulti"
    return "direct"


def fetch_mekzip(url: str, title: str, client: "HttpClient") -> ParsedBook:
    """MEK (mek.oszk.hu) vícesouborové HTML: mekzip:00600/00656 → <num>html.zip, soubory *.htm po pořadí."""
    import io, zipfile
    mid = url.split(":", 1)[1].strip("/")
    num = mid.split("/")[1]
    data, _ = client.get_bytes(f"https://mek.oszk.hu/{mid}/{num}html.zip")
    zf = zipfile.ZipFile(io.BytesIO(data))
    names = sorted(n for n in zf.namelist() if n.lower().endswith((".htm", ".html"))
                   and n.lower().split("/")[-1] not in ("index.htm", "index.html", "mek.html"))
    chapters: list[Chapter] = []
    for n in names:
        raw = _mek_nadpisy(decode_bytes(zf.read(n)))
        chapters.extend(html_to_chapters(raw, title))
    return ParsedBook(source_url=f"https://mek.oszk.hu/{mid}/", chapters=chapters, source_kind="mekzip")


def fetch_nbno(url: str, title: str, client: "HttpClient") -> ParsedBook:
    """Národní knihovna Norska: ALTO OCR volného vydání (viz nbno.py)."""
    import nbno
    item_id = url.split(":", 1)[1] if url.startswith("nbno:") else url.rstrip("/").split("/")[-1]
    try:
        kap, info = nbno.stahni_kapitoly(item_id, title)
    except Exception as exc:  # noqa: BLE001
        raise DownloadError(f"nb.no: {exc}") from exc
    chapters = [Chapter(title=c["title"], paragraphs=c["paragraphs"]) for c in kap]
    return ParsedBook(source_url=f"https://www.nb.no/items/{item_id}", chapters=chapters, source_kind="nbno")


def is_short_work(entry: dict[str, Any]) -> bool:
    if entry.get("allow_short") or entry.get("is_short") or entry.get("short_story") or entry.get("poetry"):
        return True
    genre = str(entry.get("genre") or entry.get("type") or "").strip().lower()
    if genre in SHORT_GENRES:
        return True
    tags = entry.get("tags") or []
    if isinstance(tags, list):
        for tag in tags:
            if str(tag).strip().lower() in SHORT_GENRES:
                return True
    return False


def quality_gate(chapters: list[Chapter], entry: dict[str, Any]) -> tuple[list[Chapter], int]:
    """Validate and finalize chapters. Returns (cleaned_chapters, word_count)."""
    cleaned_chapters: list[Chapter] = []
    for idx, ch in enumerate(chapters, start=1):
        ch_title = clean_text_piece(ch.title) or f"Kapitel {idx}"
        paras = [p for raw_p in ch.paragraphs if (p := clean_text_piece(raw_p, preserve_newlines="\n" in raw_p))]
        if paras:
            cleaned_chapters.append(Chapter(title=ch_title, paragraphs=paras))

    if not cleaned_chapters:
        raise DownloadError("Quality gate failed: 0 non-empty chapters extracted")

    word_count = count_words_in_chapters(cleaned_chapters)
    min_words = entry.get("min_words")
    if min_words is None:
        min_words = SHORT_MIN_WORDS if is_short_work(entry) else DEFAULT_MIN_WORDS

    if word_count < int(min_words):
        raise DownloadError(
            f"Quality gate failed: stub detected ({word_count} words < minimum {min_words})"
        )

    # Check for residual broken HTML entities or excessive replacement characters
    sample_text = "\n".join(p for ch in cleaned_chapters for p in ch.paragraphs)
    broken_entities = BROKEN_ENTITY_RE.findall(sample_text)
    if len(broken_entities) > 5:
        raise DownloadError(
            f"Quality gate failed: {len(broken_entities)} residual HTML entities "
            f"(e.g. {broken_entities[:3]})"
        )

    repl_count = sample_text.count("\ufffd")
    if repl_count > max(10, int(len(sample_text) * 0.002)):
        raise DownloadError(
            f"Quality gate failed: encoding corruption ({repl_count} U+FFFD replacement chars)"
        )

    return cleaned_chapters, word_count


def candidate_urls(entry: dict[str, Any]) -> list[str]:
    """Collect ordered candidate source URLs/paths from a katalog.json entry."""
    urls: list[str] = []
    for key in ("source_url", "url", "runeberg_url", "wikisource_url"):
        val = entry.get(key)
        if isinstance(val, str) and val.strip():
            urls.append(val.strip())
    for key in ("source_urls", "fallback_urls", "urls"):
        val = entry.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str) and item.strip():
                    urls.append(item.strip())
    if pg_id := (entry.get("gutenberg_id") or entry.get("pg_id")):
        pg_str = str(pg_id).strip()
        if pg_str:
            urls.append(f"https://www.gutenberg.org/cache/epub/{pg_str}/pg{pg_str}.txt")
    if rb_work := entry.get("runeberg_work"):
        rb_str = str(rb_work).strip("/")
        if rb_str:
            urls.append(f"https://runeberg.org/{rb_str}/")
    if local_path := entry.get("local_path"):
        urls.append(str(local_path).strip())
    # Deduplicate preserving order
    return list(dict.fromkeys(urls))


def download_book(entry: dict[str, Any], client: HttpClient) -> dict[str, Any]:
    """Download, clean, validate, and format one catalog entry."""
    slug = str(entry["slug"]).strip()
    title = str(entry.get("title") or slug).strip()
    lang = str(entry.get("lang") or entry.get("trh") or entry.get("language") or "").strip().lower()
    if lang not in VALID_LANGS:
        raise DownloadError(f"Unsupported or missing lang '{lang}' for {slug} (expected da|sv|nb)")

    urls = candidate_urls(entry)
    if not urls:
        raise DownloadError(f"No source_url / local_path defined for {slug}")

    explicit_type = str(entry.get("source_type") or "").strip().lower()
    errors: list[str] = []
    parsed: ParsedBook | None = None

    for url in urls:
        src = detect_source(url, explicit_type if len(urls) == 1 else "")
        try:
            if src == "gutenberg":
                attempt = fetch_gutenberg(url, title, client)
            elif src == "runeberg":
                attempt = fetch_runeberg(url, title, client)
            elif src == "wikisource":
                attempt = fetch_wikisource(url, title, client)
            elif src == "nbno":
                attempt = fetch_nbno(url, title, client)
            elif src == "mekzip":
                attempt = fetch_mekzip(url, title, client)
            elif src == "wsmulti":
                attempt = fetch_wsmulti(url, title, client)
            elif src == "tei":
                attempt = fetch_tei(url, title, client)
            elif src == "pgmulti":
                parts = [fetch_gutenberg(f"https://gutenberg.pglaf.org/cache/epub/{i}/pg{i}-images.html", title, client)
                         for i in url.split(":", 1)[1].split("+")]
                attempt = ParsedBook(source_url=parts[0].source_url, chapters=[c for p_ in parts for c in p_.chapters],
                                     source_kind="gutenberg-multi")
            else:
                attempt = fetch_direct_or_local(url, title, client)

            chapters, word_count = quality_gate(attempt.chapters, entry)
            parsed = ParsedBook(source_url=attempt.source_url, chapters=chapters, source_kind=attempt.source_kind)
            break
        except DownloadError as exc:
            errors.append(f"[{src}] {url} -> {exc}")

    if parsed is None:
        raise DownloadError("All sources failed:\n  " + "\n  ".join(errors))

    pub_year_raw = entry.get("pub_year")
    pub_year: int | str | None = None
    if pub_year_raw is not None and str(pub_year_raw).strip():
        try:
            pub_year = int(pub_year_raw)
        except (ValueError, TypeError):
            pub_year = str(pub_year_raw).strip()

    author_years = str(entry.get("author_years") or "").strip()
    if not author_years:
        birth = entry.get("author_birth")
        death = entry.get("author_death")
        if birth and death:
            author_years = f"{birth}–{death}"
        elif birth:
            author_years = f"{birth}–"
        elif death:
            author_years = f"–{death}"

    return {
        "vendor_id": str(entry.get("vendor_id") or "").strip(),
        "slug": slug,
        "lang": lang,
        "title": title,
        "author": str(entry.get("author") or "").strip(),
        "author_years": author_years,
        "pub_year": pub_year,
        "source_url": parsed.source_url,
        "word_count": word_count,
        "chapter_count": len(parsed.chapters),
        "chapters": [ch.to_dict() for ch in parsed.chapters],
    }


# ---------------------------------------------------------------------------
# Catalog loading & CLI
# ---------------------------------------------------------------------------

def load_trhy(path: Path) -> set[str]:
    if not path.is_file():
        return set(VALID_LANGS)
    with path.open("rb") as fh:
        cfg = tomllib.load(fh)
    return set(cfg.get("trhy", {}).keys()) or set(VALID_LANGS)


def load_katalog(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"Katalog not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("books", "knihy", "items", "catalog", "katalog"):
            if isinstance(data.get(key), list):
                return data[key]
    raise ValueError(f"Unsupported katalog.json structure in {path}")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stahni.py",
        description="Multi-source public domain text downloader & cleaner for expanze-katalog.",
    )
    parser.add_argument(
        "--trh",
        choices=VALID_LANGS,
        default=None,
        help="Filter by market/language code (da, sv, nb).",
    )
    parser.add_argument(
        "--slugs",
        nargs="+",
        default=None,
        help="Download only specific book slugs (space- or comma-separated).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of books to process in this run.",
    )
    parser.add_argument(
        "--jen-ok",
        action="store_true",
        help="Download only catalog entries with status == 'OK'.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing zdroje/<slug>.json files.",
    )
    parser.add_argument(
        "--katalog",
        type=Path,
        default=DEFAULT_KATALOG,
        help=f"Path to katalog.json (default: {DEFAULT_KATALOG}).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help=f"Output directory for <slug>.json files (default: {DEFAULT_OUT_DIR}).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="HTTP request timeout in seconds (default: 30).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Polite delay between HTTP requests in seconds (default: 0.5).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    valid_trhy = load_trhy(TRHY_TOML)
    if args.trh and args.trh not in valid_trhy:
        print(f"ERROR: Market '{args.trh}' not configured in {TRHY_TOML}", file=sys.stderr)
        return 2

    try:
        entries = load_katalog(args.katalog)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    slug_filter: set[str] | None = None
    if args.slugs:
        slug_filter = {
            s.strip()
            for token in args.slugs
            for s in token.split(",")
            if s.strip()
        }

    selected: list[dict[str, Any]] = []
    for entry in entries:
        slug = str(entry.get("slug") or "").strip()
        lang = str(entry.get("lang") or entry.get("trh") or entry.get("language") or "").strip().lower()
        if not slug:
            continue
        if args.trh and lang != args.trh:
            continue
        if args.jen_ok and str(entry.get("status") or "").upper() != "OK":
            continue
        if slug_filter is not None and slug not in slug_filter:
            continue
        selected.append(entry)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    client = HttpClient(timeout=args.timeout, delay=args.delay)

    processed = 0
    downloaded = 0
    skipped = 0
    failed = 0

    for entry in selected:
        if args.limit is not None and processed >= args.limit:
            break

        slug = str(entry["slug"]).strip()
        out_path = args.out_dir / f"{slug}.json"
        if out_path.exists() and not args.force:
            print(f"[SKIP] {slug} (already exists: {out_path.name})")
            skipped += 1
            continue

        processed += 1
        print(f"[GET ] {slug} ({entry.get('lang') or entry.get('trh')}) ...")
        try:
            result = download_book(entry, client)
            out_path.write_text(
                json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(
                f"[OK  ] {slug}: {result['word_count']} words, "
                f"{result['chapter_count']} chapters -> {out_path.name}"
            )
            downloaded += 1
        except DownloadError as exc:
            print(f"[FAIL] {slug}: {exc}", file=sys.stderr)
            failed += 1

    print(
        f"\nDone: downloaded={downloaded}, skipped={skipped}, failed={failed}, "
        f"matched={len(selected)}"
    )
    return 1 if failed and downloaded == 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())

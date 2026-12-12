#!/usr/bin/env python3
"""Nordia Press — dávkový generátor obálek pro skandinávskou edici (da / sv / nb).

Reuses the Playwright + Chromium HTML/CSS engine from jiujirka2/obalky_lp2.py.
Visual identity: clean, modern Nordic literary cloth-edition look (Nordia Press),
distinct from both Volf Editions and Libri Perennes.

Two automatic modes:
  1. Typographic Nordic Edition (default, ~0.3 s/book, 0 API cost)
  2. Illustrated Plate Mode (automatic whenever ilustrace/<slug>.jpg or .png exists)

Output:
  obalky/<slug>.jpg — 1600×2400 px RGB JPEG (quality 92).
  Existing covers are skipped unless --force is passed (or a newer illustration exists).

Usage:
  /Users/jirivolfy/Documents/volfEditions.com/books-ownership/3-obalka/.venv/bin/python obalky.py \\
      [--trh da|sv|nb] [--slugs SLUG ...] [--limit N] [--force]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import sys
import tomllib
from pathlib import Path
from typing import Any

from PIL import Image
from playwright.sync_api import sync_playwright

ZDE = Path(__file__).resolve().parent
TRHY_TOML = ZDE / "trhy.toml"
ILUSTRACE_DIR = ZDE / "ilustrace"
VYSTUP_DIR = ZDE / "obalky"

COVER_WIDTH = 1600
COVER_HEIGHT = 2400
JPEG_QUALITY = 92

# Distinct Nordic cloth palettes per language (cloth_bg, cloth_deep, accent_brass, ink_ivory, mat_bg).
# Every palette draws from the curated Nordia Press cloth family:
# deep fjord navy, Nordic pine, Baltic slate, burgundy oxblood, charcoal birch, warm ochre-umber.
PALETTES: dict[str, list[dict[str, str]]] = {
    "da": [
        {
            "name": "burgundy-oxblood",
            "bg": "#4A1B22",
            "deep": "#2D0F14",
            "accent": "#D4B67B",
            "ivory": "#F6F1E6",
            "muted": "#E3D8C5",
            "mat": "#F1E9D8",
        },
        {
            "name": "deep-fjord-navy",
            "bg": "#172A3E",
            "deep": "#0D1A28",
            "accent": "#D2B783",
            "ivory": "#F5F2EA",
            "muted": "#DCE1E6",
            "mat": "#EFECE3",
        },
        {
            "name": "baltic-slate",
            "bg": "#24353F",
            "deep": "#152128",
            "accent": "#CEB88C",
            "ivory": "#F4F1E8",
            "muted": "#D8DFDF",
            "mat": "#EEEBE2",
        },
        {
            "name": "nordic-pine",
            "bg": "#1D382E",
            "deep": "#10231C",
            "accent": "#D5BC84",
            "ivory": "#F5F1E6",
            "muted": "#DCE2D8",
            "mat": "#F0ECE0",
        },
        {
            "name": "warm-ochre-umber",
            "bg": "#4D3321",
            "deep": "#311F13",
            "accent": "#DEC189",
            "ivory": "#F7F1E4",
            "muted": "#E7DAC4",
            "mat": "#F2EAD9",
        },
        {
            "name": "charcoal-birch",
            "bg": "#2B2D31",
            "deep": "#191B1E",
            "accent": "#D2BC8E",
            "ivory": "#F5F2EB",
            "muted": "#DCDAD4",
            "mat": "#F0EDE4",
        },
    ],
    "sv": [
        {
            "name": "deep-fjord-navy",
            "bg": "#142942",
            "deep": "#0B192B",
            "accent": "#D9C186",
            "ivory": "#F6F3EB",
            "muted": "#DDE2E8",
            "mat": "#F0ECE2",
        },
        {
            "name": "nordic-pine",
            "bg": "#1A3A30",
            "deep": "#0F241D",
            "accent": "#D6BE86",
            "ivory": "#F5F2E8",
            "muted": "#DAE2DC",
            "mat": "#EFECE2",
        },
        {
            "name": "warm-ochre-umber",
            "bg": "#523722",
            "deep": "#342214",
            "accent": "#DFC48D",
            "ivory": "#F8F2E6",
            "muted": "#E8DCC7",
            "mat": "#F3EBDB",
        },
        {
            "name": "baltic-slate",
            "bg": "#263742",
            "deep": "#17232B",
            "accent": "#D1BC8E",
            "ivory": "#F5F2EA",
            "muted": "#DAE0E2",
            "mat": "#EFECE4",
        },
        {
            "name": "charcoal-birch",
            "bg": "#2C2F33",
            "deep": "#1A1C1F",
            "accent": "#D5BF90",
            "ivory": "#F6F3EC",
            "muted": "#DDDCD6",
            "mat": "#F1EEE6",
        },
        {
            "name": "burgundy-oxblood",
            "bg": "#4E1E26",
            "deep": "#301016",
            "accent": "#D7BA80",
            "ivory": "#F7F1E7",
            "muted": "#E4D8C8",
            "mat": "#F2EAD9",
        },
    ],
    "nb": [
        {
            "name": "baltic-slate",
            "bg": "#22323D",
            "deep": "#141F27",
            "accent": "#CEB98A",
            "ivory": "#F4F1E9",
            "muted": "#D7DFE2",
            "mat": "#EEEBE3",
        },
        {
            "name": "charcoal-birch",
            "bg": "#292C30",
            "deep": "#17191C",
            "accent": "#CFC094",
            "ivory": "#F4F2EB",
            "muted": "#DAD9D3",
            "mat": "#EFEDE5",
        },
        {
            "name": "deep-fjord-navy",
            "bg": "#18273A",
            "deep": "#0E1825",
            "accent": "#D2BC89",
            "ivory": "#F5F2EA",
            "muted": "#DBE0E6",
            "mat": "#EFECE3",
        },
        {
            "name": "nordic-pine",
            "bg": "#1F362D",
            "deep": "#12221C",
            "accent": "#D3BC87",
            "ivory": "#F4F1E7",
            "muted": "#DAE0D8",
            "mat": "#EFEBE1",
        },
        {
            "name": "burgundy-oxblood",
            "bg": "#471C23",
            "deep": "#2B0F14",
            "accent": "#D3B67E",
            "ivory": "#F6F0E6",
            "muted": "#E2D7C7",
            "mat": "#F1E9D9",
        },
        {
            "name": "warm-ochre-umber",
            "bg": "#4A3221",
            "deep": "#2E1E13",
            "accent": "#DBC08A",
            "ivory": "#F6F0E4",
            "muted": "#E5D8C3",
            "mat": "#F2E9D8",
        },
    ],
}
PALETTES["de"] = PALETTES["nb"]
for _k in ("fi", "hu", "ro", "ca", "sk", "et", "sl", "lt"):
    PALETTES.setdefault(_k, PALETTES["nb"])
PALETTES["pt"] = PALETTES["sv"]
PALETTES["nl"] = PALETTES["da"]
PALETTES["es"] = PALETTES["sv"]

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<style>
@font-face {{
  font-family: 'PlayfairDisplay';
  src: url('{playfair_uri}');
  font-weight: 400 900;
  font-style: normal;
}}
@font-face {{
  font-family: 'EBGaramond';
  src: url('{garamond_uri}');
  font-weight: 400 800;
  font-style: normal;
}}
* {{
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}}
html, body {{
  width: 1600px;
  height: 2400px;
  overflow: hidden;
}}
body {{
  position: relative;
  background-color: {bg};
  color: {ivory};
  font-family: 'EBGaramond', Georgia, serif;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}}

/* Subtle woven Nordic bookcloth texture + vignette */
.cloth-texture {{
  position: absolute;
  inset: 0;
  background-image:
    radial-gradient(ellipse at 50% 38%, rgba(255,255,255,0.06) 0%, rgba(0,0,0,0.0) 54%, rgba(0,0,0,0.34) 100%),
    repeating-linear-gradient(
      0deg,
      rgba(255,255,255,0.022) 0px,
      rgba(255,255,255,0.022) 1px,
      transparent 1px,
      transparent 4px
    ),
    repeating-linear-gradient(
      90deg,
      rgba(0,0,0,0.045) 0px,
      rgba(0,0,0,0.045) 1px,
      transparent 1px,
      transparent 4px
    );
  pointer-events: none;
}}

/* Architectural double-line brass/ivory frame */
.frame-outer {{
  position: absolute;
  inset: 68px;
  border: 3px solid {accent};
  opacity: 0.92;
  pointer-events: none;
}}
.frame-inner {{
  position: absolute;
  inset: 84px;
  border: 1.5px solid {accent};
  opacity: 0.55;
  pointer-events: none;
}}
/* Minimal Nordic corner squares */
.corner {{
  position: absolute;
  width: 16px;
  height: 16px;
  border: 1.5px solid {accent};
  opacity: 0.85;
  pointer-events: none;
}}
.corner.tl {{ top: 68px; left: 68px; }}
.corner.tr {{ top: 68px; right: 68px; }}
.corner.bl {{ bottom: 68px; left: 68px; }}
.corner.br {{ bottom: 68px; right: 68px; }}

/* Shared layout container */
.canvas {{
  position: absolute;
  inset: 118px 144px 124px 144px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  text-align: center;
}}

/* ================= TYPOGRAPHIC NORDIC EDITION ================= */
body.mode-typo .top-band {{
  width: 100%;
  padding-top: 56px;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: none;
}}
.author-rule {{
  width: 240px;
  height: 1.5px;
  background: {accent};
  opacity: 0.65;
}}
body.mode-typo .author {{
  margin: 26px 0;
  font-family: 'EBGaramond', Georgia, serif;
  font-size: 56px;
  font-weight: 500;
  letter-spacing: 0.20em;
  text-transform: uppercase;
  color: {accent};
  line-height: 1.24;
  text-wrap: balance;
  max-width: 100%;
}}

body.mode-typo .title-zone {{
  width: 100%;
  height: 980px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 20px 10px;
  overflow: hidden;
  flex: none;
}}
body.mode-typo .title {{
  font-family: 'PlayfairDisplay', Georgia, serif;
  font-size: 164px;
  font-weight: 700;
  line-height: 1.07;
  letter-spacing: -0.01em;
  color: {ivory};
  text-wrap: balance;
  overflow-wrap: break-word;
  max-width: 100%;
}}

.divider {{
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  margin: 18px 0 26px 0;
  flex: none;
}}
.divider svg {{
  width: 340px;
  height: 28px;
  display: block;
}}

body.mode-typo .subtitle {{
  font-family: 'EBGaramond', Georgia, serif;
  font-size: 46px;
  font-weight: 400;
  line-height: 1.35;
  letter-spacing: 0.03em;
  color: {muted};
  max-width: 1060px;
  text-wrap: balance;
  margin-bottom: 36px;
}}

/* ================= ILLUSTRATED PLATE MODE ================= */
body.mode-plate .canvas {{
  inset: 112px 136px 116px 136px;
}}
body.mode-plate .top-band {{
  width: 100%;
  height: 430px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  flex: none;
  padding: 6px 12px;
}}
body.mode-plate .author {{
  font-family: 'EBGaramond', Georgia, serif;
  font-size: 44px;
  font-weight: 500;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: {accent};
  line-height: 1.2;
  text-wrap: balance;
  margin-bottom: 24px;
  max-width: 100%;
}}
body.mode-plate .title {{
  font-family: 'PlayfairDisplay', Georgia, serif;
  font-size: 116px;
  font-weight: 700;
  line-height: 1.06;
  letter-spacing: -0.01em;
  color: {ivory};
  text-wrap: balance;
  overflow-wrap: break-word;
  max-width: 100%;
}}

.plate-wrap {{
  width: 1088px;
  height: 1320px;
  background: {mat};
  padding: 26px;
  border: 2px solid {accent};
  box-shadow:
    0 0 0 8px {deep},
    0 0 0 10px rgba(212, 182, 123, 0.55),
    0 24px 48px rgba(0, 0, 0, 0.42);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
}}
.plate-inner {{
  width: 100%;
  height: 100%;
  border: 1.5px solid rgba(30, 30, 30, 0.25);
  overflow: hidden;
  background: {deep};
  display: flex;
  align-items: center;
  justify-content: center;
}}
.plate-inner img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}}

body.mode-plate .subtitle {{
  font-family: 'EBGaramond', Georgia, serif;
  font-size: 38px;
  font-weight: 400;
  line-height: 1.3;
  letter-spacing: 0.025em;
  color: {muted};
  max-width: 1120px;
  text-wrap: balance;
  margin-top: 28px;
}}

/* ================= KRESBA: standardní obálka Libri Perennes s perokresbou (10. 12. 2026) ================= */
body.mode-kresba .canvas {{
  inset: 116px 140px 118px 140px;
  justify-content: flex-start;
}}
body.mode-kresba .top-band {{
  width: 100%;
  height: 190px;
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}}
body.mode-kresba .author-rule {{
  width: 150px;
  height: 1.5px;
  background: {accent};
  opacity: 0.6;
}}
body.mode-kresba .author {{
  font-family: 'EBGaramond', Georgia, serif;
  font-size: 50px;
  font-weight: 500;
  letter-spacing: 0.2em;
  padding-left: 0.2em;
  text-transform: uppercase;
  color: {accent};
  line-height: 1.2;
  text-wrap: balance;
  margin: 22px 0;
  max-width: 100%;
}}
body.mode-kresba .art {{
  width: 1040px;
  height: 1040px;
  flex: none;
  margin-top: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: {ivory};
  opacity: 0.94;
}}
body.mode-kresba .art svg {{
  width: 100%;
  height: 100%;
  display: block;
}}
body.mode-kresba .divider {{
  width: 300px;
  flex: none;
  margin-top: 40px;
}}
body.mode-kresba .divider svg {{ width: 100%; height: auto; display: block; }}
body.mode-kresba .title-zone {{
  width: 100%;
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  padding: 10px 8px;
}}
body.mode-kresba .title {{
  font-family: 'PlayfairDisplay', Georgia, serif;
  font-size: 132px;
  font-weight: 700;
  line-height: 1.06;
  letter-spacing: -0.005em;
  color: {ivory};
  text-wrap: balance;
  overflow-wrap: break-word;
  max-width: 100%;
}}
body.mode-kresba .subtitle {{
  font-family: 'EBGaramond', Georgia, serif;
  font-size: 34px;
  line-height: 1.3;
  letter-spacing: 0.025em;
  color: {muted};
  max-width: 1120px;
  text-wrap: balance;
  margin-bottom: 18px;
}}
body.mode-kresba .imprint {{
  font-size: 36px;
}}
body.mode-kresba .imprint-wrap {{
  gap: 14px;
  padding-bottom: 4px;
}}

/* ================= BOTTOM IMPRINT ================= */
.bottom-band {{
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: none;
}}
.imprint-wrap {{
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18px;
  padding-bottom: 18px;
}}
.imprint-line {{
  width: 120px;
  height: 1.5px;
  background: {accent};
  opacity: 0.65;
}}
.imprint {{
  font-family: 'EBGaramond', Georgia, serif;
  font-size: 40px;
  font-weight: 500;
  letter-spacing: 0.44em;
  padding-left: 0.44em;
  text-transform: uppercase;
  color: {accent};
}}
body.mode-plate .imprint {{
  font-size: 34px;
  letter-spacing: 0.42em;
  padding-left: 0.42em;
}}
body.mode-plate .imprint-wrap {{
  gap: 12px;
  padding-bottom: 6px;
}}
</style>
</head>
<body class="{mode_class}">
  <div class="cloth-texture"></div>
  <div class="frame-outer"></div>
  <div class="frame-inner"></div>
  <div class="corner tl"></div>
  <div class="corner tr"></div>
  <div class="corner bl"></div>
  <div class="corner br"></div>

  <main class="canvas">
    {body_markup}
  </main>

  <script>
  document.fonts.ready.then(() => {{
    const isPlate = document.body.classList.contains('mode-plate');
    const isKresba = document.body.classList.contains('mode-kresba');
    const box = document.getElementById('fit-box');
    const titleEl = document.getElementById('title');
    const authorEl = document.getElementById('author');

    let tSize = isKresba ? 132 : (isPlate ? 116 : 164);
    let aSize = isKresba ? 50 : (isPlate ? 44 : 56);
    const minT = isKresba ? 60 : (isPlate ? 42 : 54);
    const minA = isKresba ? 30 : (isPlate ? 28 : 34);

    const fits = () => (
      box.scrollHeight <= box.clientHeight &&
      box.scrollWidth <= box.clientWidth &&
      titleEl.scrollWidth <= box.clientWidth &&
      (!authorEl || authorEl.scrollWidth <= box.clientWidth)
    );

    // Shrink author if it wraps excessively or overflows horizontally
    if (authorEl) {{
      while (authorEl.scrollWidth > box.clientWidth && aSize > minA) {{
        aSize -= 2;
        authorEl.style.fontSize = aSize + 'px';
      }}
    }}

    while (!fits() && tSize > minT) {{
      tSize -= 4;
      titleEl.style.fontSize = tSize + 'px';
      if (isPlate && authorEl && tSize < 84 && aSize > minA) {{
        aSize -= 2;
        authorEl.style.fontSize = aSize + 'px';
      }}
    }}

    document.body.dataset.hotovo = fits() ? 'ok' : 'nevejde';
  }});
  </script>
</body>
</html>
"""

NORDIC_DIVIDER_SVG = """<svg viewBox="0 0 340 28" fill="none" xmlns="http://www.w3.org/2000/svg">
  <line x1="0" y1="14" x2="128" y2="14" stroke="{accent}" stroke-width="1.5" stroke-opacity="0.72"/>
  <line x1="212" y1="14" x2="340" y2="14" stroke="{accent}" stroke-width="1.5" stroke-opacity="0.72"/>
  <polygon points="170,3 181,14 170,25 159,14" stroke="{accent}" stroke-width="1.6" fill="none"/>
  <polygon points="170,8.5 175.5,14 170,19.5 164.5,14" fill="{accent}" fill-opacity="0.85"/>
  <circle cx="144" cy="14" r="2.2" fill="{accent}" fill-opacity="0.75"/>
  <circle cx="196" cy="14" r="2.2" fill="{accent}" fill-opacity="0.75"/>
</svg>"""


def load_config(path: Path = TRHY_TOML) -> dict[str, Any]:
    """Load trhy.toml configuration."""
    with path.open("rb") as fh:
        return tomllib.load(fh)


def normalize_market(record: dict[str, Any]) -> str:
    """Resolve market code ('da', 'sv', 'nb') from a catalog record."""
    for key in ("trh", "market", "bcp47", "lang", "jazyk", "language"):
        val = record.get(key)
        if val:
            code = str(val).strip().lower()
            if code in ("de", "ger", "deu", "at", "ch", "german", "deutsch"):
                return "de"
            if code in ("pt", "por", "br", "portuguese", "português", "portugues"):
                return "pt"
            if code in ("da", "dk", "dan", "danish", "dansk"):
                return "da"
            if code in ("nl", "dut", "nld", "be", "dutch", "nederlands"):
                return "nl"
            if code in ("es", "spa", "mx", "ar", "spanish", "español", "espanol"):
                return "es"
            if code in ("sv", "se", "swe", "swedish", "svenska"):
                return "sv"
            if code in ("nb", "no", "nob", "norwegian", "norsk"):
                return "nb"
            if code in ("fi", "fin", "finnish", "suomi"):
                return "fi"
            if code in ("hu", "hun", "hungarian", "magyar"):
                return "hu"
            if code in ("ro", "rum", "ron", "romanian", "română"):
                return "ro"
            if code in ("ca", "cat", "catalan", "català"):
                return "ca"
            if code in ("sk", "slo", "slk", "slovak", "slovenčina"):
                return "sk"
            if code in ("et", "est", "estonian", "eesti"):
                return "et"
            if code in ("sl", "slv", "slovenian", "slovenščina"):
                return "sl"
            if code in ("lt", "lit", "lithuanian", "lietuvių"):
                return "lt"

    vendor_id = str(record.get("vendor_id") or record.get("apple_id") or "").upper()
    for code in ("DE", "PT", "DA", "NL", "ES", "SV", "NB", "FI", "HU", "RO", "CA", "SK"):
        if f"_{code}_" in vendor_id or vendor_id.startswith(f"{code}_"):
            return code.lower()
    return "da"


def normalize_record(raw: dict[str, Any], default_trh: str | None = None) -> dict[str, Any]:
    """Flatten and normalize a book record from JSON/TSV catalog formats."""
    item = dict(raw["book"]) if isinstance(raw.get("book"), dict) else dict(raw)
    if isinstance(raw.get("book"), dict):
        for k, v in raw.items():
            if k != "book" and k not in item:
                item[k] = v

    trh = normalize_market(item) if any(
        item.get(k) for k in ("trh", "market", "bcp47", "lang", "jazyk", "language", "vendor_id")
    ) else (default_trh or "da")

    slug = str(item.get("slug") or item.get("id") or item.get("vendor_id") or "").strip()
    vendor_id = str(item.get("vendor_id") or item.get("apple_id") or slug).strip()
    title = str(item.get("title") or item.get("nazev") or item.get("Název") or "").strip()
    author = str(item.get("author") or item.get("autor") or item.get("Autor") or "").strip()
    subtitle = str(item.get("cover_subtitle") or item.get("subtitle") or "").strip()

    return {
        "slug": slug,
        "vendor_id": vendor_id,
        "trh": trh,
        "title": title,
        "author": author,
        "subtitle": subtitle,
    }


def _load_json_catalog(path: Path, default_trh: str | None = None) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        for key in ("books", "knihy", "items", "catalog", "katalog"):
            if isinstance(data.get(key), list):
                items = data[key]
                break
        else:
            items = list(data.values()) if all(isinstance(v, dict) for v in data.values()) else [data]
    else:
        return []
    return [normalize_record(r, default_trh=default_trh) for r in items if isinstance(r, dict)]


def _load_delimited_catalog(path: Path, default_trh: str | None = None) -> list[dict[str, Any]]:
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter=delimiter)
        return [normalize_record(row, default_trh=default_trh) for row in reader]


def load_catalog(katalog_path: Path | None = None, trh_filter: str | None = None) -> list[dict[str, Any]]:
    """Load catalog entries from explicit path or standard expanze-katalog files."""
    if katalog_path is not None:
        if not katalog_path.exists():
            raise FileNotFoundError(f"Catalog file not found: {katalog_path}")
        if katalog_path.suffix.lower() in (".tsv", ".csv"):
            return _load_delimited_catalog(katalog_path, default_trh=trh_filter)
        return _load_json_catalog(katalog_path, default_trh=trh_filter)

    # 1. Unified catalog file
    for candidate in (
        ZDE / "katalog.json",
        ZDE / "catalog-manifest.json",
        ZDE / "katalog.tsv",
        ZDE / "katalog.csv",
    ):
        if candidate.exists():
            if candidate.suffix.lower() in (".tsv", ".csv"):
                return _load_delimited_catalog(candidate)
            return _load_json_catalog(candidate)

    # 2. Per-market catalog files: katalog-da.json, katalog-sv.json, katalog-nb.json
    records: list[dict[str, Any]] = []
    markets = [trh_filter] if trh_filter else ["de", "pt", "da", "nl", "es", "sv", "nb", "fi", "hu", "ro", "ca", "sk", "et", "sl", "lt"]
    for m in markets:
        for ext in (".json", ".tsv", ".csv"):
            p = ZDE / f"katalog-{m}{ext}"
            if p.exists():
                if ext == ".json":
                    records.extend(_load_json_catalog(p, default_trh=m))
                else:
                    records.extend(_load_delimited_catalog(p, default_trh=m))
    if records:
        return records

    # 3. Fallback: individual source metadata JSON files in zdroje/
    zdroje_dir = ZDE / "zdroje"
    if zdroje_dir.is_dir():
        for p in sorted(zdroje_dir.glob("*.json")):
            records.extend(_load_json_catalog(p))
    return records


def find_illustration(slug: str, ilustrace_dir: Path = ILUSTRACE_DIR) -> Path | None:
    """Return path to ilustrace/<slug>.jpg or .png if present."""
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = ilustrace_dir / f"{slug}{ext}"
        if candidate.exists():
            return candidate
    return None


KRESBY_DIR = ZDE / "kresby-lp"  # schválené perokresby <slug>.png (pdobalka, kontrola v session)


def find_kresba(slug: str, kresby_dir: Path = KRESBY_DIR) -> Path | None:
    p = kresby_dir / f"{slug}.png"
    return p if p.exists() else None


def kresba_svg(path: Path) -> str:
    """Vektorizace kresby z 3-obalka (cache vedle PNG); SVG kreslí currentColor, barvu dá CSS."""
    obalka = ZDE.parent / "3-obalka"
    if str(obalka) not in sys.path:
        sys.path.insert(0, str(obalka))
    from pdobalka.art import vectorize_cached
    svg, _ = vectorize_cached(path)
    return svg


def pick_palette(trh: str, vendor_id: str) -> dict[str, str]:
    """Deterministically select a Nordic cloth palette for (trh, vendor_id)."""
    market_palettes = PALETTES.get(trh, PALETTES["da"])
    digest = int(hashlib.md5(vendor_id.encode("utf-8")).hexdigest(), 16)
    return market_palettes[digest % len(market_palettes)]


def build_html(
    *,
    title: str,
    author: str,
    subtitle: str,
    imprint: str,
    lang: str,
    palette: dict[str, str],
    playfair_path: Path,
    garamond_path: Path,
    illustration_path: Path | None = None,
    art_svg: str | None = None,
) -> str:
    """Render cover HTML for either Typographic Nordic Edition or Illustrated Plate Mode."""
    esc_author = html.escape(author)
    esc_title = html.escape(title)
    esc_subtitle = html.escape(subtitle)
    esc_imprint = html.escape(imprint)

    if art_svg:
        mode_class = "mode-kresba"
        divider_svg = NORDIC_DIVIDER_SVG.format(accent=palette["accent"])
        body_markup = (
            '<header class="top-band">'
            '<div class="author-rule"></div>'
            f'<div class="author" id="author">{esc_author}</div>'
            '<div class="author-rule"></div>'
            "</header>"
            f'<div class="art">{art_svg}</div>'
            f'<div class="divider">{divider_svg}</div>'
            '<section class="title-zone" id="fit-box">'
            f'<h1 class="title" id="title">{esc_title}</h1>'
            "</section>"
            '<footer class="bottom-band">'
            + (f'<p class="subtitle">{esc_subtitle}</p>' if esc_subtitle else "")
            + '<div class="imprint-wrap">'
            '<div class="imprint-line"></div>'
            f'<div class="imprint">{esc_imprint}</div>'
            "</div>"
            "</footer>"
        )
    elif illustration_path is not None:
        mode_class = "mode-plate"
        body_markup = (
            '<header class="top-band" id="fit-box">'
            f'<div class="author" id="author">{esc_author}</div>'
            f'<h1 class="title" id="title">{esc_title}</h1>'
            "</header>"
            '<section class="plate-wrap">'
            f'<div class="plate-inner"><img src="{illustration_path.resolve().as_uri()}" alt=""></div>'
            "</section>"
            '<footer class="bottom-band">'
            f'<p class="subtitle">{esc_subtitle}</p>'
            '<div class="imprint-wrap">'
            '<div class="imprint-line"></div>'
            f'<div class="imprint">{esc_imprint}</div>'
            "</div>"
            "</footer>"
        )
    else:
        mode_class = "mode-typo"
        divider_svg = NORDIC_DIVIDER_SVG.format(accent=palette["accent"])
        body_markup = (
            '<header class="top-band">'
            '<div class="author-rule"></div>'
            f'<div class="author" id="author">{esc_author}</div>'
            '<div class="author-rule"></div>'
            "</header>"
            '<section class="title-zone" id="fit-box">'
            f'<h1 class="title" id="title">{esc_title}</h1>'
            "</section>"
            '<footer class="bottom-band">'
            f'<div class="divider">{divider_svg}</div>'
            f'<p class="subtitle">{esc_subtitle}</p>'
            '<div class="imprint-wrap">'
            '<div class="imprint-line"></div>'
            f'<div class="imprint">{esc_imprint}</div>'
            "</div>"
            "</footer>"
        )

    return HTML_TEMPLATE.format(
        lang=html.escape(lang),
        playfair_uri=playfair_path.resolve().as_uri(),
        garamond_uri=garamond_path.resolve().as_uri(),
        bg=palette["bg"],
        deep=palette["deep"],
        accent=palette["accent"],
        ivory=palette["ivory"],
        muted=palette["muted"],
        mat=palette["mat"],
        mode_class=mode_class,
        body_markup=body_markup,
    )


def ensure_rgb_jpeg(path: Path, quality: int = JPEG_QUALITY) -> None:
    """Verify output JPEG is exact 1600×2400 RGB (re-saving via Pillow if needed)."""
    with Image.open(path) as img:
        if img.mode != "RGB" or img.size != (COVER_WIDTH, COVER_HEIGHT):
            rgb = img.convert("RGB")
            if rgb.size != (COVER_WIDTH, COVER_HEIGHT):
                rgb = rgb.resize((COVER_WIDTH, COVER_HEIGHT), Image.Resampling.LANCZOS)
            rgb.save(path, format="JPEG", quality=quality, subsampling=0, optimize=True)


def launch_browser(pw: Any) -> Any:
    """Launch Chrome via Playwright (matching obalky_lp2.py), with bundled Chromium fallback."""
    try:
        return pw.chromium.launch(channel="chrome")
    except Exception:
        return pw.chromium.launch()


def generate_covers(
    records: list[dict[str, Any]],
    *,
    config: dict[str, Any],
    output_dir: Path = VYSTUP_DIR,
    ilustrace_dir: Path = ILUSTRACE_DIR,
    force: bool = False,
) -> dict[str, Any]:
    """Render covers for the given catalog records using a single Playwright browser session."""
    nastroje = config["nastroje"]
    playfair_path = Path(nastroje["fonts_dir"]) / "PlayfairDisplay[wght].ttf"
    garamond_path = Path(nastroje["eb_garamond"])
    imprint = config.get("ucet", {}).get("imprint", "Nordia Press")
    trhy_cfg = config.get("trhy", {})

    if not playfair_path.exists():
        raise FileNotFoundError(f"Playfair Display font not found: {playfair_path}")
    if not garamond_path.exists():
        raise FileNotFoundError(f"EB Garamond font not found: {garamond_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    tmp_html = output_dir / "_sazba.html"

    generated = 0
    skipped = 0
    illustrated = 0
    overflowed: list[str] = []

    with sync_playwright() as pw:
        browser = launch_browser(pw)
        try:
            page = browser.new_page(viewport={"width": COVER_WIDTH, "height": COVER_HEIGHT})
            for idx, rec in enumerate(records, 1):
                slug = rec["slug"]
                if not slug:
                    continue
                target = output_dir / f"{slug}.jpg"
                ilustrace = find_kresba(slug) or find_illustration(slug, ilustrace_dir)

                newer_art = (
                    ilustrace is not None
                    and target.exists()
                    and ilustrace.stat().st_mtime > target.stat().st_mtime
                )
                if target.exists() and not force and not newer_art:
                    skipped += 1
                    continue

                trh = rec["trh"]
                market_info = trhy_cfg.get(trh, {})
                subtitle = rec["subtitle"] or market_info.get("cover_subtitle", "")
                lang = market_info.get("bcp47", trh)
                palette = pick_palette(trh, rec["vendor_id"] or slug)

                html_doc = build_html(
                    title=rec["title"],
                    author=rec["author"],
                    subtitle=subtitle,
                    imprint=imprint,
                    lang=lang,
                    palette=palette,
                    playfair_path=playfair_path,
                    garamond_path=garamond_path,
                    illustration_path=ilustrace,
                    art_svg=kresba_svg(ilustrace) if ilustrace is not None and ilustrace.parent == KRESBY_DIR else None,
                )
                tmp_html.write_text(html_doc, encoding="utf-8")
                page.goto(tmp_html.as_uri())
                page.wait_for_function("document.body.dataset.hotovo")
                status = page.evaluate("document.body.dataset.hotovo")
                if status != "ok":
                    overflowed.append(slug)

                page.screenshot(path=str(target), type="jpeg", quality=JPEG_QUALITY)
                ensure_rgb_jpeg(target, quality=JPEG_QUALITY)

                generated += 1
                if ilustrace is not None:
                    illustrated += 1

                if idx % 25 == 0 or idx == len(records):
                    print(
                        f"[{idx}/{len(records)}] generated={generated} "
                        f"(plate={illustrated}) skipped={skipped}",
                        flush=True,
                    )
        finally:
            browser.close()
            if tmp_html.exists():
                tmp_html.unlink()

    return {
        "total": len(records),
        "generated": generated,
        "illustrated": illustrated,
        "skipped": skipped,
        "overflowed": overflowed,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="obalky.py",
        description=(
            "Nordia Press batch cover generator (1600×2400 RGB JPEG, quality 92). "
            "Automatically switches between Typographic Nordic Edition and Illustrated Plate Mode "
            "when ilustrace/<slug>.jpg or .png is present."
        ),
    )
    parser.add_argument(
        "--trh",
        choices=("de", "pt", "da", "nl", "es", "sv", "nb", "fi", "hu", "ro", "ca", "sk", "et", "sl", "lt"),
        help="Filter catalog to a single market: da (Denmark), sv (Sweden), or nb (Norway).",
    )
    parser.add_argument(
        "--slugs",
        nargs="+",
        help="Only generate covers for the specified slug(s) (space- or comma-separated).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Maximum number of books to process after filtering.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate covers even if obalky/<slug>.jpg already exists.",
    )
    parser.add_argument(
        "--katalog",
        type=Path,
        help="Optional explicit path to catalog JSON/TSV/CSV (default: auto-detect in expanze-katalog/).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config = load_config(TRHY_TOML)
    records = load_catalog(args.katalog, trh_filter=args.trh)

    if args.trh:
        records = [r for r in records if r["trh"] == args.trh]

    if args.slugs:
        wanted: set[str] = set()
        for token in args.slugs:
            for part in token.split(","):
                if part.strip():
                    wanted.add(part.strip())
        records = [r for r in records if r["slug"] in wanted]

    if args.limit is not None:
        records = records[: max(0, args.limit)]

    if not records:
        print("No matching catalog records found to render.", file=sys.stderr)
        return 0

    summary = generate_covers(records, config=config, force=args.force)
    overflow_msg = (
        f", overflow={len(summary['overflowed'])} ({' '.join(summary['overflowed'][:15])})"
        if summary["overflowed"]
        else ""
    )
    print(
        f"Done: total={summary['total']}, generated={summary['generated']} "
        f"(plate={summary['illustrated']}), skipped={summary['skipped']}{overflow_msg}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

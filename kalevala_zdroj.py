#!/usr/bin/env python3
"""Zdroj Kalevaly (1849) z Project Gutenberg 7000 (zrcadlo pglaf): kapitola = runo, odstavec = blok veršů
(řádky oddělené \\n → v EPUB p.verse). Moderní úvod SKS (chráněný) se vynechá.
  python3 kalevala_zdroj.py [slug]
"""
import json, re, sys, urllib.request
from pathlib import Path
ZDE = Path(__file__).resolve().parent
slug = sys.argv[1] if len(sys.argv) > 1 else "lonnrot-kalevala"
URL = "https://gutenberg.pglaf.org/7/0/0/7000/7000-8.txt"
raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "LibriPerennes/1.0"}), timeout=60).read()
t = raw.decode("latin-1")
t = t[t.index("  Ensimmäinen runo"):t.index("End of the Project Gutenberg EBook")]
lines = t.splitlines()
chapters, akt, blok = [], None, []
RUNO = re.compile(r"^\s{2,}([A-ZÄÖ][a-zäö]+(?:[a-zäö]+)?)\s+runo\s*$")
def flush():
    global blok
    if akt is not None and blok:
        akt["paragraphs"].append("\n".join(blok))
    blok = []
for ln in lines:
    m = RUNO.match(ln)
    if m and len(ln.strip().split()) == 2:
        flush()
        akt = {"title": ln.strip()[0].upper() + ln.strip()[1:], "paragraphs": []}
        chapters.append(akt)
        continue
    if not ln.strip():
        flush()
        continue
    blok.append(ln.strip())
flush()
assert len(chapters) == 50, len(chapters)
wc = sum(len(p.split()) for c in chapters for p in c["paragraphs"])
out = {"slug": slug, "title": "Kalevala", "author": "Elias Lönnrot", "lang": "fi", "trh": "fi",
       "source_url": "https://www.gutenberg.org/ebooks/7000", "source_kind": "gutenberg-txt-verse",
       "chapters": chapters, "word_count": wc, "opraveno": True}
(ZDE / "zdroje" / f"{slug}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(slug, len(chapters), "runoa,", wc, "slov,", sum(len(c["paragraphs"]) for c in chapters), "bloků")

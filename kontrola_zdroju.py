#!/usr/bin/env python3
"""Kontrola stažených zdrojů trhu: slova vs. odhad, kapitoly, šum OCR po oknech 2000 slov, nadpisy.

  python3 kontrola_zdroju.py --trh nb [--detail slug]
"""
import argparse, json, re
from pathlib import Path
ZDE = Path(__file__).resolve().parent
SUM = re.compile(r"[a-zæøåäöü][0-9|^]|[0-9][a-zæøåäöü]|[^\w.,;:!?'\"()«»„“”‘’\-–—]")

ap = argparse.ArgumentParser(); ap.add_argument("--trh", required=True); ap.add_argument("--detail")
a = ap.parse_args()
k = [e for e in json.load(open(ZDE / "data/katalog.json")) if e["trh"] == a.trh and e["status"] == "OK"]
for e in k:
    if a.detail and e["slug"] != a.detail:
        continue
    p = ZDE / "zdroje" / f"{e['slug']}.json"
    if not p.exists():
        print(f"CHYBI  {e['slug']}"); continue
    z = json.load(open(p))
    ch = z.get("chapters") or []
    words = [x for c in ch for par in (c.get("paragraphs") or []) for x in par.split()]
    n = len(words)
    okna = [sum(1 for x in words[i:i + 2000] if SUM.search(x.lower())) / max(1, len(words[i:i + 2000]))
            for i in range(0, n, 2000)] or [0]
    est = e.get("estimated_words") or 1
    kr = [c for c in ch if sum(len(x.split()) for x in c.get("paragraphs") or []) < 150]
    flag = []
    if not 0.5 <= n / est <= 2.0: flag.append(f"slova×{n/est:.2f}")
    if len(ch) < 3: flag.append(f"{len(ch)}kap")
    if max(okna) > 0.05: flag.append(f"ocrmax{100*max(okna):.0f}%")
    if kr: flag.append(f"kratke{len(kr)}")
    tit = [c.get("title", "")[:18] for c in ch]
    print(f"{'!!' if flag else 'ok'} {e['slug'][:40]:<40} {n:>7}/{est:<6} kap {len(ch):>3} {' '.join(flag):<24} "
          f"{tit[:4]}…{tit[-2:]}")
    if a.detail:
        for c in ch:
            ps = c.get("paragraphs") or []
            print(f"  [{c.get('title')}] {len(ps)} odst, {sum(len(x.split()) for x in ps)} sl | {' '.join(ps)[:120]}")
        print("ZAČÁTEK:", " ".join(ch[0]["paragraphs"][:2])[:800])
        print("KONEC:", " ".join(ch[-1]["paragraphs"][-2:])[-800:])

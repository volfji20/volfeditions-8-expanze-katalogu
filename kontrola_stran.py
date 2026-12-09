#!/usr/bin/env python3
"""Hledá ztracené strany v OCR z nb.no: prázdná (nebo skoro prázdná) strana mezi dvěma plnými stranami textu.
  python3 kontrola_stran.py --trh nb
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nbno

ap = argparse.ArgumentParser(); ap.add_argument("--trh", required=True); a = ap.parse_args()
kat = [e for e in json.load(open("data/katalog.json")) if e["trh"] == a.trh and e["status"] == "OK"
       and (e.get("source_url") or "").startswith("nbno:")]
for e in kat:
    podezrele = []
    for iid in e["source_url"][5:].split("+"):
        _, s = nbno.stahni_strany(iid)
        slova = [sum(len(l["text"].split()) for b in p["blocks"] for l in b["lines"]) for p in s]
        plne = sorted(slova)[len(slova) // 2] if slova else 0  # medián
        for i in range(1, len(s) - 1):
            if slova[i] < 0.25 * plne and slova[i - 1] >= 0.7 * plne and slova[i + 1] >= 0.7 * plne:
                prev = [l["text"] for b in s[i - 1]["blocks"] for l in b["lines"]]
                nxt = [l["text"] for b in s[i + 1]["blocks"] for l in b["lines"]]
                konec = (prev[-1] if prev else "").strip()
                zac = next((t.strip() for t in nxt if len(t.strip()) > 3), "")
                vlakno = not konec.endswith((".", "!", "?", "»", "«", ":", '"', "”")) or zac[:1].islower()
                if vlakno:
                    podezrele.append(f"{iid[:6]}:{i}({slova[i]} sl) …{konec[-30:]} | {zac[:30]}")
    print(f"{'!!' if podezrele else 'ok'} {e['slug'][:42]:<42} {len(podezrele)}" + "".join(f"\n     {x}" for x in podezrele[:6]))

#!/usr/bin/env python3
"""Reusable literary title cleaner for Libri Perennes (DE / PT / DA).

Strips raw Gutenberg edition/translation/subtitle cruft from `data/katalog.json`
and existing `zdroje/*.json` so covers and Apple Books metadata look like true
literary editions.
"""
import json
import re
from pathlib import Path

SYS = Path(__file__).resolve().parent
KATALOG = SYS / "data" / "katalog.json"
ZDROJE = SYS / "zdroje"


def clean_literary_title(raw: str) -> str:
    t = re.sub(r"\s+", " ", (raw or "").strip())
    # Strip bracketed editor notes like "[des Picard]", "[Illustriert]"
    t = re.sub(r"\s*\[[^\]]{2,40}\]\s*", " ", t).strip()
    # Strip Portuguese edition tags
    t = re.sub(
        r"[\s,;:-]+(?:Primeira|Segunda|Terceira|Quarta|Quinta|Sexta|Sétima|Oitava|[0-9]+[ªa°])\s+[Ee]diç[ãa]o\b\.?$",
        "",
        t,
    ).strip()
    # Strip German edition/translation tags
    t = re.sub(
        r"\s+(?:Aus|Nach|nach)\s+dem\s+Franz(?:ö|oe)sischen\b.*$",
        "",
        t,
        flags=re.IGNORECASE,
    ).strip()
    t = re.sub(
        r"\s+(?:Ein\s+)?Lustspiel\s+in\s+drei\s+Aufz(?:ü|ue)gen\.?$",
        "",
        t,
        flags=re.IGNORECASE,
    ).strip()
    t = re.sub(
        r"\s+Ein\s+Lustspiel\s*$",
        "",
        t,
        flags=re.IGNORECASE,
    ).strip()
    # Strip German/Portuguese trailing period
    t = re.sub(r"\.$", "", t).strip()
    # Strip overly verbose subtitle if total title > 72 chars
    if len(t) > 72:
        for sep in (": ", " — ", " - ", " nebst ", ", oder, "):
            if sep in t:
                head = t.split(sep, 1)[0].strip()
                if len(head) >= 8:
                    t = head
                    break
    t = re.sub(r"\s+", " ", t).strip(" ,;:-.")
    return t


def main() -> None:
    changed_k = []
    if KATALOG.is_file():
        kdata = json.loads(KATALOG.read_text(encoding="utf-8"))
        books = kdata.get("books", kdata) if isinstance(kdata, dict) else kdata
        for b in books:
            old = b.get("title", "")
            new = clean_literary_title(old)
            if new and new != old:
                b["title"] = new
                changed_k.append((b.get("vendor_id"), b.get("slug"), old, new))
        KATALOG.write_text(json.dumps(kdata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    changed_z = []
    for sp in sorted(ZDROJE.glob("*.json")):
        src = json.loads(sp.read_text(encoding="utf-8"))
        old = src.get("title", "")
        new = clean_literary_title(old)
        if new and new != old:
            src["title"] = new
            sp.write_text(json.dumps(src, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            changed_z.append((sp.stem, old, new))

    print(f"Cleaned katalog.json titles: {len(changed_k)}")
    for vid, slug, old, new in changed_k[:20]:
        print(f"  {vid} ({slug}): '{old}' -> '{new}'")
    print(f"Cleaned zdroje/*.json titles: {len(changed_z)}")
    for slug, old, new in changed_z:
        print(f"  zdroje/{slug}: '{old}' -> '{new}'")


if __name__ == "__main__":
    main()

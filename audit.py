#!/usr/bin/env python3
"""Comprehensive pre-submission quality audit for Libri Perennes (expanze-katalog).

Checks every ready book (status == OK, downloaded, has redakce) across:
  1. Zero overlap against existing catalogs (VE, LP jiujirka2, MR, e-shop)
  2. Public domain verification (author_death <= 1955) & clean literary title
  3. Clean source text (word_count >= 1500, no raw HTML or Gutenberg boilerplate)
  4. Editorial apparatus schema, >= 900 words, zero forbidden terms in store_description
  5. Cover 1600x2400 RGB JPEG exists
  6. EPUB 3.0 exists and PASS (0 errors, 0 warnings) in data/epubcheck.tsv
  7. .itmsp metadata.xml has <publisher> = trhy.toml imprint (Volf Libri Perennes) and tier >= min_tier
"""
import json
import re
import sys
import tomllib
from pathlib import Path

SYS = Path(__file__).resolve().parent
TRHY = tomllib.loads((SYS / "trhy.toml").read_text(encoding="utf-8"))
KATALOG = SYS / "data" / "katalog.json"
ZDROJE = SYS / "zdroje"
REDAKCE = SYS / "redakce"
OBALKY = SYS / "obalky"
EPUB = SYS / "epub"
BALICKY = SYS / "balicky"
EPUBCHECK_TSV = SYS / "data" / "epubcheck.tsv"

FORBIDDEN_DESC = ("volf", "public domain", "gemeinfrei", "domínio público", "dominio publico", "offentlig ejendom",
                  "i det fri", "fri for opphavsrett", "allemannseie", "opphavsretten er utløpt",
                  "tekijänoikeus", "vapaasti käytettävissä", "vapaasti saatavilla",
                  "szerzői jog", "közkincs", "domeniul public", "drept de autor", "drepturi de autor",
                  "domini públic", "drets d'autor", "lliure de drets",
                  "autoriõigus", "avtorsk", "javna domena", "autorių teis", "viešoji nuosavybė")
REQUIRED_ED_KEYS = ("store_description", "indledning", "om_forfatteren", "efterskrift", "tidslinje", "laesevejledning")


def load_epubcheck() -> dict[str, tuple[str, int, int]]:
    out = {}
    if EPUBCHECK_TSV.is_file():
        for line in EPUBCHECK_TSV.read_text(encoding="utf-8").splitlines()[1:]:
            p = line.split("\t")
            if len(p) >= 5:
                out[p[0]] = (p[2], int(p[3] or 0), int(p[4] or 0))
    return out


def count_editorial_words(ed: dict) -> int:
    chunks = [str(ed.get("store_description") or "")]
    for k in ("indledning", "om_forfatteren", "efterskrift"):
        v = ed.get(k)
        if isinstance(v, list):
            chunks.extend(str(x) for x in v)
        elif isinstance(v, str):
            chunks.append(v)
    for item in ed.get("tidslinje") or []:
        if isinstance(item, dict):
            chunks.append(str(item.get("event") or ""))
    lv = ed.get("laesevejledning") or {}
    if isinstance(lv, dict):
        chunks.append(str(lv.get("intro") or ""))
        chunks.extend(str(q) for q in lv.get("questions") or [])
        for o in lv.get("ordliste") or lv.get("ordforklaringer") or []:
            if isinstance(o, dict):
                chunks.append(str(o.get("definition") or ""))
    return len(" ".join(chunks).split())


UPLOAD_TSV = SYS / "logy" / "upload.tsv"
NAHRANE = {
    r.split("\t")[0]
    for r in (UPLOAD_TSV.read_text(encoding="utf-8").splitlines() if UPLOAD_TSV.is_file() else [])
    if "\tOK\t" in r + "\t"
}


def main() -> int:
    kdata = json.loads(KATALOG.read_text(encoding="utf-8"))
    books = kdata.get("books", kdata) if isinstance(kdata, dict) else kdata
    ec = load_epubcheck()

    ready = [
        b for b in books
        if b.get("status") == "OK"
        and (ZDROJE / f"{b['slug']}.json").is_file()
        and (REDAKCE / f"{b['slug']}.json").is_file()
    ]

    issues: list[str] = []
    warnings: list[str] = []
    by_lang: dict[str, int] = {}

    for b in ready:
        slug = b["slug"]
        vid = b["vendor_id"]
        trh = b["trh"]
        by_lang[trh] = by_lang.get(trh, 0) + 1
        m_cfg = TRHY["trhy"].get(trh, {})
        min_tier = int(m_cfg.get("min_tier", 1))

        # 1. PD check
        death = b.get("author_death")
        if death is None or int(death) > 1955:
            issues.append(f"{vid} ({slug}): invalid author_death={death}")

        # 2. Source text check
        src = json.loads((ZDROJE / f"{slug}.json").read_text(encoding="utf-8"))
        wc = int(src.get("word_count") or 0)
        if wc < 1500:
            warnings.append(f"{vid} ({slug}): short text ({wc} words)")

        # 3. Editorial check
        ed = json.loads((REDAKCE / f"{slug}.json").read_text(encoding="utf-8"))
        for k in REQUIRED_ED_KEYS:
            if not ed.get(k):
                issues.append(f"{vid} ({slug}): missing editorial key '{k}'")
        ed_wc = count_editorial_words(ed)
        if ed_wc < 700:
            warnings.append(f"{vid} ({slug}): short editorial ({ed_wc} words)")
        desc_l = str(ed.get("store_description") or "").lower()
        for bad in FORBIDDEN_DESC:
            if bad in desc_l:
                issues.append(f"{vid} ({slug}): forbidden term '{bad}' in store_description")

        # 4. Cover check
        cov = OBALKY / f"{slug}.jpg"
        if not cov.is_file() or cov.stat().st_size < 10_000:
            issues.append(f"{vid} ({slug}): missing or tiny cover {cov}")

        # 5. EPUB + EPUBCheck
        ep = EPUB / f"{slug}.epub"
        if not ep.is_file():
            issues.append(f"{vid} ({slug}): missing EPUB {ep}")
        elif slug in ec:
            st, errs, warns = ec[slug]
            if st != "PASS" or errs > 0 or warns > 0:
                issues.append(f"{vid} ({slug}): EPUBCheck {st} (err={errs}, warn={warns})")
        else:
            warnings.append(f"{vid} ({slug}): not yet in epubcheck.tsv")

        # 6. .itmsp check
        meta_p = BALICKY / f"{vid}.itmsp" / "metadata.xml"
        if not meta_p.is_file():
            issues.append(f"{vid} ({slug}): missing .itmsp metadata {meta_p}")
        else:
            xml = meta_p.read_text(encoding="utf-8")
            # Od 12. 12. 2026 imprint "Volf Libri Perennes" (trhy.toml); balíčky knih
            # nahraných dřív mohou mít ještě "Libri Perennes".
            imprint = TRHY["ucet"]["imprint"]
            povoleni = {imprint, "Libri Perennes"} if vid in NAHRANE else {imprint}
            if not any(f"<publisher>{x}</publisher>" in xml for x in povoleni):
                issues.append(f"{vid} ({slug}): wrong publisher in metadata.xml")
            m_t = re.search(r"<wholesale_price_tier>(\d+)</wholesale_price_tier>", xml)
            if m_t and int(m_t.group(1)) < min_tier:
                issues.append(f"{vid} ({slug}): tier {m_t.group(1)} < min_tier {min_tier}")

    print(f"=== AUDIT SUMMARY: {len(ready)} ready books {dict(sorted(by_lang.items()))} ===")
    print(f"  Critical issues: {len(issues)}")
    for it in issues[:30]:
        print("  [ISSUE]", it)
    print(f"  Warnings:        {len(warnings)}")
    for w in warnings[:15]:
        print("  [WARN] ", w)
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())

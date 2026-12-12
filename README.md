# Libri Perennes — Expanze katalogu (`de` / `pt` / `da`)

Reusable end-to-end publishing pipeline for the top 3 commercially highest-potential Apple Books markets (German `de` — DE/AT/CH, Portuguese `pt` — BR/PT, Danish `da` — DK; see `analyza-trhu/analyza-trhu.md`) published under unified imprint **Libri Perennes** on Apple Books (`jiujirka@seznam.cz`, provider `JiriVolf105181411221`, prefix `LP_`).

## Prerequisites

- **Working directory:** `cd /Users/jirivolfy/Documents/volfEditions.com/books-ownership/8-expanze-katalogu`
- **Python 3** (system `python3`) for `katalog.py`, `stahni.py`, `epub_builder.py`, `balicky.py`
- **Pillow venv** for `obalky.py`:
  `/Users/jirivolfy/Documents/volfEditions.com/books-ownership/3-obalka/.venv/bin/python`
- **EPUBCheck 5.4.0** (used by `epub_builder.py --check`)
- **Apple Transporter** (`/Applications/Transporter.app/Contents/itms/bin/iTMSTransporter`) with app-specific password stored in macOS Keychain under service `volf-itms-jiujirka`:
  ```zsh
  security add-generic-password -U -s volf-itms-jiujirka -a jiujirka@seznam.cz -w
  ```

## Directory Layout

| Path | Purpose |
| --- | --- |
| `trhy.toml` | Market config (currencies, pricing tiers, blocked territories, BISAC, localization) |
| `data/katalog.json` | Master catalog (360 discovered titles across `de`, `pt`, `da`) |
| `data/konkurence.json` | Apple Books competition & price-check cache |
| `data/epubcheck.tsv` | EPUBCheck 5.4.0 validation log |
| `zdroje/<slug>.json` | Cleaned public-domain source texts |
| `redakce/<slug>.json` | Editorial apparatus (intro, afterword, bio, chronology, reading guide, blurb) |
| `obalky/<slug>.jpg` | Generated 1600×2400 RGB JPEG covers |
| `epuby/<slug>.epub` | Validated EPUB 3.0 files |
| `balicky/<VENDOR_ID>.itmsp` | Apple Books Book Package 5.2 bundles |
| `logy/` | Transporter `verify` / `upload` / `status` logs and `.tsv` summaries |

---

## End-to-End Pipeline (Scaling from 6 to 250–350 Books)

Every Python script supports `--trh {de,pt,da}`, `--slugs ...`, and `--limit N`, so you can scale market-by-market or run the full catalog at once.

### 1. Catalog Discovery & Competition Check (`katalog.py`)

Discover, deduplicate, and verify public-domain status (author death ≤ 1955):

```zsh
# Full catalog (default: 120 titles per market across de, pt, da -> 360 titles)
python3 katalog.py discover --trhy de pt da --cil 120

# Check Apple Books competition & suggested price tiers (incremental; skips cached entries)
python3 katalog.py konkurence --trh de
python3 katalog.py konkurence --trh pt
python3 katalog.py konkurence --trh da
# Or in batches: python3 katalog.py konkurence --limit 50

# View catalog status table
python3 katalog.py stav
```

### 2. Download & Clean Source Texts (`stahni.py`)

Downloads and cleans public-domain texts into `zdroje/<slug>.json` (skips already downloaded files unless `--force` is passed):

```zsh
# Single market
python3 stahni.py --trh da

# Entire catalog (all 3 markets)
python3 stahni.py
```

*(Optional / Recommended)* Add localized editorial apparatus in `redakce/<slug>.json` before steps 4–5 so each book includes introduction, afterword, author portrait, chronology, reading guide, and store blurb.

### 3. Covers: `obalky_lp` (new books from 11. 12. 2026)

Every new book gets an original pen-and-ink drawing on the standard Libri Perennes cover (dark cloth, gold frame, author at the top, light drawing in the middle, title below). Everything is plain Python (Pillow, numpy, google-genai) with no HTML or browser. Settings live in `obalky_lp/nastaveni.py`. Fonts (SIL OFL) are in `obalky_lp/pisma/`.

```zsh
PY=../3-obalka/.venv/bin/python
$PY -m obalky_lp stav                 # what is missing; budget used and left
$PY -m obalky_lp kresli --nanecisto   # free dry run
$PY -m obalky_lp kresli               # paid Gemini batch, 1 attempt per book, cap 600 images since 8. 12. (shared with agent C)
$PY -m obalky_lp nahled               # review sheets → obalky-podklady/nahledy/; Claude writes verdicts to obalky-podklady/kontrola.jsonl
$PY -m obalky_lp schval               # ok → kresby-lp/<slug>.png
$PY -m obalky_lp sazej                # → obalky/<slug>.jpg (read by epub_builder.py and balicky.py)
$PY -m obalky_lp nahled --obalky      # review sheets of finished covers
```

Motifs are written by Claude in session (`obalky-podklady/MOTIVY-BRIEF.md` → `motivy.jsonl`). To override a title, author, subtitle or palette on one cover, add a `[slug]` section to `obalky-podklady/upravy-obalek.toml`.

### 3b. Older covers (`obalky.py`, HTML + Playwright; books uploaded before 11. 12. 2026)

Generates 1600×2400 RGB JPEG covers (`obalky/<slug>.jpg`). Automatically uses Illustrated Plate Mode if `ilustrace/<slug>.jpg` or `.png` exists, otherwise Typographic Nordic Edition. Requires the `3-obalka` venv:

```zsh
COVER_PY="/Users/jirivolfy/Documents/volfEditions.com/books-ownership/3-obalka/.venv/bin/python"

# Single market
"$COVER_PY" obalky.py --trh da

# Entire catalog
"$COVER_PY" obalky.py
```

### 4. Build EPUB 3.0 & Validate with EPUBCheck 5.4.0 (`epub_builder.py`)

Builds Apple-Books-compliant EPUB 3.0 files (`epuby/<slug>.epub`) and validates every file with EPUBCheck 5.4.0 (`--check` is on by default; results logged to `data/epubcheck.tsv`):

```zsh
# Single market
python3 epub_builder.py --trh da --check

# Entire catalog
python3 epub_builder.py --check
```

Use `--force` to rebuild existing EPUBs after updating `redakce/<slug>.json` or covers.

### 5. Build Apple Books `.itmsp` Packages (`balicky.py`)

Packages validated EPUBs, covers, and Book Package 5.2 `metadata.xml` (with localized descriptions, price tiers, and territory blocks) into `balicky/<VENDOR_ID>.itmsp`:

```zsh
# Single market
python3 balicky.py --trh da

# Entire catalog
python3 balicky.py
```

### 6. Verify & Upload via Apple Transporter (`nahraj.sh`)

> **From 12. 12. 2026 new books are uploaded only through the GitHub Actions queue** (`4.5-automatize-nahravani-knih/gh-upload`, section B2 of its README). The source is `4.5-automatize-nahravani-knih/fronta-expanze-lp.tsv` and the account is jiujirka. Locally, use only `verify`. **Never** run `./nahraj.sh upload` without arguments: it would upload the queued books a second time. Exceptions are takedowns and metadata updates of books that are already live.

Always run `verify` before `upload`. Concurrency is hard-capped at `PARALEL=2` Transporter instances. Successful uploads are recorded in `logy/upload.tsv` and automatically skipped on re-runs.

```zsh
# Verify a single package (smoke test)
./nahraj.sh verify LP_DE_0002 LP_PT_0001 LP_DA_0001

# Verify all built packages in balicky/
./nahraj.sh verify

# Upload specific vendor IDs or all packages in balicky/
./nahraj.sh upload NP_DA_0001 NP_DA_0002
./nahraj.sh upload

# Check Apple processing status (writes logy/status.xml)
./nahraj.sh status
```

---

## Verified Smoke-Test Set (6 Books)

The full pipeline has been verified end-to-end (covers, EPUBCheck 5.4.0 with 0 errors/0 warnings, `.itmsp` packaging, and live Transporter `verify` on `NP_DA_0001`) on:

```zsh
SLUGS=(
  jacobsen-fru-marie-grubbe
  bang-ved-vejen
  strindberg-froken-julie
  lagerlof-herr-arnes-penningar
  ibsen-et-dukkehjem
  hamsun-sult
)

/Users/jirivolfy/Documents/volfEditions.com/books-ownership/3-obalka/.venv/bin/python obalky.py --slugs "${SLUGS[@]}"
python3 epub_builder.py --slugs "${SLUGS[@]}" --check
python3 balicky.py --slugs "${SLUGS[@]}"
./nahraj.sh verify NP_DA_0001
```

"""Reusable resumable batch editorial orchestrator for Libri Perennes (DE / PT / DA).

Run via `run_workflow(ScriptPath=..., Args={"wave_size": 60, "batch_size": 5})`.
Writes native-language `redakce/<slug>.json` for all downloaded OK books missing editorial files.
STRICT: ZERO external paid APIs.
"""
import json
from pathlib import Path

SYS = Path("/Users/jirivolfy/Documents/volfEditions.com/books-ownership/8-expanze-katalogu")
KATALOG = SYS / "data" / "katalog.json"
ZDROJE = SYS / "zdroje"
REDAKCE = SYS / "redakce"

wave_size = int(args.get("wave_size", 60)) if "args" in dir() and isinstance(args, dict) else 60
batch_size = int(args.get("batch_size", 5)) if "args" in dir() and isinstance(args, dict) else 5
trh_filter = args.get("trh") if "args" in dir() and isinstance(args, dict) else None

phase("1. Collect Downloaded OK Books Missing Editorial Apparatus")
kdata = json.loads(KATALOG.read_text(encoding="utf-8"))
books = kdata.get("books", kdata) if isinstance(kdata, dict) else kdata

todo = []
for b in books:
    if b.get("status") != "OK":
        continue
    if trh_filter and b.get("trh") != trh_filter:
        continue
    slug = b["slug"]
    src_p = ZDROJE / f"{slug}.json"
    red_p = REDAKCE / f"{slug}.json"
    if src_p.is_file() and not red_p.is_file():
        todo.append({
            "vendor_id": b["vendor_id"],
            "slug": slug,
            "trh": b["trh"],
            "author": b["author"],
            "title": b["title"],
            "author_death": b.get("author_death"),
            "pub_year": b.get("pub_year"),
            "word_count": b.get("word_count"),
            "src_path": str(src_p),
            "red_path": str(red_p),
        })

wave = todo[:wave_size]
log(f"Found {len(todo)} downloaded OK books missing redakce; processing wave of {len(wave)} in batches of {batch_size}.")

if not wave:
    print(json.dumps({"processed": 0, "remaining": 0, "ok": True}))
else:
    batches = [wave[i : i + batch_size] for i in range(0, len(wave), batch_size)]

    phase(f"2. Parallel Native Editorial Generation ({len(batches)} batches × ~{batch_size} books)")

    LANG_META = {
        "de": ("German (Deutsch)", "Mit Einleitung, Autorenporträt und Nachwort"),
        "pt": ("Portuguese (Português)", "Com introdução, retrato do autor e posfácio"),
        "da": ("Danish (Dansk)", "Med indledning, forfatterportræt og efterskrift"),
        "nl": ("Dutch (Nederlands)", "Met inleiding, auteursportret en nawoord"),
        "es": ("Spanish (Español)", "Con introducción, retrato del autor y epílogo"),
    }

    async def run_batch(idx_batch):
        idx, items = idx_batch
        item_desc = "\n".join(
            f"- `{it['slug']}` ({it['trh']}) | {it['author']} (†{it.get('author_death')}) — {it['title']} | src: `{it['src_path']}` -> save to: `{it['red_path']}`"
            for it in items
        )
        prompt = f"""You are a Senior Literary Editor for **Libri Perennes**. Write authentic, publication-grade native-language editorial apparatus JSON files for these {len(items)} public-domain books:

{item_desc}

STRICT RULES:
- ZERO external paid APIs. Write all text yourself in fluent, idiomatic native language (`de` = German, `pt` = Portuguese, `da` = Danish, `nl` = Dutch, `es` = Spanish).
- For EACH book:
  1. Peek quickly at the chapter titles and first ~600 chars of its `src_path` JSON (using one python snippet for all {len(items)} books) so your commentary is accurate.
  2. Save valid UTF-8 JSON to `red_path` with these EXACT keys:
     - `slug`, `lang` (`"de"|"pt"|"da"|"nl"|"es"`), `subtitle` (`de`: `"Mit Einleitung, Autorenporträt und Nachwort"`, `pt`: `"Com introdução, retrato do autor e posfácio"`, `da`: `"Med indledning, forfatterportræt og efterskrift"`, `nl`: `"Met inleiding, auteursportret en nawoord"`, `es`: `"Con introducción, retrato del autor y epílogo"`)
     - `store_description` (140–200 words Apple Books blurb in native language; mention **Libri Perennes** naturally; NEVER mention "Volf", "public domain", "gemeinfrei", "domínio público", "offentlig ejendom", "publiek domein", or "dominio público"!)
     - `description` (identical copy of `store_description`)
     - `indledning` (4 rich paragraphs), `om_forfatteren` (4 rich paragraphs), `efterskrift` (4 rich paragraphs)
     - `tidslinje` (7–8 `{{"year": "...", "event": "..."}}` milestones)
     - `laesevejledning` (`{{"intro": "...", "questions": [5 questions], "ordliste": [6 {{"term": "...", "definition": "..."}}]}}`)
  3. Verify all {len(items)} saved JSON files parse cleanly with `json.loads`, have total word count >= 900 words, and contain ZERO forbidden words in `store_description`.

CRITICAL: You MUST finish by calling the `finish` tool with `{{"batch": {idx}, "written": [<slugs>]}}`!"""
        schema = {
            "type": "object",
            "properties": {
                "batch": {"type": "integer"},
                "written": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["batch", "written"],
        }
        last_err = ""
        for mdl in ("flash", "inherit", "pro"):
            try:
                return await agent(
                    prompt,
                    schema=schema,
                    role=f"Editorial Batch #{idx + 1} ({len(items)} books, {mdl})",
                    model=mdl,
                )
            except Exception as exc:
                last_err = str(exc)
                log(f"[WARN] Batch #{idx + 1} failed on model={mdl} ({str(exc)[:140]}); trying next tier...")
        return {"batch": idx, "written": [], "error": last_err}

    results = await parallel(list(enumerate(batches)), run_batch)
    total_written = sum(len(r["written"]) for r in results)
    log(f"Wave complete: wrote {total_written}/{len(wave)} editorial files. Remaining: {len(todo) - total_written}.")
    print(json.dumps({"processed": total_written, "remaining": max(0, len(todo) - total_written), "batches": len(batches), "ok": True}, ensure_ascii=False, indent=2))

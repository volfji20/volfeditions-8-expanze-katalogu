#!/usr/bin/env python3
"""Quantitative Commercial Potential Model across all 24 Apple Books storefronts (21 language blocs)."""
import json
import math
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path("/Users/jirivolfy/Documents/volfEditions.com/books-ownership/8-expanze-katalogu/analyza-trhu")

BLOC_MAP = {
    "en": ("English (US/UK/CA/AU/NZ/IE)", ["en_us"]),
    "es": ("Spanish (ES + MX & 15 LatAm)", ["es_es", "es_mx"]),
    "pt": ("Portuguese (BR + PT)", ["pt_br", "pt_pt"]),
    "fr": ("French (FR/CA-QC/CH/BE/LU)", ["fr_fr"]),
    "de": ("German (DE/AT + CH)", ["de_de", "de_ch"]),
    "nl": ("Dutch (NL + Flanders BE)", ["nl_nl"]),
    "it": ("Italian (IT/CH)", ["it_it"]),
    "pl": ("Polish (PL)", ["pl_pl"]),
    "hu": ("Hungarian (HU)", ["hu_hu"]),
    "da": ("Danish (DK)", ["da_dk"]),
    "sv": ("Swedish (SE)", ["sv_se"]),
    "nb": ("Norwegian (NO)", ["nb_no"]),
    "fi": ("Finnish (FI)", ["fi_fi"]),
    "ro": ("Romanian (RO — domácí klasika)", ["ro_ro"]),
    "el": ("Greek (GR/CY — domácí klasika)", ["el_gr"]),
    "bg": ("Bulgarian (BG)", ["bg_bg"]),
    "sl": ("Slovenian (SI)", ["sl_si"]),
    "et": ("Estonian (EE)", ["et_ee"]),
    "lv": ("Latvian (LV)", ["lv_lv"]),
    "lt": ("Lithuanian (LT)", ["lt_lt"]),
    "ja": ("Japanese (JP)", ["ja_jp"]),
}


def load_scans() -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    macro_raw = json.loads((OUT_DIR / "macro.json").read_text(encoding="utf-8"))
    macro = {m["code"]: m for m in macro_raw["markets"]}

    tier1: dict[str, dict] = {}
    for fn, key in [
        ("scan_big_global.json", "markets"),
        ("scan_nordic_east_south.json", "summary"),
        ("scan_remaining.json", "markets"),
    ]:
        p = OUT_DIR / fn
        if not p.exists():
            continue
        raw = json.loads(p.read_text(encoding="utf-8"))
        for m in raw.get(key, []):
            code = m["code"]
            # Prefer non-zero scans (scan_remaining overrides failed fr_fr and el_gr)
            if code not in tier1 or m.get("avg_editions_per_title", 0) > 0 or fn == "scan_remaining.json":
                tier1[code] = m

    tier2: dict[str, dict] = {}
    t2_path = OUT_DIR / "scan_tier2.json"
    if t2_path.exists():
        raw2 = json.loads(t2_path.read_text(encoding="utf-8"))
        for m in raw2.get("markets", []):
            tier2[m["code"]] = m

    return macro, tier1, tier2


def headroom_factor(existing_books: int) -> float:
    if existing_books < 30:
        return 1.00
    if existing_books < 80:
        return 0.85
    if existing_books < 200:
        return 0.60
    return 0.35


def main() -> None:
    macro, tier1, tier2 = load_scans()

    # Check completeness
    missing = [c for c in macro if c not in tier1]
    if missing:
        print(f"WARNING: missing Tier-1 scans for {missing}")

    blocs = []
    for lang, (bloc_name, codes) in BLOC_MAP.items():
        m_list = [macro[c] for c in codes if c in macro]
        t1_list = [tier1[c] for c in codes if c in tier1]
        t2_list = [tier2[c] for c in codes if c in tier2]

        # Demand aggregation across multi-country storefronts (1 EPUB sells in all storefronts of that language!)
        pop_m = round(sum(m["population_m"] for m in m_list), 1)
        buyers_m = round(sum(m["est_ios_ebook_buyers_m"] for m in m_list), 3)
        # Buyer-weighted GDP PPP
        if buyers_m > 0:
            gdp_ppp = round(sum(m["gdp_ppp_eu100"] * m["est_ios_ebook_buyers_m"] for m in m_list) / buyers_m, 1)
        else:
            gdp_ppp = round(sum(m["gdp_ppp_eu100"] for m in m_list) / len(m_list), 1)

        # Shared language catalog count (max across storefronts of same language, not double-counted!)
        existing_books = max(m["our_existing_books"] for m in m_list)
        pd_richness = max(m.get("pd_source_richness", 3) for m in m_list)

        # Buyer-weighted Tier-1 metrics
        def wavg(items: list[dict], field: str) -> float:
            vals = [(it.get(field, 0.0), macro[it["code"]]["est_ios_ebook_buyers_m"]) for it in items if it["code"] in macro]
            tot_w = sum(w for _, w in vals)
            if tot_w <= 0:
                return round(sum(v for v, _ in vals) / max(len(vals), 1), 2)
            return round(sum(v * w for v, w in vals) / tot_w, 2)

        t1_avg_ed = wavg(t1_list, "avg_editions_per_title")
        t1_free_pct = wavg(t1_list, "free_block_pct")
        t1_med_eur = wavg(t1_list, "paid_median_eur")
        t1_q25_eur = wavg(t1_list, "paid_q25_eur")
        t1_total_ratings = sum(it.get("total_ratings_sum", 0) for it in t1_list)
        t1_paid_ratings = sum(it.get("paid_ratings_sum", 0) for it in t1_list)
        t1_zero_ed = round(sum(it.get("titles_with_zero_editions", 0) for it in t1_list) / max(len(t1_list), 1), 1)

        if t2_list:
            t2_avg_ed = wavg(t2_list, "avg_editions_per_title")
            t2_free_pct = wavg(t2_list, "free_block_pct")
            t2_med_eur = wavg(t2_list, "paid_median_eur")
            t2_paid_ratings = sum(it.get("paid_ratings_sum", 0) for it in t2_list)
        else:
            t2_avg_ed = None
            t2_free_pct = None
            t2_med_eur = None
            t2_paid_ratings = None

        # Effective catalog metrics (for a Top 200-400 catalog, Tier-2 reflects #30-#250 much better than Top-10 icons!)
        eff_free_pct = t2_free_pct if t2_free_pct is not None else t1_free_pct
        eff_avg_ed = t2_avg_ed if t2_avg_ed is not None else t1_avg_ed
        eff_med_eur = t2_med_eur if (t2_med_eur is not None and t2_med_eur > 0) else t1_med_eur
        eff_paid_ratings = t1_paid_ratings + (t2_paid_ratings or 0)

        # Realistic achievable price in EUR (floor 0.49 if store has paid books, else small default 1.49 for empty EU stores)
        if eff_med_eur > 0:
            achievable_eur = max(0.49, round(eff_med_eur * 0.85, 2))
        else:
            achievable_eur = 1.49 if gdp_ppp >= 70 else 0.99

        # Winnability: free-competitor blockage + organic competition density
        # Cap free penalty at 0.08 floor so 100%-free-in-sample doesn't zero out completely if long-tail exists
        free_open = max(0.08, 1.0 - (eff_free_pct / 100.0))
        comp_factor = 1.0 / (1.0 + eff_avg_ed / 10.0)
        winnability = round(free_open * comp_factor, 4)

        # Headroom & PD source readiness
        headroom = headroom_factor(existing_books)
        pd_factor = 0.75 + 0.05 * pd_richness  # 0.80 to 1.00

        # Purchasing power & observed paid ratings proof-of-demand multiplier
        ppp_mult = (gdp_ppp / 100.0) ** 0.35
        ratings_mult = 1.0 + 0.18 * math.log1p(eff_paid_ratings)

        # Model A: Balanced Expected Revenue (Demand ** 0.55 × Price × Winnability × Headroom)
        raw_a = (max(buyers_m, 0.02) ** 0.55) * ppp_mult * ratings_mult * (achievable_eur ** 0.85) * winnability * headroom * pd_factor

        # Model B: Volume-First / Big Market (Demand ** 0.75 × Ratings × Price ** 0.6 × Winnability × Headroom)
        raw_b = (max(buyers_m, 0.02) ** 0.75) * ppp_mult * (1.0 + 0.25 * math.log1p(eff_paid_ratings)) * (achievable_eur ** 0.60) * winnability * headroom * pd_factor

        # Model C: Margin & Blue-Ocean (Price ** 1.15 × Winnability ** 1.3 × Demand ** 0.35 × Headroom)
        raw_c = (max(buyers_m, 0.02) ** 0.35) * ppp_mult * (achievable_eur ** 1.15) * (winnability ** 1.30) * headroom * pd_factor

        blocs.append({
            "lang": lang,
            "bloc_name": bloc_name,
            "storefronts": codes,
            "population_m": pop_m,
            "est_ios_buyers_m": buyers_m,
            "gdp_ppp_eu100": gdp_ppp,
            "our_existing_books": existing_books,
            "pd_source_richness": pd_richness,
            "t1_avg_editions": t1_avg_ed,
            "t1_free_block_pct": t1_free_pct,
            "t1_paid_median_eur": t1_med_eur,
            "t1_paid_q25_eur": t1_q25_eur,
            "t1_zero_editions_avg": t1_zero_ed,
            "t1_total_ratings": t1_total_ratings,
            "t1_paid_ratings": t1_paid_ratings,
            "t2_avg_editions": t2_avg_ed,
            "t2_free_block_pct": t2_free_pct,
            "t2_paid_median_eur": t2_med_eur,
            "t2_paid_ratings": t2_paid_ratings,
            "eff_free_block_pct": eff_free_pct,
            "eff_avg_editions": eff_avg_ed,
            "eff_paid_median_eur": eff_med_eur,
            "achievable_eur": achievable_eur,
            "eff_paid_ratings": eff_paid_ratings,
            "winnability": winnability,
            "headroom": headroom,
            "raw_a": raw_a,
            "raw_b": raw_b,
            "raw_c": raw_c,
        })

    # Normalize scores 0..100
    max_a = max(b["raw_a"] for b in blocs) or 1.0
    max_b = max(b["raw_b"] for b in blocs) or 1.0
    max_c = max(b["raw_c"] for b in blocs) or 1.0
    for b in blocs:
        b["score_balanced"] = round(100.0 * b["raw_a"] / max_a, 1)
        b["score_volume"] = round(100.0 * b["raw_b"] / max_b, 1)
        b["score_margin"] = round(100.0 * b["raw_c"] / max_c, 1)

    blocs.sort(key=lambda x: x["score_balanced"], reverse=True)
    for i, b in enumerate(blocs, 1):
        b["rank"] = i

    # Save ranking.json
    ranking_out = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_storefronts_scanned": len(tier1),
        "total_tier2_scanned": len(tier2),
        "blocs": blocs,
        "storefronts_tier1": tier1,
        "storefronts_tier2": tier2,
    }
    (OUT_DIR / "ranking.json").write_text(json.dumps(ranking_out, ensure_ascii=False, indent=2), encoding="utf-8")

    # Print clean summary table to stdout
    print("\n=== 21 LANGUAGE BLOCS RANKED BY BALANCED EXPECTED REVENUE (MODEL A) ===")
    print(f"{'#':>2} {'Lang':<4} {'Bloc':<34} {'BuyersM':>7} {'Med€':>5} {'T1Fr%':>5} {'T2Fr%':>5} {'Ed':>5} {'PaidR':>6} {'Exist':>5} | {'ModA':>5} {'ModB':>5} {'ModC':>5}")
    for b in blocs:
        t2f = f"{b['t2_free_block_pct']:5.0f}" if b["t2_free_block_pct"] is not None else "    -"
        print(
            f"{b['rank']:>2} {b['lang']:<4} {b['bloc_name'][:34]:<34} {b['est_ios_buyers_m']:>7.2f} "
            f"{b['eff_paid_median_eur']:>5.2f} {b['t1_free_block_pct']:>5.0f} {t2f} "
            f"{b['eff_avg_editions']:>5.1f} {b['eff_paid_ratings']:>6d} {b['our_existing_books']:>5d} | "
            f"{b['score_balanced']:>5.1f} {b['score_volume']:>5.1f} {b['score_margin']:>5.1f}"
        )

    # Also print Top 5 by Model B and Model C
    print("\nTop 5 Model B (Volume-First):", [(b["lang"], b["score_volume"]) for b in sorted(blocs, key=lambda x: x["score_volume"], reverse=True)[:5]])
    print("Top 5 Model C (Margin/Blue-Ocean):", [(b["lang"], b["score_margin"]) for b in sorted(blocs, key=lambda x: x["score_margin"], reverse=True)[:5]])


if __name__ == "__main__":
    main()

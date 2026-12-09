#!/usr/bin/env python3
"""Tier-2 Depth Check (rank #30-#250 classics) on top big-market contenders + Nordic benchmarks.

Tests 10 well-known second-tier public domain classics (NOT the #1 global icon) in each
contender market so we accurately measure free-competitor blockage and competition density
for a Top 200-400 catalog!
"""
import json
import statistics as st
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path("/Users/jirivolfy/Documents/volfEditions.com/books-ownership/8-expanze-katalogu/analyza-trhu")
OUT_PATH = OUT_DIR / "scan_tier2.json"

FX_TO_EUR = {
    "USD": 0.92, "EUR": 1.0, "CHF": 1.06, "GBP": 1.18,
    "DKK": 0.134, "SEK": 0.088, "NOK": 0.085, "PLN": 0.235,
    "HUF": 0.0025, "RON": 0.20, "MXN": 0.048, "BRL": 0.165,
    "JPY": 0.0061, "BGN": 0.51,
}

TIER2_MARKETS = [
    ("nl_nl", "NL", "nl", "Dutch (NL/BE) — Tier 2", [
        ("Marcellus Emants", "Een nagelaten bekentenis"),
        ("Frederik van Eeden", "Van de koele meren des doods"),
        ("Louis Couperus", "Van oude menschen"),
        ("Multatuli", "Woutertje Pieterse"),
        ("Carry van Bruggen", "Eva"),
        ("Stijn Streuvels", "De vlaschaard"),
        ("Cyriel Buysse", "Het recht van de sterkste"),
        ("Jacob van Lennep", "Ferdinand Huyck"),
        ("Bosboom-Toussaint", "Majoor Frans"),
        ("Herman Gorter", "Mei"),
    ]),
    ("fr_fr", "FR", "fr", "French (FR/CA/CH/BE/LU) — Tier 2", [
        ("Émile Zola", "La Bête humaine"),
        ("Émile Zola", "L'Assommoir"),
        ("Honoré de Balzac", "Illusions perdues"),
        ("Guy de Maupassant", "Pierre et Jean"),
        ("George Sand", "La Mare au diable"),
        ("Barbey d'Aurevilly", "Les Diaboliques"),
        ("Villiers de l'Isle-Adam", "L'Ève future"),
        ("Eugène Fromentin", "Dominique"),
        ("Alphonse Daudet", "Tartarin de Tarascon"),
        ("Octave Mirbeau", "Le Journal d'une femme de chambre"),
    ]),
    ("es_es", "ES", "es", "Spanish (ES) — Tier 2", [
        ("Benito Pérez Galdós", "Misericordia"),
        ("Benito Pérez Galdós", "Doña Perfecta"),
        ("Benito Pérez Galdós", "Trafalgar"),
        ("Pío Baroja", "Zalacaín el aventurero"),
        ("Valle-Inclán", "Sonata de otoño"),
        ("Emilia Pardo Bazán", "La madre naturaleza"),
        ("Juan Valera", "Juanita la Larga"),
        ("Pedro Antonio de Alarcón", "El sombrero de tres picos"),
        ("José María de Pereda", "Peñas arriba"),
        ("Armando Palacio Valdés", "La hermana San Sulpicio"),
    ]),
    ("es_mx", "MX", "es", "Spanish LatAm (MX) — Tier 2", [
        ("Benito Pérez Galdós", "Misericordia"),
        ("Benito Pérez Galdós", "Doña Perfecta"),
        ("Mariano Azuela", "Los de abajo"),
        ("Ricardo Palma", "Tradiciones peruanas"),
        ("Horacio Quiroga", "Anaconda"),
        ("José Mármol", "Amalia"),
        ("Ignacio Manuel Altamirano", "Clemencia"),
        ("Manuel Payno", "Los bandidos de Río Frío"),
        ("José Eustasio Rivera", "La vorágine"),
        ("Federico Gamboa", "Santa"),
    ]),
    ("pt_br", "BR", "pt", "Portuguese Brazil (BR) — Tier 2", [
        ("Machado de Assis", "Quincas Borba"),
        ("Machado de Assis", "Esaú e Jacó"),
        ("Lima Barreto", "Clara dos Anjos"),
        ("Eça de Queirós", "A Ilustre Casa de Ramires"),
        ("Eça de Queirós", "A Cidade e as Serras"),
        ("Camilo Castelo Branco", "A Queda dum Anjo"),
        ("Júlio Dinis", "Uma Família Inglesa"),
        ("Aluísio Azevedo", "Casa de Pensão"),
        ("Graça Aranha", "Canaã"),
        ("Visconde de Taunay", "Inocência"),
    ]),
    ("pt_pt", "PT", "pt", "Portuguese Portugal (PT) — Tier 2", [
        ("Eça de Queirós", "A Ilustre Casa de Ramires"),
        ("Eça de Queirós", "A Cidade e as Serras"),
        ("Eça de Queirós", "A Relíquia"),
        ("Camilo Castelo Branco", "A Queda dum Anjo"),
        ("Camilo Castelo Branco", "Novelas do Minho"),
        ("Júlio Dinis", "Uma Família Inglesa"),
        ("Júlio Dinis", "A Morgadinha dos Canaviais"),
        ("Alexandre Herculano", "Eurico, o Presbítero"),
        ("Almeida Garrett", "Frei Luís de Sousa"),
        ("Raul Brandão", "Húmus"),
    ]),
    ("de_de", "DE", "de", "German DE/AT — Tier 2", [
        ("Theodor Fontane", "Der Stechlin"),
        ("Theodor Fontane", "Irrungen, Wirrungen"),
        ("Adalbert Stifter", "Der Nachsommer"),
        ("Wilhelm Raabe", "Die Chronik der Sperlingsgasse"),
        ("Theodor Storm", "Pole Poppenspäler"),
        ("Conrad Ferdinand Meyer", "Jürg Jenatsch"),
        ("Gottfried Keller", "Die Leute von Seldwyla"),
        ("Marie von Ebner-Eschenbach", "Das Gemeindekind"),
        ("Arthur Schnitzler", "Leutnant Gustl"),
        ("Joseph Roth", "Radetzkymarsch"),
    ]),
    ("de_ch", "CH", "de", "German Switzerland (CH) — Tier 2", [
        ("Theodor Fontane", "Der Stechlin"),
        ("Adalbert Stifter", "Der Nachsommer"),
        ("Wilhelm Raabe", "Die Chronik der Sperlingsgasse"),
        ("Conrad Ferdinand Meyer", "Jürg Jenatsch"),
        ("Gottfried Keller", "Die Leute von Seldwyla"),
        ("Jeremias Gotthelf", "Uli der Knecht"),
        ("Robert Walser", "Jakob von Gunten"),
        ("Arthur Schnitzler", "Leutnant Gustl"),
        ("Joseph Roth", "Radetzkymarsch"),
        ("Marie von Ebner-Eschenbach", "Das Gemeindekind"),
    ]),
    ("en_us", "US", "en", "English (US) — Tier 2", [
        ("Anthony Trollope", "The Way We Live Now"),
        ("George Gissing", "New Grub Street"),
        ("Wilkie Collins", "Armadale"),
        ("Elizabeth Gaskell", "Wives and Daughters"),
        ("Arnold Bennett", "The Old Wives' Tale"),
        ("Edith Wharton", "The Custom of the Country"),
        ("Theodore Dreiser", "Sister Carrie"),
        ("Sherwood Anderson", "Winesburg, Ohio"),
        ("Joseph Conrad", "Nostromo"),
        ("Thomas Hardy", "The Mayor of Casterbridge"),
    ]),
    ("hu_hu", "HU", "hu", "Hungarian (HU) — Tier 2", [
        ("Jókai Mór", "Fekete gyémántok"),
        ("Jókai Mór", "Egy magyar nábob"),
        ("Mikszáth Kálmán", "Különös házasság"),
        ("Mikszáth Kálmán", "Beszterce ostroma"),
        ("Móricz Zsigmond", "Rokonok"),
        ("Móricz Zsigmond", "Légy jó mindhalálig"),
        ("Kosztolányi Dezső", "Pacsirta"),
        ("Kosztolányi Dezső", "Aranysárkány"),
        ("Krúdy Gyula", "A vörös postakocsi"),
        ("Gárdonyi Géza", "A láthatatlan ember"),
    ]),
    ("da_dk", "DK", "da", "Danish (DK) — Tier 2", [
        ("Steen Steensen Blicher", "Brudstykker af en Landsbydegns Dagbog"),
        ("Steen Steensen Blicher", "Hosekræmmeren"),
        ("Henrik Pontoppidan", "Det forjættede Land"),
        ("Henrik Pontoppidan", "Nattevagt"),
        ("Herman Bang", "Tine"),
        ("Herman Bang", "Stuk"),
        ("Jeppe Aakjær", "Vredens Børn"),
        ("Gustav Wied", "Livsens Ondskab"),
        ("Martin Andersen Nexø", "Pelle Erobreren"),
        ("Meïr Aron Goldschmidt", "En Jøde"),
    ]),
    ("nb_no", "NO", "nb", "Norwegian (NO) — Tier 2", [
        ("Henrik Ibsen", "Vildanden"),
        ("Henrik Ibsen", "Hedda Gabler"),
        ("Knut Hamsun", "Victoria"),
        ("Knut Hamsun", "Mysterier"),
        ("Alexander Kielland", "Skipper Worse"),
        ("Jonas Lie", "Kommandørens Døtre"),
        ("Amalie Skram", "Constance Ring"),
        ("Arne Garborg", "Fred"),
        ("Bjørnstjerne Bjørnson", "En glad Gut"),
        ("Camilla Collett", "Amtmandens Døtre"),
    ]),
]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").lower()
    return "".join(c for c in s if not unicodedata.combining(c))


def query_itunes(term: str, country: str) -> list[dict]:
    url = "https://itunes.apple.com/search?" + urllib.parse.urlencode({
        "term": term,
        "country": country.lower(),
        "media": "ebook",
        "limit": 50,
    })
    backoffs = [15, 30, 60, 60]
    for attempt in range(len(backoffs) + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8")).get("results", [])
        except urllib.error.HTTPError as e:
            if attempt < len(backoffs):
                wait = backoffs[attempt]
                print(f"  [WARN] HTTP {e.code} for {country}/{term!r}, backing off {wait}s...", file=sys.stderr, flush=True)
                time.sleep(wait)
            else:
                return []
        except Exception as e:
            if attempt < len(backoffs):
                time.sleep(backoffs[attempt])
            else:
                return []
    return []


def match_item(item: dict, author: str, title: str) -> bool:
    tn = norm(item.get("trackName", ""))
    an = norm(item.get("artistName", ""))
    a_parts = [p for p in norm(author).replace("-", " ").split() if len(p) >= 2]
    t_words = [w for w in norm(title).replace("-", " ").replace("'", " ").replace(",", " ").split() if len(w) >= 3]
    a_hit = any(p[:4] in an for p in a_parts) if a_parts else True
    if not t_words:
        t_hit = norm(title) in tn
    else:
        key_words = sorted(t_words, key=len, reverse=True)[:2]
        t_hit = any(w in tn for w in key_words)
    return a_hit and t_hit


def scan_market(code: str, country: str, lang: str, name: str, works: list[tuple[str, str]]) -> dict:
    total_editions = 0
    titles_with_free = 0
    titles_with_zero = 0
    paid_eur = []
    paid_local = []
    currency = "EUR"
    total_ratings = 0
    paid_ratings = 0
    details = []

    for author, title in works:
        term = f"{title} {author.split()[0]}" if lang == "hu" else f"{title} {author.split()[-1]}"
        results = query_itunes(term, country)
        matched = [r for r in results if match_item(r, author, title)]
        time.sleep(1.2)

        ed_cnt = len(matched)
        total_editions += ed_cnt
        if ed_cnt == 0:
            titles_with_zero += 1

        has_free = False
        t_ratings = 0
        t_paid_ratings = 0
        for r in matched:
            p = r.get("price")
            c = r.get("currency") or currency
            rc = int(r.get("userRatingCount") or 0)
            t_ratings += rc
            if p is None:
                continue
            currency = c
            if p == 0:
                has_free = True
            else:
                paid_local.append(float(p))
                paid_eur.append(float(p) * FX_TO_EUR.get(c, 1.0))
                t_paid_ratings += rc
        if has_free:
            titles_with_free += 1
        total_ratings += t_ratings
        paid_ratings += t_paid_ratings
        details.append({
            "author": author,
            "title": title,
            "editions": ed_cnt,
            "has_free": has_free,
            "ratings": t_ratings,
            "paid_ratings": t_paid_ratings,
        })

    if paid_eur:
        med_eur = round(st.median(paid_eur), 2)
        med_loc = round(st.median(paid_local), 2)
        if len(paid_eur) >= 4:
            qs = st.quantiles(paid_eur, n=4)
            q25_eur, q75_eur = round(qs[0], 2), round(qs[2], 2)
        else:
            q25_eur, q75_eur = round(min(paid_eur), 2), round(max(paid_eur), 2)
    else:
        med_eur = q25_eur = q75_eur = med_loc = 0.0

    return {
        "code": code,
        "country": country,
        "lang": lang,
        "name": name,
        "avg_editions_per_title": round(total_editions / len(works), 2),
        "titles_with_free": titles_with_free,
        "free_block_pct": round(100.0 * titles_with_free / len(works), 1),
        "titles_with_zero_editions": titles_with_zero,
        "paid_median_eur": med_eur,
        "paid_q25_eur": q25_eur,
        "paid_q75_eur": q75_eur,
        "paid_median_local": med_loc,
        "currency": currency,
        "total_ratings_sum": total_ratings,
        "avg_ratings_per_title": round(total_ratings / len(works), 2),
        "paid_ratings_sum": paid_ratings,
        "paid_editions_count": len(paid_eur),
        "details": details,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_PATH.exists():
        data = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        done = {m["code"]: m for m in data.get("markets", [])}
    else:
        done = {}

    for code, country, lang, name, works in TIER2_MARKETS:
        if code in done and done[code].get("avg_editions_per_title", 0) > 0:
            print(f"[SKIP] {code} already complete (avg_ed={done[code]['avg_editions_per_title']})", flush=True)
            continue

        print(f"[TIER2] {code} ({country}) — {name}...", flush=True)
        res = scan_market(code, country, lang, name, works)
        if res["avg_editions_per_title"] == 0:
            print(f"  [WARN] Tier2 {code} returned 0 editions! Waiting 60s and retrying...", file=sys.stderr, flush=True)
            time.sleep(60)
            res = scan_market(code, country, lang, name, works)

        done[code] = res
        payload = {
            "description": "Tier-2 depth check (rank #30-#250 classics) across 12 contender storefronts",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "fx_to_eur": FX_TO_EUR,
            "markets": [done[m[0]] for m in TIER2_MARKETS if m[0] in done],
        }
        OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"  -> {code}: avg_ed={res['avg_editions_per_title']}, free={res['free_block_pct']}%, "
            f"med=€{res['paid_median_eur']} ({res['paid_median_local']} {res['currency']}), "
            f"ratings={res['total_ratings_sum']} (paid={res['paid_ratings_sum']})",
            flush=True,
        )

    print("ALL 12 TIER-2 STOREFRONTS COMPLETE.", flush=True)


if __name__ == "__main__":
    main()

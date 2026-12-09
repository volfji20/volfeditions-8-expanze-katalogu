#!/usr/bin/env python3
"""Scan the 14 missing / rate-limited Apple Books storefronts with polite pacing and backoff."""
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
OUT_PATH = OUT_DIR / "scan_remaining.json"

FX_TO_EUR = {
    "USD": 0.92, "EUR": 1.0, "CHF": 1.06, "GBP": 1.18,
    "DKK": 0.134, "SEK": 0.088, "NOK": 0.085, "PLN": 0.235,
    "HUF": 0.0025, "RON": 0.20, "MXN": 0.048, "BRL": 0.165,
    "JPY": 0.0061, "BGN": 0.51,
}

MAJOR_STORES = {"fr_fr", "de_de", "de_ch", "nl_nl", "it_it", "pl_pl", "hu_hu", "ja_jp"}

MARKETS = [
    ("fr_fr", "FR", "fr", "French (FR/CA/CH/BE/LU)", [
        ("Victor Hugo", "Les Misérables"), ("Gustave Flaubert", "Madame Bovary"),
        ("Émile Zola", "Germinal"), ("Honoré de Balzac", "Le Père Goriot"),
        ("Stendhal", "Le Rouge et le Noir"), ("Guy de Maupassant", "Bel-Ami"),
        ("Alexandre Dumas", "Le Comte de Monte-Cristo"), ("Charles Baudelaire", "Les Fleurs du mal"),
        ("Marcel Proust", "Du côté de chez Swann"), ("Jules Verne", "Vingt mille lieues sous les mers"),
    ]),
    ("el_gr", "GR", "el", "Greek (GR/CY - native classics)", [
        ("Αλέξανδρος Παπαδιαμάντης", "Η Φόνισσα"), ("Κωνσταντίνος Καβάφης", "Ποιήματα"),
        ("Εμμανουήλ Ροΐδης", "Η Πάπισσα Ιωάννα"), ("Γεώργιος Βιζυηνός", "Το αμάρτημα της μητρός μου"),
        ("Ανδρέας Καρκαβίτσας", "Ο Ζητιάνος"), ("Κωστής Παλαμάς", "Ο Δωδεκάλογος του Γύφτου"),
        ("Διονύσιος Σολωμός", "Ύμνος εις την Ελευθερίαν"), ("Γρηγόριος Ξενόπουλος", "Στέλλα Βιολάντη"),
        ("Κωνσταντίνος Θεοτόκης", "Η τιμή και το χρήμα"), ("Όμηρος", "Οδύσσεια"),
    ]),
    ("de_de", "DE", "de", "German - DE/AT", [
        ("Johann Wolfgang von Goethe", "Faust"), ("Theodor Fontane", "Effi Briest"),
        ("Thomas Mann", "Buddenbrooks"), ("Franz Kafka", "Die Verwandlung"),
        ("Stefan Zweig", "Schachnovelle"), ("Arthur Schnitzler", "Traumnovelle"),
        ("Theodor Storm", "Der Schimmelreiter"), ("E. T. A. Hoffmann", "Der Sandmann"),
        ("Gottfried Keller", "Romeo und Julia auf dem Dorfe"), ("Heinrich von Kleist", "Michael Kohlhaas"),
    ]),
    ("de_ch", "CH", "de", "German - Switzerland (CH)", [
        ("Gottfried Keller", "Der grüne Heinrich"), ("Johanna Spyri", "Heidi"),
        ("Jeremias Gotthelf", "Die schwarze Spinne"), ("Conrad Ferdinand Meyer", "Das Amulett"),
        ("Johann Wolfgang von Goethe", "Faust"), ("Theodor Fontane", "Effi Briest"),
        ("Franz Kafka", "Der Prozess"), ("Stefan Zweig", "Schachnovelle"),
        ("Theodor Storm", "Der Schimmelreiter"), ("Robert Walser", "Der Gehülfe"),
    ]),
    ("nl_nl", "NL", "nl", "Dutch (NL/BE)", [
        ("Multatuli", "Max Havelaar"), ("Louis Couperus", "Eline Vere"),
        ("Louis Couperus", "De stille kracht"), ("Frederik van Eeden", "De kleine Johannes"),
        ("Nescio", "De uitvreter"), ("Hildebrand", "Camera Obscura"),
        ("Hendrik Conscience", "De Leeuw van Vlaanderen"), ("Marcellus Emants", "Een nagelaten bekentenis"),
        ("Herman Heijermans", "Op hoop van zegen"), ("Arthur van Schendel", "Het fregatschip Johanna Maria"),
    ]),
    ("it_it", "IT", "it", "Italian (IT/CH)", [
        ("Alessandro Manzoni", "I promessi sposi"), ("Giovanni Verga", "I Malavoglia"),
        ("Luigi Pirandello", "Il fu Mattia Pascal"), ("Italo Svevo", "La coscienza di Zeno"),
        ("Dante Alighieri", "Divina Commedia"), ("Giovanni Boccaccio", "Decameron"),
        ("Carlo Collodi", "Le avventure di Pinocchio"), ("Gabriele D'Annunzio", "Il piacere"),
        ("Grazia Deledda", "Canne al vento"), ("Ugo Foscolo", "Ultime lettere di Jacopo Ortis"),
    ]),
    ("pl_pl", "PL", "pl", "Polish (PL)", [
        ("Bolesław Prus", "Lalka"), ("Henryk Sienkiewicz", "Quo vadis"),
        ("Adam Mickiewicz", "Pan Tadeusz"), ("Stefan Żeromski", "Przedwiośnie"),
        ("Władysław Reymont", "Chłopi"), ("Eliza Orzeszkowa", "Nad Niemnem"),
        ("Bruno Schulz", "Sklepy cynamonowe"), ("Stanisław Wyspiański", "Wesele"),
        ("Gabriela Zapolska", "Moralność pani Dulskiej"), ("Juliusz Słowacki", "Balladyna"),
    ]),
    ("hu_hu", "HU", "hu", "Hungarian (HU)", [
        ("Jókai Mór", "Az arany ember"), ("Gárdonyi Géza", "Egri csillagok"),
        ("Mikszáth Kálmán", "Szent Péter esernyője"), ("Móricz Zsigmond", "Árvácska"),
        ("Kosztolányi Dezső", "Édes Anna"), ("Babits Mihály", "A gólyakalifa"),
        ("Krúdy Gyula", "Szindbád"), ("Madách Imre", "Az ember tragédiája"),
        ("Molnár Ferenc", "A Pál utcai fiúk"), ("Katona József", "Bánk bán"),
    ]),
    ("sl_si", "SI", "sl", "Slovenian (SI)", [
        ("Ivan Cankar", "Hlapec Jernej"), ("Ivan Cankar", "Na klancu"),
        ("France Prešeren", "Poezije"), ("Josip Jurčič", "Deseti brat"),
        ("Ivan Tavčar", "Visoška kronika"), ("Ivan Tavčar", "Cvetje v jeseni"),
        ("Fran Saleški Finžgar", "Pod svobodnim soncem"), ("Prežihov Voranc", "Samorastniki"),
        ("Oton Župančič", "Čaša opojnosti"), ("Srečko Kosovel", "Integrali"),
    ]),
    ("et_ee", "EE", "et", "Estonian (EE)", [
        ("A. H. Tammsaare", "Tõde ja õigus"), ("Oskar Luts", "Kevade"),
        ("Eduard Vilde", "Mäeküla piimamees"), ("Eduard Vilde", "Mahtra sõda"),
        ("Lydia Koidula", "Emajõe ööbik"), ("Friedrich Reinhold Kreutzwald", "Kalevipoeg"),
        ("Juhan Liiv", "Luuletused"), ("August Kitzberg", "Libahunt"),
        ("Eduard Bornhöhe", "Tasuja"), ("Marie Under", "Sonetid"),
    ]),
    ("lv_lv", "LV", "lv", "Latvian (LV)", [
        ("Rainis", "Uguns un nakts"), ("Rūdolfs Blaumanis", "Indrāni"),
        ("Rūdolfs Blaumanis", "Nāves ēnā"), ("Andrejs Pumpurs", "Lāčplēsis"),
        ("Reinis Kaudzīte", "Mērnieku laiki"), ("Aspazija", "Sidraba šķidrauts"),
        ("Jānis Jaunsudrabiņš", "Baltā grāmata"), ("Kārlis Skalbe", "Kaķīša dzirnavas"),
        ("Aleksandrs Čaks", "Mūžības skartie"), ("Jānis Poruks", "Pērļu zvejnieks"),
    ]),
    ("lt_lt", "LT", "lt", "Lithuanian (LT)", [
        ("Kristijonas Donelaitis", "Metai"), ("Vincas Kudirka", "Tautiška giesmė"),
        ("Žemaitė", "Marti"), ("Maironis", "Pavasario balsai"),
        ("Vaižgantas", "Dėdės ir dėdienės"), ("Šatrijos Ragana", "Sename dvare"),
        ("Jonas Biliūnas", "Liūdna pasaka"), ("Vincas Krėvė", "Skerdžius"),
        ("Balys Sruoga", "Dievų miškas"), ("Antanas Baranauskas", "Anykščių šilelis"),
    ]),
    ("bg_bg", "BG", "bg", "Bulgarian (BG)", [
        ("Иван Вазов", "Под игото"), ("Алеко Константинов", "Бай Ганьо"),
        ("Елин Пелин", "Гераците"), ("Йордан Йовков", "Старопланински легенди"),
        ("Христо Ботев", "Стихотворения"), ("Пейо Яворов", "Стихотворения"),
        ("Димчо Дебелянов", "Стихотворения"), ("Пенчо Славейков", "Сън за щастие"),
        ("Никола Вапцаров", "Моторни песни"), ("Захари Стоянов", "Записки по българските въстания"),
    ]),
    ("ja_jp", "JP", "ja", "Japanese (JP)", [
        ("夏目漱石", "こころ"), ("夏目漱石", "吾輩は猫である"),
        ("太宰治", "人間失格"), ("芥川龍之介", "羅生門"),
        ("宮沢賢治", "銀河鉄道の夜"), ("森鷗外", "舞姫"),
        ("樋口一葉", "たけくらべ"), ("中島敦", "山月記"),
        ("坂口安吾", "堕落論"), ("梶井基次郎", "檸檬"),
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
                print(f"  [ERR] HTTP {e.code} persisted for {country}/{term!r}", file=sys.stderr, flush=True)
                return []
        except Exception as e:
            if attempt < len(backoffs):
                wait = backoffs[attempt]
                print(f"  [WARN] {e} for {country}/{term!r}, backing off {wait}s...", file=sys.stderr, flush=True)
                time.sleep(wait)
            else:
                print(f"  [ERR] {e} persisted for {country}/{term!r}", file=sys.stderr, flush=True)
                return []
    return []


def match_item(item: dict, author: str, title: str, lang: str) -> bool:
    tn = norm(item.get("trackName", ""))
    an = norm(item.get("artistName", ""))
    t_norm = norm(title)
    a_parts = [p for p in norm(author).replace("-", " ").split() if len(p) >= 2]
    t_words = [w for w in t_norm.replace("-", " ").replace("'", " ").split() if len(w) >= 3]

    if lang == "ja":
        return (title in (item.get("trackName") or "")) and (author[:2] in (item.get("artistName") or "") or author in (item.get("artistName") or ""))

    if lang in ("el", "bg"):
        # Keep non-Latin matching simple
        t_toks = [w for w in title.lower().split() if len(w) >= 3]
        a_tok = author.lower().split()[-1]
        t_hit = any(w in (item.get("trackName") or "").lower() for w in t_toks) if t_toks else title.lower() in (item.get("trackName") or "").lower()
        a_hit = a_tok[:5] in (item.get("artistName") or "").lower()
        return t_hit and a_hit

    # Latin scripts
    # Hungarian puts surname first (e.g. Jókai Mór)
    a_hit = any(p[:4] in an for p in a_parts) if a_parts else True
    if not t_words:
        t_hit = t_norm in tn
    else:
        # Match longest significant word in title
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
        if lang == "ja":
            term = f"{title} {author}"
        elif lang == "hu":
            term = f"{title} {author.split()[0]}"
        else:
            term = f"{title} {author.split()[-1]}"
        results = query_itunes(term, country)
        matched = [r for r in results if match_item(r, author, title, lang)]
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

    for code, country, lang, name, works in MARKETS:
        if code in done and not (code in MAJOR_STORES and done[code].get("avg_editions_per_title", 0) == 0):
            print(f"[SKIP] {code} already complete (avg_ed={done[code]['avg_editions_per_title']})", flush=True)
            continue

        print(f"[SCAN] {code} ({country}) — {name}...", flush=True)
        res = scan_market(code, country, lang, name, works)
        if code in MAJOR_STORES and res["avg_editions_per_title"] == 0:
            print(f"  [WARN] Major store {code} returned 0 editions! Waiting 60s and retrying...", file=sys.stderr, flush=True)
            time.sleep(60)
            res = scan_market(code, country, lang, name, works)

        done[code] = res
        payload = {
            "description": "Remaining 14 Apple Books storefronts (re-scanned fr_fr/el_gr + west_central_eu + baltic_slovenia_jp)",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "fx_to_eur": FX_TO_EUR,
            "markets": [done[m[0]] for m in MARKETS if m[0] in done],
        }
        OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"  -> {code}: avg_ed={res['avg_editions_per_title']}, free={res['free_block_pct']}%, "
            f"med=€{res['paid_median_eur']} ({res['paid_median_local']} {res['currency']}), "
            f"ratings={res['total_ratings_sum']} (paid={res['paid_ratings_sum']})",
            flush=True,
        )

    print("ALL 14 REMAINING STOREFRONTS COMPLETE.", flush=True)


if __name__ == "__main__":
    main()

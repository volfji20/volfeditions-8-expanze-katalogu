# Brief: redakční aparát pro maďarské knihy (Libri Perennes, trh HU)

Píšeš redakční aparát v **současné spisovné maďarštině** pro e-knihy volných děl,
které prodáváme v maďarském Apple Books. Žádná placená API ani skripty, které je volají; text píšeš sám.

## Vstup pro každou knihu
- `expanze-katalog/zdroje/<slug>.json`: stažený text díla (`title`, `author`, `author_years`, `pub_year`,
  `chapters[].title`, `chapters[].paragraphs`). **Přečti si začátek, několik míst uprostřed a konec**, ať víš, o čem
  kniha je, kdo jsou postavy a jak končí. Nevymýšlej děj; co nevíš jistě, vynech.
- `expanze-katalog/data/katalog.json`: záznam knihy (`slug`, `title`, `author`, `pub_year`, `genre`).
- Vzor kvality a formátu (norsky, jen struktura a hloubka): `expanze-katalog/redakce/hamsun-sult.json`.

## Výstup: `expanze-katalog/redakce/<slug>.json` (UTF-8, platný JSON)

```json
{
  "slug": "<slug>",
  "lang": "hu",
  "subtitle": "Bevezetővel, írói arcképpel és utószóval",
  "store_description": "…",
  "description": "… (stejný text jako store_description)",
  "indledning": ["odstavec", "odstavec", "odstavec", "odstavec"],
  "om_forfatteren": ["odstavec", "odstavec", "odstavec", "odstavec"],
  "efterskrift": ["odstavec", "odstavec", "odstavec", "odstavec"],
  "tidslinje": [{"year": "1859", "event": "…"}, … 8–10 položek],
  "laesevejledning": {
    "intro": "1–2 věty",
    "questions": ["5 otázek k diskusi"],
    "ordliste": [{"term": "…", "definition": "…"}, … 6–8 hesel]
  }
}
```

Názvy klíčů jsou dánské záměrně (společné pro všechny trhy), obsah je maďarsky.

## Obsah a rozsah (celkem asi 1 500–2 200 slov)
- **store_description** (150–220 slov): popis do obchodu. Háček prvních vět, o čem kniha je, proč ji číst dnes,
  na konci jedna věta, že vydání obsahuje úvod, portrét autora, doslov, časovou osu a průvodce čtením.
  **Zakázáno:** „szerzői jog“ (v jakémkoli tvaru), „közkincs“, „szabadon felhasználható“, „public domain“, „Volf“, ceny, superlativy
  typu „a legjobb kiadás“. Neprozrazuj konec.
- **indledning** (4 odstavce, 400–550 slov): vznik díla, dobový kontext, místo v díle autora, na co se při
  čtení dívat. Bez spoilerů.
- **om_forfatteren** (4 odstavce, 300–450 slov): život a dílo. Fakta jen jistá (data, místa, hlavní díla, ceny).
- **efterskrift** (4 odstavce, 350–500 slov): rozbor po přečtení (smí obsahovat pointu), recepce, význam,
  adaptace, pokud jsi si jistý.
- **tidslinje**: 8–10 položek: život autora a vznik díla, roky jako řetězec.
- **laesevejledning**: 5 otázek, 6–8 hesel ordliste. Vysvětluj zastaralá nebo nářeční slova a reálie,
  které se v textu opravdu vyskytují (ověř v `zdroje`).

## Pozor
- Pravopis zdrojového textu je často starší (cz/ts, starší tvary). V aparátu piš současnou maďarštinou; citace
  z díla ponech přesně podle textu. Jména autorů piš maďarsky (Jókai Mór, Gárdonyi Géza).
- Rok 1. vydání ber z katalogu (`pub_year`). U sbírek a cestopisů popiš, co svazek obsahuje.
- Žádné vymyšlené citáty kritiků, ocenění ani filmové adaptace, o kterých nevíš jistě.
- Soubor musí projít `python3 -c "import json;json.load(open('redakce/<slug>.json'))"`.
- Rok v katalogu (`pub_year`) je orientační. Pokud zdroj (titulní list) nebo jistá znalost říká jiný rok 1. vydání,
  použij správný a uveď ho ve zprávě (opravím katalog).
- Autoři zemřelí po 1938 (Szerb †1945, Móricz †1942, Babits †1941, Molnár †1952, Herczeg †1954): život a dílo věcně;
  u Szerba jeho smrt v pracovním táboře v Balfu 1945 (jisté), u Herczega jeho politickou roli jen věcně.

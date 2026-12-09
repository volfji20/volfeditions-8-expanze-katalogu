# Brief: redakční aparát pro finské knihy (Libri Perennes, trh FI)

Píšeš redakční aparát v **současné spisovné finštině** (nykysuomi) pro e-knihy volných děl,
které prodáváme ve finském Apple Books. Žádná placená API ani skripty, které je volají; text píšeš sám.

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
  "lang": "fi",
  "subtitle": "Johdanto, kirjailijan muotokuva ja jälkisanat",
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

Názvy klíčů jsou dánské záměrně (společné pro všechny trhy), obsah je finsky.

## Obsah a rozsah (celkem asi 1 500–2 200 slov)
- **store_description** (150–220 slov): popis do obchodu. Háček prvních vět, o čem kniha je, proč ji číst dnes,
  na konci jedna věta, že vydání obsahuje úvod, portrét autora, doslov, časovou osu a průvodce čtením.
  **Zakázáno:** „tekijänoikeus“ (v jakémkoli tvaru), „vapaasti käytettävissä/saatavilla“, „public domain“, „Volf“, ceny, superlativy
  typu „paras laitos“. Neprozrazuj konec.
- **indledning** (4 odstavce, 400–550 slov): vznik díla, dobový kontext, místo v díle autora, na co se při
  čtení dívat. Bez spoilerů.
- **om_forfatteren** (4 odstavce, 300–450 slov): život a dílo. Fakta jen jistá (data, místa, hlavní díla, ceny).
- **efterskrift** (4 odstavce, 350–500 slov): rozbor po přečtení (smí obsahovat pointu), recepce, význam,
  adaptace, pokud jsi si jistý.
- **tidslinje**: 8–10 položek: život autora a vznik díla, roky jako řetězec.
- **laesevejledning**: 5 otázek, 6–8 hesel ordliste. Vysvětluj zastaralá nebo nářeční slova a reálie,
  které se v textu opravdu vyskytují (ověř v `zdroje`).

## Pozor
- Pravopis zdrojového textu je často starší (w místo v, starší tvary). V aparátu piš současnou finštinou; citace
  z díla ponech přesně podle textu.
- Rok 1. vydání ber z katalogu (`pub_year`). U sbírek a cestopisů popiš, co svazek obsahuje.
- Žádné vymyšlené citáty kritiků, ocenění ani filmové adaptace, o kterých nevíš jistě.
- Soubor musí projít `python3 -c "import json;json.load(open('redakce/<slug>.json'))"`.
- Rok v katalogu (`pub_year`) je orientační. Pokud zdroj (titulní list) nebo jistá znalost říká jiný rok 1. vydání,
  použij správný a uveď ho ve zprávě (opravím katalog).
- U překladů (Topelius) uveď překladatele (Juhani Aho, Theodolinda Hahnsson) a že originál je švédsky.

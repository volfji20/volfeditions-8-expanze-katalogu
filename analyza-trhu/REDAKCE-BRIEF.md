# Zadání: redakční aparát pro knihy Libri Perennes (všechny trhy)

Sloučeno 12. 12. 2026 ze zadání vlny 1 (de, pt, nl, es, da; agent E, 10. 12.) a z osmi jazykových briefů (ca, et, fi, hu, lt, nb, ro, sl). Subagentovi se předá tento soubor a kód trhu; zvláštnosti trhu jsou v oddílu „Jazyky“ na konci.

Píšeš redakční aparát v **současném spisovném jazyce trhu** pro e-knihy volných děl, které prodáváme v Apple Books.
Text píšeš sám. Žádné placené API, žádný model ani skript, který by text psal za tebe.

Cesty jsou relativní ke složce `/Users/jirivolfy/Documents/volfEditions.com/books-ownership/8-expanze-katalogu/`.

## Vstup pro každou knihu
- `zdroje/<slug>.json`: stažený text díla (`title`, `author`, `chapters[].title`, `chapters[].paragraphs`).
  **Přečti začátek, několik míst uprostřed a konec**, ať víš, o čem kniha je, kdo jsou postavy a jak končí.
  Nevymýšlej děj. Co nevíš jistě, vynech. Pokud zdroj obsahuje jiné dílo, než říká katalog, nebo je zjevně neúplný
  (chybí konec, jen úryvek, obsah bez textu), aparát nepiš a nahlas to ve zprávě.
- `data/katalog.json`: záznam knihy (`slug`, `title`, `author`, `author_death`, `pub_year`, `genre`, `trh`).
- Vzor formátu a hloubky (stejný trh): de `redakce/schiller-die-jungfrau-von-orleans.json`,
  pt `redakce/branco-o-condemnado-drama-em-tres-actos-e-quatro-quadros.json`, nl `redakce/heijermans-kamertjeszonde.json`,
  es `redakce/galdos-la-familia-de-leon-roch-tomos-1-y-2.json`, da `redakce/nexo-ditte-menneskebarn.json`.

## Výstup: `redakce/<slug>.json` (UTF-8, platný JSON)

```json
{
  "slug": "<slug>",
  "lang": "<kód jazyka>",
  "subtitle": "<podtitul trhu, viz níže>",
  "store_description": "…",
  "description": "… (stejný text jako store_description)",
  "indledning": ["odstavec", "odstavec", "odstavec"],
  "om_forfatteren": ["odstavec", "odstavec", "odstavec"],
  "efterskrift": ["odstavec", "odstavec", "odstavec"],
  "tidslinje": [{"year": "1859", "event": "…"}],
  "laesevejledning": {"intro": "1–2 věty", "questions": ["…"], "ordliste": [{"term": "…", "definition": "…"}]}
}
```
Názvy klíčů jsou dánské záměrně (společné pro všechny trhy), obsah je v jazyce trhu.

Podtitul (`subtitle`) přesně podle tabulky v oddílu „Jazyky“.

## Obsah a rozsah (celkem asi 1 100–1 600 slov; trhy ca, et, fi, hu, lt, nb, ro, sl dosud 1 500–2 200 slov, viz „Jazyky“)
- **store_description** (130–200 slov, 2–3 odstavce oddělené `\n\n`): háček v prvních větách, o čem kniha je,
  proč ji číst dnes, na konci jedna věta, že vydání obsahuje úvod, portrét autora, doslov, časovou osu a průvodce
  čtením se slovníčkem. Neprozrazuj konec.
  **Zakázáno** (v jakémkoli tvaru): autorská práva a volné dílo (slova trhu v tabulce „Jazyky“; nikde „public domain“),
  „Volf“, ceny, „zdarma“, superlativy o vydání („die beste Ausgabe“). Smí se jmenovat „Libri Perennes“.
- **indledning** (3–4 odstavce, 300–450 slov): vznik díla, dobový kontext, místo v díle autora, na co se při čtení dívat. Bez spoilerů.
- **om_forfatteren** (3–4 odstavce, 250–400 slov): život a dílo, jen jistá fakta (data, místa, hlavní díla).
- **efterskrift** (3–4 odstavce, 300–450 slov): rozbor po přečtení (smí obsahovat pointu), recepce, význam; adaptace jen jisté.
- **tidslinje**: 7–10 položek (život autora a vznik díla), roky jako řetězec.
- **laesevejledning**: intro, 5 otázek k diskusi, 6–8 hesel `ordliste`. Vysvětluj zastaralá nebo nářeční slova a reálie,
  které se v textu **opravdu vyskytují** (ověř hledáním ve `zdroje/<slug>.json`).

## Pozor
- Pravopis zdroje bývá starší (příklady v „Jazyky“). V aparátu piš současným pravopisem, citace z díla ponech přesně podle textu.
- Autory zemřelé ve 20. století a jejich politickou roli (okupace, kolaborace, tábory) popiš věcně, bez moralizování i bez zamlčení; národní obrození a vztahy národů bez politizace.
- U překladu (autor psal jiným jazykem) jmenuj překladatele, jen pokud ho zdroj uvádí, a napiš, z jakého jazyka je originál.
- Rok 1. vydání ber z katalogu (`pub_year`). Pokud titulní list nebo jistá znalost říká jiný rok, použij správný a uveď to ve zprávě.
- U sbírek, výborů a svazků vícedílných děl popiš, co přesně svazek obsahuje (podle `chapters[].title`).
- Žádné vymyšlené citáty kritiků, ocenění, filmy ani adaptace, o kterých nevíš jistě.
- Soubor musí projít `python3 -c "import json;json.load(open('redakce/<slug>.json'))"`.

## Zpráva (poslední odpověď subagenta)
Pro každou knihu jeden řádek: `slug | hotovo / NEPSÁNO (důvod) | poznámka (rok, vada zdroje, jiné dílo, neúplné)`.

## Jazyky

| Trh | Jazyk aparátu | `subtitle` | Zakázaná slova trhu | Vzor (`redakce/`) |
|---|---|---|---|---|
| de | současná spisovná němčina | Mit Einleitung, Autorenporträt und Nachwort | gemeinfrei, urheberrechtsfrei, kostenlos | `schiller-die-jungfrau-von-orleans.json` |
| pt | evropská nebo brazilská norma podle země autora | Com introdução, retrato do autor e posfácio | domínio público, grátis | `branco-o-condemnado-drama-em-tres-actos-e-quatro-quadros.json` |
| nl | současná nizozemština | Met inleiding, auteursportret en nawoord | publiek domein, rechtenvrij, gratis | `heijermans-kamertjeszonde.json` |
| es | současná španělština | Con introducción, retrato del autor y epílogo | dominio público, gratis | `galdos-la-familia-de-leon-roch-tomos-1-y-2.json` |
| da | současná dánština | Med indledning, forfatterportræt og efterskrift | ophavsret, fri for ophavsret, gratis | `nexo-ditte-menneskebarn.json` |
| ca | současná katalánština (norma IEC, l·l, apostrofy) | Amb introducció, retrat de l'autor i epíleg | drets d'autor, domini públic, lliure de drets | `hamsun-sult.json` (jen struktura) |
| et | současná estonština | Sissejuhatuse, autori portree ja järelsõnaga | autoriõigus, avalik omand, tasuta | `hamsun-sult.json` (jen struktura) |
| fi | současná finština (nykysuomi) | Johdanto, kirjailijan muotokuva ja jälkisanat | tekijänoikeus, vapaasti käytettävissä/saatavilla | `hamsun-sult.json` (jen struktura) |
| hu | současná maďarština | Bevezetővel, írói arcképpel és utószóval | szerzői jog, közkincs, szabadon felhasználható | `hamsun-sult.json` (jen struktura) |
| lt | současná litevština | Su įvadu, autoriaus portretu ir pabaigos žodžiu | autorių teisės, viešoji nuosavybė, nemokamai | `hamsun-sult.json` (jen struktura) |
| nb | moderní bokmål (ne riksmål 19. stol.) | Med innledning, forfatterportrett og etterord | i det fri, fri for opphavsrett, allemannseie | `hamsun-sult.json` |
| ro | současná rumunština (ș, ț s čárkou, ă, â, î) | Cu introducere, portretul autorului și postfață | drept/drepturi de autor, domeniul public, liber de drepturi | `hamsun-sult.json` (jen struktura) |
| sl | současná slovinština | Z uvodom, portretom avtorja in spremno besedo | avtorske pravice, javna domena, prosto dostopno | `hamsun-sult.json` (jen struktura) |

**Rozsah u ca, et, fi, hu, lt, nb, ro, sl** (dosavadní briefy): celkem 1 500–2 200 slov; store_description 150–220 slov; indledning 4 odstavce 400–550 slov, om_forfatteren 4 odstavce 300–450, efterskrift 4 odstavce 350–500; tidslinje 8–10 položek.

**Zvláštnosti trhů:**
- **de, pt, nl, da:** starší pravopis zdroje (de „Thür“, pt „pharmacia“, nl „menschen“, da „Kjærlighed“).
- **ca:** texty z Viquitexts mívají pravopis před normou Fabry („Sanch nova“, „feréstechs“, „y“ místo „i“); v úvodu jednou větou uveď, že kniha zachovává původní pravopis vydání (bez hodnocení „zastaralý“); názvy děl v moderní podobě (Sang nova, Els sots feréstecs, L'hereu Noradell). Středověké texty (Tirant lo Blanc, Lo somni, Crònica de Desclot): vysvětli jazyk a dobu, ordliste pomůže se starou katalánštinou. Jistá adaptace: Terra baixa → opera Tiefland (d'Albert 1903). Nepolitizuj (Katalánsko/Španělsko), Renaixença a modernismus věcně.
- **et:** některé texty z Vikitekstid mají starý pravopis (w místo v). Vilde, Bornhöhe, Kreutzwald: národní probuzení věcně.
- **fi:** starší pravopis (w místo v, starší tvary). U překladů (Topelius) uveď překladatele (Juhani Aho, Theodolinda Hahnsson) a že originál je švédsky.
- **hu:** starší pravopis (cz/ts). Jména autorů maďarsky (Jókai Mór, Gárdonyi Géza). Szerb †1945 (smrt v pracovním táboře v Balfu, jisté), Móricz †1942, Babits †1941, Molnár †1952, Herczeg †1954 (politickou roli věcně).
- **lt:** svazky jsou naše výbory povídek z Wikisource; v úvodu poctivě uveď, co obsahují, a netvrď, že jde o historické vydání. Kudirka, Šatrijos Ragana, Lazdynų Pelėda: národní obrození a tiskový zákaz (spaudos draudimas 1864–1904) věcně.
- **nb:** starý pravopis zdroje (aa, Mænd, sulted); ordliste vysvětluje i dánsko-norská slova. U Hamsuna věcně i podpora nacistické okupace, soud 1947–48 a pokuta.
- **ro:** starší pravopis (â/î, ş/ţ s cedillou) → v aparátu ș, ț s čárkou. Mihail Sebastian (†1945): Jurnal a antisemitismus doby věcně; Rebreanu (†1944) věcně; Mateiu Caragiale je syn I. L. Caragiala.
- **sl:** texty z Wikivir většinou v současném pravopisu. Prežihov Voranc (†1950) věcně i s politickou činností; Cankar a jeho doba věcně.

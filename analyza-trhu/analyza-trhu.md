# Hloubková analýza obchodního potenciálu 24 Apple Books trhů (21 jazykových bloků)

Datum: 1. 12. 2026  
Cíl: Identifikovat s maximální jistotou **Top 3 trhy** s nejvyšším reálným obchodním potenciálem pro expanzi **Top 200–400 volných děl** (s redakční přidanou hodnotou a novými obálkami) na účtu `jiujirka@seznam.cz`.

---

## 1. Metodika (proč dřívější rychlý odhad nestačil)

Původní rychlý test hodnotil pouze 5 trhů a díval se primárně na mediánovou cenu. Hloubková analýza pokrývá **všech 24 hlavních storefrontů Apple Books** sloučených do **21 jazykových bloků** (1 nahraný EPUB se v Apple Books automaticky prodává ve všech zemích daného jazyka: např. `es` = Španělsko + 15 zemí LatAm; `pt` = Brazílie + Portugalsko; `de` = DE + AT + CH; `nl` = NL + Vlámsko).

Pro každý trh jsme spojili:
1. **Makro poptávku (`macro.json`):** populace v Apple Books zemích × podíl iOS × penetrace kupujících e-knih (`est_ios_ebook_buyers_m`) × kupní síla (HDP PPP, EU=100) × naše stávající pokrytí (Volf Editions + Libri Perennes).
2. **Živá data z Apple Books — Tier 1 (`scan_big_global.json`, `scan_nordic_east_south.json`, `scan_remaining.json`):** 10 nejznámějších domácích klasik na každý storefront — průměrný počet konkurenčních edic, % titulů zablokovaných bezplatnou konkurencí (`price == 0`), medián/Q25/Q75 placených cen v EUR a **součet hodnocení placených vydání (`paid_ratings_sum`)** jako přímý důkaz, že v daném obchodě zákazníci za klasiku skutečně platí.
3. **Hloubkový Tier-2 test (`scan_tier2.json`):** 10 známých klasik „druhého sledu“ (žebříček #30–#250) u 12 hlavních kandidátů. Pro katalog **Top 200–400** je Tier-2 zásadní: top 10 ikon (např. *Don Quijote*, *Dom Casmurro*) má často zdarma vydání, ale díla #30–#250 už ne!

### Tři modely skórování (citlivostní analýza)
- **Model A – Vyvážený očekávaný výnos (primární):** `poptávka^0.55 × kupní_síla × důkaz_placených_hodnocení × dosažitelná_cena_EUR^0.85 × prostupnost(bez_zdarma, hustota_konkurence) × volný_prostor_v_našem_katalogu`
- **Model B – Objemový (Big Markets):** vyšší váha na počet kupujících (`^0.75`) a objem placených hodnocení.
- **Model C – Marže & Blue-Ocean:** vyšší váha na vysokou cenu v EUR a nízkou hustotu konkurence.

---

## 2. Kompletní žebříček všech 21 jazykových bloků

| # | Jazyk | Jazykový blok | iOS kupující (mil.) | Medián € (efekt.) | T1 zdarma % | T2 zdarma % | Prům. edic | Plac. hodn. | Naše knihy (VE+LP) | **Model A (Vyváž.)** | Model B (Objem) | Model C (Marže) |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1** | **da** | **Danish (DK)** | 0,91 | **6,57 €** | 10 % | **20 %** | **4,7** | 9 | **0** | **100,0** | 84,0 | **100,0** |
| **2** | **de** | **German (DE/AT + CH)** | **4,23** | 2,01 € | 31 % | **29 %** | 19,4 | **640** | **0** | **59,9** | **100,0** | 15,8 |
| **3** | **pt** | **Portuguese (BR + PT)** | **4,76** | 1,84 € | 57 % | **32 %** | 13,3 | **496** | 26 | **47,8** | 83,3 | 13,0 |
| **4** | **nl** | **Dutch (NL + Flanders BE)** | 1,58 | **2,74 €** | 40 % | **30 %** | **2,8** | 0 | 45 | **41,2** | 43,2 | 40,2 |
| **5** | **es** | **Spanish (ES + MX & 15 LatAm)** | **7,73** | 2,02 € | 57 % | 45 % | 20,2 | **418** | 34 | **38,4** | 71,8 | 8,6 |
| 6 | et | Estonian (EE) | 0,06 | 8,74 € | 0 % | – | 0,2 | 0 | 0 | 27,3 | 11,1 | 86,8 |
| 7 | sl | Slovenian (SI) | 0,04 | 9,24 € | 0 % | – | 0,2 | 0 | 0 | 24,6 | 9,0 | 87,4 |
| 8 | nb | Norwegian (NO) | 0,61 | 2,12 € | 20 % | 30 % | 9,5 | 6 | 0 | 20,9 | 21,2 | 14,9 |
| 9 | ro | Romanian (RO — domácí klasika) | 0,18 | 3,00 € | 10 % | – | 1,6 | 8 | 76 | 20,2 | 15,0 | 24,9 |
| 10 | fi | Finnish (FI) | 0,33 | 4,74 € | 30 % | – | 3,5 | 0 | 119 | 16,7 | 11,2 | 25,8 |
| 11 | en | English (US/UK/CA/AU/NZ/IE) | 63,52 | 1,83 € | **100 %** | **100 %** | 58,0 | 8 990 | 4 | 15,0 | 45,2 | 0,7 |
| 12 | ja | Japanese (JP) | 12,65 | 2,99 € | **100 %** | – | 21,9 | 190 | 0 | 12,9 | 23,8 | 1,7 |
| 13 | hu | Hungarian (HU) | 0,14 | 1,25 € | **0 %** | **0 %** | 3,8 | 133 | 44 | 11,7 | 10,9 | 8,4 |
| 14 | lv | Latvian (LV) | 0,02 | 5,99 € | 0 % | – | 0,1 | 0 | 0 | 10,6 | 3,8 | 37,5 |
| 15 | pl | Polish (PL) | 1,56 | 2,11 € | 30 % | – | 19,5 | 380 | 389 | 10,4 | 13,9 | 3,5 |
| 16 | sv | Swedish (SE) | 1,15 | 4,84 € | **80 %** | – | 14,0 | **0** | 20 | 9,7 | 8,3 | 6,8 |
| 17 | bg | Bulgarian (BG) | 0,04 | 1,99 € | 0 % | – | 0,7 | 0 | 22 | 6,2 | 3,4 | 13,3 |
| 18 | lt | Lithuanian (LT) | 0,09 | 0,49 € | 10 % | – | 0,9 | 187 | 0 | 5,7 | 5,8 | 3,6 |
| 19 | fr | French (FR/CA-QC/CH/BE/LU) | 3,43 | 2,99 € | **100 %** | **100 %** | 37,9 | 264 | 73 | 3,9 | 5,5 | 0,6 |
| 20 | el | Greek (GR/CY — domácí klasika) | 0,20 | 0,49 € | 0 % | – | 1,3 | 0 | 119 | 2,9 | 3,0 | 3,1 |
| 21 | it | Italian (IT/CH) | 1,44 | 1,99 € | 80 % | – | 51,1 | 4 265 | 269 | 1,7 | 2,3 | 0,3 |

---

## 3. Klíčové objevy (co předchozí odhad minul)

1. **Dřívější „Nordic Trio“ (`DK + SE + NO`) nebylo optimální:**
   - **Švédsko (`sv`) spadlo až na 16. místo** — 80 % klasických titulů je zablokováno bezplatnou konkurencí a v našem vzorku mělo **0 placených hodnocení**.
   - **Norsko (`nb`) skončilo až 8.** — malý trh (0,61 mil. iOS kupujících), jen 6 placených hodnocení, Tier-2 medián klesá na 2,12 €.
   - Naopak **Dánsko (`da`) potvrdilo absolutní špičku (#1 v Modelu A i C, #2 v Modelu B)** díky mediánu **6,57 €**, pouze 10–20 % bezplatné blokaci a minimální konkurenci (4,7 edice/titul).

2. **Němčina (`de` = DE/AT + CH) je obrovské překvapení (#2 celkově, #1 v objemu):**
   - Při přesném měření na konkrétních klasikách má **medián ~2,01 €** (2,0 CHF ve Švýcarsku), **pouze 29–31 % bezplatných blokací** (i v Tier-2!), **640 placených hodnocení** (nejvyšší reálný důkaz placené poptávky mimo EN/IT!), **4,23 mil. kupujících na iOS** (vysoká kupní síla DE/AT/CH) a **0 knih v našich katalozích**.
   - Navíc existují obrovské čisté PD repozitáře (Projekt Gutenberg-DE, Zeno.org, Deutsches Textarchiv, Wikisource DE).

3. **Portugalština (`pt` = Brazílie + Portugalsko) je #3 celkově a #3 v objemu:**
   - **4,76 mil. iOS kupujících** (1 kniha prodává v BR i PT současně!), **496 placených hodnocení** (prokázaná silná ochota platit v Brazílii — 177 placených hodnocení i v Tier-2!).
   - V Tier-2 klesá bezplatná blokace v Brazílii z 57 % na **pouhých 30 %** při rozumné konkurenci (13,3 edice) a jen **26 stávajících knihách** v LP.
   - Zdroje: Domínio Público (170 tis.+ děl), Wikisource PT, Gutenberg PT.

4. **Silné zálohy (#4 a #5):**
   - **Nizozemština (`nl` = NL + Vlámsko, #4):** 1,58 mil. bohatých iOS kupujících (HDP PPP 129), **nejnižší konkurence ze všech velkých EU trhů (jen 2,8 edice v Tier-2!)**, pouze 30 % zdarma, vysoký medián **2,74 €** a gigantická knihovna čistých volných textů **DBNL**.
   - **Španělština (`es` = Španělsko + 15 zemí LatAm, #5):** největší adresovatelný trh mimo EN/JP (**7,73 mil. iOS kupujících**), **418 placených hodnocení**, medián ~2,02 €, v LatAm jen 40 % zdarma v Tier-2, jen 34 našich knih v LP.

5. **Pasti, kterým jsme se vyhnuli:**
   - **Francouzština (`fr`, #19), Angličtina (`en`, #11), Japonština (`ja`, #12):** **100 % bezplatných blokací** i v Tier-2 (Wikisource/Gutenberg/Aozora Bunko zdarma přímo v Apple Books).
   - **Estonsko (`et`, #6) a Slovinsko (`sl`, #7):** lákavá cena ~9 € a prázdný obchod, ale pouhých 40–60 tis. iOS kupujících a 0 hodnocení — příliš malé na 100+ knih.

---

## 4. Doporučené finální Top 3 trhy pro katalog Top 200–400

### Doporučené vyvážené Top 3 (nejvyšší celkový očekávaný výnos)
1. **`de` — Němčina (DE + AT + CH)** — velkoobjemový motor #1 (4,23 mil. kupujících, 640 placených hodnocení, jen 29 % zdarma v Tier-2, 0 našich knih)
2. **`pt` — Portugalština (Brazílie + Portugalsko)** — velkoobjemový motor #2 (4,76 mil. kupujících, 496 placených hodnocení, 30 % zdarma v Tier-2 v BR, jen 26 našich knih)
3. **`da` — Dánština (Dánsko)** — vysokomaržový šampion (6,57 € medián, jen 10–20 % zdarma, 4,7 edic, 0 našich knih — a v `expanze-katalog/` už máme připravený základ)

*(Alternativa pro čistě západoevropský profil s nejnižší konkurencí: vyměnit `pt` nebo `da` za **`nl` — Nizozemština (NL + BE)** s pouhými 2,8 edicemi v Tier-2 a mediánem 2,74 €; nebo pro maximální objem přidat **`es` — Španělština (ES + 15 LatAm)**).*

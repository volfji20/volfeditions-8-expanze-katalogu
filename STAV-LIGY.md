# Expanze 1. a 2. ligy trhů (od 3. 12. 2026)

Rozhodnutí uživatele (3. 12. 2026):
- trhy: 1. liga **NB, FI, HU**; 2. liga **RO (domácí klasika), CA (katalánština, obchod ES), SK (domácí klasika)**,
  případně malý test ET / SL / LT. **Ukrajinci zatím ne.**
- postup jako Antigravity, **trh po trhu**: 1) analýza trhu (konkurence, co je zdarma, co se vyplatí) a návrh
  strategie pro daný trh → 2) aplikace strategie → 3) zpracování (stažení, redakce, obálky, EPUB, balíčky, audit, upload);
- výsledek: volná díla s tržním potenciálem; zdroj textu je jedno (i neoficiální), jde jen o převzatý text;
- **žádná placená API na nic** (ani obrázky); redakce píše Claude v session;
- vše na účet **`jiujirka@seznam.cz`** (Libri Perennes, `LP_`, provider `JiriVolf105181411221`);
- nejvýš 2 Transportery najednou.

Nástroje: `analyza_trhu.py --trh xx` (nový: celá nabídka autorů v obchodě trhu → `analyza-trhu/xx/{dila,autori}.tsv`,
`souhrn.json`), pak stávající pipeline (`katalog.py`, `stahni.py`, …, `nahraj.sh`).

Ceny úrovní (report Apple `jiujirka2/reporty/ceny/*PRICING*`):
- NOK: T1 4, T2 8, T3 12, T5 19, T6 25, T7 29, T8 35, T9 39, T10 45, T11 49, T12 55, T13 59, T14 65, T15 69
- EUR (FI, SK, ES/CA): T1 0,49, T2 0,99, T3 1,49, T4 1,99, T5 2,49, T6 2,99 … T10 4,99
- HUF: T1 99, T3 299, T4 399, T5 499, T6 599, T7 699, T8 799, T9 899, T10 999, T12 1190
- RON: T2 1,99, T4 3,99, T5 4,99, T6 5,99, T7 7,99, T8 9,99, T9 12,99, T10 14,99

## Rozšíření katalogu podle potenciálu (pokyn uživatele 3. 12. 2026: „rozšířit do škály, která dává smysl“)

Rozsah podle síly trhu (poptávka = hodnocení, cenová hladina, kolik kánonu chybí, kvalita volných zdrojů):

| Trh | Teď | Cíl | Proč |
|---|---|---|---|
| HU | 55 | **~127** (+72, běží) | reálná poptávka (268 hodnocení), zdarma jen 8 vydání, medián 999 Ft, 753 děl v mezeře; MEK + PG korektury |
| RO | 46 | **~80–90** (+35–45) | kánon v obchodě z velké části chybí, medián 9,99 lei; rozšířená analýza (+19 autorů): Teodoreanu (La Medeleni v obchodě vůbec není), Gib Mihăescu, V. I. Popa, Ghica, Russo, Cantemir, Neculce, Pann, Rosetti; limit = volné texty |
| FI | 47 | **~65** (+~18) | slabá poptávka (hodnocení skoro jen u děl zdarma) → jen delší romány kánonu, kde je jen Cairn 2,99/5,49 € nebo Saga |
| NB | 69 | **69** (bez rozšíření) | mezery (Hamsun, Undset, polární) pokryty; zbytek je E-artnow 25 NOK / Ublu 8 NOK / zdarma; odložené tituly mají nečitelné OCR |
| CA | ✅ `analyza-trhu/ca/STRATEGIE.md` | ✅ (min T4 1,99 €) | ✅ 11 OK (22 odloženo – zdroje/konkurence) | ✅ | ✅ 11 | ✅ 11 EPUB PASS, audit 0, verify OK | ✅ **11/11 OK** |
| SK | – | analýza (cíl ~30–50) | domácí klasika v obchodě SK |
| ET/SL/LT | – | test ~10 každý, jen když CA/SK vyjdou | malé trhy |

## Stav

| Trh | Analýza | Strategie | Katalog | Staženo | Redakce | EPUB/balíček | Nahráno |
|---|---|---|---|---|---|---|---|
| NB | ✅ `analyza-trhu/nb/STRATEGIE.md` | ✅ (`trhy.toml` nb, min T5 19 NOK) | ✅ 69 OK (z 80; 11 ODLOZENO/BEZ_ZDROJE) | ✅ 69 zdrojů | ✅ 69 aparátů | ✅ 69 EPUB (EPUBCheck 0/0), 69 balíčků, audit 0/0 | ✅ **69/69 OK** (verify 69 OK) |
| FI | ✅ `analyza-trhu/fi/STRATEGIE.md` | ✅ (`trhy.toml` fi, min T4 1,99 €) | ✅ 47 OK (2 odloženy) | ✅ 47 (+ opravy `analyza-trhu/fi/opravy.toml`) | ✅ 47 | ✅ 47 EPUB (0/0), 47 balíčků, audit 0/0 | ✅ **47/47 OK** |
| HU | ✅ `analyza-trhu/hu/STRATEGIE.md` | ✅ (min T3 299 Ft) | ✅ 56 OK (2 odloženy) | ✅ 55 (+ `analyza-trhu/hu/opravy.toml`) | ✅ 55 | ✅ 55 EPUB (0/0), 55 balíčků, audit 0/0 | ✅ **55/55 OK** |
| RO | ✅ `analyza-trhu/ro/STRATEGIE.md` | ✅ (min T4 3,99 lei) | ✅ 46 OK (LP_RO_*, 1 odloženo) | ✅ 46 (+ `analyza-trhu/ro/opravy.toml`) | ✅ 46 | ✅ 46 EPUB (0/0), 46 balíčků, audit 0/0 | ✅ **46/46 OK** |
| HU rozšíření | ✅ | ✅ | ✅ +55 OK (17 odloženo) | ✅ | ✅ 55 | ✅ EPUB PASS, audit 0 | ✅ **110/110 OK** (+4 opravené znovu) |
| RO rozšíření | ✅ +19 autorů | ✅ | ✅ +29 OK (22 odloženo) | ✅ | ✅ 29 | ✅ 29 EPUB PASS, audit 0 | ✅ **75/75 OK** |
| FI rozšíření | ✅ | ✅ | ✅ +14 OK | ✅ | ✅ 14 | ✅ 14 EPUB PASS, audit 0 | ✅ **61/61 OK** |
| CA | ✅ `analyza-trhu/ca/STRATEGIE.md` | ✅ (min T4 1,99 €) | ✅ 11 OK (22 odloženo – zdroje/konkurence) | ✅ | ✅ 11 | ✅ 11 EPUB PASS, audit 0, verify OK | ✅ **11/11 OK** |
| SK | – | – | – | – | – | – | – |
| SL (test) | ✅ `analyza-trhu/sl/` | ✅ 2,49 € | ✅ 16 | ✅ Wikivir | ✅ 16 | ✅ PASS, audit 0, verify OK | ✅ **16/16 OK** |
| ET (test) | ✅ `analyza-trhu/et/` | ✅ 2,49 € | ✅ 8 (1 odl.) | ✅ Vikitekstid | ✅ 8 | ✅ PASS, audit 0, verify OK | ✅ **8/8 OK** |
| LT (test) | ✅ `analyza-trhu/lt/` | ✅ 0,99–1,49 € | ✅ 1 (2 odl.) | ✅ | ✅ 1 | ✅ PASS, verify OK | ✅ **1/1 OK** |

## Deník

- 3. 12. 2026 1:15 (Claude): založeno, napsán `analyza_trhu.py`, spouštím analýzu NB (obchod NO).
- 3. 12. 1:40–2:40 (Claude): NB analýza (79 autorů, obchod NO) → STRATEGIE.md. Konkurence: E-artnow „(Kommentert)“ 25 NOK
  přes kánon, Ublu Tuba Ibsen 8 NOK, Gyldendal/Saga 49–249 NOK. Mezery: Hamsun (~20 románů bez vydání), Undset, polární lit.
  Nové nástroje: `analyza_trhu.py` (přísná detekce jazyka, párování autora), `nbno.py` (nb.no API zdarma, ALTO OCR,
  vícesvazková vydání), `vyber.py` (kandidati.toml → katalog.json), zdroj `nbno:` v `stahni.py`, `[trhy.nb]` v trhy.toml.
  Záloha katalogu před NB: `data/katalog.pred-nb.json`. Výběr: 80 OK, 3 bez zdroje, Jenny vynechána (Passerino 12 NOK).
  Stahování NB spuštěno na pozadí: `logy/stahni-nb.log`.
- 3. 12. ~3:30 (Claude): nbno.py vylepšen (čísla stran podle posunu, značky archů, kontrola a souvislé číslování
  kapitol, části „Jørundgård – I“, chráněná vydání bez stran se přeskočí `pristupne()`). Sult z Gutenbergu 30027
  (korekturovaný), Gutenberg čištění poznámky přepisovatele v `stahni.py`. Běží `prefetch_nbno.py` (keš ALTO,
  `logy/prefetch-nb.log`), pak `stahni.py --trh nb --jen-ok --force` (z keše). Brief pro aparát:
  `analyza-trhu/nb/REDAKCE-BRIEF.md`; aparát Sult (Antigravity, 1. 12.) ponechán.
  DALŠÍ KROK: po stažení kontrola zdrojů (slova vs. odhad, nadpisy), aparát 78 knih (subagenti po ~10),
  `katalog.py ceny --trh nb`, obálky (`obalky.py --trh nb --force`), EPUB, balíčky, audit, verify, upload.
- 3. 12. dopoledne (Claude): parser `nbno.py` výrazně vylepšen (horní indexy, lokální posun čísel stran, archové značky,
  poziční nadpisy kapitol s chybami OCR, „X. Kapitel“/„Hapitel“, pojmenované kapitoly literatury faktu, popisky obrázků,
  zástupné nadpisy podle polohy textu, navazování číslování svazků). Nový `opravy_zdroju.py` + `analyza-trhu/nb/opravy.toml`
  (ruční začátek/konec každé knihy: pryč reklamy, moderní úvody a poznámky – chráněné!, recenze, errata; surové kopie
  `data/cache/zdroje-surove/`), `kontrola_zdroju.py` (slova, kapitoly, šum OCR po oknech), `kontrola_stran.py` (ztracené strany).
  Pořadí: `stahni.py --trh nb --jen-ok --force` → `opravy_zdroju.py --trh nb` → `kontrola_zdroju.py --trh nb`.
  ODLOZENO (pole `vynechat` v kandidati.toml, podpora ve `vyber.py`): Splinten av Troldspeilet (nečitelné OCR), Friluftsliv
  (dtto), Fram over Polhavet a Sydpolen (struktura OCR), Troldskab (chybějící text na ilustracích), básně Det vilde Kor,
  Welhaven, Obstfelder, Nordlands Trompet a veršované drama Wessel (verše z OCR bez řádků). Jiná vydání: Paa ski (1890 úplné),
  Arne (pozdější vydání, 1868 má prázdnou 1. stranu), En glad Gut (1868, ne americké školní), Albertine (1886),
  I Cancelliraadens Dage (1916), Fiskerjenten/Nordlands/Wessel (bez ALTO).
  DALŠÍ KROK: aparát 68 knih (7 subagentů podle `analyza-trhu/nb/REDAKCE-BRIEF.md`), pak ceny, obálky, EPUB, balíčky, audit, verify, upload.
- 3. 12. odpoledne (Claude): aparát 68 knih napsán 7 subagenty (Undset/Hamsun/polární/klasici), validace 69/69 OK.
  Subagenti našli vady zdrojů → opraveno: Olav Audunssøn og hans Børn (byla jen 2. část; teď 1944 sv. 1 + 1949 sv. 2,
  186 tis. slov), De knyttede Næver (svazek obsahoval 3 Frichovy romány → jen kap. 0–8), živá záhlaví a archové značky
  („6 — Hamsun: Benoni.“, „Krohg: Albertine. 1“) automaticky v `opravy_zdroju.py` (vzory z názvu a autora), názvy
  povídek ve sbírkách (Siesta, Stridende Liv, Fattige Skjæbner), Glahns død v Panu, Kong Artur. Nové volby opravy.toml:
  ponechat_kapitoly, nazvy_poradi, sloucit, smazat_odstavce, nahradit, konec_doplnit, bez_zahlavi.
  Ceny: min 19, med 39, max 55 NOK. Obálky 69 (typografické, 0 API). EPUB 70× PASS, balíčky 69, audit 0 krit./0 var.
  Otevřené: Madame Dorthea (OCR r→t v celém textu), Sværmere (rozházená poslední strana), Familien paa Gilje
  (konec uprostřed věty) – hledám jiná vydání. Verify běží (`logy/verify-nb.out`).
- 3. 12. večer (Claude): NB nahráno **69/69 OK** (`logy/upload.tsv`). Opraveny ještě Madame Dorthea (vydání 1939),
  Sværmere (konec podle 1904), Familien paa Gilje (konec z vydání 1956), doslov Gilje.
- 3. 12. (Claude): FI analýza (56 autorů): 1 064 děl, Cairn Press 2,99/5,49 € (celý PG), Apple „Public Domain“ zdarma
  ~150 kánon, E-artnow 0,99, Otb 1,99, Saga 4,99–19,99. Výběr 49 (Kalevala úplná 1849 jako výjimka z duplicit –
  jiujirka2 má jen zkrácenou 1862). Nástroje rozšířeny o fi/hu/ro/ca/sk, verše v EPUB (odstavec s \n = p.verse),
  `kalevala_zdroj.py`. gutenberg.org vrací 503 → zdroje přes zrcadlo `gutenberg.pglaf.org/cache/epub/`.
  Brief `analyza-trhu/fi/REDAKCE-BRIEF.md`. DALŠÍ: stažení, kontrola, aparát (subagenti), ceny, obálky, EPUB, upload.
- 3. 12. noc (Claude): FI zdroje staženy (zrcadlo pglaf), opravy: dělení podle obsahu/vzoru (`rozdelit_obsah`,
  `rozdelit_vzor`), kódování ‰→ä (`kodovani_mac`), titulní listy PG fi automaticky, úvod A. Simelia (†1959, chráněný)
  v Kevättä ja kesää vyřazen. Ceny FI 1,99–2,99 €. 5 subagentů píše aparát (brief `analyza-trhu/fi/REDAKCE-BRIEF.md`).
- HU: analýza + strategie (`analyza-trhu/hu/STRATEGIE.md`). Naše jiujirka2 (Libri Perennes, 44 HU) vyloučeno z
  konkurence přes Apple ID z reportu (`vyber.vlastni_apple_id`). Zdroje MEK (`mek.py`, `mekzip:` v stahni.py) + PG.
  58 OK. Stahování běží (`logy/stahni-hu.log`). Pozor: MEK zipy mají poznámky „[VISSZA]“ a čísla kapitol jako
  odstavce → při kontrole zdrojů `smazat_vzor`/`rozdelit_vzor` v `analyza-trhu/hu/opravy.toml`.
- 3. 12. (Claude): FI aparát 47/47 (5 subagentů), opravy podle jejich nálezů (roky v katalogu, kódování ƒ/÷,
  `nadpis_odstavce`, `precislovat`, názvy oddílů Tyttö ruusutarhassa, Helena, Onnelliset, Erämaan lapset).
  EPUB 47 PASS, balíčky 47, audit 0/0, Kalevala verše OK. Upload FI běží (`logy/upload-fi.out`).
  HU brief `analyza-trhu/hu/REDAKCE-BRIEF.md`; stahování HU běží.
- 3. 12. (Claude): FI nahráno **47/47 OK**. HU zdroje staženy (MEK/PG) a vyčištěny: výchozí HU pravidla v `opravy_zdroju.py`
  (poznámky moderních editorů [VISSZA] a značky [n] pryč – chráněné; obsah/opravy/Függelék pryč jen u kapitol < 2000 slov;
  dělení podle verzálek a čísel u MEK; titulní kapitoly „Autor – Název“). Odloženo: A Pendragon-legenda (MEK pod CC BY-SA 4.0
  – nelze s DRM), Mennyei riport (struktura). Ceny HU 299–599 Ft (med 299). Obálky HU hotové. 7 subagentů píše aparát.
- 3. 12. (Claude): HU aparát 55/55 (7 subagentů). Nálezy → opravy: Jókai/Mikszáth/Eötvös měly z PG jen 1. svazek →
  nový zdroj `pgmulti:id1+id2(+id3)` ve stahni.py (10 knih), aparát přepsán podle celých textů; editorské texty pryč
  (Schöpflinův úvod Noszty, Rákosi u Zord idő, esej BÁRÓ EÖTVÖS JÓZSEF, JEGYZET, Mannův dopis v Nero – neznámý
  překladatel); Így írtok ti odloženo. HU: poznámky ponechány u PG (autorské), u MEK pryč (editorské). Nové volby:
  `sloucit_nazvy`, titulní/poznámková kapitola s názvem knihy. EPUB 56 PASS, balíčky 55, audit 0/0. Upload HU běží.
  RO: `[trhy.ro]`, `analyza-trhu/ro/autori.txt` (33 autorů ≤1955; Sadoveanu/Arghezi/Bacovia/C. Petrescu chránění).
- 3. 12. (Claude): HU nahráno **55/55 OK**. RO: analýza (125 děl, medián 9,99 lei, kánon z velké části chybí), strategie,
  výběr 47 z ro.wikisource (`analyza-trhu/ro/wikisource.json`), brief `analyza-trhu/ro/REDAKCE-BRIEF.md`. Stahování běží.
- 3. 12. (Claude): RO stažení #1: 44/47; nalezena chyba – Wikisource API vrací podstránky abecedně → kapitoly Mara,
  Ciocoii … byly přeházené. Oprava v `stahni.py` (_wikisource_parse řadí podle pořadí odkazů na hlavní stránce).
  Výchozí pravidla RO v `opravy_zdroju.py`: kapitoly „Note“ a značky [n] pryč, u dramat scény sloučeny do jednání
  (`sceny_do_jednani`, scéna zůstane mezititulkem). Ispirescu Legende odloženo (rozcestník). Stahování #2 běží.
  Ověřeno: žádná dříve nahraná kniha (DE/PT/DA/NL/ES/NB/FI/HU) nemá zdroj z Wikisource → chyba se jich netýká.
- 3. 12. dopoledne (Claude): RO nahráno **46/46 OK** (ceny 3,99–7,99 lei, med. 4,99). Rozhodnutí o rozsahu katalogu podle
  potenciálu (tabulka nahoře): HU ~127, RO ~95, FI ~65, NB beze změny, pak CA a SK.
  HU rozšíření: staženo 72, odloženo 8 – CC BY-SA na MEK (Boldog világ, Magneta, A patronus; kontrola licence v surových
  zdrojích, staré HU knihy čisté), struktura (A kapitány, Két választás, Zivatar pékéknél, No még öggyet), duplicita Akli Miklós.
  Opravy nástrojů: MEK zlomy oddílů (`§§ODDIL§§` → římské oddíly u knih bez kapitol), MEK nadpisy z kotev `<a name>` + centrovaný
  odstavec (`_mek_nadpisy`), PG nadpisy z obrázků (`_nadpisy_z_obrazku`, Mire megvénülünk), obsah na začátku MEK se už neslije
  s 1. kapitolou (dřív mohl s ní zmizet – Rab oroszlán), kapitola s obsahem „ELSŐ FEJEZET …“ pryč, vždy pryč errata/licence PG/
  reklamy, titulní list každého svazku pryč, „poslední kapitola = název → poznámky“ jen < 5 000 slov, HU dramata `sceny_do_jednani`
  (i „ELSŐ JELENET“), nová volba `vzor_nadpisu_odstavce` (Forr a bor).
  Kontrola nahraných HU knih proti novým zdrojům: **Rózsa Sándor a lovát ugratja** měla 2. díl označený „Jegyzetek“ a chyběly
  nadpisy kapitol → opraveno (50 kapitol), **Fekete gyémántok** měla errata, **A podolini kísértet** slitou 1. kapitolu →
  všechny 3 přestavěny a znovu nahrány OK (záloha `logy/upload.pred-hu-opravy.tsv`).
  RO rozšíření: analýza +19 autorů (Teodoreanu, Gib Mihăescu, V. I. Popa, Lovinescu, Ghica, Russo, Rosetti…), seznamy děl
  z ro.wikisource (`analyza-trhu/ro/wikisource-autori.json`), 51 nových kandidátů, sbírky přes nový zdroj `wsmulti:ro:A|B|…`.
  Vynecháno: Cantemir a Neculce (text z cyrilice, nejistá novodobá transkripce), verše (Pann, Davila, Goga).
- 3. 12. odpoledne (Claude): HU aparát 64 knih (6 subagentů). Podle jejich nálezů odloženo dalších 9: duplicity a překryvy
  (Besztercze ostroma = Beszterce ostroma už vydaná; A sipsirica je celá v Mikor a mécses…; Téli zöld se kryje s Véres könyv
  a Erdélyi képek; A háromszínű kandúr a Szüleim gyémántja voltam jsou moderní výbory MEK), rozbitá struktura (Pernye,
  Béla a buta, Boldog halál szekerén, Szunyoghy miatyánkja). Kontrola překryvů textu mezi HU knihami (otisky odstavců).
  Parser: nadřazený nadpis bez textu („A VARCHONITÁK.“ + „I.“) se už nezahazuje (`events_to_chapters`), PG odsazené
  nadpisy (`margin-top ≥ 3em`, Harhama), podstránky Wikisource předřadí název části („OCTOMBRIE – 1“), osiřelé značky
  poznámek „slovo1)“ pryč i z nadpisů, název kapitoly z 1. odstavce („III. FEJEZET.“ + „AZ ÉN MESTERSÉGEM…“).
  Nahrané HU s novými nadpisy částí znovu: Az arany ember, Egy az Isten, Névtelen vár, Tündérkert.
  RO rozšíření: 51 → 38 OK (Wikisource u Teodoreana jen útržky; Gib Mihăescu Rusoaica/Zilele/Brațul jako OCR bez kapitol;
  Mușcata – slité repliky). Výchozí RO: licenční patička Wikisource pryč, slité repliky rozděleny (`rozdelit_dialogy`).
  FI rozšíření 14 (Tähtien turvatit 2–3, Harhama, Martva, Miekka ja sana, Wilkuna, Talvio, Alkio, Järnefelt…).
  CA: analýza (126 děl, 0 zdarma, medián 5,99 €, slabá poptávka), strategie, 33 děl z Viquitexts. Pozor: ve Španělsku
  80 let pro autory zemřelé před 1987 → jen úmrtí ≤ 1945. Detekce katalánštiny v `katalog.py`, štítky CA v builderu.
- 3. 12. večer (Claude): **Kontrola konkurence podle názvu** (`kontrola_konkurence.py`, doplněk k `vyber.py`, který hledá
  podle autora): hledání každého díla názvem v obchodě trhu, u sbírek `wsmulti:` i jednotlivé texty. Výsledek
  (`logy/kontrola-konkurence-<trh>.tsv`): RO 37/38 OK (1 falešný nález – angl. překlad), HU 54/55 OK (Egy magyar nábob 5 vydání
  od 399 Ft – ponecháno, my 299), FI 14/14, CA 32/33 (Tirant lo Blanc 5 vydání → odloženo). Žádné nové vydání zdarma.
  Pravidlo: obě kontroly PŘED stahováním a aparátem (pokyn uživatele).
  HU nahráno 110/110 OK. RO: podle agentů odloženo dalších 9 (moderní edice / překlad neznámého překladatele / OCR):
  Avatarii (Eminescu), Russo, Rosetti, Holban ×2, Minulescu, Sebastian Ultima oră, Femeia de ciocolată, Hogaș Amintiri.
  Z RO sbírek vyřazeny texty: Creangă – obscénní Ionică cel prost a Povestea poveștilor, useknutý Făt-Frumos fiul iepei,
  Bratu; Slavici – Ispirescův Împăratul șerpilor, novodobý Stan Bolovan, rozcestník Comoara; Gârleanu – Furnica; Negruzzi –
  překlad Zuma. FI roky opraveny podle titulních listů, Viimeiset luostariasukkaat (název). CA: 10 dalších odloženo
  (Viquitexts – slité odstavce z ProofreadPage, zlomky), zbývá 16.
- 3. 12. večer (Claude): RO nahráno 75/75, FI 61/61. CA: podle agentů odloženy další 5 (La dida je román Feliu i Codiny
  a neúplný, Els vells a Dietari – rozbitý zdroj, La festa del blat – zkrácený sešit s převyprávěním editora, Sang nova –
  rozházená struktura). Výchozí CA pravidla: zdvojené odstavce, název kapitoly v 1. odstavci, „Capítol II – II“, poznámky ↑.
  La papallona bez francouzského Zolova dopisu. CA nahráno **11/11 OK** (1,99–2,99 €, jazyk `cat`, verify OK).
  DALŠÍ: SK (domácí klasika) – analýza; po ní ET/SL/LT test. Volitelně: La Medeleni z jiného zdroje než Wikisource.
- 3. 12. odpoledne/večer (Claude): **La Medeleni I. Hotarul nestatornic** (Teodoreanu, LP_RO_0048) – v RO obchodě rumunsky
  vůbec není. Zdroj: archive.org sken vydání Cartea Românească (20. léta, z Muzeul Digital al Romanului Românesc), vlastní OCR
  (Tesseract + ron tessdata_best, lokálně, `data/cache/medeleni/`), korektura 4 subagenty stranu po straně proti skenům
  (doplněny vynechané řádky, pomlčky replik, pravopis vydání zachován, zjevné tiskové chyby opraveny), kontrola úplnosti
  po stranách. Zdroj má `source_kind = ocr-korektura` → `opravy_zdroju.py` ho nemění. Nahráno OK (5,99 lei).
  Díly 2–3 (Drumuri, Între vânturi) volně dostupné nejsou. MDRR má i další volné meziválečné romány (Papadat-Bengescu,
  Lovinescu, Holban, Minulescu…) – možné rozšíření RO stejnou cestou.
  **Malý test ET/SL/LT** (nástroje rozšířeny o et/sl/lt: detekce jazyka, štítky, šablony, audit):
  SL obchod prázdný (jen souborná díla 9–14 €) → 16 děl školního kánonu z Wikiviru, 2,49 €; hlavička Wikiviru („Dovoljenje…
  javni domeni“) v 17 kapitolách odstraněna obecným pravidlem. ET obchod prázdný → 8 děl (Vilde, Kreutzwald, Bornhöhe, Jaik).
  LT: poptávka (411 hodnocení), ale kánon za 0,49 €/zdarma → jen Šatrijos Ragana (Vincas Stonis…); Lazdynų Pelėda odložena
  (pseudonym dvou sester, Lastauskienė †1957 → chráněno), Kudirka odložen (překlad + antisemitská báseň).
  Nahráno: SL 16, ET 8, LT 1 OK. Pozor: upload SL se na chvíli překryl se starším během (krátce víc než 2 Transportery).
  DALŠÍ: vyhodnotit prodeje testu (SL/ET/LT) za několik týdnů; SK analýza; RO rozšíření z MDRR.

# NB (norština, obchod NO): analýza trhu a strategie

3. 12. 2026, `analyza_trhu.py --trh nb --country no`, 79 autorů (úmrtí ≤ 1955), celá nabídka každého autora
v norském Apple Books (iTunes Search, `attribute=authorTerm`, limit 200), jen vydání v norštině/dánštině.
Data: `dila.tsv`, `autori.tsv`, `souhrn.json`, `raw/`.

## Co je na trhu

| Ukazatel | Hodnota |
|---|---|
| autorů s nějakým vydáním | 47 / 79 |
| děl s nabídkou | 301 (342 vydání) |
| díla s vydáním zdarma | 26 (8,6 %) |
| ceny placených vydání | min 8, Q1 25, **medián 25**, Q3 62 NOK |
| hodnocení celkem | 398, z toho ~360 lidové pohádky (Asbjørnsen & Moe), jinak Ibsen 28, Nansen 10, Hamsun 6 |

Hlavní konkurenti:
- **E-artnow (CZ), řada „(Kommentert)“, 25 NOK**: od 2023 pokryl skoro celý kánon (Bjørnson, Kielland, Lie, Skram,
  Collett, Garborg, Duun, Grieg, Normann, Zwilgmeyer, Kinck, Obstfelder, menší díla Undset…).
- **Ublu Tuba, 8 NOK**: celý Ibsen (2012). Ibsen má navíc 4 tituly zdarma (Vildanden, Hærmændene, Nora, Kjæmpehøien).
- **Gyldendal / Saga (Lindhardt & Ringhof) / Cappelen, 49–249 NOK**: Hamsun, Undset, Collett, Peer Gynt, Synnøve.
- **Passerino, 12 NOK**: jednotlivé tituly (Undset Jenny, Hamsun Hunger).

Poptávka: placených hodnocení je minimum. Norský obchod je malý (0,6 mil. kupujících iOS) a klasiku kupuje málo.
Realistické čekání: desítky prodaných kusů měsíčně za celý trh, ne stovky. Proto vybírat díla s nejsilnějším
jménem a s mezerou v nabídce.

## Mezery (kde jsme sami nebo nejlevnější)

1. **Hamsun (volný od 1. 1. 2023):** levně (25 NOK) jen Sult, Victoria, Markens grøde. Mysterier 49, Sværmere
   a Paa gjengrodde stier 85. **~20 románů nemá norské e-vydání vůbec**: Pan, Redaktør Lynge, Ny jord, Siesta,
   I æventyrland, Kratskog, Stridende liv, Under høststjærnen, Benoni, Rosa, En vandrer spiller med sordin,
   Børn av tiden, Segelfoss by, Den siste glæde, Konerne ved vandposten, Siste kapitel, Landstrykere, August,
   Men livet lever, Ringen sluttet + dramata.
2. **Undset (volná od 2020, Nobelova cena):** Kristin Lavransdatter I–III 79–129 NOK, Olav Audunssøn 129 NOK,
   nic levného. Bez vydání: Fru Marta Oulie, Gymnadenia, Den brændende busk, Den trofaste hustru, Splinten av
   troldspeilet, Fattige skjæbner, De kloge jomfruer, Madame Dorthea, Kong Artur.
3. **Polární literatura** (jediná kategorie s hodnocením mimo pohádky): Nansen Fram over Polhavet (nic),
   Amundsen Sydpolen, Nordvestpassagen (nic), Mitt liv som polarforsker (59).
4. **Nepokrytí autoři:** Aanrud (Sidsel Sidsærk, Fjeldmus — školní četba), Petter Dass (Nordlands Trompet),
   Aukrust, Nygard, Moren, Kittelsen (Troldskab, Svartedauen), Ivar Aasen, Welhaven, Heiberg, Elster.
5. **Kánon pokrytý jen E-artnow za 25 NOK:** můžeme být o úroveň levnější (19 NOK) a s plným aparátem.

## Strategie NB

1. **Výběr (~60 knih, pořadí priority):**
   - A: Hamsun všechny romány bez levného vydání (~20) a Undset Kristin I–III, Olav Audunssøn I–II + díla bez vydání (~12);
   - B: polární literatura (Nansen, Amundsen, ~5);
   - C: nepokrytí autoři, jen díla se školním nebo národním věhlasem (~10);
   - D: zbytek do ~60 z hlavního kánonu, který má jen E-artnow (Bjørnson, Kielland, Lie, Skram, Collett, Garborg, Duun).
   - Vynechat: všechno s vydáním zdarma (pohádky Asbjørnsen & Moe, část Ibsena) a Ibsena za 8 NOK (nelze podlézt
     a nižší než 19 NOK nedává s aparátem smysl).
2. **Cena (NOK, `trhy.toml`):** strop podle délky ≤ 5 tis. slov T5 19 · ≤ 25 tis. T7 29 · ≤ 60 tis. T9 39 ·
   ≤ 110 tis. T10 45 · víc T12 55. O úroveň pod nejlevnější cizí vydání, **dno T5 19 NOK** (`min_tier = 5`).
   V praxi: proti E-artnow 19 NOK, Hamsun/Undset bez levné konkurence 39–55 NOK (pořád pod polovinou Gyldendalu).
3. **Zdroje textu:** Národní knihovna nb.no (API zdarma, ALTO OCR, volná díla „EVERYWHERE“), Runeberg
   (Hamsun Samlede verker 1963–64), bokselskap.no, no.wikisource. Pravopis podle zdrojového vydání; u starších
   textů dánsko-norský (tak je prodávají i konkurenti).
4. **Teritoria:** jako u ostatních (`balicky.py`): US blok pro díla vydaná 1931+ (pozdní Hamsun, Undset),
   MX/CO/GT/HN podle úmrtí (Hamsun 1952 a Undset 1949 → MX, CO; Hamsun i GT/HN).
5. **Kvalita:** OCR z nb.no/Runebergu se čistí (dělení slov, záhlaví stran, čísla stran) a kontroluje vzorkem;
   redakční aparát v norštině (bokmål) píše Claude v session.

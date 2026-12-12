# DA (Apple Books Danmark): strategie výběru

Soubor založen ve vlně 3 (dříve pro da neexistoval; výběr vln 1–2 je jen v `data/katalog.json`, `zdroje-davka2.tsv`).

## Vlna 3 (agent E, 11. 12. 2026)

**Výsledek:** 13 kandidátů v `kandidati.toml` (A 5, B 7, C 1), ~760 000 slov.

### Postup
1. Zdroje: (a) všech 459 stránek `Indeks:` na da.wikisource (API, pole `Status`): 27 × F (færdig), 336 × K;
   literární díla mimo katalog prověřena, hlavní namespace rozložen na stránky děl (odkazy z obsahu, i z obsahu
   transkludovaného ze stránek `Side:`), u každé podstránky ověřena existence a rozsah (`<pages from to>`), slova
   odhadnuta podle vzorku 2 stran × počet stran; (b) PG `pg_catalog.csv`, 84 dánských titulů, slova spočítána z textu;
   (c) SKS TEI (kb-dk/SKS_tei, kritická korigovaná edice, už použitá pro Frygt og Bæven ad.), slova z XML bez poznámek.
2. Vyřazeno vše z `data/katalog.json` (trh da, 160 záznamů, všechny statusy).
3. `vylouceni.py dilo --trh da` u každého kandidáta: vše PONECHAT, kromě Kipling a Machiavelli = RUCNE
   (jiné dílo téhož autora v plánu překladu: *The Light That Failed*, *La mandragola*) → ponecháno.
4. iTunes Search API `country=dk&media=ebook` podle názvu: dánská vydání téhož díla 0–3, žádné zdarma, nejlevnější
   placené ≥ 29 DKK (naše min. 15 DKK).

### Kandidáti
| sk. | autor | dílo | zdroj | vydání v DK (min. cena) |
|---|---|---|---|---|
| A | Søren Kierkegaard | Philosophiske Smuler (1844) | SKS TEI | 0 samostatně |
| A | Søren Kierkegaard | Kjerlighedens Gjerninger (1847) | SKS TEI | 1 (99) |
| A | Søren Kierkegaard | Indøvelse i Christendom (1850) | SKS TEI | 0 samostatně |
| A | Leonora Christina Ulfeldt | Jammers-Minde (vyd. 1869, S. Birket Smith †1901) | PG 41072 | 3 (42) |
| A | Herman Bang | Liv og Død (1899) | WS, index F | 3 (29) |
| B | C. Henrik Scharling | Ved Nytaarstid i Nøddebo Præstegaard (1862) | PG 38220 | 2 (42) |
| B | Knud Rasmussen | Under Nordenvindens Svøbe (1906) | PG 34747 | 2 (42) |
| B | Sophus Schandorph | Det gamle Apothek (1885) | WS, index F, 33 kapitol | 1 (99) |
| B | Harald Kidde | Den Anden (1909) | WS, index F | 1 (69) |
| B | Peter Nansen | Unge Mennesker (1883) | WS, index F | 1 (69) |
| B | Christian Winther | Fire Noveller (1843) | WS, index F | 0 |
| B | Niccolò Machiavelli | Fyrsten (přel. J. C. Barth, 1876) | WS, index K | 2 (69) |
| C | Gustaf af Geijerstam | Fattigfolk (přel. Peter Nansen †1918, 1884) | WS, index F | 0 dánsky |

Poznámky pro zpracování: u `wsmulti` se kapitoly jmenují podle stránek („Det gamle Apothek/1“, „Den Anden/1“),
názvy kapitol nastavit při čištění. Fyrsten: podstránka „Bilag“ na WS chybí (příloha, vynechána). Jammers-Minde obsahuje
úvod a poznámky editora Birket Smitha (PD) – ponechat, nebo zkrátit při redakci.

### Zamítnuto
- **V plánu (VYLOUCIT):** Mill, Om Friheden (WS K, 1876) – `1005-mill-om-friheden`.
- **Neúplný zdroj na WS:** Kipling, Den Nye Junglebog (kap. 4–6 chybí); E. Brandes, Det unge blod (jen 15 stran
  z knihy); Sacher-Masoch, Jødiske fortællinger (hlavní stránka bez podstránek).
- **Krátké (< 8 000 slov):** Kierkegaard, Dette skal siges (WS F).
- **5+ vydání / levně:** Boothby, Doktor Nikola (PG, 4 vydání, jedno 15 DKK; vynecháno pro slabý potenciál).
- **Překladatel bez data úmrtí a překlad po roce 1900:** Doyle, Etienne Gerards Bedrifter (Salskov); Marsh, Glyn (PG).
- **Nízký potenciál (ponecháno jako rezerva, vše PONECHAT, 1–2 vydání po 42–99 DKK):** PG Bauditz Absalons Brønd,
  Mylius-Erichsen Strandingshistorier, Zahle Vildsomme Veje, Breum Hyld og Humle, Østergaard Et Ægteskabs Historie,
  Gnudtzmann Det stille Vand, Bondesen Skovstrup-Folk, Hjortø (Støv og Stjærner, Hans Råskov, To verdener),
  Tang Kristensen Fra Mindebo, Ussing Af mit Levned; SKS Kierkegaard Lilien paa Marken (16 000 sl., 0 vydání),
  Til Selvprøvelse, Synspunktet, Stadier paa Livets Vei, Afsluttende uvidenskabelig Efterskrift.

### Co by šlo získat dalšími zdroji
- Holberg (komedie Den Vægelsindede, Henrik og Pernille, Den pantsatte Bondedreng, Det lykkelige Skibbrud: v DK
  0–1 samostatné vydání) a Schack, Phantasterne (2 vydání): na da.wikisource bez hotového indexu; čistý text je v ADL
  TEI (kb-dk/public-adl-text-sources), kvalitu je třeba ověřit (část ADL je OCR).
- Kierkegaard: další spisy v SKS TEI (viz rezerva).
- Runeberg: jen výslovně korigované texty; v této vlně nepoužit.

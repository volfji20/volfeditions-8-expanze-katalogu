# NL (nizozemština, Apple Books Nederland a België, EUR): analýza trhu a strategie

10. 12. 2026, agent E. Data: `analyza_trhu.py --trh nl` (57 autorů, úmrtí ≤ 1955, celá nabídka každého autora
v NL Apple Books), `dila.tsv`, `autori.tsv`, `souhrn.json`, `raw/`. Cena: `trhy.toml` → `min_tier = 2` (0,99 EUR).

## Co je na trhu

| Ukazatel | Hodnota |
|---|---|
| autorů s nějakým vydáním | 48 / 57 |
| děl s nabídkou | 384 (599 vydání) |
| díla s vydáním zdarma | 72 |
| ceny placených vydání | min 0,49, Q1 2,49, **medián 4,99**, Q3 5,49 EUR |
| hodnocení celkem | 713 u 22 děl: Couperus 267, Kieviet (Dik Trom) 165, Multatuli 128, Van Eeden 92, Van Lennep 29 |

Poptávka je soustředěná na pár jmen (Couperus, Multatuli, Dik Trom, Van Eeden) a na indickou literaturu
(Max Havelaar 123 hodnocení, De stille kracht, Eline Vere). Konkurence: řady „(Geannoteerd)“ za 0,49–1,99 EUR
a DBNL-přetisky za 2,99–5,49 EUR; volné PG-epuby za 0 EUR (proto 48 našich položek `ZDARMA_VYNECHAT`).

## Stav po vlně 1
`data/katalog.json`: 130 položek NL (79 OK, 48 ZDARMA_VYNECHAT, 3 VYLOUCENO). Vlna 1 vybrala skoro celý
nizozemský Gutenberg u kanonických autorů (Couperus, Buysse, Conscience, Heijermans, Borel, Louwerse, Vondel…).
Účet jiujirka2 (Volf-Books) navíc už má řadu NL PG-titulů (Eline Vere, De Zwarte Kost, De Geest van China,
Holland en de oorlog, Thijsse Friesland, Bilderdijkovu Luchtreis aj.), `vylouceni.py` je vyřazuje.

## Vlna 2 (10. 12. 2026)

Postup: všechna nizozemská díla PG (`pg_catalog.csv`, jazyk nl) od 57 analyzovaných autorů, která ještě nejsou
v katalogu (85 záznamů) → odstraněna díla jiných osob se stejným příjmením (Ida Heijermans, E. F. E. Douwes Dekker,
Kloosterman…), překlady a výbory → kontrola konkurence (`vyber.konkurence` nad `raw/`) a `vylouceni.py dilo`
u každého → ruční kontrola textu (úplnost, autor úvodu/ilustrací, rozsah slov z PG txt).

**Výsledek: 22 kandidátů** (`kandidati.toml`), všichni zdroj PG, všichni `vylouceni.py` = PONECHAT.

| Skupina | Díla |
|---|---|
| A (6) kánon | Busken Huet *Lidewyde*, De Meester *Geertje*, Daum *„Ups“ en „downs“*, Potgieter *Jan, Jannetje… / Het Rijksmuseum*, A. de Wit *Orpheus in de dessa*, Querido *Menschenwee* |
| B (7) známá díla | Daum *Goena-goena*, *Indische menschen in Holland*, *Aboe Bakar*; Timmermans *Begijnhof-sproken*, *Het Kindeken Jezus in Vlaanderen*; Heimans & Thijsse *In sloot en plas*; Querido *Napoleon* |
| C (9) doplněk | Daum *Nummer Elf*, *H. van Brakel*, *L. van Velton-Van der Linden*, *De Hogerveldt's*; Van Lennep *Vermakelijke anekdoten*; Andriessen *De Prins en Johan de Witt*, *Uit ons dorp*, *De erfenis eener moeder*; Kieviet *De twee broeders* |

Klíčová mezera: **P. A. Daum** (kánon indické literatury, „předchůdce Couperuse“) nemá v NL obchodě žádné vydání
a PG má 8 jeho románů; ostatní kandidáti mají nejvýš 1–3 placená vydání za 1,99–12,99 EUR.

Zamítnuto (33 z 55 prověřených):
- **vyloučení (účet jiujirka2):** Buysse De Zwarte Kost, Borel De Geest van China, Thijsse Friesland,
  A. de Wit De drie vrouwen in het Heilige Woud, Verwey Holland en de oorlog, A. Jacobs De Vrouw, Bilderdijk
  Kort verhaal van eene aanmerkelijke luchtreis (na účtu pod zkomoleným názvem „Kort Verhaal van eene Aanduiding“).
- **vydání zdarma:** Van Lennep Ferdinand Huyck, De roos van Dekama, De pleegzoon, Vertellingen; Louwerse
  In het schemeruur; A. Jacobs De vrouw en de vredesbeweging, Brieven uit en over Amerika; A. de Wit Natuur en
  menschen in Indië; Perk Gedichten; Cats Spaens Heydinnetie; Potgieter Liedekens van Bontekoe; De Haan Jerusalem;
  Bilderdijk De ondergang der eerste wareld.
- **levná konkurence / 5+ vydání:** Timmermans Pallieter (5 vydání, od 0,49).
- **práva / úplnost:** Wolff & Deken Sara Burgerhart (PG 10400 je zkrácená školní úprava J. B. Meerkerka, ne celé
  dílo); Multatuli Woutertje Pieterse I–II (sestavila J. van den Bergh van Eysinga-Elias, †1957); Verkadeho alba
  Thijsse (Lente, Winter, Bosch en heide, De bonte wei, Langs de Zuiderzee, Texel, Paddenstoelen: obrazové
  publikace, ilustrátor Jan Voerman †1976, Koeman †1978); Andriessen Tusschen mal en dwaas (úprava díla
  C. Helmové) a De zilveren schaatsen (překlad Dodgeové, autorka není v analýze).
- **poezie / školní vydání s aparátem:** Hooft Granida (Zwolsche herdrukken, aparát J. H. van den Bosche),
  Huygens Hofwyck, Bilderdijk Mijn verlustiging.
- Poznámka: Kieviet *De twee broeders* má ilustrace A. Rünckela (†1956, volné od 1. 1. 2027); do té doby sázet bez ilustrací.

## Co by šlo získat dalšími zdroji
1. **DBNL (dbnl.org)**: kompletní díla Couperuse (Van oude menschen, De boeken der kleine zielen, De berg van licht,
   Psyche, Fidessa, Xerxes, Iskander, Herakles…: v obchodě 1–2 vydání za 2,99–9,99 EUR), Emantse (Een nagelaten
   bekentenis), Van Eedena (Van de koele meren des doods), Thijssena, Loveling, Van Schendela, Bredera, Wolff & Deken
   (celá Sara Burgerhart). Stahovač DBNL zatím neumí; DBNL texty volných děl jsou volně čitelné (TEI/HTML/PDF).
   Odhad: 40–60 dalších kandidátů s doloženou poptávkou (Couperus).
2. **Další autoři na PG (nl), mimo analýzu:** Melati van Java, J. J. Cremer, L. Penning, M. T. H. Perelaer,
   Jacob Dermout, Marie Ovink-Soer, Kees Valkenstein, Elias d'Oliveira, Henriette Roland Holst, Jan Ligthart
   (každý 3–4 díla). Před výběrem nutno doplnit `autori.txt` a pustit `analyza_trhu.py --trh nl`.
3. **Překlady na PG s volným překladatelem** (Verne 28, Lagerlöf 10, Scott, Dickens, Hugo, Alcott, Marryat…):
   vyžadují analýzu cizích autorů v NL obchodě a kontrolu úmrtí překladatelů.

## Vlna 3 (11. 12. 2026, agent E)

Postup: všechna nizozemská díla PG (`pg_catalog.csv`, jazyk nl), která nejsou v `data/katalog.json` (nl, všechny
statusy) ani v `kandidati.toml` (963 záznamů) → ručně vyřazeny časopisy (De Aarde en haar Volken), učebnice,
slovníky, kuchařky, obrazové a dětské publikace, díla autorů a překladatelů zemřelých po 1955 → zhruba 75 děl
prověřeno v iTunes Search API (`country=nl`, `media=ebook`, hledání podle názvu i autora; počítána jen
nizozemská vydání téhož díla, duplicitní záznamy podle `trackId`) → `vylouceni.py dilo` u každého kandidáta
→ kontrola PG textu (hlavička, překladatel, úvod, úplnost, počet slov).

Obchod NL je PG-přetisky nasycený: skoro každé PG dílo má 1 vydání za 5,49 EUR (sériový vydavatel) a známější
tituly k tomu „(Geannoteerd)“ za 1,99 EUR a volný epub za 0 EUR. Brali jsme díla s 1–3 placenými vydáními.

**Výsledek: 21 kandidátů**, všichni PG, všichni `vylouceni.py` = PONECHAT (u Zoly jen RUCNE na jiná díla
v plánu překladů, ne na tato).

| Skupina | Díla |
|---|---|
| A (5) kánon | Kartini *Door duisternis tot licht*; Krüseman *Een huwelijk in Indië*; Goekoop-de Jong van Beek en Donk *Hilda van Suylenburg*; Perelaer *Baboe Dalima*; Junghuhn *Licht- en schaduwbeelden uit de binnenlanden van Java* |
| B (10) známá díla | Maeterlinck *Het leven der bijen* (přel. Van der Wissel-Herderschee †1929); E. F. E. Douwes Dekker *Het boek van Siman den Javaan*; Melati van Java *Van slaaf tot vorst*, *Hermelijn*; Limburg Brouwer *Akbar*; Robbers *De roman van Bernard Bandt*; Zola *De drie steden: Rome*, *Parijs* (přel. Roldanus †1940; Lourdes už v katalogu); Foore *Bogoriana*; Platón *Phaidoon* (přel. Boutens †1943) |
| C (6) doplněk | Kielland *Vergif*, *Fortuna* (přel. M. Meijboom †1927); Dermout *Piong Pan Ho*; Karamati *Clara van Merenstein*; Van Groeningen *Een nest menschen*; Dioscorides (P. Harting) *Anno 2070* |

Těžiště je **indická a ženská literatura 19. století** (Kartini, Krüseman, Goekoop, Perelaer, Melati van Java,
Foore, Dermout, Karamati), navazuje na Dauma a Couperuse z vlny 1 a 2. Pozor pro `vyber.py`: autoři vlny 3
nejsou v `raw/` analýzy trhu (`konkurence` hlásí „autor není v analýze trhu“), konkurenci jsme ověřili ručně
(počty a ceny v komentářích `kandidati.toml`).

Zamítnuto (výběr z prověřených):
- **5 a více vydání:** Lagerlöf *Gösta Berling* (6), *Niels Holgersson* (5), *Christuslegenden* (6), *Ingrid* (5),
  *Vonken* (5); Huizinga *Herfsttij der Middeleeuwen* (5); Dickens *David Copperfield* (přel. Dutric, 5).
- **vydání zdarma:** Van Looy *Gekken*; Robbers *De vreemde plant*, *De bruidstijd van Annie de Boogh*; Cremer
  *Betuwsche novellen*, *Dokter Helmond en zijn vrouw*, *De lelie van 's-Gravenhage*; Vosmaer *Vogels van diverse
  pluimage*; Hamel *Verhaal van het vergaan van het jacht de Sperwer*; překlady Malot *Alleen op de wereld*,
  Spinoza *Ethica*, Dante *Hel*, Wilde *De profundis*, Rizal *Noli me tangere*, Murger *Kunstenaarsleven te
  Parijs*, Scott *Ivanhoe*, Tolstoj *Anna Karenina*, Wallace *Ben-Hur*, Erasmus *De lof der zotheid*.
- **úplnost:** Lagerlöf *Mårbacka* (Meijboomová, PG 76129: jen 17 kapitol a 40 tis. slov, anglický překlad
  Howardové má 35 kapitol; zkrácený výbor).
- **překladatel neznámý a překlad z 20. století:** Webster *Vadertje Langbeen*; Verne *Michael Strogoff*
  (Elsevier 1910, překladatel neuveden).
- **autor nebo překladatel †> 1955:** Nescio, Streuvels, Teirlinck, Baekelmans, Boudier-Bakker,
  Scharten-Antink, Jehu, Van Abkoude, Fabricius, Salomons, Rutten; Wilde *Dorian Gray* (Couperus-Baud †1960),
  Flaubert *Drie vertellingen* (Koenen †1959), Turgeněv (Saalborn †1973), Komenský (Oosterhuis †1980).
- **mimo pravidla:** Langendijk *Drie blyspelen* (rýmované veršované komedie), Van Ostaijen *Bezette stad*
  (typografická poezie), Hugo *De Ellendigen* (5 samostatných svazků PG).

## Zásoba pro další vlnu (ověřeno jen v obchodě, ne text)
Všechna s 1–2 placenými vydáními ≥ 1,49 EUR, `vylouceni.py` = PONECHAT: Melati van Java *In extremis*;
Dermout *Moderne schelmen*, *In de koffie*; Karamati *Zoo'n Nonna!*; Foore *Indische huwelijken*; Penning
*De Leeuw van Modderspruit*, *De Helden van Zuid-Afrika*, *De Scherpschutters van Zuid-Afrika*, *De ruiters van
Zuid-Afrika*; Cremer *Overbetuwsche novellen* (nářečí); Ovink-Soer *Vrouwenleven in de dessa*; Ten Brink,
Van Nievelt *Chiaroscuro*, Brusse, Hasebroek *Waarheid en droomen*, J. van Woude *Een verlaten post*, Van Hulzen
*De ontredderden*, Alberdingk Thijm *Karolingsche verhalen*, Ligthart *Jeugdherinneringen*; překlady Tagore
*De hoovenier* (Van Eeden †1932), Ebers *Eene Egyptische koningsdochter* (Rogge †1905), Hamerling *Aspasia*,
Hebbel *Judith* (Van Suchtelen †1949), Lagerlöf *Oud en nieuw*, *De groote betoovering*, *De wonderen van den
Antichrist* (po 4 vydáních).

## Co by šlo získat dalšími zdroji (doplněk k vlně 2)
DBNL zůstává hlavní rezervou (Couperus, Emants, Van Eeden, Van Schendel, celá Sara Burgerhart). Úplný překlad
*Mårbacky* by šlo hledat v DBNL/Delpheru. nl.wikisource.org jsme v této vlně neprocházeli.

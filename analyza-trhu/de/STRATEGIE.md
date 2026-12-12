# DE (němčina, Apple Books Deutschland): strategie výběru

## Vlna 2 (agent E, 10. 12. 2026)

**Výsledek: 37 kandidátů** (A 5, B 13, C 19, celkem asi 2,0 mil. slov) v `kandidati.toml`. Cíl byl asi 50. Zbytek
volných zdrojů ale buď má levnou konkurenci, nebo nejde o celé dílo, takže jsem dal přednost kvalitě před počtem.

### Trh
`analyza_trhu.py`: 101 autorů, 5 808 děl, 11 302 vydání, z toho 338 zdarma. Ceny placených vydání: min 0,49 ·
Q1 0,99 · **medián 1,99** · Q3 2,49 EUR. Hodnocení: 9 515 na 197 dílech (Kafka 3 303, Goethe 776, Lessing 611,
Busch 551, Fontane 441). Kánon pokrývají e-artnow, Musaicum a Null Papier za 0,49–0,99 EUR, často i souborně.
Naše dno je `min_tier = 2` = 0,99 EUR, takže kánon s vydáním za 0,49 brát nejde. Mezery jsou jen v méně
vydávaných dílech známých autorů.

### Postup
1. **Zdroje:** všech 528 německých textů z PG (lokální `pg_catalog.csv`) od 101 autorů trhu a 1 913 odkazů
   z autorských stránek de.wikisource. Většina Wikisource jsou básně a články, celých knih je tam málo.
   Dílo jsem bral, jen když stránka má stav „fertig“ nebo „korrigiert“ a celý text je na jedné stránce (vložené
   strany knihy nebo seriálu z Gartenlaube).
2. **Konkurence:** stejná logika jako `vyber.konkurence` (raw), navíc hledání podle klíčového slova v raw
   a **cílený dotaz na iTunes Search (autor + název, DE)** u každého kandidáta.
3. **Pravidla:** žádné vydání zdarma, nejvýš 4 vydání, nejlevnější placené vydání ≥ 0,99 EUR. Nesmí být
   v `katalog.json` (de, jakýkoli status). `vylouceni.py dilo` vrátil u všech 37 PONECHAT.

### Důležité zjištění pro `vyber.py` (raw nestačí)
Dotaz na autora (`attribute=authorTerm`, limit 200) **nevrací všechna vydání**. U 33 autorů je odpověď uříznutá
na 200–210 výsledcích (Gerstäcker, Heyse, Keller, Huch, Wieland, Raabe, Stifter, Zweig, Roth, Fallada…). Vydání
s jiným tvarem jména („E.T.A.“ místo „E. T. A.“) v raw chybí i u autorů pod limitem. Cílený dotaz našel
levná vydání nebo příliš mnoho vydání, která raw neukázal:
- Storm *Zur Chronik von Grieshuus*: vydání za 0,49 (raw ukázal 1 vydání za 0,99),
- Hoffmann *Das Majorat* 0,49; Gerstäcker *Inselwelt* 0,49 a *Aus dem Matrosenleben* 0,49,
- Gerstäcker *Der Kunstreiter* (9 vydání), *Herrn Mahlhubers Reiseabenteuer* (6), *Californische Skizzen* (5),
  *Unter Palmen und Buchen* (8); Keller *Dietegen* (6), *Der Schmied seines Glückes* (6).

Porovnání názvů ve `vyber.py` navíc nepozná varianty pravopisu: *Fantasiestücke in Callots Manier* za 0,49
(oproti „Callot's“), *Eine Gemsjagd in Tirol* za 0,49 (oproti „Tyrol“), *Leutnant/Lieutenant Gustl*. Proto jsem
každého kandidáta ověřil přímo v obchodě. `vyber.py` z raw tyto případy neodhalí.

Ze stejného důvodu: v katalogu má status OK z vlny 1 127 děl de. U 63 z nich je `min_paid` < 0,99 a u 77 je
5 a víc vydání. Podle dnešních pravidel by to byla LEVNA_KONKURENCE nebo MNOHO_VYDANI. Hlavní agent by měl
rozhodnout, jestli vlnu 1 přepočítat (`vyber.py --znovu`). Já ji neměnil.

### Výběr
**A (5), kánon nebo autor s poptávkou:** Keller *Das verlorene Lachen* (Seldwyla, 3 vydání od 0,99) ·
Ebner-Eschenbach *Dorf- und Schloßgeschichten* (Kreisphysikus, Jakob Szela, Krambambuli…; jako sbírka bez
vydání; PG svazek 2 Gesammelte Schriften, který se titulem i obsahem kryje se sbírkou z roku 1883) ·
Freytag *Das Nest der Zaunkönige* (Die Ahnen II, 3 vydání od 0,99) · Rosegger *Erdsegen* (1 vydání za 5,49) ·
Thoma *Briefwechsel eines bayrischen Landtagsabgeordneten* (1909, nejlevnější 0,99).

**B (13), známá díla:** Rosegger *Die Försterbuben*, *Sonderlinge* · Zschokke *Abaellino der große Bandit* ·
Huch *Wonnebald Pück* · Spielhagen *Was will das werden?* a *Was die Schwalbe sang* (velké romány z Gartenlaube,
v obchodě 1, resp. 0 vydání) · Sudermann *Stein unter Steinen* · Altenberg *Pròdromos* · Kraus *Die demolirte
Literatur* · Ganghofer *Dschapei* · Gerstäcker *Die Moderatoren* · Bonsels *Blut* · Heyse *Vetter Gabriel*.

**C (19), doplněk:** Rosegger (*Feierabende*, *Das Buch der Novellen I*, *Geschichten aus Steiermark*,
*Der Adlerwirt von Kirchbrunn*), Huch *Das Judengrab; Aus Bimbos Seelenwanderungen*, Altenberg *Neues Altes*,
*Fechsung*, Lasker-Schüler *Gesichte*, Uhland *Walther von der Vogelweide*, Gerstäcker *Aus zwei Welttheilen*
(pgmulti 2 sv.), *Kreuz und Quer* (pgmulti 3 sv.), *Ruine Wildenfels*, Möllhausen *Engelid*, *Das Haus in der
Schlucht*, Heyse *Marthas Briefe an Maria*, *Fräulein Johanne*, *Lorenz und Lore*, Lewald *Josias*, Suttner
*Ketten und Verkettungen*.

Rosegger je zastoupen 7 tituly, protože PG má jeho celé sbírky a v obchodě je od nich jen 1–3 vydání za
2,49–5,49. Cena: pro většinu výběru vychází podle délky 1,49–1,99 EUR, a to pod konkurencí nebo bez ní.

### Zamítnuto (hlavní důvody)
- **Vydání zdarma:** Goethe *Wilhelm Meister*, *Italienische Reise*; Wieland *Agathon*, *Oberon*;
  Gerstäcker *Nach Amerika!*; Lessing *Die Juden*, *Philotas*; Kafka *Der Mord*; Schnitzler *Der Mörder*;
  Raimund (všechny hry); Spyri *Wo Gritlis Kinder hingekommen sind*; Keller *Die Leute von Seldwyla*.
- **Levná konkurence (< 0,99):** Storm *Grieshuus*, Hoffmann *Majorat* a *Fantasiestücke*, Gerstäcker
  *Inselwelt*, *Matrosenleben*, *Gemsjagd*, *Eine Mutter*, *Parcerie-Vertrag*; Jean Paul *Schmelzle*
  (souborné vydání za 0,49), Ebner *Lotti*, Zschokke *Goldmacherdorf*, Huch *Wallenstein*, Thoma *Filsers
  Briefwexel*, Dauthendey *Gedankengut*, Bonsels *Eros und die Evangelien*, Sealsfield *Transatlantische
  Reiseskizzen*, Schwab *Schildbürger*, Heine *Memoiren* a *Tragödien*, Tieck *Phantasus* (Märchen za 0,49),
  Raabe *Die schwarze Galeere*, *Unruhige Gäste*, Ganghofer (Gartenlaube romány), Löns, Viebig.
- **5 a víc vydání:** Keller *Dietegen*, *Schmied*, *Pankraz*, *Frau Regel Amrain*, *Liebesbriefe*;
  Gerstäcker *Kunstreiter*, *Mahlhuber*, *Californische Skizzen*, *Unter Palmen und Buchen*, *Wald- und
  Strombilder*; Löns *Das Tal der Lieder*.
- **Forma nebo délka:** Busch *Hernach*, *Zu guter Letzt*, *Ut ôler Welt* (verše s kresbami; Ut ôler Welt
  má na Wikisource rozdělené podstránky); Rilke *Larenopfer*, *Traumgekrönt*, Heym *Der ewige Tag*
  (rýmovaná lyrika); Wieland *Biribinker* (úryvek z Don Sylvia); Bonsels *Norby*, Heyse *Kaiserin von
  Spinetta*, Lasker-Schüler *Wenn mein Herz gesund wär* (krátké); Tieck *Schriften*, Hauff *Sämtliche Werke*,
  *Deutsche Humoristen* (sebrané spisy, antologie); Musil *Lehren Machs* (disertace).
- **Vyloučení (vylouceni.py):** žádné. Všech 37 vrátilo PONECHAT.

### Co by šlo získat dalšími zdroji (do kandidátů nedáno)
- **Keller, Züricher Novellen jednotlivě:** *Die drei gerechten Kammmacher* (4 vydání od 0,99), *Hadlaub* (1),
  *Der Landvogt von Greifensee* (3), *Ursula* (2–3). Prošly by konkurencí, ale chybí PG i Wikisource
  (zdroj: zeno.org, Projekt Gutenberg-DE, DTA).
- **Autoři 20. století s poptávkou bez volného zdroje v PG/Wikisource:** Thomas Mann (*Joseph und seine Brüder*
  3 vydání od 1,49 a 28 hodnocení; *Mario und der Zauberer*; *Doktor Faustus*; *Felix Krull*), Zweig
  (*Magellan*, *Die Welt von Gestern*, obojí 1 vydání a 8–9 hodnocení), Roth, Fallada, Horváth, Tucholsky,
  Musil. Díla z let 1931+ by navíc potřebovala blok US.
- **Wikisource se sbírkou rozdělenou na podstránky** (šlo by přes `wsmulti:`): Bechstein *Thüringische
  Volksmährchen* (0 vydání), *Thüringer Sagenbuch I–II* (1 vydání za 9,99), Busch *Ut ôler Welt*.
- **Deutsches Textarchiv (TEI, kvalitní přepisy, např. Rosegger *Die Schriften des Waldschulmeisters*)**
  a skeny v Internet Archive/MDZ k autorským stránkám Wikisource: velká zásoba, ale chce to nový stahovač
  nebo OCR.

## Vlna 3 (agent E, 11. 12. 2026)

**Výsledek: 25 kandidátů** (B 7, C 18, celkem asi 1,45 mil. slov), připojeno na konec `kandidati.toml` pod
hlavičku vlny 3. Každý má `narozen`/`zemrel` (autor mimo analýzu trhu). Všech 25 prošlo `vylouceni.py dilo`:
24× PONECHAT, 1× RUCNE (Hamsun, jen kvůli plánovanému překladu *Segen der Erde*, tedy jiné dílo → ponecháno).
Shoda s `katalog.json` (de, všechny statusy) ani s kandidáty vlny 2 není. Sbírky mají v komentáři názvy textů.
Proti kapitolám `zdroje/*.json` nahraných de knih nejsou duplicity.

### Postup
1. **PG:** všech 2 416 německých textů z `pg_catalog.csv`. Po odečtení katalogu a kandidátů a s podmínkou, že
   všechny osoby zemřely nejpozději 1955, zbylo 1 510 textů. Automaticky jsem v iTunes podle názvu prověřil
   237 z nich (přednostně autory zemřelé 1935–1955 a texty s PG id nad 60 000): 46 má vydání zdarma, 60 levné
   vydání (pod 0,99), 19 má 5 a víc vydání. Zbytek jsem ručně prověřil dotazem „autor + název“.
2. **Wikisource:** 2 392 stránek z kategorií Roman, Novelle, Erzählung, Drama, Komödie, Humoreske,
   Autobiographie, Reisebericht, Märchen a Biographie. Wikitext přes `action=raw`, protože API vracelo 429.
   Bral jsem jen stav „fertig“/„korrigiert“ a dílo s podstránkami (`/I`, `/II`, `/Weiter`) nebo s vloženými
   stranami knihy. Délku a úplnost jsem ověřil z vykresleného textu (`action=render`).
3. **Konkurence:** iTunes Search podle názvu (DE, ebook). Počítal jsem jen německá vydání téhož díla.
   Souborná vydání nebo výbory za 0,49, které dílo obsahují, jsem jako ve vlně 2 bral jako levnou konkurenci.

### Hlavní zjištění
Německý obchod má prakticky celý PG pokrytý levnými přetisky: e-artnow „(Kommentiert)“ a Musaicum za 0,49,
často i u autorů zemřelých ve 40. letech (Kellermann, Huch, Sternheim, Werfel, Latzko, Jacques *Mabuse*,
Mader, Carry Brachvogel). Volné místo zůstává hlavně:
- u **pozdějších PG titulů od autorů zemřelých 1934–1952**, které přetiskovači ještě nemají (Kisch,
  Bilse, Bloem, Bartsch, Roda Roda, Speyer, Dreyer, Wolzogen),
- u **románů na pokračování z Gartenlaube na Wikisource** (Hillern, Heimburg, Boy-Ed, Bernhard, Heiberg,
  E. Werner). Ty mimo Wikisource nikdo nepřepsal a v obchodě nemají žádné, nebo jen jedno drahé vydání.

### Výběr
**B (7):** Kisch *Der Fall des Generalstabschefs Redl*, *Aus Prager Gassen und Nächten* · Hamsun *Sklaven
der Liebe* (přel. Mathilde Mann) · Roda Roda *Schwabylon* · Müllner *Der Kaliber* (první německá detektivka) ·
Spyri *Am Silser- und am Gardasee* · Schurz *Lebenserinnerungen bis zum Jahre 1852*.

**C (18):** Bilse *Aus einer kleinen Garnison* · Bloem *Komödiantinnen* · Bechstein *Thüringische
Volksmährchen* (wsmulti) · Bartsch *Der Satansgedanke*, *Vom sterbenden Rokoko* · Hillern *Aus eigener
Kraft* · Heimburg *Antons Erben* · Speyer *Wie wir einst so glücklich waren!* · Dreyer *Die Siedler von
Hohenmoor* · Wolzogen *Der Dichter in Dollarica* · Wengeroff *Memoiren einer Grossmutter* (pgmulti) ·
Boy-Ed *Die Lampe der Psyche* · Bernhard *Die Perle* · Paul Adler *Elohim* · Essig *Die Weiber von
Weinsberg* · Otto Ernst *Die größte Sünde* · Heiberg *Ein Mann* · E. Werner *Gebannt und erlöst* (wsmulti).

Pozor pro stahování: u Schurze je hlavní stránka delší než 1 000 slov, takže `fetch_wikisource` by podstránku
`/Weiter` vynechal. Proto `wsmulti`. U E. Wernera budou obě části mít stejný název kapitoly (wsmulti odřízne
„(Teil 2)“), při čištění je přejmenovat.

### Zamítnuto (hlavní důvody)
- **Levná konkurence (< 0,99, často sborník nebo souborné vydání):** Kellermann (*Der Tunnel*, *Das Meer*,
  *Ingeborg*, *Der Tor*, *Yester und Li*, *Die Brüder Schellenberg*, *Schwedenklees Erlebnis*), Huch *Der Fall
  Deruga*, *Der Hahn von Quakenbrück*, Werfel *Nicht der Mörder…*, Klabund *Die Krankheit*, *Bracke*, Latzko
  *Menschen im Krieg*, Sternheim (*Busekow*, *Ulrike*, *Meta*, *Napoleon*; sborník za 0,49), Jacques *Dr. Mabuse*,
  C. Brachvogel *Die große Gauklerin*, Mader *Wunderwelten*, Bahr *Dalmatinische Reise*, Rosen *Der deutsche
  Lausbub in Amerika*, Lily Braun *Memoiren einer Sozialistin* (17 vydání), Bonsels *Indienfahrt*, Stifter
  *Der Condor*, Marlitt *Das Heideprinzeßchen*, *Das Eulenhaus*, Ganghofer *Der laufende Berg*, *Der Unfried*,
  Schirokauer *Der Held von Berlin*, Keyserling *Beate und Mareile*, Heer *Der König der Bernina*, E. Werner *Am
  Altar*, *Die Alpenfee*, Eckstein *Die Hexe von Glaustädt*, Kabel *Die Goldkarawane*, Meißner *Die Prinzessin
  von Portugal*, Reventlow *Ellen Olestjerne*, Ebner-Eschenbach *Nach dem Tode* (sborník za 0,49), J. Schopenhauer
  *Jugendleben und Wanderbilder*, Stratz *Montblanc*, Heimburg *Lore von Tollen*.
- **Vydání zdarma:** Stifter *Das Haidedorf* a 46 PG titulů z automatické kontroly (hlavně Goethe, Lessing,
  Raimund, Shakespeare v. Schlegel).
- **Krátké (< 8 000 slov) nebo nejisté:** Ehrenstein *Tubutsch*, Weiß *Die Verdorrten* (sborník za 0,49),
  Ringelnatz *Phantasie*. Dále Max Schraut (data úmrtí neznám) a Buck *Oberschwäbische Dorfgeschichte*
  (vydavatel a autor předmluvy Friedrich Pressel bez známého data úmrtí). Vidocq *Landstreicherleben*
  (přel. Rubiner) jsem nebral, protože paměti jsou v němčině v obchodě i pod jinými názvy. Reymont *Der Vampir*
  nemá známé datum úmrtí překladatele (Leon Richter).
- **Sbírka s titulem v katalogu:** Spyri *Heimatlos* (obsahuje *Wiseli*, ZDARMA_VYNECHAT), proto jen první
  příběh.

### Co by šlo získat dalšími zdroji nebo prací
- **Gartenlaube na Wikisource** je největší nevyužitá zásoba: desítky románů na pokračování od Heimburg,
  E. Werner, Boy-Ed, Bernhard, Hillern a Eckstein, často bez vydání v obchodě. Prověřené a volné zůstaly
  Boy-Ed *Nicht im Geleise* a *Nur ein Mensch* a E. Werner *Glück auf!* a *Ein Held der Feder* (u Wernera
  jsem konkurenci nedokončil, iTunes blokoval dotazy).
- **Díla rozdělená na stránky s dvojtečkou** (`Dílo:Band 1:Kapitel 1`), např. J. Schopenhauer *Jugendleben
  und Wanderbilder*: `fetch_wikisource` je nesbírá, šlo by to jen přes dlouhý `wsmulti`.
- **Automatická kontrola PG** skončila po 237 z 675 titulů (limit iTunes asi 20 dotazů za minutu, při
  souběhu 403). Zbytek, hlavně autoři zemřelí do roku 1934 s nižším PG id, zatím nikdo neprověřil. Pozor:
  iTunes blokuje výchozí User-Agent Pythonu (`Python-urllib`), `curl` projde.

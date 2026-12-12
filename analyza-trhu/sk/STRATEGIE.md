# SK (slovenčina, Apple Books Slovensko, EUR): analýza trhu a strategie

10. 12. 2026, agent E. Nový trh, v `data/katalog.json` zatím žádná kniha SK; účty jiujirka ani jiujirka2 nemají
nic slovensky (`vylouceni.py` u všech prověřených děl PONECHAT). Data: `analyza_trhu.py --trh sk` (32 autorů
z `autori.txt`, úmrtí ≤ 1955), `dila.tsv`, `autori.tsv`, `souhrn.json`, `raw/`.
Cena: `trhy.toml` → `min_tier = 4` (1,99 EUR), strop podle délky T4/T4/T5/T6/T6 (1,99 / 2,49 / 2,99 EUR).

## Co je na trhu

| Ukazatel | Hodnota |
|---|---|
| autorů s nějakým vydáním | 27 / 32 (bez vydání: Ján Chalupka, Škultéty, Kellner-Hostinský, Nosák-Nezabudov, Kmeť) |
| děl s nabídkou | 173 (180 vydání), skoro vždy **jediné vydání na dílo** |
| díla s vydáním zdarma | 8 (5 z nich „Výber z tvorby“: Chalupka, Kukučín, Botto, Hviezdoslav, Sládkovič) |
| ceny placených vydání | min 0,99, Q1 1,99, **medián 2,49**, Q3 3,49 EUR |
| hodnocení celkem | 216 u 11 děl: výbory zdarma (Chalupka 70, Kukučín 42, Botto 21, Hviezdoslav 13, Sládkovič 12), Dobšinský pohádky 23, Vansová kuchařka 10, Kukučín Rysavá jalovica 8, Tajovský Statky-zmätky 7, Keď báčik z Chochoľova umrie 5 |

Poptávka: hodnocení mají jen díla povinného čtení (školní četba) a pohádky; trh je malý (5,4 mil. obyv.)
a slovenská klasika se v Apple Books prodává hlavně jako levná jednotlivá e-kniha (0,99–3,49 EUR).
Konkurence je roztříštěná: na jedno dílo typicky jedno placené vydání; levné řady za 0,99–1,49 EUR
pokrývají část Kukučína, Timravy, Tajovského, Nádašiho, Vajanského a Podjavorinské.

## Strategie SK

1. **Výběr:** školní kánon (povinné čítanie) bez levného vydání: Kukučín, Timrava, Tajovský, Jesenský, Kalinčiak,
   Palárik, Vajanský, Nádaši-Jégé, Hurban; pak známá díla bez jakéhokoli vydání (Demokrati, Suchá ratolesť,
   Adam Šangala, Kotlín, Bez Boha na svete, Maroško, Hrdinovia). Rýmovaná poezie jen výjimečně (Hájnikova žena,
   Detvan: obě povinná četba). Nebrat nic s vydáním pod 1,99 EUR ani zdarma.
2. **Cena:** dno 1,99 EUR; proti konkurenci o úroveň níž, ale ne pod dno (proti 1,99 tedy 1,99). Díla bez vydání
   podle délky 1,99–2,99 EUR, tj. kolem mediánu trhu.
3. **Zdroje textu:** viz níže. Hlavní překážka trhu není konkurence, ale **zdroj čistého volného textu**.

## Zdroje textu (zjištění 10. 12. 2026)

- **Project Gutenberg:** 0 knih ve slovenštině (`pg_catalog.csv`).
- **sk.wikisource.org (Wikizdroje):** malé, 501 článků / 0,5 mil. slov, většinou dokumenty a krátké básně.
  Knižního rozsahu jen: Hájnikova žena (36 tis.), Od Silvestra do Troch kráľov (25,6 tis.), Dva dni v Chujave (21,5 tis.,
  zdroj Klasici.sk), Detvan (15 tis.), Svadba krále veľkomoravského (12,5 tis.), Shoda liptovská (9,3 tis.; autor jen
  podle kategorie „Janko Kráľ“, v textu neuveden, nebráno). Marína je neúplná (5,5 tis. slov), Smrť Jánošíkova
  krátká (5,7 tis.). **Hájnikova žena** na Wikizdrojích výslovně uvádí „Zdroj: Zlatý fond SME“ → nebráno jako aktivní
  (viz licence ZF). U Detvanu není původ uveden; před vydáním ověřit, že nejde o kopii Zlatého fondu.
- **Zlatý fond denníka SME (zlatyfond.sme.sk):** ~2 540 děl, pokrývá prakticky celý slovenský kánon. Ověřeno na
  2 dílech (archiv Wayback, živý web je za ochranou proti botům: curl i WebFetch dostanou 403 „Security Verification“):
  - *Kukučín, Dom v stráni* (`/dielo/22/…`, stav 2023): text po kapitolách v HTML (18 stránek) a u každého díla odkazy
    „Stiahnite si“ `…/download/html`, `txt`, `pdf`, `rtf` (DOC), `odt`, `wml`, `xml` a „e-kniha pre iPad“ (EPUB),
    bez přihlášení.
  - *Timrava, Ťapákovci* (`/dielo/3050/…`, stav 2026, nový vzhled webu): celé dílo na jedné HTML stránce
    (~10 tis. slov), odkazy ke stažení v novém vzhledu nejsou vidět (jen „Dielo“ a „Bibliografia“).
  - **Licence (`/dokument/autorske-prava`, stav 2026):** díla digitalizovaná ZF lze šířit jen podle
    **CC BY-NC-ND 2.5** (beze změn, s uvedením zdroje a digitalizátora, **ne komerčně**). Navíc Petit Press uplatňuje
    právo pořizovatele databáze: extrakce či reutilizace podstatné části, „t. j. napr. v časti čo aj len jedného
    diela“, za účelem obchodního prospěchu jen s písemným souhlasem podle ceníku (sluzby@smeonline.sk).
    Texty ZF navíc vycházejí z poválečných edic s jazykovou úpravou editorů.
  - **Závěr: Zlatý fond pro placené knihy použít nelze** bez smlouvy s Petit Press, ani přes kopie na Wikizdrojích.
    I kdyby stahni.py ZF uměl, kandidáty se zdrojem ZF neodkomentovávat, dokud není licence.
- **Alternativy bez licenčního rizika:** skeny původních vydání do roku ~1940 v Slovenské národní knihovně
  (Slovakiana / Kramerius SNK), Digitální knihovna UKB, Internet Archive, Google Books: volné, ale OCR a starší
  pravopis (nutné čištění a rozhodnutí o pravopisu). Klasici.sk (zdroj Dva dni v Chujave): podmínky neověřeny.

## Vlna 2 (10. 12. 2026): kandidáti

`kandidati.toml`: **4 aktivní** (zdroj sk.wikisource) + **35 zakomentovaných** (`# ZLATYFOND: url`), celkem 39.
U všech: vylouceni.py PONECHAT, bez vydání zdarma, nejlevnější placené ≥ 1,99 EUR, méně než 5 vydání.

| | A | B | C |
|---|---|---|---|
| aktivní (Wikizdroje) | Detvan | Od Silvestra do Troch kráľov, Dva dni v Chujave | Svadba kráľa veľkomoravského |
| Zlatý fond (zakomentováno) | 15: Hájnikova žena, Kukučín Dom v stráni, Keď báčik z Chochoľova umrie, Mladé letá, Neprebudený; Timrava Ťapákovci, Hrdinovia; Tajovský Statky-zmätky, Ženský zákon; Jesenský Demokrati, Malomestské rozprávky; Vajanský Suchá ratolesť; Kalinčiak Reštavrácia; Nádaši-Jégé Adam Šangala; Palárik Zmierenie | 14: Kukučín Lukáš Blahosej Krasoň, Zo stupňa na stupeň, Tichá voda; Timrava Bez hrdosti, Veľké šťastie, Skon Paľa Ročku; Tajovský Smrť Ďurka Langsfelda; Vajanský Letiace tiene, Kotlín; Royová Bez Boha na svete; Rázus Maroško; Vansová Sirota Podhradských; Šoltésová Moje deti; Palárik Inkognito | 6: Kukučín Koniec a začiatok; Timrava Všetko za národ; Rázus Maroško študuje; Kalinčiak Mních; Záborský Faustiáda; Hurban Olejkár |

Počty slov u ZF jsou odhad (ZF nelze stáhnout); Ťapákovci podle archivní stránky ~10,5 tis.

**Zamítnuto:**
- levná konkurence (< 1,99 EUR): Kukučín Rysavá jalovica, Dedinský jarmok, Drotárove Vianoce (0,99), Pred skúškou
  (1,49); Tajovský Žliebky, Do kúpeľa (0,99), Prvé hodinky (1,49); Vajanský Rubačova žienka, Požiar z lásky (0,99);
  Nádaši-Jégé Svätopluk, Renesančné poviedky, Aké sú naše cesty? (0,99), Magister rytier Donč, Kozinský mlyn,
  Niet ľuďom pomoci?, Wieniawského legenda (1,49); Timrava Tak je darmo, Mocnár, Bál, Prípad Jana Hrkaľu (1,49);
  Vansová Pani Georgiadesová na cestách, Royová V pevnej ruke, Čajak Rodina Rovesných, Podjavorinská Čin-čin,
  Kmotrovia figliari, Chalupka Turčín Poničan (0,99); Botto Hádanky, Kráľ Zakliata panna, Hviezdoslav Letorosty II,
  Hurban Prechádzka po považskom svete, Záborský Chruňo a Mandragora, Rázus Argumenty, Ahasver (1,49).
- zdarma: Jesenský Cestou k slobode, Nádaši-Jégé Horymír, Rázus Cestou; výbory zdarma Chalupka, Kukučín, Botto,
  Hviezdoslav, Sládkovič (obsah výborů neznámý; jednotlivá díla těchto autorů v nich mohou být, před vydáním ověřit).
- krátké nebo neúplné: Botto Smrť Jánošíkova (5,7 tis.), Marína na Wikizdrojích (neúplná), Tajovský Maco Mlieč,
  Mamka Pôstková, většina básní Wikizdrojů.
- vícesvazková díla: Kukučín Mať volá I–V, Bohumil Valizlosť Zábor I–III, Prechádzka po Patagónii I–III;
  Šoltésová Proti prúdu I–II.
- nejistá atribuce: Shoda liptovská (Wikizdroje).

**Rezerva (trh v pořádku, zdroj ZF):** Kukučín Veľkou lyžicou (2,49), Čas tratí – čas platí, Do školy (1,99), Za ženou,
Obecné trampoty, Hajtman, Pán majster Obšíval, Na podkonickom bále, Dve cesty, Mišo; Tajovský Horký chlieb (1,99);
Nádaši-Jégé Cesta životom (1,99), Alina Orságová (3,49); Rázus Krčmársky kráľ (3,99); Zechenter Listy Štefana a Ďura
Pinku, Žarty a rozmary; Dobšinský Prostonárodné slovenské povesti I–III (od 2,99); Záborský Najdúch (3,49);
Vajanský Koreň a výhonky; Ján Chalupka Kocúrkovo (jazyk originálu ověřit); Hviezdoslav Ežo Vlkolinský,
Gábor Vlkolinský (verš).

## Doporučení
1. Hned lze vydat jen 4 aktivní kandidáty (Detvan po ověření původu textu).
2. Rozhodnout zdroj pro zbytek: (a) licence od Petit Press na komerční užití vybraných ~35 děl ZF, nebo
   (b) vlastní zpracování skenů původních vydání ze Slovakiany/Kramerius SNK (OCR + čištění, starý pravopis).
   Bez jednoho z toho slovenský trh zůstane na 4 knihách.

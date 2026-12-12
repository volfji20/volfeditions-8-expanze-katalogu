# Nálezy redakčních subagentů, dávka 1 (10. 12. 2026) – co opravit před sazbou

Stav: [ ] = čeká, [x] = hotovo. Roky 1. vydání zapsat do `pub_year` v katalogu (jen přes `katalog.save_katalog`).

## Obecné (parser `stahni.py`, `opravy_zdroju.py`)
- [x] Verše jen přes `<br>` v `<p>` se slepily (Cesário Verde) a odstavce oddělené `<br><br>` v jednom `<p>` se slily (Fradique: odstavce 12–40 tis. znaků). Oprava v `stahni.py` (`BR_MARK`), záloha `data/cache/stahni.pred-verse-1210.py`. Nové PG knihy znovu staženy do zkušební složky a porovnány.
- [x] Reklamy nakladatele jako poslední kapitoly (nl „IN DEZELFDE REEKS VERSCHEEN“, „NIEUWE ROMANS.“, Louwerse „Ons Genoegen“), přepisovatelovy „CORRECTIES“, „Notes“ (da PG), značky `[Inhoud]` a čísla stran `[7]` (nl Bruggen).
- [x] Chybějící iniciála (obrázek `<img alt="W">`) → `stahni.py` `_iniciala`. Značky stran `pageNum` (nl) → `NOISE_CLASSES`.
- [x] Poznámky přepisovatele uvnitř odstavců (konec knihy / začátek) → `opravy_zdroju.py` `PREPIS_RE` (20 knih). Kapitoly jen s nadpisem se u de/nl/pt/es/da připojí k další kapitole; `¡¿` už nejsou „šum“.
- [x] de, pt, es, da: zdroje staženy znovu opraveným parserem (záloha starých `data/cache/zdroje-pred-parser-1210/`), opravy znovu.
- [x] nl: znovu stáhnout (běží) a pustit opravy.

## pt
- [x] `queiros-o-mysterio-da-estrada-de-cintra…`: autoři Eça de Queirós a Ramalho Ortigão (katalog má jen Eça s daty Ramalha).
- [x] pub_year: branco-noites-de-insomnia 1874, branco-o-general-carlos-ribeiro 1884 (věnování 6. 12. 1883), verde 1887, queiros-a-correspondencia-de-fradique-mendes 1900, queiros-echos-de-pariz 1905, queiros-o-mysterio 1870, espanca-livro-de-soror-saudade 1923.
- [x] verde (zlomy veršů), fradique (odstavce): oprava parseru.

## es
- [x] pub_year: valdes-la-aldea-perdida 1903, valdes-paginas-escogidas 1917, espina-agua-de-nieve 1911, espina-despertar-para-morir 1910, espina-dulce-nombre 1921, espina-el-jayon 1919 (premiéra 1918), espina-la-esfinge-maragata 1914.
- [x] valdes-paginas-escogidas: konec „LAS BURBUJAS“ – za povídkou seznam děl a výňatky z kritik → uříznout.
- [x] espina-el-jayon: na konci ohlasy tisku → uříznout.
- [x] espina-dulce-nombre: na začátku poznámka přepisovatele PG → pryč.
- [ ] valdes-la-aldea-perdida: kapitola „FOOTNOTES:“ (3 poznámky) → přejmenovat „Notas“.

## da
- [ ] **fibiger-clara-raphael: zdroj je jiné dílo** (životopis od Margrethe Fibiger, 1891), ne román *Clara Raphael. Tolv Breve* (1851) → najít správný zdroj, redakce nenapsána.
- [x] jensen-kongens-fald: anglická „Notes“ na konci → pryč; chybí názvy tří dílů.
- [ ] gyllembourg-en-hverdagshistorie: popisky ilustrací v textu („Jette satte sig til Pianofortet…“) → pryč.
- [x] rode-en-mand-gik-ned-fra-jerusalem: reklama nakladatele a poznámky přepisovatele na konci → pryč.
- [x] pub_year: oehlenschlager-axel-og-valborg 1810, ravnkilde-judith-furste 1884, jensen-kongens-fald 1900, gyllembourg 1828, rode 1920.

## nl
- [x] bruggen-avontuurtjes: `[Inhoud]`, `[7]`.
- [x] bruggen-een-indisch-huwelijk: poslední kapitola reklama.
- [x] bruggen-heleen: chybí iniciály kapitol; poslední kapitola „NIEUWE ROMANS.“ reklama.
- [x] louwerse-janmaat-in-de-oost: kapitola „CORRECTIES“; tvrdě zalomené řádky.
- [x] louwerse-uit-ouden-tijd: poslední dvě kapitoly reklamy (slovo „gratis“).
- [x] pub_year: schendel-een-zwerver-verliefd 1904, bruggen-avontuurtjes 1922, bruggen-een-indisch-huwelijk 1921, bruggen-heleen 1913, deyssel-een-liefde 1887.

## da (dávka da-ab)
- [x] winther-til-een, winther-traesnit: surové OCR → `ODLOZENO` (redakce hotová, zůstává v `redakce/`).
- [x] nansen-julies-dagbog: poslední kapitola „Indholdsfortegnelse – Afskriverens rettelser“ → pryč (filtr patiček ji nechytil kvůli spojenému názvu).
- [x] pub_year: rosenkrantz-hvad-skovsoen-gemte 1903, nansen-guds-fred 1895, nansen-julies-dagbog 1893, nansen-maria 1894.

## de (dávka de-aa)
- [x] kleist-ausgewahlte-schriften: na začátku anglický úvod Gutenbergu → pryč; „Die heilige Cäcilie“ vložená na konec „Der Zweikampf“ → vlastní kapitola.
- [x] mann-der-zauberberg-erster-band / zweiter-band: na konci tiráž „Druck vom Bibliographischen Institut“ a seznam oprav přepisu → pryč.
- [x] mann-tonio-kroger-erstausgabe: název „Erstausgabe“ zavádějící (pozdější tisk) → titul „Tonio Kröger“; na konci reklamy a seznam oprav → pryč.
- [x] hauff-der-mann-im-mond…: první kapitola „ZWEITER TEIL.“ je zbloudilý obsah → pryč.
- [x] raabe-der-junker-von-denow: chybějící iniciály (viz obecné).
- [x] pub_year: kleist 1810, mann-zauberberg 1924 (oba), mann-gladius-dei 1902, mann-tonio-kroger 1903, hauff-der-mann-im-mond 1826.

## pt (dávka pt-ab)
- [x] pub_year zapsán (brandao 1919, botelho 1919, affonso-celso 1894, sampaio 1909, sirven 1895, campos 1873, louzada 1857); botelho author_death 1917; sirven překladatel „S. de Mendonça“ (1895, volný).
- [ ] brandao-memorias: zdvojený text v „PÓ DA ESTRADA“ (odst. 212, 235); poznámky a kus cenové tabulky v „INDICE DAS GRAVURAS“ → kapitolu pryč.
- [ ] botelho-amor-crioulo: zdvojený úsek v kap. VI („guisalhadas de tr, atraídos…“).
- [ ] sampaio-cronicas-imorais: reklama na konci („ALBINO FORJAZ DE SAMPAYO“, „NOVIDADES LITERÁRIAS“).
- [x] sirven: 337 značek stran `{n}` → nahradit_vzor; inzerce Correio da Europa na začátku.
- [ ] campos-a-filha-do-cabinda: překlep „CABIDA“ v názvu kap. 0.
- [ ] louzada-os-tripeiros: „[**P1 texto reconstituído…]“ v kap. X; katalog nakladatele v kapitole „FIM“; „1857.“ přilepené k názvu 1. kapitoly.

## de (dávka de-ab)
- [x] pub_year a data autorů zapsány (Mörike †1875, ne 1949 = ilustrátor; Kleist †1811, ne 1870 = editor Köpke; Schiller 1759–1805).
- **Systémová chyba katalogu:** `author_death` z PG = nejpozdější úmrtí ze všech přispěvatelů (ilustrátor, editor). Používá se jen v `balicky.py` pro územní blokace (US/MX/CO/GT/HN) → chyba je na opatrné straně (zbytečně blokuje), PD kontrolu neohrožuje. U nahraných knih neměněno. Pozor: bez `pub_year` se blokuje US, proto roky 1. vydání doplňovat.
- [x] raabe-hoxter-und-corvey: seznam oprav přepisovatele na konci; „[eine>>ein]“ v kap. 15; tvrdé zalomení řádků od kap. 3.
- [x] raabe-keltische-knochen: seznam oprav na konci kap. VIII.
- [ ] morike-aus-der-jugendzeit: poznámky přepisovatele na začátku 2×, motto edice, „Copyright 1920“; seznam změn na konci; čísla poznámek v textu („ferndigen1)“).
- [ ] schiller-briefe…schlegel: tiráž „Bonn, gedruckt bei Carl Georgi.“ uprostřed textu.
- [ ] kleist-politische-schriften: poznámky přepisovatele na konci „Anmerkungen“; tvrdé zalomení.
- [ ] hofmannsthal-gedichte: sloučený nadpis „INHALT – DIE GESAMMELTEN GEDICHTE – VORFRÜHLING“; tiráž „Gedruckt bei Poeschel & Trepte“ na konci.
- [ ] goethe-briefe-an-lavater: poznámky přepisovatele na konci; tvrdé zalomení.

## da (dávka da-ac, da-ad)
- [x] Odloženo (surové OCR / neúplné / jiné dílo): aarestrup-efterladte-digter, andersen-indberetning (autor H. N. Andersen, obchodní zpráva), bang-realisme-og-realister, aakjaer-mit-regnebraet, skjoldborg-en-stridsman (redakce hotová), grundtvig poetiske skrifter (sebrané spisy), grundtvig kronnike-rim (OCR).
- [x] wied-centrum: OCR jména opravena (`analyza-trhu/da/opravy.toml`); brandes-levned 1907, memoir; wied-centrum 1897, drama.
- [ ] **Dánské zdroje z Runebergu (i u knih nahraných dřív) bývají surové OCR a celé v jedné kapitole.** Nové: dělit podle nadpisů, které nahlásí redakce (da-ad2). Staré nahrané: zvážit kontrolu kvality (otázka pro uživatele, až bude přehled).

## es (dávka es-ab)
- [x] **Španělsko: život + 80 let pro autory zemřelé před 7. 12. 1987** → Concha Espina (†1955, 7 knih) a Jacinto Benavente (†1954, 3 hry) `ODLOZENO` (volné až 2036 / 2035); redakce hotové zůstávají. Pravidlo doplněno do `VYBER-BRIEF-vlna2.md`. Nahrané es knihy: žádný autor †1946–1955.
- [x] rizal-noli-me-tangere: author_death 1896 (ne 1909 = Sempau), 1887; bazan-en-tranvia 1901, nar. 1851; pereda-pachin-gonzalez 1896.
- [ ] rizal-noli-me-tangere: kapitola „Correcciones“ (816 odst.) pryč; čísla poznámek u nadpisů („Tribunal1“); „Mi último pensamiento“ zalomení veršů; kap. LIV bez názvu.
- [ ] pereda-pachin-gonzalez: chybějící iniciály (ověřit po novém stažení), čísla poznámek v nadpisech („AGOSTO[2]“), nadpis další části na konci kap. 3.
- [ ] bazan-en-tranvia: tiráž a obsah v kap. 1.
- [ ] Poznámky přepisovatele s „dominio público“ na začátku (bazan, pereda) → ověřit, že je `PREPIS_RE` odstranil.

## pt (dávka pt-ac)
- [x] pub_year: serao 1910, moreno 1887, cardoso 1912, seabra 1868, berthoud 1874 (překlad 1875), fonseca 1906.
- [x] martinez-juliao-e-a-biblia → ODLOZENO: překlad až po 1911, překladatel bez data úmrtí, ve zdroji neověřitelný.
- [ ] berthoud-nas-cinzas: titulní list „Tradução de L. C. M.“ × katalog Castilho e Melo (rozpor; překlad 1875 → převzetí OK); nakladatelský katalog s cenami na konci kap. XX; čísla stran.
- [x] patricio-serao-inquieto: 212 čísel stran `{12}`; ERRATA na konci; nadpisové kapitoly s duplicitním názvem.
- [ ] moreno-novos-contos: seznam děl s cenami na začátku.
- [x] seabra-memorias: 95 čísel stran; prázdné kapitoly „PRIMEIRA/SEGUNDA/TERCEIRA PARTE“.
- [ ] fonseca-os-bravos: tvrdé zalomení v kap. III–XII (1093 odst.); „FIM – INDICE“ na konci.

## Opravy 10. 12. 16:45
- [x] nl staženo znovu (29) a nainstalováno; Bruggen bez `[Inhoud]`/`[7]`, s iniciálami, bez reklam. `nl/opravy.toml`: Louwerse reklamy Kluitman, poznámka o voetnoten.
- [x] Obecně (`opravy_zdroju.py`): čísla stran `{12}` pryč (všechny trhy; `stahni.py` třída `pn`), samostatná iniciála „H“ + „et…“ spojena, kapitoly „ERRATA“/„CORRECTIES.“ (i s tečkou) pryč.
- [ ] Zbylé ruční položky řeší subagent „opravy zdrojů“ (pt, de, es, da) → `analyza-trhu/<trh>/opravy.toml`.

## de (dávka de-ac)
- [x] pub_year: laune 1806, goethe-und-werther 1854, leipziger-freunde 1849, rodin 1903, neue-gedichte 1908, fontane-havelland 1873; stolberg bez roku (asi 1839, neověřeno).
- [x] Goethe 3× data editora místo autora (Kestner †1853, Hecker †1948, Jahn †1869) → 1749–1832.
- [x] rilke-der-neuen-gedichte → ODLOZENO (OCR chyby, „Du mßt dein Leben ändern“, nerozdělené básně). Lepší zdroj: de.wikisource?
- [ ] rilke-auguste-rodin: seznam 96 popisků obrázků 2× (konec „ZWEITER TEIL“ + kapitola „ABBILDUNGEN“), obrázky nejsou → oba pryč; dělení slov „Zusammenfassun-gen“, „zusammen-nimmt“.
- [ ] goethe-die-laune: „sle“ → „sie“ (4. Auftritt); 7. Auftritt ztracené zalomení veršů.
- [ ] goethe-goethes-briefe-an-leipziger-freunde: kap. 125 „LXV.“ → „XLV.“.

## de (de-ad), nl (nl-ac, nl-ad) – 10. 12. večer
- [x] **Jen jeden díl vícedílného díla:** gerstacker-der-erbe (měl jen 3. díl), pfarre-und-schule, huben-und-druben, zschokke-schwarzen-bruder, chownitz-colestine, hildebrand-vampyr, nl verne-het-stoomhuis → zdroj `pgmulti:` ze všech dílů, názvy bez „Band 1“, redakce pro jeden díl odložena do `data/cache/redakce-jeden-dil-1210/`, píše se znovu (de-ae, nl-ag). Začátky dílů označeny v `nazvy` (de: `de-dily.toml` ve scratchpadu → připojit do `analyza-trhu/de/opravy.toml`, až doběhne subagent oprav).
- [x] `opravy_zdroju.py`: poznámky přepisovatele odstraněny v každé kapitole (dřív jen v poslední), filtry „Hinweise zur Transkription“, „Inhaltsverzeichniß“, „Inhalt des … Bandes“, „Opmerkingen van de bewerker“, „Overzicht aangebrachte correcties“.
- [x] sage-gil-blas → ODLOZENO (díl 1/2, anonymní překlad 20. stol.).
- [x] nl: deyssel-multatuli bez Stokvisovy bibliografie (1922, chráněná); Thijsse rejstřík a reklama pryč, data 1865–1945; Shakespeare reklama Koster; Oedipus katalog za „EINDE.“; Maurik „— PG.“.
- [x] `author_death` u překladů = úmrtí překladatele (Shakespeare 1937, Zola 1940, Oedipus 1929, Prometheus 1943) – nechávám, je to opatrnější pro územní blokace; text redakce má správná data.
- [x] Huben und Drüben obsahuje „Ruine Wildenfels“ → samostatná gerstacker-ruine-wildenfels VYLOUCENO.
- [ ] hauff-kontrovers-predigt: překlepy „warte ten“, „_bürgerlichen“, „Hofsmanns“, „affizeren“, „aus seine Mitwelt“.
- [ ] thijsse: popisky obrázků / čísla kartiček v textu (bez obrázků).
- [ ] zola-de-drie-steden: jen *Lourdes* (1. díl trilogie), v pořádku jako samostatný román; název v katalogu „De drie steden: Lourdes“.

## Ruční opravy zdrojů (subagent, 10. 12. večer) – hotovo
- [x] pt/de/es/da položky výše opraveny záznamy v `analyza-trhu/{pt,de,es,da}/opravy.toml` (pt nový). Kierkegaard ×5 rozdělen na kapitoly podle oddílů; Bang *Sommerglæder* spojené odstavce; Pereda doplněné iniciály; Rizal kap. LIV pojmenována.
- [x] gyllembourg-en-hverdagshistorie → ODLOZENO (Runeberg: odstavce = stránky, ~60 rozdělených vět).
- [ ] Zdvojené úseky textu přímo v HTML Gutenbergu (ne chyba stahovače, ověřeno na PG 24919): opraveno u brandao, botelho; zbývá u **nahraných** branco-estrellas-propicias (4×), queiros-o-primo-bazilio, queiros-os-maias (1×) a u nové queiros-a-correspondencia (4×) – nová přes `pt/opravy.toml` `nahradit`.
- [ ] queiros-o-mysterio: značky „+…+“ v 8 názvech kapitol, „2^a“, osiřelé [1] [2].
- [ ] Známé omezení `cisti_knihu`: slučuje kapitolu s krátkým názvem se značkou (*, …, [n]) do předchozí; kapitolu s názvem = název knihy pod 300 slov maže.

## Vyloučení – tvrdá kontrola (10. 12. večer, na pokyn uživatele)
- [x] `vylouceni.py` čte nově i `2.5-preklad/seznamy/*.txt` (9 939 záznamů, včetně „nenalezeno“ = vybraná díla bez zdroje). Kontrola de/nl/pt/es/da: žádná nová kniha se s plánem nekryje; shody jen u nahraných (známá otázka jiujirka × jiujirka2).
- [x] Nový `kontrola_prekryvu.py`: (1) všechna díla téhož autora v plánu a na účtech stejného jazyka – ručně prošlo 36 knih (Verne nl/pt, Zola, Shakespeare: v plánu jen jiná díla); (2) díla obsažená v jiných knihách; (3) hledání podle klíčových slov.
- [x] kierkegaard-forforerens-dagbog → VYLOUCENO (součást nahraného *Enten – Eller* LP_DA_0010, celé).
- [x] valdes-paginas-escogidas → VYLOUCENO (antologie úryvků z děl na účtu).
- [x] gerstacker-ruine-wildenfels → VYLOUCENO (ve sbírce *Hüben und Drüben*).

## pt (pt-ad)
- [x] pub_year: cabral 1895, netto 1893, vasconcellos 1905, vamire 1892 (překlad Cândido de Figueiredo †1925, 1905), leal 1865; junior-nova-castro bez roku (konec 18. stol.).
- [x] vicente-pranto → ODLOZENO (~2 000 slov). Rosny: jméno a narození 1856.
- [ ] leal-os-primeiros-amores-de-bocage: 929 kapitol (každá replika = kapitola), chybí „ACTO I“, kap. 0 tiráž + INTRODUCÇÃO → přestavět členění (sloučit na akty/scény).
- [ ] vasconcellos-flirts: 38 kapitol = 19 povídek × (věnování + text) → sloučit; poznámka přepisovatele a zdvojený titulní list na začátku.
- [ ] junior-nova-castro: „Notas de Transcrição“ na konci; scénické poznámky (1), (2) jako odstavce.
- [ ] j-h-vamire: {VI} {VII} v předmluvě (opraví `pryc_cisla_stran`, pustit opravy).
- [ ] cabral-um-novo-mundo: křestní jméno autora (Henrique × Guilherme Read Cabral) ověřit.

## pt (pt-ae)
- [x] pub_year: camara 1900, Da terra à lua 1874 (překlad Henrique de Macedo 1843–1910), Robur 1890 (Christovam Ayres †1930), fallencia 1901, era-uma-vez 1917 (6 400 slov), Electra pt 1901 (Ramalho Ortigão †1915).
- [x] Robur: reklama „VIAGENS MARAVILHOSAS“ a rejstřík pryč (`pt/opravy.toml`).
- [ ] Da terra à lua: ~42 popisků ilustrací „(pag. 19)“ v textu; rejstřík v poslední kapitole.
- [ ] galdos-electra-pt: chybí nadpis „ACTO PRIMEIRO“ (začíná „SCENA I“); `author_birth` 1836 = překladatel (nechat, opatrné).
- [ ] camara-contos: poznámka „[1] Variante em verso…“ jako poslední odstavec povídky (nechat jako poznámku?).

## da (da-af), de (de-ae)
- [x] etlar-gjongehovdingen → ODLOZENO (bez odstavců). Blicher: tiráž a poznámky Gigase pryč, název bez „Af St. St. Blicher“. Kidde a Schandorph: jisté OCR opravy (Honorius 88× ve zdroji). Nejisté („Tjær ej ut“, „Minde,u“, Aakjær „etVrød'hoved“) nechány.
- [ ] kidde-helten: názvy dílů sloučené s kapitolami („FØRSTE DEL … – FØRSTE KAPITEL“) – v pořádku?; další OCR shluky.
- [ ] gerstacker-der-erbe: za „Ende des ersten Bandes.“ (kap. 13. Vater und Sohn) 10 odst. nakladatelské reklamy s cenami → pryč.
- [ ] gerstacker-huben-und-druben: hranice svazků nevyznačené (konec 1. svazku vůbec) – doplnit `nazvy` pro první povídku 2. a 3. svazku.
- [ ] hildebrand-der-vampyr: začátek 2. dílu (kap. 13) označit „Zweiter Theil – …“.
- [ ] zschokke-die-schwarzen-bruder: 3 kapitoly „Die schwarzen Brüder.“ = věnování + obsah s čísly stran; seznam tiskových chyb na konci 2. dílu.

## nl (nl-af)
- [x] Spoluautoři: timmermans-begijnhof-sproken = Felix Timmermans en Antoon Thiry (†1954, volné od 2025; rok 1911), thijsse-in-sloot-en-plas = E. Heimans (†1914) en Jac. P. Thijsse; kontrola vyloučení čistá. Daum narozen 1850 (všechny).
- [x] querido-napoleon titulní list s reklamou pryč, daum-h-van-brakel „Afkortingen“ pryč, timmermans-kindeken seznam děl pryč.
- [ ] thijsse-in-sloot-en-plas: kap. 5 „Geïllustreerde lijst“ (latinská jména bez obrázků), rejstřík a „Blz.“ odkazy, popisky obrázků.
- [ ] querido-napoleon: popisky obrázků, „Bladz.“ odkazy v příloze.

## de (de-af)
- [x] Překryvy: Krambambuli (v Ebner-Eschenbach), Die Ahnen (Freytag, 2. díl), Die Leute von Seldwyla (Keller) nejsou v žádném plánu ani na účtech (`kontrola_prekryvu.py --hledat`). Altenberg „Prodromos“ v Neues Altes a Fechsung = jiné krátké texty stejného názvu (falešná shoda OBSAH).
- [x] Opravy (`de/opravy.toml`): titulní listy, tiráže tiskáren, reklamy Staackmann/Ullstein, poznámky přepisovatelů pryč (Keller, Ebner, Freytag, Rosegger ×3); Ebner kap. 0 „Inhalt. – …“ přejmenována; Thoma: Wikisource pravidla a titulní list pryč, rozděleno na 23 kapitol (dopisy podle 1. řádku adresy).
- [x] `opravy_zdroju.py`: kapitola s „hlučným“ nadpisem (… ! apod.) se slučuje jen pod 300 slov (Försterbuben „Coelesti benedictione …!“ se omylem připojovala). **Pustit opravy znovu pro všechny nové knihy.**
- [ ] Ebner-Eschenbach: zdroj = Gesammelte Schriften II (1893) spojuje sbírky 1883 + 1886; rok 1883 ponechán, vysvětleno v aparátu.
- [ ] rosegger-sonderlinge: text z přepracovaného vydání 1922 (rok 1875 = 1. vydání); vysvětleno v aparátu.
- [ ] thoma: chybí 20 kreseb Thönyho (titulní list je zmiňoval – pryč).
- [ ] ebner om_forfatteren 246 slov (o 4 pod mezí) – nevadí.

## de (de-ai)
- [x] **Práva:** Neues Altes – esej Hanse Francka (†1964) a reklama pryč; Adlerwirt – předmluva W. Lottiga (1907, data neznámá) pryč, Roseggerův doslov zůstává, reklamy Dichter-Gedächtnis-Stiftung pryč. **altenberg-fechsung → ODLOZENO** (Lesznai †1966, Čuang-c' asi v Buberově překladu †1965, Tao te ťing a Gorkij bez překladatele, cizí dopisy). Redakce `redakce/altenberg-fechsung.json` zůstává, kniha nejde do balíčků.
- [x] Překryvy (Gerstäcker – 15 povídek, Huch, Lasker-Schüler „Peter Hille“, Uhland): v plánech ani na účtech nic.
- [x] Opravy: Lasker-Schüler reklamy Kurt Wolff pryč; Huch tiráž a poznámka přepisovatele pryč; Gerstäcker tiráže pryč; Uhland – poznámkový aparát jako kapitola „Anmerkungen“.
- [ ] rosegger-der-adlerwirt: rok 1908 (samostatný svazek) × 1891 (Hoch vom Dachstein) – redakce uvádí obojí; zvážit pub_year 1891.

## Překryvy na úrovni textu (`kontrola_prekryvu.py` 2b, nové 10. 12. večer)
- [x] Nový oddíl 2b: kapitola ≥ 250 slov se stejným začátkem textu v nové a jiné (nahrané i nové) knize téhož jazyka.
- [x] ebner-eschenbach-dorf-und-schlossgeschichten: Der Kreisphysicus a Er laßt die Hand küssen jsou v nahrané LP_DE_0142 → pryč (zůstává Jacob Szela, Krambambuli, Die Unverstandene auf dem Dorfe, Der gute Mond, Die Resel). **Redakci přepsat** (zmiňuje vyřazené povídky).
- [x] rosegger-geschichten-aus-steiermark: Das Felsenbildnis (v Buch der Novellen I), Als Hans der Grete schrieb a Die guldene Grete (ve Feierabende) pryč, reklama na konci pryč. **Redakci přepsat.** pub_year 1871 × výbor 1923 – rozhodnout.
- [x] hofmannsthal-gedichte: „Idylle“ (v nahrané LP_DE_0099) pryč. Redakci zkontrolovat.
- [x] goethe-briefe-an-lavater: dodatek dopisů Reichovi (celé v LP_DE_0245) pryč. Redakci zkontrolovat.
- [x] LP_DE_0266 Hauff Kontrovers-Predigt → VYLOUCENO (celá ve zdroji Der Mann im Mond LP_DE_0199).
- [ ] es: kapitoly „Nota de transcripción“ / „NOTAS DEL TRANSCRIPTOR“ s názvem knihy (El lindo don Diego, Andanzas, Cenizas…) – pravidlo do opravy_zdroju; stejné vady mají nahrané LP_ES_0056, LP_ES_0075.

## de (de-ag, de-ah), nl (nl-ag)
- [x] nl: LP_NL_0146 rok 1889; LP_NL_0147 „Paul Adriaan Daum en J.J. Estor“ (†1903), rok 1886; LP_NL_0152 „W.J. Hofdijk en C. Joh. Kieviet“ (†1888), rok 1906. Kontrola překryvů čistá.
- [x] kraus-die-demolirte-literatur (opraveno: jen brožura 1899, 7 169 slov, aparát 1979 pryč; redakce upravena): text 2× (Wiener Rundschau 1896/97 + brožura 1899) a aparát Braakenburg 1979 (cizí, chráněný!) → nechat jen brožuru, aparát pryč; redakci upravit (store_description konec, indledning odst. 4, otázka 4, efterskrift odst. 3).
- [ ] zschokke-abaellino: „Innhalt.“ zlomek, poznámky přepisovatele v „Nachschrift“, zalomené řádky v kap. 22.
- [ ] huch-wonnebald-puck: titulní list a tiráž. sudermann-stein-unter-steinen: kap. 0 reklama Cotta, kap. 1 titulní list. altenberg-prodromos: hlavička „PETER ALTENBERG / PRÒDRŎMŎS“, „Schal“ → „Schlaf“.
- [ ] spielhagen-was-will-das-werden: 7. kniha – číslování 7 → 10 ověřit; kap. 67 odst. 13/14 rozdělená věta.
- [ ] ganghofer-dschapei: popisky „(S. 86.)“, „(S. 98.)“. heyse-vetter-gabriel, gerstacker-moderatoren: „Anmerkungen (Wikisource)“ (pravidlo už je). bonsels-blut: tiráž kap. 0, seznam oprav za „Ende.“, zalomené řádky. rosegger-feierabende: titulní list, kap. „I./II. Theil“, tiráž Fromme. rosegger-buch-der-novellen-i: titulní list, „Inhalt des ersten Bandes. –“, reklama kap. 9 od odst. 135.
- [ ] nl: daum-l-van-velton jedna kapitola; daum-de-hogerveldt-s reklama kap. 33 odst. 11–29; lennep-anekdoten kap. 1 reklama, značky [1] [4]; andriessen-uit-ons-dorp kap. 0 poznámka přepisovatele; andriessen-erfenis kap. 0 reklama, kap. 19 odst. 38–82 reklama; kieviet kap. 6 od odst. 94 reklama, „(Bladz. 65.)“; verne-het-stoomhuis popisky „Blz. N.“, čísla poznámek přilepená ke slovům, popisky map (kap. 17).
- [x] Redakce přepsána po překryvech (Ebner, Steiermark, Hofmannsthal, Goethe-Lavater, Kraus); zálohy `data/cache/redakce-<slug>.pred-prekryv-1210.json`.
- [x] goethe-lavater (opraveno 10. 12. noc): předmluva nakladatele ve zdroji zmiňuje „beigefügten Anhang“ (vypadl) → upravit větu přes `nahradit` (až doběhne subagent s de/opravy.toml). kraus efterskrift odst. 4: 2× „Zugleich“ po sobě.
  - konkrétně: Vorwort odstavec „Die Verlagshandlung wird für den beigefügten Anhang …“ smazat; v dopisu 7 poznámka „[2] Siehe den Anhang.“ a značka „[2]“ za „gut werde.“ pryč.

## Ruční opravy de-ag/ah, nl-ag (subagent, 10. 12. noc) – hotovo 15/16
- [x] Zschokke, Huch, Sudermann, Altenberg Prodromos, Ganghofer, Rosegger Feierabende a Buch der Novellen (zdvojené iniciály pryč), nl Daum, Lennep, Andriessen ×2, Kieviet, Verne Stoomhuis (popisky Blz. pryč).
- [x] Bonsels: tiráž, opravy přepisovatele pryč; zalomené řádky spojeny novým klíčem `spojit_zalomene = 45` (verše zůstávají).
- [ ] spielhagen-was-will-das-werden: 7. kniha – nadpisy „10“, „11“ přečíslovány na 8, 9 (`nazvy_poradi`); kap. 7 má 4 069 slov, možná v ní chybí nadpisy 8 a 9 (text úplný). Ověřit proti Wikisource, až bude čas.
- [ ] bonsels-blut: chybí „Elftes Kapitel“ (i v PG předloze).
- [ ] verne-het-stoomhuis: 10 čísel poznámek přilepených ke slovům („nabob1“), u „Wheeler1“ chybí text poznámky.
- [x] Opravy znovu puštěny pro všechny nové de/nl (109) a es/pt/da (123) se zdroji s předěly scén; `kontrola_prekryvu.py` (2 a 2b) čistá kromě známých falešných shod.

## de (de-aj)
- [x] heyse-marthas-briefe-an-maria: kap. „19.“ odst. 0–36 = cizí román z Gartenlaube (Schilcher, Rutenberg, Fritz Waldeck) → pryč (37 přesných vzorů); dopisy jako kapitoly Erster–Zehnter Brief, Vorbemerkung, Anmerkungen (poznámky redakce Gartenlaube „D. Red.“ jsou součást 1. vydání).
- [x] Překryvy (13 povídek Gerstäcker *Kreuz und Quer*, Möllhausen, Heyse, Lewald, Suttner): čisté.
- [x] Opravy: Gerstäcker tiráže a prázdné poznámky „[4]:“ pryč; Möllhausen ×2, Heyse Lorenz, Lewald, Suttner titulní řádky pryč.
- [ ] OCR drobnosti: mollhausen-engelid „einzig und allem“ (allein), heyse-lorenz „Loren;“, gerstacker „Tautenau“ (Trautenau); gerstacker chybí „Siebentes Kapitel“ (předloha).

## Stahovač ztrácel text: výčty „I. … II. …“ a „D. Jméno…“ (10. 12. noc)
- Příčina: `stahni.py` `html_to_chapters` – u stránky bez nadpisových tagů hledá nadpisy v odstavcích (`is_chapter_heading`); dva „nadpisy“ po sobě → první se přepsal a **zmizel**; „nadpis“ na konci stránky zmizel taky. `ROMAN_HEADING_RE` navíc bral „D. Terezinha…“ (Dom/Dona) jako římské D.
- Nalezeno u Ganiveta (články I a II ústavy v kap. XXI chyběly) → opraveno záznamem v es/opravy.toml (vložen celý výčet z Wikizdrojů).
- Oprava `stahni.py` (záloha `data/cache/stahni.pred-nadpisy-1210.py`): sousední „nadpisy“ se spojí „A – B“, koncový jde jako odstavec, „[DMCL]. Slovo“ není nadpis.
- Všech 227 nových OK knih staženo znovu do scratch, porovnání slov → kde přibyl text, nainstalovat do `zdroje-surove` (stará do `zdroje-surove-pred-nadpisy-1210/`) a znovu pustit opravy. **Nahrané knihy (685) mohou mít stejnou vadu – zkontrolovat zvlášť.**

## es (es-v2-1 … es-v2-4), pt (pt-v2-1) – 10. 12. noc
- **Palma, Crónicas de Marianela → ODLOZENO** (autorství jen z metadat Gutenbergu; text ukazuje na argentinskou autorku „Marianela“ z La Prensa; Advertencia od P. L. Balzy, úmrtí ?). Redakce nepsána.
- **Cizí text pryč:** Galiano „AL LECTOR.“ (syn/vnuk, úmrtí neověřeno); Moreto 16 vysvětlivek vydání Calpe 1920; López *La gran aldea* nepodepsaná předmluva 1908; Laval dva texty Roberta Rengifa („El león y el hombre“ č. 28 = kap. 28+29, „Los brujos de Peumo“) – úmrtí neznámé, pryč, redakci upravit (příklad dialektu + otázka 5); Zayas poznámka editora 19. st. „[1] Doña María de Zayas…“; Salaverría popisky obrazů (malíři † po 1945 – jen popisky, obrazy v knize nejsou).
- Ponecháno: Gorriti „INTRODUCCION“ od S. Vaca-Guzmána († 1896); Herculano „Advertência“ „Os Editores“ (anonymní, 1878); Nabuco Massangana = autorův vlastní překlad.
- Smetí ke smazání (tiráže, reklamy, obsahy, poznámky přepisovatele): Viana kap. 31–35 (INDICES de las obras), Echegaray kap. 0 (Nota de transcripción) + tiráž, Arniches kap. 0, Payró ×2 kap. 0, Gorriti kap. 0 + „De la misma autora“, Frías „OBRAS EN VENTA“, Reyles kap. 0, Urbina kap. 0–1, Zayas „TABLA.“, Cajal ×2 rejstříky (poznámky zachovat), Galiano „ÍNDICE – CORRECCIONES Y ERRATAS“, Nabuco reklamy začátek i konec, Zorrilla „Notas de edición“ ×2, Unamuno a Ibáñez titulní listy/seznamy děl.
- Kapitoly: Lugones *Ángel de la sombra* zdvojené useknuté kap. XXXIX a LXVIII; Lastarria chybí nadpis „UNA HIJA“ (kap. 69–79); Cambaceres nadpisy „Primera parte – - I -“; López tvrdé zalomení (581 odst.); pt Sousa, Caminha, Ribeiro, Barreto rozdělené kapitoly (většinou vada „D.“ – po novém stažení ověřit).
- Otevřené: Trigo *Jarrapellejos* chybí kap. XIII (i na Wikizdrojích) – rozhodnout; Galiano OCR „1890“→„1830“; Payró *Laucha* zdvojený odstavec v kap. X; Zayas obsahuje i 2. díl (Desengaños amorosos) – v indexu jinde není (ověřeno `--hledat`).
- Cajal *Recuerdos* = 1. svazek, název v katalogu to říká („Mi infancia y juventud“) – v pořádku.
- es-v2-5: **Blanco Fombona „OPINION“ (kap. 17) pryč celá** (kritici † po 1945: Key-Ayala 1959, Henríquez y Carvajal 1952, Cestero 1955, Zumeta 1955) + „ERRATAS“ pryč; Alonso „INDICE DE LAS ESCENAS“ pryč, useknuté názvy scén XIII/XV/XVIII/XX, zbytek v názvu XIX; Larra kap. 0 titulní list (zdroj Montaner y Simón 1896); Díaz-Caneja „Obras del mismo autor.“ pryč.
- pt-v2-3: bez cizího textu. Macedo *Os dois amores* kap. [18] „D. Mariquinhas…“ a Távora *Matuto* kap. [29] „D. Damiana…“ = vada „D.“ (nové stažení); Macedo *Mulheres de mantilha* „Introdução“ až za kap. I (přesunout), dvojí čísla kapitol od XXIX; Távora ×2 pseudokapitoly „Notas do autor“ (sloučit/přesunout na konec), Matuto „{SIC|qne|que}}“, Lourenço hlavička v kap. I, „Goiânia“→„Goiana“ (kap. VII, ověřit); Neto ×2 OCR.
- pt-v2-4: **„Introdução“ za kap. I** u Lopes Neto *Romualdo*, Guimarães *Ilha maldita* (a Macedo *Mulheres de mantilha* z pt-v2-3) → nejspíš systematická vada stažení (pořadí podstránek), přesunout; zdvojené názvy „I – I“ (Neto, Azevedo, Guimarães); Chagas *Flor secca* kap. 0–3 a 27–31 reklamy/tiráž 1904 pryč; Paganino předmluva 2. vyd. (J. C. Machado †1890, J. Dinis †1871, E. A. Vidal †1907, P. Chagas †1895, Bulhão Pato †1912) smí zůstat, „[1]“ v názvu kap. V; Cunha předpony „I-“, „II-“; OCR (Carvalho „Tlambert“, Azevedo „Murar“).
- pt-v2-2: **Barreto *Histórias e sonhos* „Juizos criticos“ pryč celá** (Athayde †1983, M. Araújo †1980, Oiticica †1957, Adour da Câmara †1964…), opravné poznámky Wikizdrojů „↑ Original: …“ (O moleque 12×, Harakashy 7×) pryč, „Notas do autor“ jen „↑ 48 litros.“, „Mágoa que rala“ rozdělena („II“); Caminha *Tentação*, Azevedo *Girândola*, Macedo *Moço loiro* = vada „D.“ (nové stažení); Macedo „Introdução“ za kap. I, **„Livro de minh'alma“ I–VI, VIII – chybí VII? (možná ztráta stahovačem)**; Azevedo *Sogra* chybějící apostrofy ve fr. mottech.

## Ruční opravy pt vlna 2 (subagent, 10. 12. noc) – hotovo 17/17
- Barreto Juizos criticos pryč, poznámky Wikizdrojů pryč; Sousa, Ribeiro sloučeny; Olímpio XXVI→XXVII; Nabuco, Chagas reklamy pryč; Távora ×2 a Herculano: pseudokapitoly poznámek připojeny na konec kapitol („Nota do autor: …“ / „Nota: …“); Lourenço „Goiânia“→„Goiana“.
- Zbývá: Sousa „Os os rompiam“ (VIII) nejisté; Cunha kap. „III“ bez skutečného názvu; Macedo *Moço loiro* „e’ se tens“ (V).
- **Obecně: interpunkce v cp1252 (\x91–\x97)** v 6 knihách → `opravy_zdroju.py` ji nově převádí pro de/nl/pt/es/da (záloha `.pred-cp1252-1210`); Wied „de\x9c“→„der“, Azevedo barão de „Tautphoeus“.

## Ruční opravy es vlna 2 (subagent, 10. 12. noc) – hotovo 29/29
- Vše opraveno (podrobně v opravy.toml, komentář „subagent E 10. 12. noc (vlna 2)“). Věnování v kapitole pojmenované podle knihy → „Dedicatoria“ (jinak by je smazalo pravidlo titulní kapitoly).
- **Trigo *Jarrapellejos* → ODLOZENO:** chybí kap. XIII (Wikizdroje obsah XII→XIV, stránka neexistuje; Cervantes Virtual za Cloudflarem, IA jen výpůjční vydání 1988). Ověřit podle tisku, zda jde jen o číslování.
- Nahlas zůstává: Zorrilla „Allende el mar – IX“ jen řádky teček (tak v předloze); Lugones *Imperio jesuítico* věta o mapě, která v knize není; Lastarria „[29] A Alude…“ a číslování Mercedes XV/XIV/XVIII; Echegaray obsazení po buňkách; Alonso „REFLESSIONES“.
- Překryvy po opravách (`logy/prekryv-1210-noc2.txt`): 2 a 2b jen známé falešné shody, autoři es/pt vlny 2 jen s jinými díly. Motivy pro 66 knih sloučeny (`motivy.jsonl` 217, `dila.json` 216).

## nl vlna 3 (11. 12.)
- 21 kandidátů (subagent) → `vyber.py`: 21 OK (LP_NL_0153–0173). Opraveno ve `vyber.py`: stejný slug = nepřidávat (dřív by vznikly duplicity Timmermans *Begijnhof-sproken*, Daum *De Hogerveldt's* se slugem „-2“). Zola Rome/Parijs: `dedup_key` řeže za dvojtečkou → název v kandidátech „Rome. De drie steden“, v katalogu pak „De drie steden: Rome“; ručně ponechat (vylouceni-rucne.toml).
- **⚠ Starší nález: LP_NL_0028 Conscience *De Leeuw van Vlaanderen* je nahraná (2. 12.) a stejné dílo je na jiujirka2** (6740167845) → duplicita mezi účty; patří do `4.5-…/duplicity-ucty.toml` (agent B), nahlásit uživateli.
- Autoři vlny 3 musí mít v kandidátech `narozen`/`zemrel` a před `vyber.py` být v `autori.txt` + `analyza_trhu.py --trh X` (jinak CHRANENO / „autor není v analýze trhu“).

## Chyba stahovače (nadpis za nadpisem) a už nahrané knihy – výsledek kontroly (11. 12. 2026)

Znovu staženo 402 nahraných knih opraveným `stahni.py` (scratch), porovnáno se `data/cache/zdroje-surove/` a `zdroje/`
(hledány nadpisové řádky „I. …“ / „5. …“, které jsou jen v novém stažení; značky stran `[81]` a „[VISSZA]“ ignorovány).
- **Skutečná ztráta textu:**
  - **ghica-scrisori-catre-vasile-alecsandri:** v programu Bălcescu (kapitola „Nicu Bălcescu“) chybějí body „5. Desființarea Regulamentului.“ a „6. Încetarea protectoratului Rusiei.“ (za bodem 4, před „Poporul român se scula…“). Nové stažení je má, ale slepené do falešného názvu kapitoly; při opravě vrátit jako 2 odstavce.
- **Chybí nadpis, text celý:**
  - **szerb-utas-es-holdvilag:** chybí nadpis „IV. rész A pokol kapuja“. Čtvrtá část má v knize název podle epigrafu „V. A porta inferi R. erue, Domine, animam eius.“ (℣/℟ liturgického verše). Správně je to nadpis „IV. rész: A pokol kapuja“ a epigraf „A porta inferi erue, Domine, animam eius.“
- **Bez ztráty:**
  - **borel ×2 (nl):** číslované odstavce jsou ve staré verzi taky, jen se značkami stran.
  - **babits-halalfiai, gardonyi-egri-csillagok, kemeny-ozvegy-es-leanya, moricz-rokonok:** jde o seznamy slovníčkových poznámek MEK („… [VISSZA]“), které stará verze vynechala celé. V textu po nich nezůstaly odkazy. Jsou to poznámky redakce MEK, ne autorův text, takže jejich absence je v pořádku.
- **Oprava publikovaných knih** (ghica, szerb) znamená novou verzi a nové nahrání. Bez pokynu uživatele se nedělá; zapsáno do predani-E.

## nl vlna 3 (11. 12. 2026)
- **nl-v3-1:** redakce 4/5. Opravy z `opravy-nl-v3-1.toml` sloučeny do `analyza-trhu/nl/opravy.toml` a puštěny.
  - **kartini:** dopisy rozděleny po letech, pryč popisky fotek, rejstřík a index PG. Úvod a poznámky J. H. Abendanona (†1925) smějí zůstat.
  - **kruseman:** pryč titulní list, ↑ a ĳ, opraveny názvy dílů.
  - **donk-hilda:** román byl jedna kapitola, rozdělen na I.–LVII.; pryč reklama s recenzemi.
  - **perelaer:** pryč ↑ (296×).
  - **junghuhn-licht-en-schaduwbeelden → ODLOZENO:** zdroj je jen 1. díl (1854), končí „(Vervolg hierna.)“.
  - Poznámka subagenta: `nazvy` musí být tabulka TOML (`["slug".nazvy]`), ne seznam dvojic. `nahradit_vzor` slučuje bílé znaky v celém odstavci, takže rozbije verše; u veršů použít `nahradit`.
- **nl-v3-4:** redakce 5/5 hotová, opravy sloučené a puštěné.
  - **karamati:** pryč Afkortingen.
  - **groeningen:** pryč titulní list a DRUKFOUTEN, opraveno zdvojené „II.“. Předmluva P. Tidemana (†1943) zůstává.
  - **dioscorides:** rozdělen na Voorbericht a Een blik in de toekomst, poznámka vložena do textu. Zdroj je 3. vydání („Anno 2070“, 1870), 1. vydání 1865 neslo název „Anno 2065“.
  - **Zola Rome/Parijs:** poznámky překladatele (30 a 11) vloženy do textu v [ ], kapitoly Parijs pojmenovány „EERSTE BOEK – I.“ až „VIJFDE BOEK – V.“, `author_death` 1940 (překladatel), stejně jako u LP_NL_0117. Poznámky v [ ] jsou nový postup, jinde zatím nepoužitý.
- **nl-v3-2 a nl-v3-3:** redakce 11/11 hotová, opravy sloučené a puštěné.
  - **Siman (Dekker):** tabulky a výpočty vráceny do textu, tři rozbité kapitoly slepeny. Slovníček „Woordverklaringen“ je anonymní (1908), takže volný (70 let od vydání), a ponechán.
  - **maeterlinck:** členění 7 knih / 115 oddílů odpovídá originálu, odstraněn obsah PG.
  - **akbar:** podtituly kapitol přesunuty do názvů.
  - **plato-phaidoon:** odstraněny Stephanovy značky (302×).
  - **kielland ×2:** odstraněna reklama WB a opraven rozvrh hodin.
  - **dermout:** názvy obou dílů.
  - **Opravit `pub_year`:** foore-bogoriana 1890 (katalog 1888), dermout-piong-pan-ho 1894 (katalog 1906).
- **Nové obecné pravidlo pro poznámky pod čarou z PG (`poznamky_pg` v `opravy_zdroju.py`, de/nl/pt/es/da):**
  - Převod: „1 Text. ↑“ na konci kapitoly → „[1] Text.“, značka „slovo1“ v textu → „slovo[1]“. Zvládá poznámky přes víc odstavců, „↑ a b“ (víc odkazů) i poznámky na konci dílu. Klíč `poznamky_bez_sipky = true` je pro poznámky bez ↑ (Wereld-Bibliotheek).
  - Puštěno na všechny nenahrané OK knihy vln 1–3 (zálohy `data/cache/zdroje-pred-poznamky-1211/`). Změnilo se 7 knih vln 1/2: bruggen, daum, deyssel, jacobs-herinneringen, louwerse-vlissinger, rizal (181 poznámek), zola-de-drie-steden.
  - Zola *Rome* a *Parijs* mají poznámky vložené do textu v [ ] (subagent), *Lourdes* má [N]. V trilogii je to nejednotné, ale přijatelné.
  - **daum-indische-menschen-in-holland má jen 1 kapitolu (2 457 odstavců)**, je třeba zkontrolovat členění.

## da vlna 3 (11. 12. 2026)
- **da-v3-2:** redakce 5/6, opravy sloučené do `da/opravy.toml` a puštěné.
  - **Názvy kapitol:** pryč předpony stránek Wikisource („Det gamle Apothek/1“ → I…).
  - **OCR:** opravy u Kidde, Winthera a Geijerstama.
  - **Poznámky bez značky:** autorovy poznámky (Schandorph) a překladatelovy (Geijerstam, Nansen †1918) mají návěští „Anm.“.
  - **machiavelli-fyrsten → ODLOZENO:** da.wikisource 1876 neúplný (chybí 47 stran, kap. 21–26 útržky).
  - **Chybějící úvodní texty:** Kidde nemá věnování a motto, Geijerstam motto. Jen poznámka.
- **da-v3-1:** redakce 7/7, opravy sloučené a puštěné.
  - **Kierkegaard ×3:** odstraněny titulní listy, kapitoly rozděleny (Smuler 25, Kjerlighedens Gjerninger 22, Indøvelse 47).
  - **Jammers-Minde:** pryč německá předmluva, errata a prázdné znaky; marginální letopočty jako „[1664]“.
  - **Scharling:** příběh rozdělen na I–XVII.
  - **Rasmussen:** opraveny názvy.
- **Parser SKS (`stahni.py`) zahazoval Kierkegaardovy vlastní poznámky** (`<note type="author">` a odkazy `<ptr type="author">`). Opraveno, nově „[N]“ v textu a „[N] text“ na konci kapitoly. Nové knihy staženy znovu: Smuler 15 poznámek, Indøvelse 4 (staré surové v `data/cache/zdroje-surove-pred-sks-pozn-1211/`).
  - **Nahrané knihy bez poznámek:** Begrebet Angest 56, Frygt og Bæven 18, Sygdommen 9, Gjentagelsen 1 → otázka 31.
- **ADL TEI:** `<note anchored="true">` (např. Aakjær, 319 slovníčkových poznámek „1) rejse.“) se dál zahazují. Nevím, jestli jsou autorovy nebo ediční; neřešeno.
- **Nové obecné pravidlo `presun_poznamky`** (`opravy_zdroju.py`): poznámka „[N] …“ se po rozdělení kapitol přesune ke kapitole se značkou [N], i když je značka v názvu.

## es vlna 3 (11. 12. 2026)
- **es-v3-1:** redakce 6/6, opravy sloučené (pomocník `scratchpad/epubtest-run/sloucit.py <dávka>`).
  - **dario:** iniciály jako samostatné odstavce pryč, ligatura œ.
  - **groussac:** kapitoly podle originálu (25), 83 poznámek z kapitoly NOTAS přesunuto ke značkám.
  - **merou:** pryč anonymní medailon nakladatele (1916), tabulky přestavěny. Úvod Díaze Romera (†1927) zůstává.
  - **fabra:** doplněn inzerát z alt textu, tabulky.
  - **salaverria:** pryč titulní list a copyright 1918.
  - **rey:** bez vad, Carta-prólogo Gestosa (†1917) zůstává.
- **`presun_poznamky` rozšířen:** víceodstavcové poznámky jako blok (až k další poznámce), samotné „[N]“ se spojí s dalším odstavcem, prázdné kapitoly (NOTAS) pryč, pořadí poznámek zachováno.
- **Na konci vlny pustit opravy znovu na všechny nenahrané knihy** (nová pravidla `poznamky_pg` a `presun_poznamky`) a zkontrolovat přesuny.
- **es-v3-2:** redakce 6/6, opravy sloučené.
  - **Alhambra:** pryč seznam ilustrací, doplněna Leyenda VI a opraveno číslování; 163 poznámek přesunuto ke značkám, opakovaná čísla nejsou.
  - **Laval:** cizí vložky v překladu Lenze (†1938) a Barahony (†1918) jsou volné; 35 poznámek u značek, 4 bez značky zůstávají v NOTAS.
  - **López:** pryč anonymní Prefacio nakladatele z roku 1870 (es: neznámý autor → ven) a moderní poznámka Wikisource; spojeny rozdělené odstavce.
  - **Caramurú:** pryč NOTA vydavatele Reala y Prado (data neznámá); opraveno 7 překlepů.
  - **Teresa la limeña:** bez vad.
  - **Daireaux:** skutečné názvy kapitol.

## de vlna 3 (11. 12. 2026)
- **de-v3-2:** redakce 6/6, opravy sloučené.
  - **heimburg:** rozdělen na I–XXXI podle předělů v Gartenlaube.
  - **roda-schwabylon:** pryč titulní list a reklamy, tabulka opravena.
  - **bartsch-rokoko:** převedena 1 poznámka.
  - **speyer, dreyer:** spojeny tvrdé konce řádků, pryč reklamy.
  - **müllner:** pryč titulní listy, opraveny 3 poznámky.
  - **dreyer-die-siedler-von-hohenmoor → ODLOZENO (otázka 32):** politicky vyhraněný román (dolchstoß, völkisch).
- **es-v3-3:** redakce 6/6, opravy sloučené.
  - **prado:** OCR (letopočty, pomlčky).
  - **silva-de-sobremesa:** rozdělen na rámec a 34 deníkových zápisů.
  - **riofrío:** Primera/Segunda parte.
  - **vargas-vila Rosas:** pryč torzo PREFACIO, názvy podle mott.
  - **vargas-vila Césares:** pryč titulní list Sopena, doplněno 21 autorových poznámek, které stahovač ztratil (na Wikisource v HTML komentáři).
  - **trigo-del-frío:** úplnost ověřena po podstránkách, dialogové pomlčky.
  - **Otevřené:** stahovač Wikisource ztrácí poznámky v HTML komentářích, zatím jen pozorováno.
- **de-v3-1:** redakce 7/7, opravy sloučené.
  - **kisch-redl:** 9 oddílů, pryč titulní list a reklama.
  - **kisch-prag:** spojeno 289 zalomených odstavců.
  - **bilse, bloem:** pryč tiráž / poznámka PG.
  - **bechstein:** 4 pohádky jsou celý svazek z roku 1823 (s. 1–165); 3 opravy [Korrektur], 8 autorových poznámek.
  - **bartsch-satansgedanke:** 27 kapitol, `pub_year` 1918 → 1923 (opraveno).
  - **hillern:** 35 kapitol podle Gartenlaube.

## pt vlna 3 (11. 12. 2026)
- **pt-v3-1:** redakce 5/6, opravy sloučené.
  - **rio:** OCR, `pub_year` 1910 → 1911 (opraveno).
  - **bilac-atraves-do-brasil:** chyběla celá kap. XXX „Doença“ (chybí i na Wikisource) → doplněna z vydání Fundação Darcy Ribeiro 2012. **Před vydáním ověřit proti skenu 10. vyd. 1923.** Dále asi 100 oprav OCR a názvů.
  - **dolores:** OCR; 2 opravy jsou odhad („severo“, „fictícias“).
  - **silva-brasileiras:** 106 poznámek [N], opravena jména v názvech.
  - **badaró:** falešný nadpis vrácen do textu, „XXXV 2“ → XLI, OCR.
  - **neto-a-mandinga → ODLOZENO:** části podepsané neidentifikovanými spoluautory.
- **es-v3-4:** redakce 5/5, úplnost všech ověřena po podstránkách, opravy sloučené.
  - **trigo ×2:** názvy částí (Primera/Segunda/Tercera parte).
  - **roca:** 22 poznámek převedeno na [n], Dedicatoria a Prólogo pojmenovány, Cuarta parte XIV.
  - **dicenta ×2:** Capítulo I…
- **es-v3-5:** redakce 4/5, opravy sloučené.
  - **lanza:** podtituly částí, 19 překlepů.
  - **espronceda:** čisté.
  - **wilde:** 193 kapitol, pryč 48 oddělovačů 𓋊; `author_death` 1887 → 1885 (opraveno).
  - **mariátegui:** 176 autorových poznámek obnoveno z wikitextu (stahovač zahazoval `<ref>`), „El problema de la tierra“ rozděleno na 13 oddílů.
  - **montalvo:** zdroj byl jen prolog a rejstřík. Source_url změněno na wsmulti prolog + 60 podstránek, staženo znovu (143 000 slov, 72 kap., staré v `data/cache/zdroje-surove-pred-montalvo-1211/`). Redakce: dávka es-v3-6.
- **Stahovač, Wikisource / MediaWiki (opraveno 11. 12.):**
  - `<sup class="reference">` se zahazoval jako šum, takže v textu chyběly značky poznámek. Nově „[N]“ v textu a `<ol class="references"><li>` → „[N] text“ (backlink ↑ pryč).
  - Platí jen pro nová stažení. Starší knihy z Wikisource s poznámkami „↑ …“ bez značek (pt „Nota:“ apod.) mají vadu dál, jejich surové zdroje se nemění.

## 11. 12. noc: de-v3-3, de-v3-4, pt-v3-2, pt-v3-3, pt-v3-4 (sloučeno do opravy.toml, opravy puštěny)
- **de-v3-3:** všech 6 hotových. `OBSAH_RE` nechytal „Inhaltsverzeichnis“ (jen -niß/-niss), opraveno na `(s|ß|ss)`. Wengeroff: písmenné poznámky [A], [R] `presun_poznamky` nepřesouvá (zůstávají, jako dosud v de). Adler *Elohim* má 4 texty (dřív 2 kapitoly).
- **de-v3-4:** všech 6 hotových. Hamsun *Sklaven der Liebe*: překladatelka Mathilde Mann †1925; katalog má 1922 (dotisk), norský originál 1903, první německé vydání asi 1907, ponecháno.
- **pt-v3-2:** všech 6 hotových. Lima: 285 poznámek se značkami (obnoveny podle wikitextu). Taunay: tabulky PG přestavěny ručně. **Parser:** tabulky PG se rozpadají po buňkách; názvy kapitol z obsahu Wikisource se nestahují (zůstane jen číslo). Zatím řešeno ručně v opravy.toml.
- **pt-v3-3:** všech 5 hotových. Seabra: dopisy-předmluvy z roku 1861 (autoři „Insulano“, „J.“ byli dospělí, nutně †před 1955). Filho: chybí věnování „Dedico este livrinho aos meus patrícios campeiros. O Autor“ (drobnost, nedoplněno); rok 1897 vs. Wikisource 1898, neověřeno. **Alegre:** klíče `nazvy` musely být „I – I“ (název před sloučením zdvojení), opraveno, 24 názvů se uplatní.
- **pt-v3-4:** 4 z 5 hotové. **Vasconcelos *A saudade portuguesa*: NEPSÁNO**, stahovač ztratil 168 poznámek PG (bloky „FOOTNOTES:“ na konci kapitol, asi 10 000 slov). Nutná oprava `stahni.py` pro PG HTML a nové stažení; do té doby se nevydává (nemá redakci).

## 11. 12. noc: otázka 31 a 32
- Kierkegaard ×4 (Frygt, Sygdommen, Begrebet Angest, Gjentagelsen) **nahrané nebyly**, „CEKA“ v `ucty-libri-perennes.json` = zařazené v katalogu expanze. Staženy znovu s parserem SKS: poznámky 18 / 9 / 56 / 1, staré surové v `data/cache/zdroje-surove-pred-sks-pozn-1211/`.
- Ghica (body 5 a 6 programu Bălcescu, `vlozit_odstavce`) a Szerb (nadpis „IV. rész A pokol kapuja“ a epigraf „A porta inferi erue, Domine, animam eius.“ / „Officium defunctorum.“) opraveny v `ro/` a `hu/opravy.toml`. EPUBCheck PASS, verify OK, **nahráno 11. 12.** (`logy/aktualizace-1211/`, staré EPUB a balíčky v `data/cache/pred-q31-1211/`).
- Dreyer LP_DE_0330 zpět na OK.

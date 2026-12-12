# ES (španělština, Apple Books España, EUR): strategie

Analýza `analyza_trhu.py` (agent E, 10. 12. 2026): 67 autorů (španělští a hispanoameričtí, úmrtí ≤ 1945),
2 479 děl v 5 740 vydáních, 197 zdarma; ceny min 0,49, **Q1 0,99, medián 2,99**, Q3 4,99 EUR; 8 803 hodnocení
(Galdós 2 169, Lorca 1 797, Blasco Ibáñez 1 056, Unamuno 870). Naše dno **T2 = 0,99 EUR** (`trhy.toml`).

**Právo:** ve Španělsku platí pro autory zemřelé před 7. 12. 1987 ochrana 80 let po smrti → volní jsou jen autoři
(a překladatelé) zemřelí **nejpozději 1945**. V katalogu vlny 1 jsou Concha Espina (†1955) a Jacinto Benavente
(†1954) se statusem OK: ve Španělsku nejsou volní (Espina do 2036, Benavente do 2035) → vyřadit (hlavní agent).

Trh je nejnasycenější ze všech: velcí vydavatelé PG textů prodávají skoro celý kánon v 10–30 vydáních od 0,49 EUR.

## Vlna 2 (10. 12. 2026)

### Postup
1. Kandidáti z PG (`pg_catalog.csv`, jazyk es, díla, která v katalogu es nejsou: 696 záznamů, po odfiltrování
   autorů zemřelých po 1945 a anonymních 673) a z **es.wikisource** (díla s kapitolami na podstránkách).
2. **Konkurence ověřena hledáním podle názvu** v obchodě ES (iTunes Search, název + autor; asi 190 děl).
   `dila.tsv` (hledání podle autora) výrazně podhodnocuje: např. Blasco *El caballero de la Virgen* 1 → 3 vydání,
   *La reina Calafia* 1 → 10, Unamuno *Tres novelas ejemplares y un prólogo* 1 → 10, Lugones *Las fuerzas extrañas* 12.
3. Pravidla: žádné vydání zdarma, **nejvýš 4 vydání, nejlevnější placené ≥ 0,99 EUR**, autor i překladatel †≤ 1945,
   `vylouceni.py dilo` u každého (všech 33 PONECHAT), celé dílo v jednom zdroji, žádné výbory.

### Výsledek: 33 kandidátů (`kandidati.toml`)

| Skupina | Díla |
|---|---|
| A (6) kánon s mezerou | Zorrilla *Recuerdos del tiempo viejo* (ws, všechny 3 svazky); Ramón y Cajal *Recuerdos de mi vida I: Mi infancia y juventud*, *Reglas y consejos sobre investigación científica*; María de Zayas *Novelas ejemplares y amorosas* (obě části); Unamuno *Andanzas y visiones españolas*; Ganivet *La conquista del reino de Maya* (ws) |
| B (13) známá díla | Chaves Nogales *Narraciones maravillosas…*; Blasco Ibáñez *El caballero de la Virgen*; Alcalá Galiano *Recuerdos de un anciano*; Echegaray *O locura o santidad*; Arniches *Los caciques*; Moreto *El lindo don Diego*; Payró *Pago Chico*, *El casamiento de Laucha*; L. V. López *La gran aldea*; Cambaceres *Sin rumbo* (ws); Lugones *El imperio jesuítico*, *El ángel de la sombra* (ws); Trigo *Jarrapellejos* (ws) |
| C (14) doplněk | Gorriti *Oasis en la vida*; Lastarria *Antaño i ogaño*; Ortega y Frías *La gente cursi*; Angélica Palma *Crónicas de Marianela*; Reyles *La muerte del cisne*; Salaverría *Alma vasca*; Viana *Ranchos*; Urbina *Estampas de viaje*; Laval *Cuentos populares en Chile*; M. A. Alonso *El Gíbaro*; Blanco-Fombona *Cuentos de poeta*; Deledda *Cenizas* (překl. Domenge Mir †1936); L. M. de Larra *¡Si yo fuera rico!*; Díaz-Caneja *Escuela de humorismo* |

Zdroje: 27 × PG, 6 × es.wikisource. Konkurence: 4 díla s 1 vydáním, ostatní 2–4; u 8 děl je nejlevnější vydání
přesně 0,99 EUR (Zayas, Arniches, Payró ×2, Lugones *El ángel*, Trigo, Ortega y Frías, Larra) → cena nejvýš T2/T3,
podle délky. Autoři nově volní díky pravidlu 80 let: Arniches (†1943, od 2024), Chaves Nogales a Blanco-Fombona
(†1944, od 2025).

Rizika:
- *Jarrapellejos*: na Wikisource chybí podstránka „Capítulo XIII“ → ověřit proti skenu, jinak dílo vynechat.
- *El lindo don Diego*: veršovaná komedie (výjimka: kánon divadla zlatého věku).
- *Cenizas*: na konci PG nakladatelská reklama na další Deleddiny překlady → vyhodit.
- Díaz-Caneja: datum úmrtí (1933) ověřit před sazbou.

### Zamítnuto (asi 155 prověřených děl)
- **5 a více vydání nebo vydání pod 0,99 EUR (většina):** Blasco Ibáñez (*El papa del mar*, *A los pies de Venus*,
  *La reina Calafia*, *Novelas de la Costa Azul*, *La maja desnuda*, *Flor de mayo*, *La horda*, *Sónnica*, *Oriente*,
  *Los enemigos de la mujer*: 8–18 vydání), Valera (*Genio y figura*, *Morsamor*, *Juanita la Larga*, *El comendador
  Mendoza*…), Valle-Inclán (*Divinas palabras*, *Luces de bohemia*, *Tirano Banderas*, *El Marqués de Bradomín*,
  *La media noche*), Unamuno (*Tres novelas ejemplares* 10, *Amor y pedagogía* 19, *El espejo de la muerte* 6),
  Galdós (*Miau* 24, *Tormento* 20), Alarcón (*Cosas que fueron*, *El Niño de la Bola*), Clarín (*El Señor y los demás…*),
  Pereda (*Esbozos y rasguños*), Fernán Caballero (*Clemencia*), Lugones (*Las fuerzas extrañas*, *El payador*),
  Trigo (*Cuentos ingenuos*, *Sí sé por qué*), Muñoz Seca *La venganza de Don Mendo* (0,49), Gaspar *El anacronópete*
  (0,49), Gómez de Avellaneda *Sab* (11), Gil y Carrasco *El señor de Bembibre* (14), Espinel, Delgado *Angelina*,
  Dicenta *Juan José*, Hoyos y Vinent, Ingenieros, Riva Palacio, Villaverde *Cecilia Valdés*, Vélez de Guevara,
  Lope (*El castigo sin venganza*, *La moza de cántaro*), Ruiz de Alarcón *La verdad sospechosa*, García Gutiérrez
  *El trovador*, Arniches *La señorita de Trevélez* (7), *Es mi hombre* (5), *Sainetes* (5), Payró *Divertidas
  aventuras…* (5), Mansilla *Una excursión a los indios ranqueles* (10), Sarmiento *Facundo* (23), Mera *Cumandá* (6),
  Altamirano *El Zarco*, *Clemencia*, Mármol *Amalia* (8), Acevedo Díaz *Ismael*, *Nativa*, *Grito de gloria*,
  Blest Gana *Martín Rivas* (7), Gamboa *Santa* (7), Lillo *Sub terra*, *Sub sole* (0,49), Matto de Turner
  *Aves sin nido* (0,49), Rivera *La vorágine* (14), Güiraldes *Don Segundo Sombra* (14), Arlt (0,49), Fernández
  y González (*El cocinero de su majestad*, *El manco de Lepanto*, *Amparo*), Salaverría *Los conquistadores* (12),
  Palacio Valdés *Semblanzas literarias*, *La guerra injusta* (6), překlady (Flaubert *Salambó* 49, Hawthorne 30,
  Prévost 101, Shakespeare *Hamlet* v překladu Moratína).
- **Vydání zdarma:** Alarcón *Viajes por España*, Clarín *Su único hijo*, Fray Mocho *Memorias de un vigilante*,
  Bunge *Thespis*, Cané *Juvenilia*, *En viaje*, Coloma *Pequeñeces*, Hartzenbusch *Los amantes de Teruel*, Pereda
  *Escenas montañesas*, Valera *De varios colores*, Vedia *Transfusión*, Picón *Velázquez*, Ruiz de Alarcón *Los favores
  del mundo*, Estébanez Calderón *Novelas y cuentos*, Valle-Inclán *Romance de lobos*.
- **Výbor / svazek z více / neúplné:** Rodó *Parábolas* (výbor z Ariel a Motivos de Proteo), Escosura *El conde de
  Candespina* (2 svazky PG), Fernández y González *Los monfíes de las Alpujarras* (368 000 slov, 3 vydání: odloženo),
  Bretón de los Herreros *Marcela*, *Muérete ¡y verás!* (veršované komedie; možná vlna 3), Ruiz de Alarcón *Las paredes
  oyen* (veršovaná, 4 vydání; možná vlna 3), Sinués *Amor y llanto*, Pérez Escrich *Fortuna*, Salaverría *Paisajes
  argentinos* (způsobilé, vynechány jako nejslabší).
- **Bez zdroje:** Ganivet *Los trabajos del infatigable creador Pío Cid* (2 vydání), *Cartas finlandesas* (4),
  *Granada la bella*; Mesonero Romanos *Memorias de un setentón* (1), *Escenas matritenses*; Blest Gana *Durante la
  Reconquista* (2); Teresa de la Parra *Ifigenia* (3), *Memorias de Mamá Blanca* (1, 0,99); Zeno Gandía *La charca* (3);
  López Portillo *La parcela* (1); Frías *Tomóchic* (1); Rabasa *La bola* (1); Carrasquilla *Frutos de mi tierra* (0);
  Díaz Rodríguez *Ídolos rotos* (0); Reyles *La raza de Caín*, *El embrujo de Sevilla* (0); Lugones *La guerra gaucha*
  (povídky jako samostatné stránky).
- **Vyloučení (účty):** Galdós *Tormento* (jiujirka2); jinak žádný z prověřovaných kandidátů na účtech nebyl.

### Co by šlo získat dalšími zdroji
1. **Biblioteca Virtual Miguel de Cervantes (cervantesvirtual.com)**, HTML/PDF: Ganivet *Los trabajos de Pío Cid*,
   *Cartas finlandesas*, *Idearium español*; Mesonero Romanos *Memorias de un setentón*, *Escenas matritenses*;
   Blest Gana *Durante la Reconquista*; Zeno Gandía *La charca*; Carrasquilla *Frutos de mi tierra*; Díaz Rodríguez
   *Ídolos rotos*; Reyles *La raza de Caín*; Rabasa *La bola*; López Portillo *La parcela*; Frías *Tomóchic*. Všechno
   díla s 0–3 vydáními v ES. Stahovač BVMC zatím neexistuje.
2. **Teresa de la Parra** (†1936): *Ifigenia*, *Memorias de Mamá Blanca* (1 vydání za 0,99) – texty z 1924/1929,
   zdroj by bylo potřeba najít (BVMC, Internet Archive).
3. **`wsmulti:es:…`**: Lugones *La guerra gaucha* (3 vydání, od 0,99).

## Vlna 3 (agent E, 11. 12. 2026)

### Postup
1. **PG** (`pg_catalog.csv`, es, autor †≤ 1945, není v katalogu es ani v `kandidati.toml`): zbylo 528 záznamů, většina
   prověřena už ve vlně 2; nově prověřeno asi 60 děl (Darío, Blasco, Valera, Fernández y González, Ingenieros…).
2. **es.wikisource**: kategorie „Novelas“ (436) a „Obras por capítulos“ (930), přednost latinskoamerickým autorům, kteří
   v katalogu chybí. Úplnost ověřena přes API: všechny podstránky odkazované z obsahu existují, počet slov sečten
   z textu podstránek (`action=query`/`parse`). Díla označená `{{incompleta}}` nebo s neodkazovanými částmi vyřazena.
3. Konkurence: iTunes Search ES podle názvu (a název + příjmení), asi 190 dotazů; pravidla jako ve vlně 2
   (≤ 4 vydání, žádné zdarma, nejlevnější ≥ 0,99 EUR). `vylouceni.py dilo`: všech 28 PONECHAT.
4. Autor, překladatel i pisatel předmluvy †≤ 1945 (překlady v této vlně nejsou; předmluvy ověřeny, viz komentáře).

### Výsledek: 28 kandidátů (8 × PG, 19 × Wikisource, 1 × wsmulti)

| Skupina | Díla |
|---|---|
| A (1) | Mariátegui *7 ensayos de interpretación de la realidad peruana* |
| B (8) | Darío *Parisiana*; Groussac *Del Plata al Niágara*; V. F. López *La novia del hereje*; J. A. Silva *De sobremesa*; Vargas Vila *Las rosas de la tarde*; Espronceda *Sancho Saldaña*; Montalvo *Capítulos que se le olvidaron a Cervantes* (wsmulti s předmluvou *El buscapié*); J. A. Wilde *Buenos Aires desde setenta años atrás* |
| C (19) | García Mérou *Estudios americanos*; Fabra *Cuentos ilustrados*; Salaverría *El poema de la Pampa*; Chaves Rey *Páginas sevillanas*; Fernández y González *La Alhambra*; Laval *Cuentos chilenos de nunca acabar*; Magariños Cervantes *Caramurú*; Acosta de Samper *Teresa la limeña*; Daireaux *Los dioses de la Pampa*; M. Prado *La guerra al malón*; Riofrío *La emancipada*; Vargas Vila *Los césares de la decadencia*; Trigo *Del frío al fuego*, *En la carrera*, *Los abismos*; Pastor de la Roca *La corona de fuego*; Dicenta *Galerna*, *Página rota*; S. Lanza *Los gusanos* |

Konkurence: 2 díla bez vydání (La guerra al malón, La corona de fuego), 11 s jediným vydáním, ostatní 2–3 vydání;
nejlevnější vydání přesně 0,99 EUR jen u Galerna, Página rota, Los gusanos („Anotado/Anotada“ edice Wikisource textů)
a u sbírky obsahující Teresa la limeña → tam cena nejvýš T2/T3.
Nové země/autoři: Nikaragua (Darío), Kolumbie (Silva, Vargas Vila, Acosta de Samper), Ekvádor (Montalvo, Riofrío),
Peru (Mariátegui), Uruguay (Magariños Cervantes), Argentina (Groussac, López, Wilde, Daireaux, Prado, García Mérou).

Rizika a úkoly pro sazbu:
- *Parisiana* (ilustrace Enrique Ochoa †1978) a *Cuentos ilustrados* (kresby mj. Luis Masriera †1958): **obrázky vyhodit**.
- *Capítulos…*: zdroj `wsmulti:es:El buscapié|Capítulos que se le olvidaron a Cervantes`; předmluva je samostatná
  stránka (~37 000 slov), `fetch_wikisource` bere jen podstránky → bez wsmulti by chyběla.
- Krátká díla (Laval, Riofrío, Dicenta ×2, Lanza: 11–12 000 slov; Daireaux 17 000) → nejnižší cenová úroveň.
- *Teresa la limeña* je novela ze sbírky *Novelas y cuadros de la vida sur-americana* (sbírka v ES 3×, od 0,99).
- *La corona de fuego*: data autora jen podle Wikisource (1824–1875); dílo z 1863 je volné v každém případě.
- Trigo potřetí (×3) a Dicenta ×2: pokud hlavní agent chce víc rozmanitosti, škrtnout nejdřív *Los abismos* a *Página rota*.

### Zamítnuto (asi 120 prověřených děl)
- **5+ vydání nebo vydání pod 0,99 / zdarma:** Darío *Los raros* (10), *Peregrinaciones*, *Autobiografía*, *Todo al vuelo*,
  *Opiniones*, *Tierras solares*, *España contemporánea*, *Letras* (5–8; vydavatel PG textů „Obras Completas Vol. …“);
  Blasco *El préstamo de la difunta*, *La condenada*, *Los argonautas*, *La tierra de todos*, *El paraíso de las mujeres*
  (zdarma), *Cuentos valencianos* (12), *La familia del doctor Pedraza* (5), *La vuelta al mundo de un novelista* (9);
  Valera *Pasarse de listo* (zdarma), *Las ilusiones del doctor Faustino* (0,49), *Cartas americanas*, *A vuela pluma*,
  *El superhombre*; Ingenieros *La simulación…*, *Hacia una moral sin dogmas*; Hostos *Moral social*; Palma *Las mejores
  tradiciones peruanas* (35); Unamuno *Vida de Don Quijote y Sancho*, *Del sentimiento trágico*; Balmes *El criterio*;
  Isla *Fray Gerundio*; Rizal *Filipinas dentro de cien años*; Galdós *Gloria*; Alarcón *El clavo*; Alas *Doctor Sutilis*;
  Coloma *Ratón Pérez*; Samper *Viajes de un colombiano* (zdarma); F. y González *El infierno del amor* (zdarma),
  *Los hermanos Plantagenet*, *Historia de los siete murciélagos*; Chaves Rey *Cosas nuevas y viejas*; Acevedo Díaz *Brenda* (7);
  E. Gutiérrez *Juan Moreira* (5); Trigo *El médico rural* (5); Vargas Vila *Aura o las violetas* (0,49); Cuéllar
  *Baile y cochino* (0,49); Payno *El fistol del diablo* (0,49); Vallejo *El tungsteno* (0,49); Avellaneda *Dos mujeres* (5);
  Altamirano *La Navidad en las montañas* (26); Ganivet *Granada la bella* (6), *Cartas finlandesas* (5); Rodó *Motivos de
  Proteo* (0,49); Carrión *Las honradas* (5).
- **Předmluva nebo spoluautor po 1945:** Darío *La caravana pasa* (prólogo Alberto Ghiraldo †1946); Darío *Cabezas*
  (posmrtný výbor redakce Obras completas).
- **Neúplné na Wikisource / jinak nevhodné:** González Prada *Pájinas libres* (části 4–5 bez odkazů), Montalvo *Siete
  tratados*, Blas Infante *Ideal andaluz*, Pi y Margall *Las nacionalidades* (vše `incompleta`); López Soler *Los bandos
  de Castilla* (3 samostatné svazky); Sarmiento *Recuerdos de provincia* a Payno *El hombre de la situación* (jen přes
  ProofreadPage index, bez podstránek); Urbina *El corazón juglar* (rýmovaná poezie, 8 000 slov); Castelar *Recuerdos de
  Italia* (2 svazky PG); Zorrilla *Traidor, inconfeso y mártir* (veršované drama).
- **Bez zdroje (žádný text na PG ani es.wikisource):** González Prada *Horas de lucha*; Ganivet *Idearium español*;
  Hostos *La peregrinación de Bayoán* (2); Barrett *El dolor paraguayo*, *Moralidades actuales* (0); Gómez Carrillo
  *El alma japonesa*, *La Grecia eterna*, *Jerusalén y la Tierra Santa* (0); E. Mansilla *Lucía Miranda*, L. V. Mansilla
  *Mis memorias*, *Entre-nos* (0); E. Wilde *Aguas abajo* (0); Carrasquilla *La marquesa de Yolombó* (1), *Grandeza* (0);
  Matto *Índole*, *Herencia* (1); Cabello *Blanca Sol* (2); Zeno Gandía *Garduña* (0); Tapia *Cofresí* (1), *Póstumo el
  transmigrado* (0); Meza *Mi tío el empleado* (3); Loveira *Generales y doctores* (3); Delgado *La calandria*,
  *Los parientes ricos*; Rabasa *La gran ciencia* (0); Inclán *Astucia* (2); Viana *Gurí*, *Gaucha*, *Macachines* (1).

### Rezerva (ověřeno, nezapsáno kvůli cíli ~25)
Alberto del Solar *Contra la marea* (Wikisource, úplné, 51 800 slov, 1 vydání 0,99); Trigo *La de los ojos color de uva*
(úplné, 22 000 slov, 1 vydání 2,99); Bonafoux *Huellas literarias*, Sastre *El Tempe argentino* (1 vydání 2,99),
Alberdi *Veinte días en Génova* (3 vydání od 0,99), Mariátegui *La escena contemporánea* (0), Lastarria *Don Diego
Portales* (0), Núñez de Arce *Recuerdos de la campaña de África* (3 od 2,99), Echagüe *La Chapanay* (úplné, 27 600 slov,
0 vydání; ověřit autora „Prefacio“ vydání 1924), Florencio Sánchez *M'hijo el dotor*, *Barranca abajo*, *Moneda falsa*,
*La gente honesta* (každá 1 vydání; krátké hry) – u nich ještě ověřit úplnost a `vylouceni.py`.

### Co by šlo získat dalšími zdroji
1. **BVMC (cervantesvirtual.com)**: latinskoamerické romány s 0–3 vydáními v ES, které nejsou na PG ani es.wikisource
   (Matto *Índole*, *Herencia*; Cabello *Blanca Sol*; Carrasquilla *La marquesa de Yolombó*; Loveira *Generales y
   doctores*; Meza *Mi tío el empleado*; Delgado *Los parientes ricos*, *La calandria*; Rabasa *La gran ciencia*; Tapia
   *Cofresí*; Barrett, Gómez Carrillo, E. Mansilla). Stahovač BVMC dál chybí.
2. **ProofreadPage index na es.wikisource** (Sarmiento *Recuerdos de provincia* 4 vydání od 2,99; Payno *El hombre
   de la situación* 2 od 3,49): `fetch_wikisource` by musel umět sestavit text ze stránek `Página:`.

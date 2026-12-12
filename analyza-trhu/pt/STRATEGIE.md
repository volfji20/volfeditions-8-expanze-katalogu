# PT (portugalština, Apple Books Brasil, BRL): strategie

Analýza `analyza_trhu.py` (agent E, 10. 12. 2026): 70 autorů (brazilští i portugalští, úmrtí ≤ 1955), 1 765 děl
ve 3 110 vydáních, 142 zdarma; ceny min 0,90, Q1 5,90, **medián 14,90**, Q3 29,90 BRL; 10 034 hodnocení, z toho
víc než polovina Machado de Assis (Dom Casmurro 2 427, O Alienista 1 209, Brás Cubas 1 201), dál O Cortiço, Iracema,
Policarpo Quaresma, Macunaíma, Senhora. Naše dno **T3 = 2,90 BRL** (`trhy.toml`).

Vlna 1 (katalog, 180 záznamů pt, 109 OK) vzala hlavně portugalské a brazilské texty z PG.

## Vlna 2 (10. 12. 2026)

### Postup
1. Kandidáti z PG (`pg_catalog.csv`, jazyk pt, díla, která v katalogu pt ještě nejsou: 458 záznamů) a hlavně
   z **pt.wikisource**, kde je velká část brazilského kánonu 19. stol. (Biblioteca Nacional, BBM USP) rozdělená
   po kapitolách na podstránky, tedy stažitelná `fetch_wikisource`.
2. **Konkurence ověřena hledáním podle názvu** v obchodě BR (iTunes Search, název + autor), nejen přes `dila.tsv`.
   `dila.tsv` je hledání podle autora a podhodnocuje: u Machada, Alencara, Lima Barreta, Lobata a João do Rio
   narazilo na strop 210 výsledků a nezná varianty jména (Inglês de Souza, Aluísio de Azevedo, Júlia Lopes).
   Např. Lobato Urupês: `dila.tsv` 6 vydání, podle názvu 9; Júlia Lopes Memórias de Marta: v `dila.tsv` chybí,
   podle názvu 14 vydání a 51 hodnocení.
3. Pravidla: žádné vydání zdarma, nejvýš 4 vydání, nejlevnější placené ≥ 2,90 BRL; `vylouceni.py dilo` u každého
   (všech 28 PONECHAT); celé dílo v jednom zdroji; u Wikisource kontrola, že podstránky jsou jen jednoúrovňové
   (`fetch_wikisource` hlubší úrovně nestáhne) a že text je úplný (počet slov podstránek nebo vykreslený text).

### Výsledek: 28 kandidátů (`kandidati.toml`)

| Skupina | Díla |
|---|---|
| A (7) kánon / školní četba | Inglês de Sousa *O Missionário*; Domingos Olímpio *Luzia-Homem*; Adolfo Caminha *A Normalista*; Júlio Ribeiro *A Carne*; Lima Barreto *Numa e a Ninfa*; Joaquim Nabuco *Minha Formação* (PG); Herculano *O Bobo* |
| B (16) známá díla kánonických autorů | Caminha *Tentação*; Lima Barreto *Histórias e Sonhos*; Aluísio Azevedo *A Condessa Vésper*, *Livro de uma Sogra*, *O Homem*, *Girândola de Amores*; Macedo *O Moço Loiro*, *Os Dois Amores*, *As Mulheres de Mantilha*; Bernardo Guimarães *O Garimpeiro*; Franklin Távora *O Matuto*, *Lourenço*; Coelho Neto *Turbilhão*, *Esfinge*; Euclides da Cunha *Contrastes e Confrontos*; Simões Lopes Neto *Casos do Romualdo* |
| C (5) doplněk | Aluísio Azevedo *Mattos, Malta ou Matta?*; Bernardo Guimarães *A Ilha Maldita*; Pinheiro Chagas *A Flor Secca* (PG); Maria Amália Vaz de Carvalho *Contos e Phantasias* (PG); Paganino *Os Contos do Tio Joaquim* (PG) |

Zdroje: 23 × pt.wikisource, 5 × PG. Konkurence: 11 děl má jen 1 vydání (většinou jedna řada po 32,90 BRL),
ostatní 2–4 vydání. Jediné s nejlevnějším vydáním přesně na našem dnu: *A Carne* (2,90) → cena T3, ne níž.

Rizika k hlídání při stahování:
- *O Missionário*: text úplný, ale korektura skenu (Index:O missionário.djvu) nedokončená → zkontrolovat OCR.
- *Mattos, Malta ou Matta?*: Wikisource přepsal vydání Nova Fronteira 1985; brát jen Azevedův text, ne ediční aparát.
- *Histórias e Sonhos*: podstránky „Errata“ a „Juizos criticos“ vyhodit. *A Flor Secca*: úvodní nakladatelský katalog vyhodit.
- *Casos do Romualdo*: knižně až 1952 (časopisecky 1914), autor †1916 → volné.

### Zamítnuto (asi 60 prověřených děl)
- **Vyloučení (účet jiujirka2):** Hugo *Os Trabalhadores do Mar* (překlad Machado de Assis), Shakespeare *Hamlet*
  (překlad krále Luíse I).
- **5 a více vydání nebo vydání pod 2,90 BRL:** Monteiro Lobato *Urupês* (9), *Cidades Mortas* (7), *Negrinha* (7);
  Alencar *O Guarani* (25), *Diva*, *A Viuvinha*, *Sonhos d'Ouro*, *O Tronco do Ipê*, *O Gaúcho*, *O Sertanejo*,
  *As Minas de Prata*, *Encarnação* (vše od 0,90); Lima Barreto *Isaías Caminha* (0,90), *Gonzaga de Sá* (8),
  *Os Bruzundangas* (9); Machado *Ressurreição* (11), *Contos Fluminenses* (12), *Histórias da Meia-Noite* (10),
  *Várias Histórias* (11), *Páginas Recolhidas* (7); Júlia Lopes *Memórias de Marta* (14), *A Viúva Simões* (8),
  *A Família Medeiros* (8), *Ânsia Eterna* (0,90); João do Rio *A Alma Encantadora das Ruas* (8), *Dentro da Noite* (10);
  Oliveira Paiva *Dona Guidinha do Poço* (8); Taunay *Inocência* (7), *A Retirada da Laguna* (6); Simões Lopes Neto
  *Contos Gauchescos* (5); Azevedo *Filomena Borges* (5); Eça *A Capital* (5), *Alves & Cia* (0,90), *Uma Campanha
  Alegre* (zdarma); Gorkij *A Mãe* (0,90); Ana de Castro Osório *Ambições* (0,90); Pimentel *Histórias de Reis e
  Príncipes* (0,90); Antonil *Cultura e Opulência do Brasil* (7); Rodrigues Lobo *Côrte na Aldeia* (5, navíc 2 svazky).
- **Vydání zdarma:** Garrett *Frei Luís de Sousa*, Nabuco *O Abolicionismo*, Fernão Lopes *Crónica de D. Pedro I*,
  Herculano *Lendas e Narrativas*, Trindade Coelho *Os Meus Amores*, Camilo *O Que Fazem Mulheres*, Wenceslau de Moraes
  *Paisagens da China e do Japão*, Rebelo da Silva *A Casa dos Fantasmas*.
- **Bez použitelného zdroje / zdroj neúplný:** Graça Aranha *Canaã* (2 vydání, 5 hodnocení; není na PG ani
  Wikisource); Martins Pena *O Noviço* (Wikisource neúplné); Abel Botelho *O Barão de Lavos* (jen kap. I–IV);
  Coelho Neto *A Conquista* (1 kapitola); Azevedo *O Coruja*, *A Mortalha de Alzira*, *Uma Lágrima de Mulher*,
  Alencar *Guerra dos Mascates* (dvouúrovňové podstránky); sbírky, jejichž povídky jsou samostatné stránky:
  Inglês de Sousa *Contos Amazônicos*, Afonso Arinos *Pelo Sertão*, Alcântara Machado *Brás, Bexiga e Barra Funda*,
  Euclides *À Margem da História*, João do Rio *As Religiões no Rio*; portugalské prózy bez online textu: Júlio Dinis
  *Serões da Província*, Raul Brandão *A Morte do Palhaço*, *Os Pescadores*, *A Farsa*, Teixeira Gomes *Gente
  Singular*, Sá-Carneiro *Céu em Fogo*, Herculano *O Monge de Cister*.
- Rýmovaná poezie (Gonçalves Dias, Castro Alves, Gonzaga, Bilac, Nobre, Pessanha) vědomě vynechána.

### Co by šlo získat dalšími zdroji
1. **Rekurzivní podstránky ve `fetch_wikisource`** (dvě úrovně: dílo/svazek/kapitola): Alencar *Guerra dos Mascates*
   (v obchodě žádné vydání), Azevedo *O Coruja* (2), *A Mortalha de Alzira* (4), *Uma Lágrima de Mulher* (2),
   Bernardo Guimarães *O Ermitão de Muquém* (ale jedno vydání za 1,90 → spíš ne).
2. **`wsmulti:pt:…`** (sbírka ze samostatných stránek): *Contos Amazônicos* (1 vydání), *Pelo Sertão* (1),
   *Brás, Bexiga e Barra Funda* (2), *À Margem da História* (1), *As Religiões no Rio* (3), *Dentro da Noite* (10 → ne).
3. **Domínio Público / BBM USP / Biblioteca Nacional Digital (purl.pt)**, PDF a OCR: Graça Aranha *Canaã* (A, poptávka),
   Raul Brandão, Teixeira Gomes, Sá-Carneiro *Céu em Fogo*, Herculano *O Monge de Cister*, *O Pároco de Aldeia*.

## Vlna 3 (agent E, 11. 12. 2026)

### Postup
1. Zdroje: kategorie pt.wikisource (Romances brasileiros/portugueses, Crônicas, Ensaios, Contos…, kategorie autorů)
   a zbývající portugalské texty PG (`pg_catalog.csv`, 452 záznamů mimo katalog pt). Prověřeno asi 190 děl.
2. Konkurence podle NÁZVU v iTunes Search, **country=pt** (EUR, dno T3 = 1,49 EUR) **i country=br** (BRL, dno 2,90),
   u textů z PG i se starým pravopisem názvu (Apple má z PG zdarma importy s původními názvy). Počítáno jen totéž dílo
   v portugalštině. Bráno: žádné vydání zdarma, nejvýš 4 vydání, nejlevnější placené ≥ dno v obou obchodech.
   Obchod PT má oproti BR navíc mnoho bezplatných importů z PG a vydání za 0,49–0,99 EUR; to vyřadilo nejvíc děl.
3. `vylouceni.py dilo --trh pt` u všech; Wikisource: jen jednoúrovňové podstránky, úplnost podle součtu slov
   podstránek a obsahu hlavní stránky; autoři ověřeni na stránkách Autor: (narozen/zemrel v kandidati.toml).

### Výsledek: 27 kandidátů
| Skupina | Díla |
|---|---|
| A (1) | Bilac a Bomfim *Através do Brasil* |
| B (11) | João do Rio *A Profissão de Jacques Pedreira*; Oliveira Lima *O Movimento da Independência*; Ana de Castro Osório *Às Mulheres Portuguesas* (PG); Porto Alegre *O Vaqueano*; Távora *O Sacrifício*; Adolfo Coelho *Contos Populares Portugueses*; Orta *Aventuras de Diófanes*; Rangel *Vida Ociosa*; Camilo *Os Brilhantes do Brasileiro*; Lobato *Mundo da Lua*, *Mister Slang e o Brasil* |
| C (15) | Carmen Dolores *A Luta*; Norberto *Brasileiras Célebres*; Badaró *Fantina*; Lopes Neto *A Mandinga*; Pardal Mallet *O Hóspede*; Taunay *Cenas de Viagem* (PG); Seabra *Paulo*; Bilac a Pardal Mallet *O Esqueleto*; Araújo Filho *Recordações Gaúchas*; Lobato *O Escândalo do Petróleo*; Maria Amália *Cenas do Século XVIII em Portugal* (PG); Zeferino Brandão *Pero da Covilhã* (PG); Carolina Michaëlis *A Saudade Portuguesa* (PG); Sabugosa *Neves de Antanho* (PG); Maximiliano de Azevedo *Histórias das Ilhas* (PG) |

Zdroje: 19 × pt.wikisource, 8 × PG. 9 děl nemá v obchodě PT ani BR žádné vydání.

### Zamítnuto (výběr)
- **Vyloučení:** Coelho Neto *Mistério do Natal* (jiujirka2), Teixeira de Queirós *A Nossa Gente* (jiujirka2),
  Machado *Casa Velha*, Afonso Celso *Lupe* (jiujirka).
- **Zdarma nebo pod dnem v PT:** Alencar *A Alma do Lázaro*, *Ao Correr da Pena*, *Til*, *O Garatuja*, *O Ermitão da Glória*;
  Capistrano *Capítulos de História Colonial*; Gandavo *Tratado/História da Província Santa Cruz*; Lima Barreto *Marginália*,
  *Vida Urbana*, *O Cemitério dos Vivos*, *Bogoloff*, *O Subterrâneo*; Pompeia *As Joias da Coroa*, *Uma Tragédia no
  Amazonas*; Júlia Lopes *Livro das Donas e Donzelas*; Macedo *Memórias da Rua do Ouvidor*; Bernardo Guimarães *Histórias
  e Tradições*; Valentim Magalhães *Flor de Sangue*; Marques de Carvalho *Entre as Nymphéas*; Oliveira Paiva *A Afilhada*;
  Patrocínio *Motta Coqueiro*; Humberto de Campos *O Brasil Anedótico*; Graciliano *Caetés*; Lobato *A Onda Verde*,
  *Ideias de Jeca Tatu*; Herculano *Inquisição*; Pimentel *Manhãs de Cascaes*, *Entre o Caffé e o Cognac* aj.; Teófilo
  *Viriatho*; Sabugosa *Na Guella do Leão*; Caminha *No Paiz dos Yankees*.
- **5+ vydání:** Missal, História da Literatura Brasileira (Veríssimo), Casa Velha, O homem que sabia javanês, A Confissão de Lúcio, São Bernardo, Angústia aj.
- **Zdroj nevyhovuje:** Herculano *O Pároco de Aldeia* (obsaženo v *Lendas e Narrativas* II, ta má vydání zdarma);
  Patrocínio *Os Retirantes* (0 vydání!), Pero Rodrigues *Vida do Padre Anchieta*, Cardim *Tratados da Terra e Gente do Brasil*,
  Eça *Últimas Páginas* (dvouúrovňové podstránky); Teófilo *Contos Tradicionais do Povo Português* (hlavní stránka má
  2 160 slov rejstříku → `fetch_wikisource` podstránky nestáhne); Sílvio Romero *Contos Populares do Brasil*, Coelho Neto
  *Sertão*, Bernardo Guimarães *O Índio Afonso*, Távora *Os Índios do Jaguaribe* (neúplné); Cruz e Sousa *Evocações*,
  Guimarães Júnior *Contos sem Pretensão*, Camilo *Anathema* (povídky jako samostatné stránky / bez podstránek);
  Couto de Magalhães *O Selvagem* (učebnice tupí); Wenceslau de Moraes *O Culto do Chá* (6 700 slov).
- **Překryv:** Lobato *O Macaco que se Fez Homem* (povídky později v *Negrinha*, 7 vydání) – nebráno.
- **Bez online zdroje, v obchodě 0–1 vydání:** Macedo *A Carteira de Meu Tio*, *O Rio do Quarto*, *Rosa*, *Vicentina*,
  *O Forasteiro*, *A Namoradeira*; Coelho Neto *Rei Negro*, *Inverno em Flor*, *Fogo Fátuo*, *Treva*; Taunay *A Mocidade
  de Trajano*, *Ouro sobre Azul*, *Manuscrito de uma Mulher*; Arinos *Os Jagunços*; Lima Barreto *Coisas do Reino de
  Jambon*, *Feiras e Mafuás*; Artur Azevedo *Contos Possíveis*, *Contos Efêmeros*; Alcântara Machado *Pathé-Baby*.

### Co by šlo získat dalšími zdroji
1. Rekurzivní podstránky ve `fetch_wikisource`: *Os Retirantes* (Patrocínio, 160 000 slov, v obchodě nic), *Vida do Padre
   José de Anchieta*, *Tratados da Terra e Gente do Brasil* (0 vydání).
2. Stahování podstránek i při delší hlavní stránce (rejstřík): Teófilo Braga *Contos Tradicionais do Povo Português* (3 vydání od 6,99 EUR).
3. `wsmulti`: Cruz e Sousa *Evocações* (prozaické básně, v obchodě 0 vydání), Guimarães Júnior *Contos sem Pretensão* (1).
4. Domínio Público / BBM USP / Biblioteca Nacional Digital: výše uvedené romány Macedo, Coelho Neta, Taunaye a Arinose.
5. Rezerva z PG (prošlo kontrolou, nebráno kvůli 6 dílům autora v katalogu): Pimentel *O Romance da Rainha Mercedes*
   (13 000 slov, 2 vydání od 2,99 EUR), *Nervosos, Lymphaticos e Sanguineos*, *Vinte Annos de Vida Litteraria*; Maria Amália
   *Mulheres e Creanças* (54 000 slov, 0 vydání; starý pravopis neověřen).

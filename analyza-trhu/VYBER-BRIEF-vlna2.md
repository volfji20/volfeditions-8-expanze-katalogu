# Zadání: výběr kandidátů, vlna 2 (agent E, 10. 12. 2026)

Cíl: pro zadaný trh najít díla, která edice Libri Perennes (účet jiujirka@seznam.cz) ještě nevydala a která má smysl
převzít: volné dílo v jazyce trhu, volně stažitelný čistý text, a v Apple Books buď žádné vydání, nebo jen placená
vydání ne levnější než naše minimální cena. Vše je zdarma: žádné placené API ani model.

Pracovní složka: `/Users/jirivolfy/Documents/volfEditions.com/books-ownership/8-expanze-katalogu/`.
**Měníš jen** `analyza-trhu/<trh>/STRATEGIE.md` (nový nebo doplněný oddíl „Vlna 2“) a `analyza-trhu/<trh>/kandidati.toml`.
Katalog, skripty ani nic jiného neměň. `vyber.py` nespouštěj (spustí ho hlavní agent).

## Podklady
- `analyza-trhu/<trh>/dila.tsv`: díla autorů v obchodě (vydání, zdarma, placená, `min` nejlevnější cena, `hodnoceni`).
  `autori.tsv` souhrn po autorech, `souhrn.json` čísla trhu. Díla, která v `dila.tsv` nejsou, v obchodě nemají vydání.
- `trhy.toml` → `[trhy.<trh>]`: `min_tier` a `price_tiers` (naše nejnižší cena). Dílo, jehož nejlevnější placené vydání
  je **pod** naší minimální cenou, nebrat. Dílo s vydáním zdarma (`zdarma` > 0) nebrat. Dílo s 5 a více vydáními nebrat.
- `data/katalog.json`: co už máme (všechny statusy, pole `trh`, `author`, `title`). Nic, co tam pro daný trh už je
  (ani `ODLOZENO`, `VYLOUCENO`, `ZDARMA_VYNECHAT`, `LEVNA_KONKURENCE`, `MNOHO_VYDANI`), znovu nenavrhuj.
- **Povinná kontrola vyloučení** pro každého kandidáta:
  `python3 vylouceni.py dilo --trh <trh> --autor "…" --nazev "…"` (účty jiujirka i jiujirka2 a plán překladů/převzetí
  ostatních agentů). Verdikt `VYLOUCIT` → nebrat; `RUCNE` → posoudit (u překladu stejné dílo pod jiným názvem = nebrat).
- Zdroj textu: Project Gutenberg, lokální katalog `../2-stazeni-titulu/data/pg_catalog.csv` (sloupce id, typ, datum,
  název, jazyk, autoři…). URL zdroje ve tvaru `https://gutenberg.pglaf.org/cache/epub/<id>/pg<id>-images.html`.
  Další podporované zdroje (`stahni.py`): runeberg.org, Wikisource (`fetch_wikisource`: URL stránky díla na
  <jazyk>.wikisource.org), mek.oszk.hu. Jiný zdroj jen popiš ve STRATEGIE.md, do kandidátů ho nedávej.

## Pravidla výběru (závazná)
- Autor zemřel nejpozději 1955 (`author_death`). **es (Španělsko): autor (i překladatel) zemřel nejpozději 1945** – ve Španělsku platí pro autory zemřelé před 7. 12. 1987 ochrana 80 let po smrti. U překladu do jazyka trhu: překladatel zemřel nejpozději 1955; bez data
  úmrtí jen když překlad prokazatelně vyšel v 19. století (jinak nebrat). Překladatele ber z pg_catalog (role [Translator]).
- Celé dílo v jednom zdroji (ne výbor úryvků, ne jeden svazek z mnoha, pokud nejde o samostatně čitelný díl), nejméně
  asi 8 000 slov. Ne sebrané spisy, časopisy, učebnice s cizojazyčným aparátem, obrazové publikace.
- Přednost: díla s doloženou poptávkou (`hodnoceni`), školní četba, kánon; pak díla známých autorů bez vydání v obchodě.
  Rýmovanou poezii dávej jen výjimečně.
- Nenavrhuj dílo, které se v obchodě nabízí jinou e-knihou téhož vydavatele „Libri Perennes“.

## Výstup `kandidati.toml`
```toml
# <TRH> vlna 2: kurátorovaný výběr podle STRATEGIE.md (agent E, 10. 12. 2026)
[[dilo]]
autor = "Celé jméno autora"
nazev = "Název díla v jazyce trhu"
rok = 1893            # 1. vydání
zanr = "roman"        # roman | noveller | drama | essay | memoir | digte | eventyr
skupina = "A"         # A kánon s poptávkou, B známé dílo, C doplněk
slova = 40000         # odhad
zdroj = "https://gutenberg.pglaf.org/cache/epub/13663/pg13663-images.html"
prekladatel = "Jméno (†1930)"   # jen u překladu
```
Na konci zprávy (poslední odpověď, do 250 slov): kolik kandidátů podle skupin, kolik zamítnuto a proč (vyloučení,
levná konkurence, zdarma, bez zdroje), a co by šlo získat dalšími zdroji.

# Motivy obálek pro nové knihy Libri Perennes (expanze, 10. 12. 2026)

Každá nová kniha expanze dostane originální obálku: tmavé plátno se zlatým rámem, nahoře autor, uprostřed **světlá perokresba jednoho motivu**, pod ní název. Kresbu kreslí model podle motivu, který napíšeš ty. Model kreslí jen motiv. Styl (černá perokresba na bílém, silný obrys, žádný text) je pevný a připojí se sám. Popisuješ tedy jen **CO** je nakresleno, nikdy styl, čáry ani barvy.

## Jak vybrat motiv (stejná pravidla jako `3-obalka/pdobalka/claude.py`, MOTIF_SYSTEM)
Jeden motiv, v tomto pořadí zdrojů:
1) ikonický předmět, který se v knize vyskytuje,
2) charakteristické místo nebo prvek prostředí,
3) symbol hlavního tématu,
4) jen když nic jiného nesedí, obecný motiv podle žánru.

Pravidla:
- Musí být poznat jako obrysová silueta a nesmí stát na barvě (žádné „bílá velryba“, „rudý“…).
- Jeden předmět, nejvýš dva. Jednoduchá scéna jen výjimečně.
- Předměty mají přednost před lidmi. Člověk smí být jen malá postava zezadu, nikdy obličej.
- Motiv vychází z textu knihy, ne z filmu, divadelní inscenace ani známé starší obálky.
- Žádné spoilery: ne konec, ne velký zvrat, ne smrt hlavní postavy.
- Žádná krev ani explicitní násilí. Náznak je v pořádku (prázdná šibenice, sekera opřená o zeď), samotný čin ne.
- Historicky věrné prostředí knihy, žádné anachronismy (19. stol. Dánsko, Nizozemsko, Portugalsko, Španělsko, Německo…).
- Nic, co potřebuje písmo: žádná písmena, nápisy, cedule, čísla ani otevřené stránky.
- Vyhni se klišé (růže, brk, svíčka, lebka, přesýpací hodiny, otevřená kniha), pokud nejsou pro příběh ústřední.
- **Neopakuj motiv**, který už v sérii je. Před zápisem prohledej `../3-obalka/podklady/motivy.jsonl` (asi 1 000 motivů, `grep -i`) a soubory `obalky-podklady/motivy*.jsonl`. U podobného motivu zvol jiný předmět nebo výrazně jiné pojetí.
- Kresba bude malá (asi 40 % šířky obálky) a světlá na tmavém. Vybírej proto motivy se silnou, jednoduchou siluetou, ne drobné scény.

## Podklady ke knize
- `obalky-podklady/dila.json`: id (= slug), autor, název, popis do obchodu.
- `redakce/<slug>.json`: úvod, doslov a popis.
- `zdroje/<slug>.json`: text knihy. Motiv z úrovně 1–2 ověř v textu (např. `grep`). Soubory jsou velké, čti po částech.

## Výstup
Jeden JSON na řádek do souboru, který ti určí zadání:
`{"id": "<slug>", "motif": "<anglicky, nejvýš 12 slov>", "source_level": 1-4, "genre": "<žánr>", "reason": "<jedna česká věta: proč motiv sedí, případně kde je v textu> (agent E, 10. 12. 2026)"}`

`genre` je jeden z: román, drama, poezie, povídky, filozofie, historie, ostatní (dopisy, cestopisy, eseje → ostatní, popř. historie).

Pravidla pro zápis:
- Motiv anglicky, konkrétně a vizuálně, například „a wooden spinning wheel beside a three-legged stool“, ne „the theme of loneliness“.
- Text píšeš sám, žádný skript ani model ho nepíše. Řádky zapisuj příkazem `python3 -c` s `json.dumps(…, ensure_ascii=False)`, ať je JSON platný.
- Nic jiného neměň.

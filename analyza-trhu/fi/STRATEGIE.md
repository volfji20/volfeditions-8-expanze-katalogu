# FI (Apple Books Suomi): analýza a strategie (3. 12. 2026)

## Analýza (`analyza_trhu.py --trh fi`, 56 finských autorů úmrtí ≤ 1955, obchod FI)
- 55 autorů má nabídku, **1 064 děl v 1 576 vydáních**, 146 vydání zdarma, medián ceny **5,49 €**, Q1 2,99 €.
- **Poptávka je velmi slabá:** 255 hodnocení na celou nabídku, 17 děl má aspoň jedno. Hodnocení mají skoro jen
  díla, která jsou i zdarma (Työmiehen vaimo 35, Juha 32, Papin tytär 31, Helsinkiin 18).
- Kdo prodává (vzorek vydání podle ceny, books.apple.com):
  - **Cairn Press** – prakticky celý finský Gutenberg, mechanické převody bez aparátu, **2,99 € / 5,49 €**;
  - **„Public Domain“** (Apple) – ~150 titulů **zdarma**, hlavně kánon (Kivi, Aho, Canth, Linnankoski, Runeberg);
  - **E-artnow** 0,99 €, **Otbebookpublishing** 1,99 € (část kánonu);
  - **SAGA Egmont** 4,99–19,99 € (prémiová vydání, i audioknihy).
- Mezera: díla, kde je jen Cairn a/nebo Saga (bez vydání zdarma a bez 0,99–1,99 €). Je jich ~820, 658 má
  text na Gutenbergu (korekturovaný, bez OCR). **Kalevala**: 8 vydání, žádné zdarma, nejlevnější 2,99 €.

## Strategie
- Malý, kvalitní výběr (49 děl), protože trh je malý: kanoničtí autoři a jejich druhá řada, kterou kupuje i Saga.
  - A: Kalevala (verše po runech, vlastní zpracování), Aho, Canth, Lehtonen (Putkinotko), Jotuni, Linnankoski,
    Kilpi, Haanpää;
  - B: Topelius – Välskärin kertomuksia 1, 2, 3, 5 (překlad Juhani Aho †1921), Tähtien turvatit 1 (Hahnsson †1919);
  - C: Talvio, Lassila (humor), Pakkala, Järnefelt, Wilkuna (historické příběhy).
- Vynecháno: vše s vydáním zdarma; vše s nejlevnějším vydáním pod 2,49 € (Kiviho hry, Seitsemän veljestä 1,49 €,
  Maamme kirja 1,49 €); sbírky veršů kromě Kalevaly; úzká literatura faktu (Mehiläinen, Kasvikon oppisanoja).
- **Cena:** o úroveň pod nejlevnějším konkurentem, strop podle délky 1,99 (≤25 tis. slov) / 2,49 (≤60 tis.) /
  2,99 € (víc), dno **T4 1,99 €** (`trhy.toml [trhy.fi]`). Proti Cairn 2,99 → 2,49 €, proti 5,49 → 2,49–2,99 €.
- Hodnota navíc proti Cairn: úvod, portrét autora, doslov, časová osa, průvodce a sanasto ve finštině, jednotná
  obálka Libri Perennes.
- Očekávání: nízké jednotky prodejů měsíčně; trh je test, ne hlavní příjem.

- **Kalevala:** na účtu jiujirka2 je jen zkrácené školní vydání (1862, „Lyhennetty laitos“). Úplná Kalevala 1849
  s aparátem je jiný produkt → výjimka z pravidla duplicit (`povolit_duplicitu`). Zdroj `kalevala_zdroj.py` (verše po runech).

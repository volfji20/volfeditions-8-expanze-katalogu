# HU (Apple Books Magyarország): analýza a strategie (3. 12. 2026)

## Analýza (`analyza_trhu.py --trh hu`, 45 maďarských autorů úmrtí ≤ 1955)
- 44 autorů má nabídku, **791 děl v 1 066 vydáních**, zdarma jen **8**. Medián 999 Ft, Q1 399 Ft.
- **Poptávka reálná:** 268 hodnocení, soustředěná na kánon – Utas és holdvilág 54, Egri csillagok 29, Édes Anna 27,
  A láthatatlan ember 18, Szent Péter esernyője 12, Légy jó mindhalálig 8, Az arany ember 8.
- Prodejci (vzorek books.apple.com):
  - **Fapadoskonyv.hu**, **Content 2 Connect** – kánon za **399 Ft** (holé texty);
  - **Adamo Books** 99–699 Ft (část Móricze, Karinthyho, Kosztolányiho), Kossuth 199–699, Noran Libro 199;
  - Digi-Book 999–1 490, **Cairn Press 2 190 Ft**;
  - **Libri Perennes 199–299 Ft = náš účet jiujirka2 (44 HU knih)** – není konkurence, ale nesmíme duplikovat.
    `vyber.py` teď vylučuje naše Apple ID z reportu jiujirka2 (`vlastni_apple_id()`).
- Mezera: 753 děl bez vydání zdarma s nejlevnějším cizím vydáním ≥ 399 Ft.

## Strategie
- Výběr **63 děl** kánonu s doloženou poptávkou nebo ve školní četbě: Szerb, Gárdonyi, Kosztolányi, Móricz,
  Jókai (13), Mikszáth, Karinthy, Babits, Eötvös, Kemény, Krúdy, Kaffka, Jósika, Molnár (A Pál-utcai fiúk), Herczeg.
  Jen próza (verše a veršované drama – Petőfi, Arany, Madách – zatím ne).
- Vynecháno: duplicity s jiujirka2 (Szent Péter esernyője, Isten rabjai, Álmoskönyv, Szindbád …), díla s vydáním
  pod 399 Ft (Adamo 99 Ft: Kivilágos kivirradtig, Együgyű lexikon …).
- **Cena:** o úroveň pod nejlevnějším cizím vydáním, strop podle délky 299/399/499/599 Ft, dno **T3 299 Ft**
  → proti 399 Ft vychází 299 Ft, proti dražším 399 Ft.
- Zdroje: **MEK** (mek.oszk.hu, `mek.py`; vícesouborové `mekzip:` v `stahni.py`), Project Gutenberg hu (Jókai).
  MEK kóduje ő/ű jako õ/û → oprava v `opravy_zdroju.py`.
- Autoři zemřelí po 1930 a díla po 1930 → US blokováno automaticky (`chranene_uzemi`).
- Výsledek výběru: 58 OK, 5 bez volného zdroje (A rossz orvos, A francia kastély, Mária évei, Állomások, Az én falum).

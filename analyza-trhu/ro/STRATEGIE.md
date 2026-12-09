# RO domácí klasika (Apple Books România): analýza a strategie (3. 12. 2026)

## Analýza (`analyza_trhu.py --trh ro`, 33 rumunských autorů úmrtí ≤ 1955)
- Jen 26 autorů má nabídku, **125 děl ve 144 vydáních**, zdarma 1 (Moara cu noroc). Ceny vysoké: min 2,99, Q1 7,99,
  **medián 9,99 lei**, Q3 14,99 lei; nakladatelé prodávají i za 24,99–82,99 lei.
- Poptávka: 144 hodnocení – Moara cu noroc 87, Sebastian (Accidentul 16, Jocul de-a vacanța 10, De două mii de ani 8),
  Rebreanu Ion 8, Filimon 5, Istrati 5.
- **Velká mezera:** většina kánonu v obchodě vůbec není (Craii de Curtea-Veche, Pădurea spânzuraților, Blecher, Holban,
  Zamfirescu, Delavrancea, Hogaș, Odobescu, většina Caragialeho dramat). Naše účty tu domácí klasiku nemají
  (hlavní účet prodává jen překlady české klasiky do RO).
- Chránění (úmrtí > 1955, nevydávat): Sadoveanu, Arghezi, Bacovia, Camil Petrescu, Agârbiceanu, Galaction, Cezar Petrescu.
  Papadat-Bengescu (†1955) je volná od 2026, ale texty online nejsou.

## Strategie
- Výběr **~48 děl** z ro.wikisource (korekturované texty): Creangă, Caragiale (dramata), Slavici, Eminescu (próza),
  Rebreanu (Ion, Pădurea spânzuraților, Răscoala…), Mateiu Caragiale, Sebastian, Blecher, Holban, Zamfirescu,
  Delavrancea, Vlahuță, Hogaș, Odobescu, Filimon, Ispirescu, Ibrăileanu, Hasdeu, Alecsandri, Negruzzi.
- Vynecháno: Moara cu noroc (vydání zdarma), verše (Eminescu Poezii, Coșbuc), Istrati (psal francouzsky, RO verze jsou
  překlady jiných).
- **Cena:** o úroveň pod nejlevnějším konkurentem, strop podle délky 3,99 (≤25 tis.) / 4,99 (≤60 tis.) / 5,99
  (≤110 tis.) / 7,99 lei; dno **T4 3,99 lei**. Bez konkurence = strop podle délky.
- US: díla po 1930 (Răscoala, Sebastian, Blecher, Holban, Ibrăileanu Adela) blokována automaticky.
- Zdroj: `stahni.py` (wikisource, podstránky); ro.wikisource omezuje rychlost (HTTP 429) → `--delay 4`.

## Rozšíření (3. 12. 2026, cíl ~95 knih)
- Analýza rozšířena o 19 autorů (`autori.txt`): v obchodě chybí Teodoreanu (La Medeleni vůbec), většina Gib Mihăescu
  (Rusoaica/Donna Alba od 5,99), R. Rosetti (jen 24,99–44,99 lei), V. I. Popa 5,99, Ghica/Russo 9,99.
- Seznamy děl autorů z ro.wikisource (`wikisource-autori.json`). Vybráno 51 dalších próz a her: školní četba a kánon
  (Harap-Alb, Povești, Momente și schițe, Novele din popor, Viforul/Luceafărul, Din lumea celor care nu cuvântă),
  meziválečný román (Teodoreanu, Gib Mihăescu, Rebreanu, Lovinescu, Holban, Blecher, Minulescu, Topîrceanu),
  paměti a cestopisy (Slavici, Ghica, Rosetti, Hogaș, Alecsandri).
- Sbírky skládané ze stránek Wikisource (`wsmulti:`), název podle 1. vydání, kde obsah odpovídá; jinak obecný název.
- Vynecháno: Cantemir, Neculce (transkripce z cyrilice, nejistý původ textu), veršované knihy, C. Stere (8 svazků).
- Cena stejně: všechna nová díla vychází T5 4,99 lei (strop délky / o úroveň pod konkurencí 5,99+).

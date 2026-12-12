"""Archy pro kontrolu v session: kresby (s motivem a varováním) nebo hotové obálky, po 12 na list."""
from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw

from obalky_lp import nastaveni as N
from obalky_lp.sazba import pismo

SLOUPCE, RADKY = 4, 3
DLAZDICE = 420


def archy(polozky: list[tuple[str, Path, str]], jmeno: str, pomer: float = 1.0) -> list[Path]:
    """polozky = (popisek, obrázek, poznámka). Vrací cesty k archům."""
    N.NAHLEDY.mkdir(parents=True, exist_ok=True)
    f_titul = pismo(str(N.PISMO_TEXT), 19, 600)
    f_text = pismo(str(N.PISMO_TEXT), 16, 400)
    vyska_obr = round(DLAZDICE * pomer)
    bunka_h = vyska_obr + 96
    na_list = SLOUPCE * RADKY
    vystup = []
    for n, zacatek in enumerate(range(0, len(polozky), na_list), 1):
        list_ = Image.new("RGB", (SLOUPCE * (DLAZDICE + 20) + 20, RADKY * (bunka_h + 20) + 20), (236, 234, 228))
        d = ImageDraw.Draw(list_)
        for i, (popisek, obr, poznamka) in enumerate(polozky[zacatek:zacatek + na_list]):
            x = 20 + (i % SLOUPCE) * (DLAZDICE + 20)
            y = 20 + (i // SLOUPCE) * (bunka_h + 20)
            with Image.open(obr) as im:
                im = im.convert("RGB")
                im.thumbnail((DLAZDICE, vyska_obr))
                list_.paste(im, (x + (DLAZDICE - im.width) // 2, y))
            d.rectangle((x, y, x + DLAZDICE - 1, y + vyska_obr - 1), outline=(190, 186, 178))
            d.text((x, y + vyska_obr + 6), f"{zacatek + i + 1}. {popisek}"[:44], font=f_titul, fill=(30, 30, 30))
            for j, r in enumerate(textwrap.wrap(poznamka, 50)[:3]):
                barva = (170, 30, 30) if poznamka.startswith("!") else (70, 70, 70)
                d.text((x, y + vyska_obr + 32 + j * 19), r, font=f_text, fill=barva)
        cil = N.NAHLEDY / f"{jmeno}-{n:02d}.jpg"
        list_.save(cil, "JPEG", quality=85)
        vystup.append(cil)
    return vystup

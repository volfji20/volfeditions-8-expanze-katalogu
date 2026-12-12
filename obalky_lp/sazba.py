"""Sazba obálky Libri Perennes v Pillow: tmavé plátno, zlatý rám, autor nahoře, světlá perokresba, název dole.

Rozvržení (1600 × 2400):
    rám             dvojitá zlatá linka 64 a 80 px od okraje, kosočtverečky v rozích
    autor           kapitálky EB Garamond, prostrkané, mezi dvěma krátkými linkami (pás 150–330)
    kresba          slonovinová tuš, nejvýš 1000 × 990 px (pás 345–1345)
    ornament        linka – kosočtverec – linka (1405)
    název           Playfair Display Bold, vyvážené řádky, 132 px a menší podle délky (pás 1450–1985)
    podtitul        EB Garamond, tlumená barva (účaří 2058)
    tiráž           linka a LIBRI PERENNES (účaří 2188)
Bez kresby je to čistě typografická obálka: název stojí v pásu 420–1985.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from obalky_lp import nastaveni as N
from obalky_lp.upravy import maska

W, H = N.SIRKA, N.VYSKA
STRED = W // 2
SIRKA_TEXTU = 1220
RAM_VNEJSI, RAM_VNITRNI = 64, 80
PAS_AUTOR = (150, 330)
PAS_KRESBA = (345, 1345)
KRESBA_MAX = (1000, 990)
ORNAMENT_Y = 1405
PAS_NAZEV = (1450, 1985)
PAS_NAZEV_BEZ_KRESBY = (420, 1985)
PODTITUL_Y = 2058
TIRAZ_LINKA_Y, TIRAZ_Y = 2116, 2188
MEZERA_PODNAZEV = 46


def rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=64)
def pismo(cesta: str, velikost: int, vaha: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(cesta, velikost)
    try:
        f.set_variation_by_axes([vaha])
    except OSError:
        pass
    return f


@lru_cache(maxsize=8)
def platno(jmeno: str) -> Image.Image:
    """Knižní plátno: barva palety, jemná vazba a tmavší okraje. Deterministické pro každou paletu."""
    p = N.PALETY[jmeno]
    bg, deep = np.array(rgb(p["bg"]), np.float32), np.array(rgb(p["deep"]), np.float32)
    rng = np.random.default_rng(sum(map(ord, jmeno)))
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2.1) / (H * 0.62)) ** 2)
    t = np.clip((r - 0.35) / 0.85, 0, 1)
    vinet = (t * t * (3 - 2 * t) * 0.8)[..., None]
    zaklad = bg * (1 - vinet) + deep * vinet
    radky = rng.normal(0, 1.1, (H, 1, 1)).astype(np.float32)
    sloupce = rng.normal(0, 1.1, (1, W, 1)).astype(np.float32)
    zrno = rng.normal(0, 1.4, (H, W, 1)).astype(np.float32)
    obraz = np.clip(zaklad + radky + sloupce + zrno, 0, 255).astype(np.uint8)
    return Image.fromarray(obraz, "RGB")


def _delka(text: str, f: ImageFont.FreeTypeFont, prostrkani: float = 0.0) -> float:
    if not prostrkani:
        return f.getlength(text)
    return sum(f.getlength(c) for c in text) + prostrkani * (len(text) - 1)


def _prostrkany(d: ImageDraw.ImageDraw, text: str, cy: float, f, barva, prostrkani: float) -> None:
    x = STRED - _delka(text, f, prostrkani) / 2
    for c in text:
        d.text((x, cy), c, font=f, fill=barva, anchor="ls")
        x += f.getlength(c) + prostrkani


def _linka(d: ImageDraw.ImageDraw, y: float, delka: int, barva, sila: int = 2) -> None:
    d.rectangle((STRED - delka // 2, round(y), STRED + delka // 2, round(y) + sila - 1), fill=barva)


def _kosoctverec(vrstva: Image.Image, cx: float, cy: float, r: float, barva) -> None:
    """Hladký kosočtverec: kreslí se 4× větší a zmenší."""
    s = 4
    n = int(r * 2 + 4)
    lat = Image.new("RGBA", (n * s, n * s), (0, 0, 0, 0))
    c = n * s / 2
    ImageDraw.Draw(lat).polygon([(c, c - r * s), (c + r * s, c), (c, c + r * s), (c - r * s, c)], fill=barva)
    lat = lat.resize((n, n), Image.Resampling.LANCZOS)
    vrstva.alpha_composite(lat, (int(cx - n / 2), int(cy - n / 2)))


def _slova(text: str) -> list[str]:
    """Slova pro zalomení: jen na obyčejné mezeře, pevná mezera (U+00A0) drží dvojici slov u sebe."""
    return [w for w in re.split(r"[ \t\n]+", text.strip()) if w]


def _vyvazene(slova: list[str], f, n: int) -> list[str]:
    """Rozdělí slova do n řádků tak, aby nejdelší řádek byl co nejkratší."""
    k = len(slova)
    if n >= k:
        return slova[:]
    sir = [[0.0] * (k + 1) for _ in range(k + 1)]
    for i in range(k):
        for j in range(i + 1, k + 1):
            sir[i][j] = f.getlength(" ".join(slova[i:j]))
    inf = float("inf")
    best = [[inf] * (k + 1) for _ in range(n + 1)]
    cut = [[0] * (k + 1) for _ in range(n + 1)]
    best[0][0] = 0.0
    for r in range(1, n + 1):
        for j in range(1, k + 1):
            for i in range(r - 1, j):
                v = max(best[r - 1][i], sir[i][j])
                if v < best[r][j]:
                    best[r][j], cut[r][j] = v, i
    radky, j = [], k
    for r in range(n, 0, -1):
        i = cut[r][j]
        radky.append(" ".join(slova[i:j]))
        j = i
    return radky[::-1]


def _nazev(text: str, pas: tuple[int, int], start: int = 132, minimum: int = 52):
    """(řádky, písmo, výška řádku) pro název: co největší písmo, které se vejde, s co nejmenším počtem řádků."""
    slova = _slova(text)
    vyska = pas[1] - pas[0]
    for velikost in range(start, minimum - 1, -4):
        f = pismo(str(N.PISMO_NAZEV), velikost, 700)
        lh = velikost * 1.1
        for n in range(1, min(5, len(slova)) + 1):
            radky = _vyvazene(slova, f, n)
            if max(f.getlength(r) for r in radky) <= SIRKA_TEXTU:
                if (n - 1) * lh + velikost * 1.05 <= vyska:
                    return radky, f, lh
                break
    f = pismo(str(N.PISMO_NAZEV), minimum, 700)
    return _vyvazene(slova, f, 5), f, minimum * 1.1


def _autor(text: str):
    """(řádky, písmo, prostrkání): kapitálky 50 px, u dlouhých jmen menší nebo na dva řádky."""
    text = text.upper()
    for velikost in range(50, 33, -2):
        f = pismo(str(N.PISMO_TEXT), velikost, 500)
        if _delka(text, f, velikost * 0.2) <= SIRKA_TEXTU:
            return [text], f, velikost * 0.2
    f = pismo(str(N.PISMO_TEXT), 40, 500)
    return _vyvazene(_slova(text), f, 2), f, 40 * 0.18


def obalka(*, autor: str, nazev: str, podtitul: str, paleta: str, kresba: Path | None, podnazev: str = "") -> Image.Image:
    p = N.PALETY[paleta]
    akcent, slon, tlum = rgb(p["accent"]), rgb(p["ivory"]), rgb(p["muted"])
    obraz = platno(paleta).copy().convert("RGBA")
    vrstva = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(vrstva)

    # Rám a rohy
    for o, sila, a in ((RAM_VNEJSI, 3, 150), (RAM_VNITRNI, 1, 105)):
        d.rectangle((o, o, W - 1 - o, H - 1 - o), outline=akcent + (a,), width=sila)
    m = (RAM_VNEJSI + RAM_VNITRNI) / 2
    for cx, cy in ((m, m), (W - 1 - m, m), (m, H - 1 - m), (W - 1 - m, H - 1 - m)):
        _kosoctverec(vrstva, cx, cy, 11, akcent + (190,))

    # Autor mezi linkami
    radky, f, pr = _autor(autor)
    lh = f.size * 1.25
    stred = sum(PAS_AUTOR) / 2
    prvni = stred - (len(radky) - 1) * lh / 2 + f.size * 0.33
    for i, r in enumerate(radky):
        _prostrkany(d, r, prvni + i * lh, f, akcent + (255,), pr)
    horni = prvni - f.size * 0.68 - 36
    dolni = prvni + (len(radky) - 1) * lh + 34
    _linka(d, horni, 150, akcent + (150,))
    _linka(d, dolni, 150, akcent + (150,))

    # Kresba
    if kresba is not None:
        mk = maska(kresba)
        meritko = min(KRESBA_MAX[0] / mk.width, KRESBA_MAX[1] / mk.height, 1.25)
        mk = mk.resize((round(mk.width * meritko), round(mk.height * meritko)), Image.Resampling.LANCZOS)
        mk = mk.point(lambda v: round(v * 0.94))
        tus = Image.new("RGBA", mk.size, slon + (0,))
        tus.putalpha(mk)
        x = STRED - mk.width // 2
        y = (PAS_KRESBA[0] + PAS_KRESBA[1]) // 2 - mk.height // 2
        vrstva.alpha_composite(tus, (x, y))
        # Ornament pod kresbou
        d.rectangle((STRED - 130, ORNAMENT_Y - 1, STRED - 22, ORNAMENT_Y), fill=akcent + (170,))
        d.rectangle((STRED + 22, ORNAMENT_Y - 1, STRED + 130, ORNAMENT_Y), fill=akcent + (170,))
        _kosoctverec(vrstva, STRED, ORNAMENT_Y, 9, akcent + (220,))
        pas = PAS_NAZEV
    else:
        pas = PAS_NAZEV_BEZ_KRESBY

    # Název (a podnázev kurzívou pod ním): blok vycentrovaný ve svém pásu podle skutečných obrysů písmen
    pod_radky, fpn, pod_lh, pod_h = [], None, 0.0, 0.0
    if podnazev:
        for velikost in range(50, 37, -2):
            fpn = pismo(str(N.PISMO_KURZIVA), velikost, 400)
            for n in range(1, 4):
                pod_radky = _vyvazene(_slova(podnazev), fpn, n)
                if max(fpn.getlength(r) for r in pod_radky) <= SIRKA_TEXTU - 100:
                    break
            if max(fpn.getlength(r) for r in pod_radky) <= SIRKA_TEXTU - 100:
                break
        pod_lh = fpn.size * 1.28
        pod_h = MEZERA_PODNAZEV + (len(pod_radky) - 1) * pod_lh + fpn.size
    radky, f, lh = _nazev(nazev, (pas[0], pas[1] - round(pod_h)), start=124 if podnazev else 132)
    boxy = [d.textbbox((0, i * lh), r, font=f, anchor="ms") for i, r in enumerate(radky)]
    vrch, spod = min(b[1] for b in boxy), max(b[3] for b in boxy)
    if pod_radky:
        prvni_pod = spod + MEZERA_PODNAZEV + fpn.size * 0.78
        spod = prvni_pod + (len(pod_radky) - 1) * pod_lh + fpn.size * 0.22
    posun = (pas[0] + pas[1]) / 2 - (vrch + spod) / 2
    for i, r in enumerate(radky):
        d.text((STRED, i * lh + posun), r, font=f, fill=slon + (255,), anchor="ms")
    for i, r in enumerate(pod_radky):
        d.text((STRED, prvni_pod + i * pod_lh + posun), r, font=fpn, fill=tlum + (245,), anchor="ms")

    # Podtitul a tiráž
    if podtitul:
        for velikost in range(34, 25, -1):
            fp = pismo(str(N.PISMO_TEXT), velikost, 400)
            if _delka(podtitul, fp, velikost * 0.025) <= SIRKA_TEXTU:
                break
        _prostrkany(d, podtitul, PODTITUL_Y, fp, tlum + (235,), fp.size * 0.025)
    _linka(d, TIRAZ_LINKA_Y, 120, akcent + (165,))
    fi = pismo(str(N.PISMO_TEXT), 36, 500)
    _prostrkany(d, N.IMPRINT.upper(), TIRAZ_Y, fi, akcent + (255,), 36 * 0.44)

    obraz.alpha_composite(vrstva)
    return obraz.convert("RGB")


def uloz(obraz: Image.Image, cil: Path) -> None:
    cil.parent.mkdir(parents=True, exist_ok=True)
    docasny = cil.with_suffix(".tmp.jpg")
    obraz.save(docasny, "JPEG", quality=N.JPEG_KVALITA, subsampling=0, optimize=True)
    docasny.replace(cil)

"""Kresba jako tuš: maska z černé perokresby na bílém, ořez a bezplatné kontroly."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from obalky_lp import nastaveni as N

BILA, CERNA = 232.0, 70.0  # jas, nad kterým je papír, a pod kterým plná tuš


def maska(cesta: Path) -> Image.Image:
    """Krytí tuše 0–255 (L), oříznuté na kresbu s malým okrajem."""
    jas = np.asarray(Image.open(cesta).convert("L"), dtype=np.float32)
    kryti = np.clip((BILA - jas) / (BILA - CERNA), 0.0, 1.0)
    m = Image.fromarray((kryti * 255).astype(np.uint8), "L")
    box = Image.fromarray(((kryti > 0.12) * 255).astype(np.uint8), "L").getbbox()
    if not box:
        return m
    x0, y0, x1, y1 = box
    o = 6
    return m.crop((max(0, x0 - o), max(0, y0 - o), min(m.width, x1 + o), min(m.height, y1 + o)))


def kontroly(cesta: Path) -> list[str]:
    """Varování, která poznají stroje; obsah kresby posuzuje Claude v session."""
    jas = np.asarray(Image.open(cesta).convert("L"), dtype=np.float32)
    tus = jas < 128
    h, w = tus.shape
    varovani = []
    podil = float(tus.mean())
    if podil > N.TUS_MAX:
        varovani.append(f"hodně tuše ({podil:.0%})")
    if podil < N.TUS_MIN:
        varovani.append(f"skoro prázdná ({podil:.1%})")
    p = max(2, int(min(h, w) * N.OKRAJ_PODIL))
    for jmeno, pruh in (("nahoře", tus[:p]), ("dole", tus[-p:]), ("vlevo", tus[:, :p]), ("vpravo", tus[:, -p:])):
        if float(pruh.mean()) > N.OKRAJ_MAX_TUS:
            varovani.append(f"sahá k okraji {jmeno}")
    sede = ((jas > 90) & (jas < 200)).mean()
    if sede > 0.18:
        varovani.append(f"šedé plochy ({sede:.0%})")
    return varovani

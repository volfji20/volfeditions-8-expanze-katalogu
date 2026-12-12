"""Všechna nastavení obálek Libri Perennes na jednom místě: cesty, rozměry, palety, písma, kreslení, strop."""
from __future__ import annotations

from pathlib import Path

BALICEK = Path(__file__).resolve().parent
ZDE = BALICEK.parent  # 8-expanze-katalogu
KOREN = ZDE.parent  # books-ownership

# --- Cesty ---------------------------------------------------------------------------------------------------
KATALOG = ZDE / "data" / "katalog.json"
UPLOAD_LOG = ZDE / "logy" / "upload.tsv"
TRHY_TOML = ZDE / "trhy.toml"
PODKLADY = ZDE / "obalky-podklady"
MOTIVY = PODKLADY / "motivy.jsonl"  # motiv kresby píše Claude v session (MOTIVY-BRIEF.md)
NAVRHY = PODKLADY / "navrhy"  # navrhy/<slug>/kresba-<pokus>.png + stav.json
KONTROLA = PODKLADY / "kontrola.jsonl"  # verdikty kontroly kreseb v session
ROZPOCET = PODKLADY / "rozpocet.jsonl"  # každý odeslaný obrázek = jeden řádek
DAVKY_GEMINI = PODKLADY / "_rozpracovane-davky-gemini.json"  # zaplacené a nevyzvednuté dávky
UPRAVY_OBALEK = PODKLADY / "upravy-obalek.toml"  # ruční přepis názvu, autora, palety pro obálku
NAHLEDY = PODKLADY / "nahledy"  # archy pro kontrolu v session
SCHVALENE = ZDE / "kresby-lp"  # schválená kresba <slug>.png
OBALKY = ZDE / "obalky"  # hotová obálka <slug>.jpg (čte epub_builder.py a balicky.py)
ENV_KLIC = KOREN / "2.5-preklad" / ".env"  # GOOGLE_API_KEY, schváleno pro kresby obálek (otázka 29 b)

# --- Písma (SIL OFL, kopie v obalky_lp/pisma) -------------------------------------------------------------------
PISMO_NAZEV = BALICEK / "pisma" / "PlayfairDisplay.ttf"
PISMO_TEXT = BALICEK / "pisma" / "EBGaramond.ttf"
PISMO_KURZIVA = BALICEK / "pisma" / "EBGaramond-Italic.ttf"

# --- Obálka ----------------------------------------------------------------------------------------------------
SIRKA, VYSKA = 1600, 2400  # 2:3, kratší strana nad minimem Apple Books (1400 px)
JPEG_KVALITA = 92
IMPRINT = "Libri Perennes"

# Tmavé knižní plátno: pozadí, tmavší okraj, zlatý akcent, slonovinová kresba a název, tlumený podtitul.
PALETY: dict[str, dict[str, str]] = {
    "bordo": {"bg": "#4A1B22", "deep": "#2B0F14", "accent": "#D4B67B", "ivory": "#F6F1E6", "muted": "#E3D8C5"},
    "fjord": {"bg": "#172A3E", "deep": "#0B192B", "accent": "#D2B783", "ivory": "#F5F2EA", "muted": "#DCE1E6"},
    "bridlice": {"bg": "#24353F", "deep": "#152128", "accent": "#CEB88C", "ivory": "#F4F1E8", "muted": "#D8DFDF"},
    "jedle": {"bg": "#1D382E", "deep": "#10231C", "accent": "#D5BC84", "ivory": "#F5F1E6", "muted": "#DCE2D8"},
    "umbra": {"bg": "#4D3321", "deep": "#2E1E13", "accent": "#DEC189", "ivory": "#F7F1E4", "muted": "#E7DAC4"},
    "uhel": {"bg": "#2B2D31", "deep": "#191B1E", "accent": "#D2BC8E", "ivory": "#F5F2EB", "muted": "#DCDAD4"},
}

# --- Kreslení (placené: jediné povolené placené volání, strop společný s agentem C) ----------------------------
MODEL = "gemini-nano-banana-2.1"
STROP_OBRAZKU = 600  # 30 USD od 8. 12. 2026 (uživatel), společně s agentem C
DRIVE_OBRAZKU = 245  # kresby agenta C od 8. 12. do spuštění tohoto balíčku (11. 12. 2026)
MAX_POKUSU = 3  # kolikrát nejvýš kreslit jednu knihu
VELIKOST_DAVKY = 40  # obrázků v jedné dávce Gemini (odpověď nese obrázky v sobě)
CEKANI_S = 30  # jak často se ptát na stav dávky

STYL = (
    "Detailed black pen-and-ink illustration for the cover of a classic literature edition, in the spirit of "
    "golden age book illustration. Show only the subject named below, isolated on empty white. No background, "
    "room, landscape, plants, architecture or props unless they are named. The subject forms one compact shape "
    "with a strong, clear outer contour that reads instantly as a silhouette, with rich detail and texture only "
    "inside that contour. A named setting, such as waves or a road, is only a small base directly under the "
    "subject. Bold outer lines, lighter inner lines, open white areas and a few small black accents, without "
    "gray tones, gradients, large solid black areas or dense hatching, so the drawing also works as light lines "
    "on a dark cover. Calm and dignified mood. The drawing fills most of the image, with only a narrow empty "
    "margin on a plain pure white background. No text, letters, numbers, signature, frame or border, no human "
    "faces. The illustration shows:"
)

# --- Automatické kontroly kresby (zdarma, před kontrolou v session) --------------------------------------------
OKRAJ_PODIL = 0.015  # pruh u každé strany, kde nesmí být tuš (kresba uříznutá)
OKRAJ_MAX_TUS = 0.004
TUS_MAX = 0.42  # víc tuše = těžká černá plocha, na tmavé obálce svítí
TUS_MIN = 0.015  # méně = prázdný obrázek

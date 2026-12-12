"""Které knihy dostanou obálku a co na ní stojí."""
from __future__ import annotations

import hashlib
import re
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from obalky_lp import nastaveni as N


@dataclass
class Kniha:
    slug: str
    vendor_id: str
    trh: str
    autor: str
    nazev: str
    podtitul: str
    paleta: str
    podnazev: str = ""
    motiv: str = ""
    zanr: str = ""
    stav: dict = field(default_factory=dict)

    @property
    def slozka(self) -> Path:
        return N.NAVRHY / self.slug

    @property
    def schvalena(self) -> Path:
        return N.SCHVALENE / f"{self.slug}.png"

    @property
    def obalka(self) -> Path:
        return N.OBALKY / f"{self.slug}.jpg"


def nacti_jsonl(cesta: Path, klic: str = "id") -> dict[str, dict]:
    if not cesta.exists():
        return {}
    out = {}
    for radek in cesta.read_text(encoding="utf-8").splitlines():
        if radek.strip():
            d = json.loads(radek)
            out[d[klic]] = d
    return out


def nahrane() -> set[str]:
    if not N.UPLOAD_LOG.exists():
        return set()
    return {r.split("\t")[0] for r in N.UPLOAD_LOG.read_text(encoding="utf-8").splitlines() if "\tOK\t" in r}


def paleta_pro(vendor_id: str) -> str:
    jmena = list(N.PALETY)
    return jmena[int(hashlib.md5(vendor_id.encode("utf-8")).hexdigest(), 16) % len(jmena)]


def rozdel_nazev(nazev: str) -> tuple[str, str]:
    """Dlouhý název → (hlavní název, podnázev) u první tečky za slovem (ne za iniciálou), středníku nebo dvojtečky.
    Tečka má přednost („Der Vampyr, oder: Die Todtenbraut. Ein Roman…“)."""
    if len(nazev) <= 30:
        return nazev, ""
    for vzor in (r"(?<=[^\W\d_]{3})\.\s+(?=\S)", r";\s+", r":\s+"):
        m = re.search(vzor, nazev)
        if m and m.start() >= 4 and len(nazev[m.end():].split()) >= 2:
            return nazev[:m.start()].strip(), nazev[m.end():].strip()
    return nazev, ""


def nacti_stav(slozka: Path) -> dict:
    p = slozka / "stav.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def uloz_stav(slozka: Path, stav: dict) -> None:
    slozka.mkdir(parents=True, exist_ok=True)
    (slozka / "stav.json").write_text(json.dumps(stav, ensure_ascii=False, indent=1), encoding="utf-8")


def knihy(vsechny: bool = False, slugy: set[str] | None = None, trh: str | None = None) -> list[Kniha]:
    """Nové knihy expanze: status OK a dosud nenahrané (s vsechny=True i nahrané, kvůli opravám obálek)."""
    katalog = json.loads(N.KATALOG.read_text(encoding="utf-8"))
    trhy = tomllib.loads(N.TRHY_TOML.read_text(encoding="utf-8")).get("trhy", {})
    upravy = tomllib.loads(N.UPRAVY_OBALEK.read_text(encoding="utf-8")) if N.UPRAVY_OBALEK.exists() else {}
    motivy = nacti_jsonl(N.MOTIVY)
    hotove = set() if vsechny else nahrane()
    out = []
    for e in katalog:
        if e.get("status") != "OK" or e["vendor_id"] in hotove:
            continue
        if slugy and e["slug"] not in slugy:
            continue
        if trh and e["trh"] != trh:
            continue
        u = upravy.get(e["slug"], {})
        m = motivy.get(e["slug"], {})
        nazev = u.get("nazev", e["title"])
        hlavni, pod = rozdel_nazev(nazev) if "podnazev" not in u else (nazev, u["podnazev"])
        out.append(Kniha(
            slug=e["slug"], vendor_id=e["vendor_id"], trh=e["trh"],
            autor=u.get("autor", e["author"]), nazev=hlavni, podnazev=pod,
            podtitul=u.get("podtitul", trhy.get(e["trh"], {}).get("cover_subtitle", "")),
            paleta=u.get("paleta", paleta_pro(e["vendor_id"])),
            motiv=m.get("motif", ""), zanr=m.get("genre", ""), stav=nacti_stav(N.NAVRHY / e["slug"]),
        ))
    return out

#!/usr/bin/env python3
"""Magyar Elektronikus Könyvtár (mek.oszk.hu): vyhledání položky podle názvu a autora, URL HTML textu.
  python3 mek.py "Szerb Antal" "Utas és holdvilág"
"""
from __future__ import annotations
import html, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
CACHE = Path(__file__).resolve().parent / "data" / "cache" / "mek"
UA = {"User-Agent": "LibriPerennes/1.0 (public-domain e-book research)"}


def _get(url: str, data: dict | None = None) -> str:
    body = urllib.parse.urlencode(data).encode() if data else None
    for wait in (0, 5, 20):
        time.sleep(wait or 0.5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=UA), timeout=60) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise RuntimeError(f"MEK nedostupný: {url} ({last})")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9áéíóöőúüű ]", "", (s or "").lower()).strip()


def polozka(mid: str) -> dict:
    """mid = '15100/15105' → {autor, nazev, htm}"""
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / (mid.replace("/", "_") + ".json")
    if p.exists():
        return json.loads(p.read_text())
    t = _get(f"https://mek.oszk.hu/{mid}/")
    lines = [html.unescape(x).strip() for x in re.sub(r"<[^>]*>", "\n", t).split("\n")]
    lines = [x for x in lines if x and not re.search(r"[{};=]|function|\$\(", x)]
    i = next((k for k, x in enumerate(lines) if x == "Kapcsolat"), 0)
    autor, nazev = (lines[i + 1], lines[i + 2]) if len(lines) > i + 2 else ("", "")
    if nazev == "\xa0" or not nazev.strip():
        nazev = lines[i + 3] if len(lines) > i + 3 else ""
    num = mid.split("/")[1]
    out = {"id": mid, "autor": autor, "nazev": nazev,
           "htm": f"https://mek.oszk.hu/{mid}/{num}.htm" if f"/{num}.htm" in t else None,
           "html_zip": f"/{num}html.zip" in t}
    p.write_text(json.dumps(out, ensure_ascii=False))
    return out


def hledej(autor: str, nazev: str) -> list[dict]:
    t = _get("https://mek.oszk.hu/hu/search/elfull/", {"dc_title": nazev, "dc_creator": autor, "dc_subject": "", "id": "", "size": "50"})
    ids = list(dict.fromkeys(re.findall(r"\b(\d{5}/\d{5})\b", t)))
    out = []
    for mid in ids[:12]:
        try:
            out.append(polozka(mid))
        except RuntimeError:
            pass
    return out


def najdi(autor: str, nazev: str) -> dict | None:
    """Autor v MEK je v maďarském pořadí (Szerb Antal); stačí příjmení."""
    prijmeni = autor.split()[-1] if not autor.split()[0].istitle() else autor.split()[-1]
    kandidati = hledej(prijmeni, nazev)
    n = _norm(nazev)
    for k in kandidati:
        if prijmeni.lower() in _norm(k["autor"]) and k["htm"] and (_norm(k["nazev"]) == n or _norm(k["nazev"]).startswith(n)):
            return k
    return None


if __name__ == "__main__":
    print(najdi(sys.argv[1], sys.argv[2]))

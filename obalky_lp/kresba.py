"""Kreslení motivů modelem Gemini: jediné placené volání obálek, hlídané stropem.

Každý odeslaný obrázek se před odesláním zapíše do rozpocet.jsonl, takže strop platí i při přerušení.
Dávky (poloviční cena) se zapisují do _rozpracovane-davky-gemini.json, dokud se nevyzvednou: přerušený běh
je při dalším spuštění vyzvedne a nikdy za ně neplatí znovu.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime

from obalky_lp import nastaveni as N
from obalky_lp.knihy import Kniha, uloz_stav

KONEC = {"JOB_STATE_SUCCEEDED", "JOB_STATE_FAILED", "JOB_STATE_CANCELLED", "JOB_STATE_EXPIRED",
         "JOB_STATE_PARTIALLY_SUCCEEDED"}


def prompt(kniha: Kniha) -> str:
    return f"{N.STYL} {kniha.motiv}"


# --- Strop ---------------------------------------------------------------------------------------------------
def utraceno() -> int:
    """Obrázků od 8. 12. 2026: kresby agenta C před tímto balíčkem + každý řádek rozpočtu."""
    n = 0
    if N.ROZPOCET.exists():
        n = sum(1 for r in N.ROZPOCET.read_text(encoding="utf-8").splitlines() if r.strip())
    return N.DRIVE_OBRAZKU + n


def zbyva() -> int:
    return max(0, N.STROP_OBRAZKU - utraceno())


def _zapis_rozpocet(polozky: list[tuple[str, int]], rezim: str, uloha: str) -> None:
    N.ROZPOCET.parent.mkdir(parents=True, exist_ok=True)
    cas = datetime.now().isoformat(timespec="seconds")
    with N.ROZPOCET.open("a", encoding="utf-8") as f:
        for slug, pokus in polozky:
            f.write(json.dumps({"cas": cas, "slug": slug, "pokus": pokus, "rezim": rezim, "uloha": uloha,
                                "model": N.MODEL}, ensure_ascii=False) + "\n")


# --- Klient --------------------------------------------------------------------------------------------------
def _klic() -> str:
    for radek in N.ENV_KLIC.read_text(encoding="utf-8").splitlines():
        if radek.strip().startswith("GOOGLE_API_KEY="):
            return radek.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit(f"V {N.ENV_KLIC} chybí GOOGLE_API_KEY.")


def _klient():
    from google import genai
    from google.genai import types
    return genai.Client(api_key=_klic(), http_options=types.HttpOptions(timeout=600_000))


def _nastaveni_generovani():
    from google.genai import types
    return types.GenerateContentConfig(response_modalities=["IMAGE"],
                                       image_config=types.ImageConfig(aspect_ratio="1:1", image_size="1K"))


def _obrazek(odpoved) -> bytes | str:
    """PNG bajty, nebo důvod, proč obrázek není."""
    for kandidat in (odpoved.candidates or []) if odpoved else []:
        for cast in (kandidat.content.parts or []) if kandidat.content else []:
            if cast.inline_data and cast.inline_data.data:
                return cast.inline_data.data
    fb = getattr(odpoved, "prompt_feedback", None)
    duvod = (fb and fb.block_reason) or (odpoved and odpoved.candidates and odpoved.candidates[0].finish_reason)
    return f"Gemini nevrátilo obrázek ({duvod or 'bez udání důvodu'})"


# --- Ukládání výsledků ---------------------------------------------------------------------------------------
def _uloz(kniha: Kniha, pokus: int, vysledek: bytes | str) -> bool:
    stav = dict(kniha.stav)
    stav.setdefault("pokusy", [])
    zaznam = {"pokus": pokus, "motiv": kniha.motiv, "cas": datetime.now().isoformat(timespec="seconds")}
    if isinstance(vysledek, bytes):
        kniha.slozka.mkdir(parents=True, exist_ok=True)
        soubor = f"kresba-{pokus}.png"
        (kniha.slozka / soubor).write_bytes(vysledek)
        zaznam["soubor"] = soubor
    else:
        zaznam["chyba"] = vysledek
    stav["pokusy"] = [p for p in stav["pokusy"] if p["pokus"] != pokus] + [zaznam]
    stav["pokusy"].sort(key=lambda p: p["pokus"])
    kniha.stav = stav
    uloz_stav(kniha.slozka, stav)
    return isinstance(vysledek, bytes)


def dalsi_pokus(kniha: Kniha) -> int:
    return max((p["pokus"] for p in kniha.stav.get("pokusy", [])), default=0) + 1


# --- Rozpracované dávky ----------------------------------------------------------------------------------------
def _davky() -> list[dict]:
    return json.loads(N.DAVKY_GEMINI.read_text(encoding="utf-8"))["davky"] if N.DAVKY_GEMINI.exists() else []


def _uloz_davky(davky: list[dict]) -> None:
    if not davky:
        N.DAVKY_GEMINI.unlink(missing_ok=True)
        return
    N.DAVKY_GEMINI.write_text(json.dumps({"davky": davky}, ensure_ascii=False, indent=1), encoding="utf-8")


def _pridej_davku(davka: dict) -> None:
    """Přidá do souboru, co v něm právě je (jiný běh mohl mezitím přidat nebo vyzvednout svou dávku)."""
    _uloz_davky([d for d in _davky() if d["jmeno"] != davka["jmeno"]] + [davka])


def _odeber_davku(jmeno: str) -> None:
    _uloz_davky([d for d in _davky() if d["jmeno"] != jmeno])


def vyzvedni(knihy_podle_slugu: dict[str, Kniha], klient=None, jen: set[str] | None = None) -> tuple[int, int]:
    """Počká na rozpracované dávky (všechny, nebo jen jmenované) a uloží obrázky. Vrací (hotové, chyby)."""
    davky = [d for d in _davky() if jen is None or d["jmeno"] in jen]
    if not davky:
        return 0, 0
    klient = klient or _klient()
    ok = chyby = 0
    for davka in davky:
        uloha = _cekej(klient, davka["jmeno"])
        odpovedi = (uloha.dest.inlined_responses if uloha.dest else None) or []
        hotovo = set()
        for i, odp in enumerate(odpovedi):
            klic = (odp.metadata or {}).get("key") or (davka["klice"][i] if i < len(davka["klice"]) else None)
            if not klic:
                continue
            slug, pokus = klic.rsplit("#", 1)
            kniha = knihy_podle_slugu.get(slug)
            if kniha is None:
                continue
            vysledek = f"Gemini: {odp.error.message or odp.error}" if odp.error else _obrazek(odp.response)
            if _uloz(kniha, int(pokus), vysledek):
                ok += 1
            else:
                chyby += 1
            hotovo.add(klic)
        for klic in davka["klice"]:
            if klic not in hotovo and klic.rsplit("#", 1)[0] in knihy_podle_slugu:
                _uloz(knihy_podle_slugu[klic.rsplit("#", 1)[0]], int(klic.rsplit("#", 1)[1]),
                      f"v dávce chybí výsledek (stav {uloha.state.name})")
                chyby += 1
        _odeber_davku(davka["jmeno"])
    return ok, chyby


def _cekej(klient, jmeno: str):
    from google.genai import errors
    import httpx
    while True:
        try:
            uloha = klient.batches.get(name=jmeno)
            if uloha.state and uloha.state.name in KONEC:
                return uloha
        except (errors.ServerError, httpx.TimeoutException, httpx.TransportError) as chyba:
            print(f"    stav dávky {jmeno} nejde zjistit ({chyba}), zkusím znovu", file=sys.stderr, flush=True)
        time.sleep(N.CEKANI_S)


# --- Kreslení --------------------------------------------------------------------------------------------------
def kresli(seznam: list[Kniha], rezim: str = "davka") -> tuple[int, int]:
    """Nakreslí jeden nový pokus pro každou knihu v seznamu (seznam už je oříznutý na strop)."""
    if not seznam:
        return 0, 0
    if len(seznam) > zbyva():
        raise SystemExit(f"Strop: zbývá {zbyva()} obrázků, žádáno {len(seznam)}.")
    klient = _klient()
    from google.genai import errors, types
    if rezim == "po-jednom":
        ok = chyby = 0
        for kniha in seznam:
            pokus = dalsi_pokus(kniha)
            _zapis_rozpocet([(kniha.slug, pokus)], "sync", "")
            try:
                odp = klient.models.generate_content(model=N.MODEL, contents=[types.Part.from_text(text=prompt(kniha))],
                                                     config=_nastaveni_generovani())
                vysledek = _obrazek(odp)
            except errors.ClientError as chyba:
                if chyba.code in (401, 403):
                    raise SystemExit(f"Gemini odmítlo klíč: {chyba}")
                vysledek = f"Gemini: {chyba}"
            except errors.APIError as chyba:
                vysledek = f"Gemini: {chyba}"
            if _uloz(kniha, pokus, vysledek):
                ok += 1
            else:
                chyby += 1
            print(f"  {kniha.slug} pokus {pokus}: {'ok' if isinstance(vysledek, bytes) else vysledek}", flush=True)
        return ok, chyby

    moje: set[str] = set()
    for zacatek in range(0, len(seznam), N.VELIKOST_DAVKY):
        cast = seznam[zacatek:zacatek + N.VELIKOST_DAVKY]
        klice = [f"{k.slug}#{dalsi_pokus(k)}" for k in cast]
        zdroj = [types.InlinedRequest(contents=[types.Content(role="user", parts=[types.Part.from_text(text=prompt(k))])],
                                      config=_nastaveni_generovani(), metadata={"key": klic})
                 for k, klic in zip(cast, klice)]
        try:
            uloha = klient.batches.create(model=N.MODEL, src=zdroj)
        except errors.ClientError as chyba:
            if not moje:
                raise SystemExit(f"Gemini odmítlo dávku, nic se neodeslalo: {chyba}")
            print(f"Gemini odmítlo další dávku ({chyba}); zbytek příště.", file=sys.stderr)
            break
        _zapis_rozpocet([(k.slug, int(klic.rsplit('#', 1)[1])) for k, klic in zip(cast, klice)], "batch", uloha.name)
        _pridej_davku({"jmeno": uloha.name, "klice": klice, "odeslano": datetime.now().isoformat(timespec="seconds")})
        moje.add(uloha.name)
        print(f"  dávka {uloha.name}: {len(cast)} obrázků odeslána", flush=True)
    print("  čekám na výsledky (dávka trvá minuty až hodiny; jde přerušit, příští běh je vyzvedne)", flush=True)
    return vyzvedni({k.slug: k for k in seznam}, klient, jen=moje)

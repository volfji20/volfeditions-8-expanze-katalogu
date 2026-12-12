#!/usr/bin/env python3
"""Vyloučení z expanze: dílo, které ve stejném jazyce už je na účtech Libri Perennes, nebo ho v tom jazyce
plánujeme přeložit, převzít či vydat, se do katalogu expanze nebere (pravidlo uživatele 3. a 10. 12. 2026).

Jediná brána pro všechny kandidáty expanze (nahrazuje WorkspaceDedupIndex v katalog.py, jehož cesty po přesunu
složky z 4.5-…/expanze-katalog do 8-expanze-katalogu ukazují do prázdna).

Zdroje (vše čte živě, nic nekešuje; přehled počtů vypíše `index`):
  účty   jiujirka2    4.5-automatize-nahravani-knih/jiujirka2/analyza.json (report účtu, všechny stavy)
         jiujirka     data/katalog.json (status OK) + logy/upload.tsv
  plán   rozdělení    4.5-…/rozdeleni-uctu.tsv (všechny řádky: hotové, k překladu, zásobník, převzaté, odložené)
         VE           4.5-…/vendor-id.json (vydané a přidělené knihy Volf Editions, klíč jazyk/kniha)
         převzetí     2.5-preklad/prevzata/<jazyk>.toml (podklady převzatých překladů)
         pipeline     2.5-preklad/books-<jazyk>/{cista,zdroj}/*/info.json (vše, co je v jazyce v systému 2/2.5)
         hotové       2.5-preklad/vystup/<jazyk>/hotove/*/meta.json
Shoda: stejný jazyk + stejné příjmení autora + podobný název (normalizace, obsahuje celá slova, společná slova,
difflib); různé svazky téže řady („Tomo 1“ × „Tomo 2“, „Kristin Lavransdatter: Kransen“ × „…: Husfrue“) se neshodují.
  skóre ≥ 0,9  → VYLOUCIT (automaticky)
  0,6 – 0,9    → RUCNE (ruční kontrola)
  stejný autor, záznam je překlad z jiného jazyka (názvy se nedají porovnat) → RUCNE
  stejný název (≥ 10 znaků) bez shody autora → RUCNE
Ruční rozhodnutí: vylouceni-rucne.toml (klíč vendor_id; verdikt = "vyloucit" | "ponechat", duvod).

  python3 vylouceni.py index                          # počty záznamů podle zdroje a jazyka
  python3 vylouceni.py kontrola [--trh de] [--stav CEKA] [--zapsat]
        → data/vylouceni-kontrola.tsv; --zapsat: status VYLOUCENO / KONTROLA_VYLOUCENI v katalog.json
          (u všech kromě už nahraných, ty jen hlášení); pouštět po každém katalog.py discover a vyber.py
  python3 vylouceni.py dilo --trh de --autor "Theodor Storm" --nazev "Der Schimmelreiter"
"""
from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sys
import tomllib
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ZDE = Path(__file__).resolve().parent
KOREN = ZDE.parent
P45 = KOREN / "4.5-automatize-nahravani-knih"
P25 = KOREN / "2.5-preklad"
KATALOG = ZDE / "data" / "katalog.json"
RUCNE = ZDE / "vylouceni-rucne.toml"
VYSTUP = ZDE / "data" / "vylouceni-kontrola.tsv"

# kódy trhů a složek → jazyk
JAZYK = {"no": "nb", "dk": "da", "ee": "et", "si": "sl", "gr": "el", "rs": "sr", "cz": "cs"}
SLOZKA_BOOKS = {"cs": "books", "nb": "books-no"}

PLEVEL = set("""a an the of and in on to der die das und von zu im am ein eine de het en van een le la les du des et un une
il lo i e di del della el los las y o z w na i a o do ze za s se je og af til et paa på i en ett och av och és az a egy ja
ta ton tis kai και η ο το των της του romance roman novelle novellen erzahlung erzahlungen fortaelling noveller
historia historie tale tales obras werke samlede skrifter gesammelte""".split())


def jazyk(k: str) -> str:
    k = (k or "").strip().lower()
    return JAZYK.get(k, k)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("ß", "ss").replace("æ", "ae").replace("ø", "o").replace("å", "aa").replace("œ", "oe")
    return " ".join(re.sub(r"[^\w\s]", " ", s).split())


def jadro(nazev: str) -> str:
    """Název bez podtitulu a závorek („De Leeuw van Vlaanderen Of de Slag…“ → „de leeuw van vlaanderen“)."""
    t = re.sub(r"\([^)]*\)|\[[^]]*\]", " ", nazev or "")
    t = re.split(r"[:;.]| - | – | — ", t)[0]
    t = re.split(r"\b(?:of|oder|ou|o|eller|eli|vagy|sau)\b", norm(t))[0] if len(norm(t)) > 25 else norm(t)
    return t.strip()


DIL = re.compile(r"\b(?:tomo|tomos|deel|del|bind|band|bd|osa|kotet|volume|vol|parte|part|livro|n|no|nr|opus|kirja|"
                 r"[ivxlc]+|\d+)\b")


def ruzne_dily(a: str, b: str) -> bool:
    """Dva svazky nebo díly téže řady („Tomo 1“ × „Tomo 2“, „Kristin Lavransdatter: Kransen“ × „…: Husfrue“)."""
    na, nb = norm(a), norm(b)
    ca = [t for t in DIL.findall(na) if t[0].isdigit() or re.fullmatch(r"[ivxlc]+", t)]
    cb = [t for t in DIL.findall(nb) if t[0].isdigit() or re.fullmatch(r"[ivxlc]+", t)]
    if ca and cb and ca != cb:
        return True
    ja, jb = jadro(a), jadro(b)
    return bool(ja and ja == jb and na != ja and nb != jb and na != nb)


def slova(s: str) -> set[str]:
    return {w for w in norm(s).split() if w not in PLEVEL and len(w) > 2 and not w.isdigit()}


def podobnost(a: str, b: str) -> tuple[float, str]:
    """Podle 4.5-…/shody-lp.py (Agent B), rozšířeno o jádro názvu."""
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0, ""
    if na == nb:
        return 1.0, "shodný název"
    ja, jb = jadro(a), jadro(b)
    if ruzne_dily(a, b):
        return 0.0, ""
    if ja and ja == jb and len(ja) >= 4:
        return 0.95, "shodné jádro názvu"
    pa, pb = (norm(re.sub(r"\([^)]*\)", " ", x)) for x in (a, b))  # bez závorek („2ª parte de Los pazos…“)
    if len(min(pa, pb, key=len)) >= 5 and (f" {pa} " in f" {pb} " or f" {pb} " in f" {pa} "):
        return 0.9, "název obsahuje druhý"
    sa, sb = slova(a), slova(b)
    spolecna = sa & sb
    pomer = difflib.SequenceMatcher(None, na, nb).ratio()
    if pomer >= 0.95:
        return 0.9, f"podobný ({pomer:.2f})"
    if spolecna and len(spolecna) / min(len(sa), len(sb)) >= 0.5:
        return max(0.6, min(pomer, 0.85)), "společná slova: " + " ".join(sorted(spolecna))
    if pomer >= 0.6:
        return pomer, f"podobný ({pomer:.2f})"
    return 0.0, ""


NESLOVA_AUTORA = set("von van der de da do dos das del della di du la le af til zu y e et and the ten ter jr sr".split())


def prijmeni(autor: str) -> str:
    a = re.sub(r"\([^)]*\)|\d{3,4}\??\s*(bce|bc|ad)?", " ", autor or "", flags=re.I)
    if "," in a and len(a.split(",")[0].split()) <= 2:  # „Storm, Theodor“
        a = a.split(",")[0]
    w = [x for x in norm(a).split() if x not in NESLOVA_AUTORA and len(x) > 1]
    return w[-1] if w else ""


def tokeny_autora(autor: str) -> tuple:
    """(první slovo, poslední slovo, všechna slova) jména; příjmení je poslední, v maďarském pořadí první."""
    a = re.sub(r"\([^)]*\)|\d{3,4}\??\s*(bce|bc|ad)?", " ", autor or "", flags=re.I)
    if "," in a and len(a.split(",")[0].split()) <= 2:  # „Storm, Theodor“
        a = " ".join(reversed(a.split(",", 1)))
    w = [x for x in norm(a).split() if x not in NESLOVA_AUTORA and len(x) >= 3]
    return (w[0], w[-1], tuple(w)) if w else ("", "", ())


def _stejne_slovo(a: str, b: str, presne: bool = False) -> bool:
    if not a or not b:
        return False
    if a == b:
        return True
    if presne or min(len(a), len(b)) < 5 or a[:5] != b[:5]:
        return False
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.8  # Tolstoi/Tolstoj, Dostojewski/Dostoevsky


def shoda_autora(a: tuple, b: tuple, presne: bool = False) -> bool:
    """Příjmení × příjmení v obou pořadích: Mór Jókai = Jókai Mór; ne Heinrich Mann = Heinrich Heine (křestní × křestní)."""
    (fa, la, va), (fb, lb, vb) = a, b
    if not va or not vb:
        return False
    if len(va) == 1 or len(vb) == 1:  # pseudonym nebo jen příjmení („Multatuli“, „Hildebrand“)
        x = va[0] if len(va) == 1 else None
        y = vb[0] if len(vb) == 1 else None
        return any(_stejne_slovo(x, t, presne) for t in vb) if x else any(_stejne_slovo(y, t, presne) for t in va)
    return (_stejne_slovo(la, lb, presne) or _stejne_slovo(la, fb, presne) or _stejne_slovo(fa, lb, presne))


# --------------------------------------------------------------------------- zdroje

def _z(jaz, autor, nazvy, zdroj, druh, ident="", preklad=False):
    nazvy = [n for n in dict.fromkeys(n.strip() for n in nazvy if n and str(n).strip())]
    return {"jazyk": jazyk(jaz), "autor": autor or "", "tokeny": tokeny_autora(autor or ""), "nazvy": nazvy,
            "zdroj": zdroj, "druh": druh, "id": ident, "preklad": preklad}


def _slug_na_autora_nazev(slug: str) -> tuple[str, str]:
    s = re.sub(r"^\d+-", "", slug)
    a, _, n = s.partition("-")
    return a, n.replace("-", " ")


def _info(jaz: str, kniha: str) -> dict:
    b = P25 / SLOZKA_BOOKS.get(jaz, f"books-{jaz}")
    for sub in ("cista", "zdroj"):
        p = b / sub / kniha / "info.json"
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                return {}
    return {}


def zdroje() -> tuple[list[dict], Counter]:
    z: list[dict] = []
    pocty: Counter = Counter()

    def pridej(e):
        z.append(e)
        pocty[(e["zdroj"], e["jazyk"])] += 1

    # účet jiujirka2
    p = P45 / "jiujirka2" / "analyza.json"
    for vid, x in json.loads(p.read_text(encoding="utf-8")).items():
        pridej(_z(x.get("jazyk"), x.get("autor"), [x.get("nazev")], "ucet:jiujirka2", "ucet", vid))
    # účet jiujirka: tato expanze
    nahrano = set()
    up = ZDE / "logy" / "upload.tsv"
    if up.exists():
        nahrano = {r.split("\t")[0] for r in up.read_text().splitlines() if "\tOK\t" in r}
    for e in json.loads(KATALOG.read_text(encoding="utf-8")):
        if e.get("status") == "OK" or e["vendor_id"] in nahrano:
            pridej(_z(e["trh"], e["author"], [e["title"]], "ucet:jiujirka", "ucet", e["vendor_id"]))
    # 4.5-…/expanze-dk je předchůdce tohoto katalogu (3 knihy jsou LP_DA_0001 ff.), nečte se zvlášť
    # plán: rozdělení po účtech
    p = P45 / "rozdeleni-uctu.tsv"
    with p.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            j = jazyk(r["jazyk"])
            info = _info(j, r["kniha"])
            _, nslug = _slug_na_autora_nazev(r["kniha"])
            pridej(_z(j, r["autor"] or info.get("author"),
                      [r["nazev"], info.get("title"), info.get("nazev_na_trhu"), info.get("czech_title"), nslug],
                      "plan:rozdeleni", f"plan ({r['ucet'][:24]}, {r['stav']})", r["kniha"],
                      preklad=jazyk(info.get("language", "")) != j if info else True))
    # plán: vydané a přidělené VE
    p = P45 / "vendor-id.json"
    for klic, vid in json.loads(p.read_text(encoding="utf-8")).items():
        j, _, kniha = klic.partition("/") if "/" in klic else ("cs", "", klic)
        j = jazyk(j)
        info = _info(j, kniha)
        a, nslug = _slug_na_autora_nazev(kniha)
        pridej(_z(j, info.get("author") or a, [info.get("title"), info.get("nazev_na_trhu"), nslug],
                  "plan:VE", "vydáno/přiděleno VE", vid, preklad=True))
    # plán: převzetí (podklady)
    for p in sorted((P25 / "prevzata").glob("*.toml")):
        m = re.match(r"([a-z]{2})(?:-|\.toml)", p.name)
        if not m or ".pred-" in p.name:
            continue
        try:
            d = tomllib.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for kniha, v in d.items():
            if not isinstance(v, dict):
                continue
            a, nslug = _slug_na_autora_nazev(kniha)
            pridej(_z(m.group(1), a, [v.get("nazev_na_trhu"), v.get("originalni_nazev"), nslug],
                      "plan:prevzeti", "převzetí", kniha, preklad=True))
    # plán: pipeline systému 2/2.5 (vše, co je v jazyce stažené nebo vyčištěné)
    for b in sorted(P25.glob("books*")):
        if not b.is_dir():
            continue
        j = "cs" if b.name == "books" else jazyk(b.name.removeprefix("books-"))
        if b.name not in ("books",) and not b.name.startswith("books-"):
            continue
        videno = set()
        for sub in ("cista", "zdroj"):
            for p in (b / sub).glob("*/info.json"):
                if p.parent.name in videno:
                    continue
                videno.add(p.parent.name)
                try:
                    info = json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    continue
                if jazyk(info.get("language", "")) == j and b.name != "books":
                    continue  # originál v jazyce trhu ve frontě překladů (zbloudilé stažení), není to plán
                _, nslug = _slug_na_autora_nazev(p.parent.name)
                pridej(_z(j, info.get("author"), [info.get("title"), info.get("nazev_na_trhu"),
                                                  info.get("czech_title"), nslug],
                          "plan:pipeline", f"systém 2.5 ({info.get('status', '')})", p.parent.name,
                          preklad=jazyk(info.get("language", "")) != j))
    # plán: seznamy k překladu / převzetí (2.5-preklad/seznamy/<jazyk>-*.txt), včetně „nenalezeno“ (dílo vybrané, zdroj chybí)
    for p in sorted((P25 / "seznamy").glob("*.txt")):
        m = re.match(r"([a-z]{2})[-_.]", p.name)
        if not m:
            continue
        j = jazyk(m.group(1))
        for radek in p.read_text(encoding="utf-8", errors="replace").splitlines():
            radek = radek.strip()
            if not radek or radek.startswith("#"):
                continue
            if "\t" in radek:  # id  název na trhu  autor  jazyk originálu
                c = radek.split("\t")
                if len(c) >= 3:
                    pridej(_z(j, c[2], [c[1]], "plan:seznam", f"seznam {p.name}", c[0], preklad=True))
                continue
            kniha = radek.split()[0]
            if not re.match(r"^\d+-", kniha):
                continue
            info = _info(j, kniha)
            a, nslug = _slug_na_autora_nazev(kniha)
            pridej(_z(j, info.get("author") or a, [info.get("title"), info.get("nazev_na_trhu"), info.get("czech_title"), nslug],
                      "plan:seznam", f"seznam {p.name}", kniha,
                      preklad=jazyk(info.get("language", "")) != j if info else True))
    # plán: hotové (k sazbě)
    for p in P25.glob("vystup/*/hotove/*/meta.json"):
        j = jazyk(p.parts[-4])
        try:
            m = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        autori = m.get("autori") or [""]
        pridej(_z(j, autori[0] if isinstance(autori, list) else str(autori),
                  [m.get("nazev_na_trhu"), m.get("puvodni_nazev")], "plan:hotove",
                  f"hotová kniha ({m.get('puvod', 'překlad')})", m.get("kniha", ""), preklad=True))
    return z, pocty


# --------------------------------------------------------------------------- kontrola

class Index:
    def __init__(self):
        self.zaznamy, self.pocty = zdroje()
        # (jazyk, první 4 písmena příjmení) → záznamy; (jazyk, název) → záznamy
        self.podle_autora = defaultdict(list)
        self.podle_nazvu = defaultdict(list)
        for e in self.zaznamy:
            for t in set(e["tokeny"][2] if len(e["tokeny"][2]) == 1 else e["tokeny"][:2]):
                self.podle_autora[(e["jazyk"], t[:4])].append(e)
            for n in e["nazvy"]:
                self.podle_nazvu[(e["jazyk"], norm(n))].append(e)
        self.rucne = tomllib.loads(RUCNE.read_text(encoding="utf-8")) if RUCNE.exists() else {}

    def najdi(self, trh: str, autor: str, nazev: str, vlastni_id: str = "") -> list[dict]:
        j = jazyk(trh)
        tk = tokeny_autora(autor)
        varianty = [nazev]
        nalezy = []
        kandidati = {}
        for t in set(tk[2]):
            kandidati.update({id(e): e for e in self.podle_autora.get((j, t[:4]), [])})
        kandidati.update({id(e): e for e in self.podle_nazvu.get((j, norm(nazev)), [])})
        for e in kandidati.values():
            if vlastni_id and e["id"] == vlastni_id:
                continue
            autor_ok = shoda_autora(tk, e["tokeny"])
            best, proc = 0.0, ""
            for n in e["nazvy"]:
                for v in varianty:
                    s, d = podobnost(v, n)
                    if s > best:
                        best, proc = s, d
            vlastni = e["zdroj"] == "ucet:jiujirka"  # vlastní katalog: jen jisté shody (sourozenecké svazky nejsou)
            if autor_ok and best >= 0.9:
                verdikt = "VYLOUCIT"
            elif autor_ok and best >= 0.6 and not vlastni:
                verdikt = "RUCNE"
            elif e["preklad"] and not vlastni and tk[1] and tk[1] == e["tokeny"][1]:
                verdikt, proc = "RUCNE", "stejný autor, v plánu jako překlad (názvy v různých jazycích)"
            elif not autor_ok and best >= 1.0 and len(norm(nazev)) >= 10 and not vlastni:
                verdikt, proc = "RUCNE", "shodný název, jiný zápis autora"
            else:
                continue
            nalezy.append({**e, "skore": round(best, 2), "proc": proc, "verdikt": verdikt})
        nalezy.sort(key=lambda x: (x["verdikt"] != "VYLOUCIT", -x["skore"]))
        return nalezy

    def verdikt(self, vid: str, nalezy: list[dict]) -> tuple[str, str]:
        r = self.rucne.get(vid)
        if r:
            return ("VYLOUCIT" if r["verdikt"] == "vyloucit" else "PONECHAT"), "ručně: " + r.get("duvod", "")
        if not nalezy:
            return "PONECHAT", ""
        n = nalezy[0]
        return n["verdikt"], f"{n['zdroj']} {n['id']} „{n['nazvy'][0] if n['nazvy'] else ''}“ ({n['proc']})"


def cmd_index(_a):
    ix = Index()
    po_zdroji = Counter()
    jazyky = defaultdict(Counter)
    for (zdroj, j), n in ix.pocty.items():
        po_zdroji[zdroj] += n
        jazyky[j][zdroj] += n
    for zdroj, n in sorted(po_zdroji.items()):
        print(f"{zdroj:<20} {n:>6}")
    print()
    for j in sorted(jazyky, key=lambda j: -sum(jazyky[j].values())):
        print(f"{j:<4} {sum(jazyky[j].values()):>5}  " + ", ".join(f"{k.split(':')[1]} {v}" for k, v in sorted(jazyky[j].items())))


def cmd_kontrola(a):
    ix = Index()
    entries = json.loads(KATALOG.read_text(encoding="utf-8"))
    up = ZDE / "logy" / "upload.tsv"
    nahrane = {r.split("\t")[0] for r in up.read_text().splitlines()} if up.exists() else set()
    stavy = set(a.stav.split(",")) if a.stav else None
    radky, souhrn, zmeny = [], Counter(), 0
    for e in entries:
        if a.trh and e["trh"] != a.trh:
            continue
        if stavy and e.get("status") not in stavy:
            continue
        nalezy = ix.najdi(e["trh"], e["author"], e["title"], vlastni_id=e["vendor_id"])
        v, duvod = ix.verdikt(e["vendor_id"], nalezy)
        souhrn[(e["trh"], e.get("status"), v)] += 1
        for n in nalezy[:5] or [None]:
            if v == "PONECHAT" and n is None:
                continue
            radky.append([e["vendor_id"], e["trh"], e.get("status"), e["author"], e["title"], v,
                          n["verdikt"] if n else "", n["zdroj"] if n else "", n["id"] if n else "",
                          n["autor"] if n else "", " | ".join(n["nazvy"][:3]) if n else "",
                          n["skore"] if n else "", n["proc"] if n else duvod])
        if a.zapsat and not (e.get("status") == "OK" and e["vendor_id"] in nahrane):
            novy = {"VYLOUCIT": "VYLOUCENO", "RUCNE": "KONTROLA_VYLOUCENI"}.get(v)
            if novy and e.get("status") != novy:
                e["status_pred_vyloucenim"] = e.get("status")
                e["status"], e["vylouceni"] = novy, duvod
                zmeny += 1
            elif v == "PONECHAT" and e.get("status") in ("VYLOUCENO", "KONTROLA_VYLOUCENI"):
                e["status"] = e.pop("status_pred_vyloucenim", "CEKA")
                e["vylouceni"] = duvod or "ručně ponecháno"
                zmeny += 1
    VYSTUP.parent.mkdir(exist_ok=True)
    with VYSTUP.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["vendor_id", "trh", "status", "autor", "nazev", "verdikt", "verdikt_shody", "zdroj", "id",
                    "autor_shody", "nazvy_shody", "skore", "proc"])
        w.writerows(radky)
    for (t, s, v), n in sorted(souhrn.items()):
        print(f"{t:<3} {s or '-':<22} {v:<9} {n:>4}")
    print(f"→ {VYSTUP.relative_to(ZDE)} ({len(radky)} řádků)")
    if a.zapsat:
        import katalog as K  # stejný zápis jako katalog.py (seřazení + katalog.tsv)
        K.save_katalog(entries)
        print(f"katalog.json: změněno {zmeny} položek")


def cmd_dilo(a):
    ix = Index()
    nalezy = ix.najdi(a.trh, a.autor, a.nazev)
    if not nalezy:
        print("PONECHAT: žádná shoda na účtech ani v plánu")
    for n in nalezy[:10]:
        print(f"{n['verdikt']:<9} {n['skore']:<5} {n['zdroj']:<16} {n['id']:<28} {n['autor'][:25]:<25} "
              f"{' | '.join(n['nazvy'][:2])[:70]}  ({n['proc']})")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("index").set_defaults(f=cmd_index)
    k = sub.add_parser("kontrola")
    k.add_argument("--trh")
    k.add_argument("--stav", help="např. CEKA nebo CEKA,KONTROLA_VYLOUCENI (výchozí: všechny)")
    k.add_argument("--zapsat", action="store_true")
    k.set_defaults(f=cmd_kontrola)
    d = sub.add_parser("dilo")
    d.add_argument("--trh", required=True)
    d.add_argument("--autor", required=True)
    d.add_argument("--nazev", required=True)
    d.set_defaults(f=cmd_dilo)
    a = ap.parse_args(argv)
    a.f(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())

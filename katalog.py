#!/usr/bin/env python3
"""Katalog, deduplikace, PD verifikace a kontrola konkurence pro 3 severské trhy (da / sv / nb).

Objevuje volná díla (autor zemřel <= 1955, pravidlo 70 let p.m.a. v EU pro rok 2026)
ze tří bezplatných veřejných zdrojů:
  1. Kurátorovaný kánon severských klasiků (Zlatý věk, Moderní průlom, realismus, klasika).
  2. Lokální katalog Project Gutenberg (`2-stazeni-titulu/data/pg_catalog.csv`).
  3. Project Runeberg (`https://runeberg.org/katalog.html`, lokálně kešováno).

Přísně deduplikuje proti všem existujícím katalogům v pracovním prostoru, přiděluje
stabilní `vendor_id` (`NP_DA_0001`, `NP_SV_0001`, `NP_NB_0001`, ...) a `slug`, kontroluje
konkurenci v Apple Books přes veřejné iTunes Search API a počítá doporučenou cenu podle
`trhy.toml`.

Použití:
    python3 katalog.py discover --trhy da sv nb --cil 110
    python3 katalog.py konkurence [--trh da|sv|nb] [--limit N]
    python3 katalog.py stav
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import statistics
import sys
import time
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

# =============================================================================
# Cesty a konstanty
# =============================================================================

ZDE = Path(__file__).resolve().parent
TRHY_TOML = ZDE / "trhy.toml"
DATA_DIR = ZDE / "data"
CACHE_DIR = DATA_DIR / "cache"
KATALOG_JSON = DATA_DIR / "katalog.json"
KATALOG_TSV = DATA_DIR / "katalog.tsv"
KATALOG_META_JSON = DATA_DIR / "katalog_meta.json"
KONKURENCE_JSON = DATA_DIR / "konkurence.json"
RUNEBERG_CACHE_HTML = CACHE_DIR / "runeberg_katalog.html"
RUNEBERG_AUTHORS_CACHE = CACHE_DIR / "runeberg_authors.json"

WORKSPACE_45 = ZDE.parent / "4.5-automatize-nahravani-knih"  # opraveno 10. 12. (E): po přesunu z 4.5-…/expanze-katalog
BOOKS_ROOT = ZDE.parent

PG_CATALOG_CSV = BOOKS_ROOT / "2-stazeni-titulu" / "data" / "pg_catalog.csv"
VYBER_TOML = BOOKS_ROOT / "5 - eshop" / "katalog" / "vyber.toml"
ROZHODNUTI_TSV = WORKSPACE_45 / "jiujirka2" / "rozhodnuti.tsv"
VENDOR_ID_JSON = WORKSPACE_45 / "vendor-id.json"
ROZBORY_DIR = WORKSPACE_45 / "rozbory-jiujirka"

MAX_DEATH_YEAR = 1955  # EU 70 let po smrti autora v roce 2026 (2026 - 71 = 1955)
RUNEBERG_KATALOG_URL = "https://runeberg.org/katalog.html"
ITUNES_PAUSE_SEC = 4.5  # Apple iTunes Search API (~13 dotazů/min, bezpečně pod 20/min limitem)
RUNEBERG_PAUSE_SEC = 0.30
USER_AGENT = "NordiaPressCatalog/1.0 (+https://volfeditions.com)"

# Naše vlastní nakladatelství / autoři v Apple Books (nepočítat jako konkurenci)
VLASTNI_VYDAVATELE = ("volf", "nordia press", "libri perennes")

# Rozbory, shrnutí a studijní příručky v Apple Books nejsou konkurence
NE_KNIHA_SLOVA = (
    "rozbor", "maturit", "shrnuti", "obsah knihy", "ctenarsky denik",
    "study guide", "summary", "book summary", "cliffnotes", "sparknotes",
    "resumé", "resume", "sammenfatning", "sammanfattning", "sammendrag",
    "studieguide", "læsevejledning", "leseguide", "läsguide",
    "litteraturanalyse", "analys av", "analyse av",
)

# Filtry pro vyřazení vícesvazkového balastu, slovníků, almanachů, biblí apod.
MULTIVOL_RE = re.compile(
    r"(?:"
    r"\b(?:del|bind|band|bd|vol|volume|tome|part|hefte|häfte|hæfte|afdeling|avdelning|book|bog|bok)\s*\.?\s*(?:[0-9]+|[ivxlcdm]+)\b"
    r"|\b(?:[0-9]+|[ivxlcdm]+)\s*\.?\s*(?:del|bind|band|bd|hefte|häfte|hæfte|aargang|årgang|årgång)\b"
    r"|\b(?:första|andra|tredje|fjärde|femte|første|andet|anden|tredje|fjerde|femte)\s+(?:delen|bind|band|del|samling|række)\b"
    r"|\bsamlede\s+(?:værker|verker|skrifter|digte|fortællinger|eventyr)\b"
    r"|\bsamlade\s+(?:skrifter|arbeten|dikter|berättelser|verk)\b"
    r"|\bskrifter\s+i\s+udvalg\b|\budvalgte\s+skrifter\b|\bvalda\s+skrifter\b"
    r"|\b(?:breve|brev|brevvexling|brevväxling|korrespondance|korrespondens)\b"
    r"|\b(?:efterladte|efterlämnade)\s+(?:skrifter|papirer|papper)\b"
    r"|\b(?:dagbøger|dagböcker|dagbøker)\b"
    r"|\b(?:årgång|aargang|årgang)\s*[0-9]{4}\b"
    r")",
    re.IGNORECASE,
)

JUNK_TITLE_RE = re.compile(
    r"\b(?:"
    r"ordbog|ordbok|lexikon|leksikon|encyklopedi|konversationsleksikon|fremmedordbog|"
    r"almanak|almanacka|almanakk|kalender|adresskalender|statskalender|matrikel|"
    r"bibeln|bibelen|testamente|psalmbok|salmebog|salmebok|katekes|katekismus|postilla|"
    r"lovbog|lagbok|lovsamling|forfatning|grundlov|författning|"
    r"katalog|bibliografi|årsbok|aarbog|årbok|årsberetning|årsberättelse|"
    r"grammatik|sproglære|språklära|lærebog|lärobok|lærebok|skolbok|skolebog|abc-bog|"
    r"handbok|håndbog|haandbog|kogebog|kokbok|kokebok|hushållsbok|"
    r"tidsskrift|tidskrift|månadsskrift|maanedsskrift|ugeskift|veckotidning|"
    r"protokoll|betänkande|utredning|statistik|förteckning|fortegnelse|register|index|"
    r"meddelelser|beretning|berättelse\s+om|handlingar|skrifter\s+utgifna|"
    r"katalog\s+över|katalog\s+over|biografisk|biografiskt|personalhistorisk|"
    r"historisk\s+tidskrift|nordisk\s+familjebok|salmonsens|dansk\s+biografisk|"
    r"svenskt\s+biografiskt|norsk\s+biografisk|illusteret\s+tidende"
    r")\b",
    re.IGNORECASE,
)

JUNK_SUBJECT_RE = re.compile(
    r"\b(?:dictionaries|encyclopedias|almanacs|bibliography|catalogs|periodicals|"
    r"bible|hymns|cookbooks|directories|genealogy|law|statutes|yearbooks|textbooks)\b",
    re.IGNORECASE,
)

# Jazyková detekce pro výsledky iTunes Search API (popis + název)
LANG_WORDS = {
    "de": re.compile(
        r"\b(?:der|die|das|und|eine|einer|einem|einen|nicht|auch|sich|oder|über|mit|von|für|"
        r"roman|erzählung|novelle|gedichte|klassiker|autor|geschichte|werk|buch|ausgabe|deutsch)\b",
        re.IGNORECASE,
    ),
    "pt": re.compile(
        r"\b(?:que|não|uma|para|com|por|mais|como|seu|sua|dos|das|pelo|pela|obra|livro|"
        r"romance|conto|contos|poesia|clássico|autor|história|edição|português|brasileiro)\b",
        re.IGNORECASE,
    ),
    "da": re.compile(
        r"\b(?:og|det|den|er|en|et|som|på|til|med|for|af|ikke|har|fra|han|hun|var|blev|"
        r"roman|fortælling|novelle|digte|klassiker|forfatter|historie|værk|bog|dansk)\b",
        re.IGNORECASE,
    ),
    "sv": re.compile(
        r"\b(?:och|att|det|som|för|med|den|är|ett|av|på|till|inte|har|från|han|hon|var|blev|"
        r"bok|roman|berättelse|novell|dikter|klassiker|författare|verk|svensk)\b",
        re.IGNORECASE,
    ),
    "nb": re.compile(
        r"\b(?:og|det|den|er|en|et|som|på|til|med|for|av|ikke|har|fra|han|hun|var|ble|"
        r"roman|fortelling|novelle|dikt|klassiker|forfatter|historie|verk|bok|norsk)\b",
        re.IGNORECASE,
    ),
    "nl": re.compile(
        r"\b(?:het|een|van|met|voor|niet|ook|maar|zijn|haar|werd|door|over|naar|uit|"
        r"roman|verhaal|verhalen|gedichten|klassieker|auteur|geschiedenis|boek|uitgave|nederlands)\b",
        re.IGNORECASE,
    ),
    "es": re.compile(
        r"\b(?:los|las|una|del|por|con|para|como|más|esta|este|pero|entre|sobre|desde|"
        r"novela|cuento|cuentos|poesía|clásico|autor|historia|obra|libro|edición|español)\b",
        re.IGNORECASE,
    ),
    "et": re.compile(r"\b(?:ja|on|ei|see|oli|kui|mis|aga|raamat|romaan|jutud|lood|eesti|autor|teos)\b", re.IGNORECASE),
    "sl": re.compile(r"\b(?:in|je|se|da|na|za|pa|tudi|kot|roman|zgodba|povest|knjiga|slovenski|avtor|delo)\b", re.IGNORECASE),
    "lt": re.compile(r"\b(?:ir|yra|kad|bet|kaip|tai|jo|jos|romanas|apsakymai|knyga|lietuvių|autorius|kūrinys)\b", re.IGNORECASE),
    "ca": re.compile(
        r"\b(?:els|les|amb|aquest|aquesta|aquests|però|també|sobre|seva|seu|seus|és|són|què|perquè|"
        r"novel·la|conte|contes|poesia|clàssic|autor|història|obra|llibre|edició|català|catalana)\b",
        re.IGNORECASE,
    ),
}
FOREIGN_STRONG_WORDS = {
    "en": re.compile(r"\b(?:the|and|that|with|from|this|which|their|about|novel|story|classic|edition|translated)\b", re.I),
    "de": re.compile(r"\b(?:der|die|das|und|eine|einer|nicht|auch|sich|oder|über|buch|ausgabe|übersetzt)\b", re.I),
    "fr": re.compile(r"\b(?:les|des|une|dans|pour|avec|plus|cette|roman|histoire|édition|traduit)\b", re.I),
    "es": re.compile(r"\b(?:los|las|una|del|por|con|para|como|más|esta|novela|historia|edición)\b", re.I),
}

# =============================================================================
# Kurátorovaný seznam ověřených severských PD autorů (všichni zemřeli <= 1955!)
# Formát: "kanonické jméno": (rok_narození, rok_úmrtí, primární_trh)
# =============================================================================

KANON_AUTORI: dict[str, tuple[int, int, str]] = {
    # --- Německo / Rakousko / Švýcarsko (de) ---
    "Theodor Fontane": (1819, 1898, "de"),
    "Theodor Storm": (1817, 1888, "de"),
    "Adalbert Stifter": (1805, 1868, "de"),
    "Gottfried Keller": (1819, 1890, "de"),
    "Heinrich von Kleist": (1777, 1811, "de"),
    "E. T. A. Hoffmann": (1776, 1822, "de"),
    "Arthur Schnitzler": (1862, 1931, "de"),
    "Stefan Zweig": (1881, 1942, "de"),
    "Wilhelm Raabe": (1831, 1910, "de"),
    "Conrad Ferdinand Meyer": (1825, 1898, "de"),
    "Marie von Ebner-Eschenbach": (1830, 1916, "de"),
    "Joseph von Eichendorff": (1788, 1857, "de"),
    "Eduard Mörike": (1804, 1875, "de"),
    "Georg Büchner": (1813, 1837, "de"),
    "Heinrich Heine": (1797, 1856, "de"),
    "Franz Grillparzer": (1791, 1872, "de"),
    "Friedrich Hebbel": (1813, 1863, "de"),
    "Johann Wolfgang von Goethe": (1749, 1832, "de"),
    "Friedrich Schiller": (1759, 1805, "de"),
    "Annette von Droste-Hülshoff": (1797, 1848, "de"),
    "Jeremias Gotthelf": (1797, 1854, "de"),
    "Gerhart Hauptmann": (1862, 1946, "de"),
    "Thomas Mann": (1875, 1955, "de"),
    "Franz Kafka": (1883, 1924, "de"),
    "Joseph Roth": (1894, 1939, "de"),
    "Rainer Maria Rilke": (1875, 1926, "de"),
    "Hugo von Hofmannsthal": (1874, 1929, "de"),
    "Frank Wedekind": (1864, 1918, "de"),
    "Heinrich Mann": (1871, 1950, "de"),
    "Jakob Wassermann": (1873, 1934, "de"),
    "Karl May": (1842, 1912, "de"),
    "Johanna Spyri": (1827, 1901, "de"),
    "Friedrich Nietzsche": (1844, 1900, "de"),
    "Arthur Schopenhauer": (1788, 1860, "de"),
    "Gustav Meyrink": (1868, 1932, "de"),
    "Paul Heyse": (1830, 1914, "de"),
    "Ludwig Ganghofer": (1855, 1920, "de"),
    "Wilhelm Hauff": (1802, 1827, "de"),
    "Novalis": (1772, 1801, "de"),
    "Friedrich Hölderlin": (1770, 1843, "de"),
    # --- Brazílie & Portugalsko (pt) ---
    "Machado de Assis": (1839, 1908, "pt"),
    "Eça de Queirós": (1845, 1900, "pt"),
    "Camilo Castelo Branco": (1825, 1890, "pt"),
    "Aluísio Azevedo": (1857, 1913, "pt"),
    "Lima Barreto": (1881, 1922, "pt"),
    "José de Alencar": (1829, 1877, "pt"),
    "Júlio Dinis": (1839, 1871, "pt"),
    "Raul Pompeia": (1863, 1895, "pt"),
    "Euclides da Cunha": (1866, 1909, "pt"),
    "Visconde de Taunay": (1843, 1899, "pt"),
    "Manuel Antônio de Almeida": (1831, 1854, "pt"),
    "Bernardo Guimarães": (1825, 1884, "pt"),
    "Alexandre Herculano": (1810, 1877, "pt"),
    "Almeida Garrett": (1799, 1854, "pt"),
    "Graça Aranha": (1868, 1931, "pt"),
    "Coelho Neto": (1864, 1934, "pt"),
    "Fernando Pessoa": (1888, 1935, "pt"),
    "Antero de Quental": (1842, 1891, "pt"),
    "Cesário Verde": (1855, 1886, "pt"),
    "Florbela Espanca": (1894, 1930, "pt"),
    "Ramalho Ortigão": (1836, 1915, "pt"),
    "Fialho de Almeida": (1857, 1911, "pt"),
    "Olavo Bilac": (1865, 1918, "pt"),
    "Cruz e Sousa": (1861, 1898, "pt"),
    "Castro Alves": (1847, 1871, "pt"),
    "Álvares de Azevedo": (1831, 1852, "pt"),
    "Joaquim Manuel de Macedo": (1820, 1882, "pt"),
    "Franklin Távora": (1842, 1888, "pt"),
    "Inglês de Sousa": (1853, 1918, "pt"),
    "Domingos Olímpio": (1850, 1906, "pt"),
    "Afonso Arinos": (1868, 1916, "pt"),
    "Raul Brandão": (1867, 1930, "pt"),
    "Luís de Camões": (1524, 1580, "pt"),
    "Guerra Junqueiro": (1850, 1923, "pt"),
    "Teixeira de Pascoaes": (1877, 1952, "pt"),
    # --- Nizozemština (nl: NL + Vlámsko BE, všichni zemřeli <= 1955) ---
    "Louis Couperus": (1863, 1923, "nl"),
    "Cyriel Buysse": (1859, 1932, "nl"),
    "Hendrik Conscience": (1812, 1883, "nl"),
    "Joost van den Vondel": (1587, 1679, "nl"),
    "Multatuli": (1820, 1887, "nl"),
    "Eduard Douwes Dekker": (1820, 1887, "nl"),
    "Frederik van Eeden": (1860, 1932, "nl"),
    "Herman Heijermans": (1864, 1924, "nl"),
    "Jacob van Lennep": (1802, 1868, "nl"),
    "Paul Adriaan Daum": (1849, 1898, "nl"),
    "Henri Borel": (1869, 1933, "nl"),
    "Jac. P. Thijsse": (1865, 1945, "nl"),
    "Cornelis Johannes Kieviet": (1858, 1931, "nl"),
    "Pieter Louwerse": (1840, 1909, "nl"),
    "Pieter Jacob Andriessen": (1815, 1877, "nl"),
    "Nicolaas Beets": (1814, 1903, "nl"),
    "Hildebrand": (1814, 1903, "nl"),
    "Marcellus Emants": (1848, 1923, "nl"),
    "Anna Louisa Geertruida Bosboom-Toussaint": (1812, 1886, "nl"),
    "Carry van Bruggen": (1881, 1932, "nl"),
    "Guido Gezelle": (1830, 1899, "nl"),
    "Willem Kloos": (1859, 1938, "nl"),
    "Lodewijk van Deyssel": (1864, 1952, "nl"),
    "Arthur van Schendel": (1874, 1946, "nl"),
    "Herman Gorter": (1864, 1927, "nl"),
    "Virginie Loveling": (1836, 1923, "nl"),
    "Justus van Maurik": (1846, 1904, "nl"),
    "Aletta Jacobs": (1854, 1929, "nl"),
    # --- Španělština (es: ES + MX + 15 zemí LatAm, všichni zemřeli <= 1955) ---
    "Benito Pérez Galdós": (1843, 1920, "es"),
    "Vicente Blasco Ibáñez": (1867, 1928, "es"),
    "Armando Palacio Valdés": (1853, 1938, "es"),
    "Rubén Darío": (1867, 1916, "es"),
    "Juan Valera": (1824, 1905, "es"),
    "Emilia Pardo Bazán": (1852, 1921, "es"),
    "José María de Pereda": (1833, 1906, "es"),
    "Ramón del Valle-Inclán": (1866, 1936, "es"),
    "Miguel de Unamuno": (1864, 1936, "es"),
    "Jacinto Benavente": (1866, 1954, "es"),
    "Concha Espina": (1869, 1955, "es"),
    "José Rizal": (1861, 1896, "es"),
    "Pedro Antonio de Alarcón": (1833, 1891, "es"),
    "Mariano José de Larra": (1809, 1837, "es"),
    "Jacinto Octavio Picón": (1852, 1923, "es"),
    "Leopoldo Alas": (1852, 1901, "es"),
    "Clarín": (1852, 1901, "es"),
    "Gustavo Adolfo Bécquer": (1836, 1870, "es"),
    "Horacio Quiroga": (1878, 1937, "es"),
    "José Martí": (1853, 1895, "es"),
    "Miguel de Cervantes": (1547, 1616, "es"),
    "Lope de Vega": (1562, 1635, "es"),
    "Pedro Calderón de la Barca": (1600, 1681, "es"),
    "Francisco de Quevedo": (1580, 1645, "es"),
    "Federico García Lorca": (1898, 1936, "es"),
    "Manuel Fernández y González": (1821, 1888, "es"),
    "Jaime Balmes": (1810, 1848, "es"),
    # --- Dánsko (da) ---
    "Hans Christian Andersen": (1805, 1875, "da"),
    "Søren Kierkegaard": (1813, 1855, "da"),
    "Jens Peter Jacobsen": (1847, 1885, "da"),
    "Herman Bang": (1857, 1912, "da"),
    "Henrik Pontoppidan": (1857, 1943, "da"),
    "Steen Steensen Blicher": (1782, 1848, "da"),
    "Georg Brandes": (1842, 1927, "da"),
    "Holger Drachmann": (1846, 1908, "da"),
    "Ludvig Holberg": (1684, 1754, "da"),
    "Adam Oehlenschläger": (1779, 1850, "da"),
    "Bernhard Severin Ingemann": (1789, 1862, "da"),
    "Poul Martin Møller": (1794, 1838, "da"),
    "Meïr Aron Goldschmidt": (1819, 1887, "da"),
    "Gustav Wied": (1858, 1914, "da"),
    "Johannes V. Jensen": (1873, 1950, "da"),
    "Martin Andersen Nexø": (1869, 1954, "da"),
    "Karin Michaëlis": (1872, 1950, "da"),
    "Sophus Claussen": (1865, 1931, "da"),
    "Jeppe Aakjær": (1866, 1930, "da"),
    "Jakob Knudsen": (1858, 1917, "da"),
    "Emil Aarestrup": (1800, 1856, "da"),
    "Christian Winther": (1796, 1876, "da"),
    "Thomasine Gyllembourg": (1773, 1856, "da"),
    "Johan Ludvig Heiberg": (1791, 1860, "da"),
    "Vilhelm Topsøe": (1840, 1881, "da"),
    "Sophus Schandorph": (1836, 1901, "da"),
    "Karl Gjellerup": (1857, 1919, "da"),
    "Helge Rode": (1870, 1937, "da"),
    "Kaj Munk": (1898, 1944, "da"),
    "Carl Ewald": (1856, 1908, "da"),
    "Carit Etlar": (1816, 1900, "da"),
    "Mathilde Fibiger": (1830, 1872, "da"),
    "Vilhelm Bergsøe": (1835, 1911, "da"),
    "Henrik Hertz": (1798, 1870, "da"),
    "Jens Baggesen": (1764, 1826, "da"),
    "Johannes Ewald": (1743, 1781, "da"),
    "N. F. S. Grundtvig": (1783, 1872, "da"),
    "Viggo Stuckenberg": (1863, 1905, "da"),
    "Ludvig Holstein": (1864, 1943, "da"),
    "Peter Nansen": (1861, 1918, "da"),
    "Adda Ravnkilde": (1862, 1883, "da"),
    "Marie Bregendahl": (1867, 1940, "da"),
    "Johan Skjoldborg": (1861, 1936, "da"),
    "Harald Kidde": (1878, 1918, "da"),
    "Otto Rung": (1874, 1945, "da"),
    "H. F. Ewald": (1821, 1908, "da"),
    "Zakarias Nielsen": (1844, 1922, "da"),
    "Palle Rosenkrantz": (1867, 1941, "da"),
    # --- Švédsko (sv) ---
    "August Strindberg": (1849, 1912, "sv"),
    "Selma Lagerlöf": (1858, 1940, "sv"),
    "Hjalmar Söderberg": (1869, 1941, "sv"),
    "Viktor Rydberg": (1828, 1895, "sv"),
    "Carl Jonas Love Almqvist": (1793, 1866, "sv"),
    "Fredrika Bremer": (1801, 1865, "sv"),
    "Victoria Benedictsson": (1850, 1888, "sv"),
    "Verner von Heidenstam": (1859, 1940, "sv"),
    "Gustaf Fröding": (1860, 1911, "sv"),
    "Erik Axel Karlfeldt": (1864, 1931, "sv"),
    "Hjalmar Bergman": (1883, 1931, "sv"),
    "Karin Boye": (1900, 1941, "sv"),
    "Edith Södergran": (1892, 1923, "sv"),
    "Esaias Tegnér": (1782, 1846, "sv"),
    "Carl Michael Bellman": (1740, 1795, "sv"),
    "Erik Johan Stagnelius": (1793, 1823, "sv"),
    "Per Daniel Amadeus Atterbom": (1790, 1855, "sv"),
    "Johan Ludvig Runeberg": (1804, 1877, "sv"),
    "Zacharias Topelius": (1818, 1898, "sv"),
    "Anne Charlotte Leffler": (1849, 1892, "sv"),
    "Alfhild Agrell": (1849, 1923, "sv"),
    "Emilie Flygare-Carlén": (1807, 1892, "sv"),
    "Sophie von Knorring": (1797, 1848, "sv"),
    "August Blanche": (1811, 1868, "sv"),
    "Ola Hansson": (1860, 1925, "sv"),
    "Oscar Levertin": (1862, 1906, "sv"),
    "Tor Hedberg": (1862, 1931, "sv"),
    "Albert Engström": (1869, 1940, "sv"),
    "Pelle Molin": (1864, 1896, "sv"),
    "Dan Andersson": (1888, 1920, "sv"),
    "Elin Wägner": (1882, 1949, "sv"),
    "Ludvig Nordström": (1882, 1942, "sv"),
    "Agnes von Krusenstjerna": (1894, 1940, "sv"),
    "Gustaf af Geijerstam": (1858, 1909, "sv"),
    "Henning Berger": (1872, 1924, "sv"),
    "Birger Sjöberg": (1885, 1929, "sv"),
    "Martin Koch": (1882, 1940, "sv"),
    "Frans G. Bengtsson": (1894, 1954, "sv"),
    "Vilhelm Ekelund": (1880, 1949, "sv"),
    "Ellen Key": (1849, 1926, "sv"),
    "Axel Munthe": (1857, 1949, "sv"),
    "Carl Snoilsky": (1841, 1903, "sv"),
    "Anna Maria Lenngren": (1754, 1817, "sv"),
    "Erik Gustaf Geijer": (1783, 1847, "sv"),
    "Runar Schildt": (1888, 1925, "sv"),
    "Mikael Lybeck": (1864, 1925, "sv"),
    "Karl August Tavaststjerna": (1860, 1898, "sv"),
    "Rosa Carlén": (1836, 1883, "sv"),
    "Marie Sophie Schwartz": (1819, 1894, "sv"),
    "Mathilda Roos": (1852, 1908, "sv"),
    # --- Norsko – bokmål (nb) ---
    "Henrik Ibsen": (1828, 1906, "nb"),
    "Bjørnstjerne Bjørnson": (1832, 1910, "nb"),
    "Knut Hamsun": (1859, 1952, "nb"),
    "Alexander Kielland": (1849, 1906, "nb"),
    "Jonas Lie": (1833, 1908, "nb"),
    "Amalie Skram": (1846, 1905, "nb"),
    "Camilla Collett": (1813, 1895, "nb"),
    "Henrik Wergeland": (1808, 1845, "nb"),
    "Johan Sebastian Welhaven": (1807, 1873, "nb"),
    "Peter Christen Asbjørnsen": (1812, 1885, "nb"),
    "Jørgen Moe": (1813, 1882, "nb"),
    "Sigrid Undset": (1882, 1949, "nb"),
    "Arne Garborg": (1851, 1924, "nb"),
    "Hans E. Kinck": (1865, 1926, "nb"),
    "Sigbjørn Obstfelder": (1866, 1900, "nb"),
    "Nils Collett Vogt": (1864, 1937, "nb"),
    "Vilhelm Krag": (1871, 1933, "nb"),
    "Gunnar Heiberg": (1857, 1929, "nb"),
    "Hans Jæger": (1854, 1910, "nb"),
    "Christian Krohg": (1852, 1925, "nb"),
    "Nini Roll Anker": (1873, 1942, "nb"),
    "Regine Normann": (1867, 1939, "nb"),
    "Dikken Zwilgmeyer": (1853, 1913, "nb"),
    "Kristian Elster d.e.": (1841, 1881, "nb"),
    "Kristian Elster d.y.": (1881, 1947, "nb"),
    "Tryggve Andersen": (1866, 1920, "nb"),
    "Jacob Breda Bull": (1853, 1930, "nb"),
    "Sven Elvestad": (1884, 1934, "nb"),
    "Øvre Richter Frich": (1872, 1945, "nb"),
    "Ronald Fangen": (1895, 1946, "nb"),
    "Nordahl Grieg": (1902, 1943, "nb"),
    "Rudolf Nilsen": (1901, 1929, "nb"),
    "Fridtjof Nansen": (1861, 1930, "nb"),
    "Roald Amundsen": (1872, 1928, "nb"),
    "Maurits Hansen": (1794, 1842, "nb"),
    "Johan Herman Wessel": (1742, 1785, "nb"),
    "Petter Dass": (1647, 1707, "nb"),
    "Magdalene Thoresen": (1819, 1903, "nb"),
    "Hulda Garborg": (1862, 1934, "nb"),
    "Barbra Ring": (1870, 1955, "nb"),
    "Oskar Braaten": (1881, 1939, "nb"),
    "Thomas Krag": (1868, 1913, "nb"),
    "Bernt Lie": (1868, 1916, "nb"),
    "Erik Lie": (1868, 1943, "nb"),
    "Theodor Caspari": (1853, 1948, "nb"),
    "Olaf Bull": (1883, 1933, "nb"),
    "Olav Duun": (1876, 1939, "nb"),
    "Alvilde Prydz": (1846, 1922, "nb"),
    "Hans Aanrud": (1863, 1953, "nb"),
    "Hjalmar Christensen": (1869, 1925, "nb"),
}

# Bezpečnostní pojistka: každý autor v kánonu MUSÍ mít úmrtí <= 1955
assert all(death <= MAX_DEATH_YEAR for _, death, _ in KANON_AUTORI.values()), (
    "Chyba kánonu: nalezen autor s rokem úmrtí > 1955!"
)

# =============================================================================
# Kurátorovaný kánon klíčových děl (trh -> seznam (autor, název, rok, žánr))
# =============================================================================

KANON_DILA: dict[str, list[tuple[str, str, int, str]]] = {
    "da": [
        ("Jens Peter Jacobsen", "Niels Lyhne", 1880, "roman"),
        ("Jens Peter Jacobsen", "Fru Marie Grubbe", 1876, "roman"),
        ("Jens Peter Jacobsen", "Mogens og andre Noveller", 1882, "noveller"),
        ("Herman Bang", "Ved Vejen", 1886, "roman"),
        ("Herman Bang", "Tine", 1889, "roman"),
        ("Herman Bang", "Stuk", 1887, "roman"),
        ("Herman Bang", "Ludvigsbakke", 1896, "roman"),
        ("Herman Bang", "Haabløse Slægter", 1880, "roman"),
        ("Herman Bang", "Det hvide Hus", 1898, "roman"),
        ("Herman Bang", "Det graa Hus", 1901, "roman"),
        ("Herman Bang", "Sommerglæder", 1902, "roman"),
        ("Henrik Pontoppidan", "Lykke-Per", 1898, "roman"),
        ("Henrik Pontoppidan", "Det forjættede Land", 1891, "roman"),
        ("Henrik Pontoppidan", "De Dødes Rige", 1912, "roman"),
        ("Henrik Pontoppidan", "Nattevagt", 1894, "roman"),
        ("Henrik Pontoppidan", "Ørneflugt", 1894, "noveller"),
        ("Henrik Pontoppidan", "Skyer", 1890, "noveller"),
        ("Søren Kierkegaard", "Enten – Eller", 1843, "filosofi"),
        ("Søren Kierkegaard", "Frygt og Bæven", 1843, "filosofi"),
        ("Søren Kierkegaard", "Sygdommen til Døden", 1849, "filosofi"),
        ("Søren Kierkegaard", "Begrebet Angest", 1844, "filosofi"),
        ("Søren Kierkegaard", "Gjentagelsen", 1843, "filosofi"),
        ("Søren Kierkegaard", "Forførerens Dagbog", 1843, "roman"),
        ("Hans Christian Andersen", "Improvisatoren", 1835, "roman"),
        ("Hans Christian Andersen", "Kun en Spillemand", 1837, "roman"),
        ("Hans Christian Andersen", "O. T.", 1836, "roman"),
        ("Hans Christian Andersen", "De to Baronesser", 1848, "roman"),
        ("Hans Christian Andersen", "Billedbog uden Billeder", 1840, "noveller"),
        ("Hans Christian Andersen", "Mit Livs Eventyr", 1855, "biografi"),
        ("Hans Christian Andersen", "Skyggen og andre Eventyr", 1847, "eventyr"),
        ("Steen Steensen Blicher", "Brudstykker af en Landsbydegns Dagbog", 1824, "noveller"),
        ("Steen Steensen Blicher", "Præsten i Vejlby", 1829, "noveller"),
        ("Steen Steensen Blicher", "Hosekræmmeren", 1829, "noveller"),
        ("Steen Steensen Blicher", "E Bindstouw", 1842, "noveller"),
        ("Poul Martin Møller", "En dansk Students Eventyr", 1824, "roman"),
        ("Ludvig Holberg", "Jeppe paa Bjerget", 1722, "drama"),
        ("Ludvig Holberg", "Erasmus Montanus", 1723, "drama"),
        ("Ludvig Holberg", "Den politiske Kandestøber", 1722, "drama"),
        ("Ludvig Holberg", "Niels Klims underjordiske Rejse", 1741, "roman"),
        ("Adam Oehlenschläger", "Aladdin eller Den forunderlige Lampe", 1805, "drama"),
        ("Adam Oehlenschläger", "Hakon Jarl hin Rige", 1807, "drama"),
        ("Adam Oehlenschläger", "Axel og Valborg", 1810, "drama"),
        ("Bernhard Severin Ingemann", "Valdemar Seier", 1826, "roman"),
        ("Bernhard Severin Ingemann", "Erik Menveds Barndom", 1828, "roman"),
        ("Bernhard Severin Ingemann", "Kong Erik og de Fredløse", 1833, "roman"),
        ("Meïr Aron Goldschmidt", "En Jøde", 1845, "roman"),
        ("Meïr Aron Goldschmidt", "Ravnen", 1867, "roman"),
        ("Meïr Aron Goldschmidt", "Avrohmche Nattergal", 1871, "noveller"),
        ("Johannes V. Jensen", "Kongens Fald", 1900, "roman"),
        ("Johannes V. Jensen", "Himmerlandshistorier", 1898, "noveller"),
        ("Johannes V. Jensen", "Madame d'Ora", 1904, "roman"),
        ("Martin Andersen Nexø", "Pelle Erobreren", 1906, "roman"),
        ("Martin Andersen Nexø", "Ditte Menneskebarn", 1917, "roman"),
        ("Gustav Wied", "Livsens Ondskab", 1899, "roman"),
        ("Gustav Wied", "Slægten", 1898, "roman"),
        ("Gustav Wied", "Knagsted", 1902, "roman"),
        ("Karin Michaëlis", "Den farlige Alder", 1910, "roman"),
        ("Karin Michaëlis", "Barnet", 1902, "roman"),
        ("Georg Brandes", "Hovedstrømninger i det 19de Aarhundredes Litteratur", 1872, "essay"),
        ("Holger Drachmann", "Forskrevet", 1890, "roman"),
        ("Holger Drachmann", "En Overkomplet", 1876, "roman"),
        ("Carit Etlar", "Gjøngehøvdingen", 1853, "roman"),
        ("Carit Etlar", "Dronningens Vagtmester", 1855, "roman"),
        ("Vilhelm Bergsøe", "Fra Piazza del Popolo", 1867, "roman"),
        ("Thomasine Gyllembourg", "En Hverdagshistorie", 1828, "noveller"),
        ("Mathilde Fibiger", "Clara Raphael", 1851, "roman"),
        ("Jakob Knudsen", "Den gamle Præst", 1899, "roman"),
        ("Jakob Knudsen", "Sind", 1903, "roman"),
        ("Jeppe Aakjær", "Vredens Børn", 1904, "roman"),
        ("Karl Gjellerup", "Germanernes Lærling", 1882, "roman"),
        ("Karl Gjellerup", "Minna", 1889, "roman"),
        ("Marie Bregendahl", "En Dødsnat", 1912, "roman"),
        ("Harald Kidde", "Helten", 1912, "roman"),
        ("Adda Ravnkilde", "Judith Fürste", 1884, "roman"),
        ("Johan Ludvig Heiberg", "Elverhøj", 1828, "drama"),
        ("Kaj Munk", "Ordet", 1932, "drama"),
        ("Kaj Munk", "En Idealist", 1928, "drama"),
        ("Vilhelm Topsøe", "Jason med det gyldne Skind", 1875, "roman"),
        ("Sophus Schandorph", "Uden Midtpunkt", 1878, "roman"),
        ("Sophus Claussen", "Unge Bander", 1894, "roman"),
    ],
    "sv": [
        ("August Strindberg", "Röda rummet", 1879, "roman"),
        ("August Strindberg", "Hemsöborna", 1887, "roman"),
        ("August Strindberg", "Fröken Julie", 1888, "drama"),
        ("August Strindberg", "Fadren", 1887, "drama"),
        ("August Strindberg", "Inferno", 1897, "roman"),
        ("August Strindberg", "Ett drömspel", 1901, "drama"),
        ("August Strindberg", "Spöksonaten", 1907, "drama"),
        ("August Strindberg", "I havsbandet", 1890, "roman"),
        ("August Strindberg", "Tjänstekvinnans son", 1886, "roman"),
        ("August Strindberg", "Giftas", 1884, "noveller"),
        ("August Strindberg", "Mäster Olof", 1872, "drama"),
        ("August Strindberg", "Dödsdansen", 1900, "drama"),
        ("August Strindberg", "Svarta fanor", 1907, "roman"),
        ("Selma Lagerlöf", "Gösta Berlings saga", 1891, "roman"),
        ("Selma Lagerlöf", "Jerusalem", 1901, "roman"),
        ("Selma Lagerlöf", "Nils Holgerssons underbara resa genom Sverige", 1906, "roman"),
        ("Selma Lagerlöf", "Kejsarn av Portugallien", 1914, "roman"),
        ("Selma Lagerlöf", "Herr Arnes penningar", 1904, "roman"),
        ("Selma Lagerlöf", "En herrgårdssägen", 1899, "roman"),
        ("Selma Lagerlöf", "Körkarlen", 1912, "roman"),
        ("Selma Lagerlöf", "Löwensköldska ringen", 1925, "roman"),
        ("Selma Lagerlöf", "Charlotte Löwensköld", 1925, "roman"),
        ("Selma Lagerlöf", "Liljecronas hem", 1911, "roman"),
        ("Hjalmar Söderberg", "Doktor Glas", 1905, "roman"),
        ("Hjalmar Söderberg", "Den allvarsamma leken", 1912, "roman"),
        ("Hjalmar Söderberg", "Martin Bircks ungdom", 1901, "roman"),
        ("Hjalmar Söderberg", "Förvillelser", 1895, "roman"),
        ("Hjalmar Söderberg", "Historietter", 1898, "noveller"),
        ("Hjalmar Söderberg", "Gertrud", 1906, "drama"),
        ("Viktor Rydberg", "Singoalla", 1857, "roman"),
        ("Viktor Rydberg", "Vapensmeden", 1891, "roman"),
        ("Viktor Rydberg", "Fribytaren på Östersjön", 1857, "roman"),
        ("Viktor Rydberg", "Lille Viggs äventyr på julafton", 1871, "noveller"),
        ("Carl Jonas Love Almqvist", "Drottningens juvelsmycke", 1834, "roman"),
        ("Carl Jonas Love Almqvist", "Amorina", 1822, "roman"),
        ("Carl Jonas Love Almqvist", "Kapellet", 1838, "noveller"),
        ("Carl Jonas Love Almqvist", "Palatset", 1838, "noveller"),
        ("Fredrika Bremer", "Grannarna", 1837, "roman"),
        ("Fredrika Bremer", "Hertha", 1856, "roman"),
        ("Fredrika Bremer", "Famillen H***", 1830, "roman"),
        ("Victoria Benedictsson", "Pengar", 1885, "roman"),
        ("Victoria Benedictsson", "Fru Marianne", 1887, "roman"),
        ("Verner von Heidenstam", "Karolinerna", 1897, "noveller"),
        ("Verner von Heidenstam", "Folkungaträdet", 1905, "roman"),
        ("Verner von Heidenstam", "Hans Alienus", 1892, "roman"),
        ("Hjalmar Bergman", "Markurells i Wadköping", 1919, "roman"),
        ("Hjalmar Bergman", "Farmor och Vår Herre", 1921, "roman"),
        ("Hjalmar Bergman", "Hans nåds testamente", 1910, "roman"),
        ("Hjalmar Bergman", "Chefen fru Ingeborg", 1924, "roman"),
        ("Hjalmar Bergman", "Clownen Jac", 1930, "roman"),
        ("Karin Boye", "Kallocain", 1940, "roman"),
        ("Karin Boye", "Kris", 1934, "roman"),
        ("Karin Boye", "Astarte", 1931, "roman"),
        ("Edith Södergran", "Dikter", 1916, "lyrik"),
        ("Edith Södergran", "Septemberlyran", 1918, "lyrik"),
        ("Esaias Tegnér", "Frithiofs saga", 1825, "lyrik"),
        ("Carl Michael Bellman", "Fredmans epistlar", 1790, "lyrik"),
        ("Carl Michael Bellman", "Fredmans sånger", 1791, "lyrik"),
        ("Johan Ludvig Runeberg", "Fänrik Ståls sägner", 1848, "lyrik"),
        ("Zacharias Topelius", "Fältskärns berättelser", 1853, "roman"),
        ("Emilie Flygare-Carlén", "Rosen på Tistelön", 1842, "roman"),
        ("Emilie Flygare-Carlén", "Ett köpmanshus i skärgården", 1860, "roman"),
        ("Sophie von Knorring", "Cousinerna", 1834, "roman"),
        ("Sophie von Knorring", "Torparen och hans omgivning", 1843, "roman"),
        ("August Blanche", "Hyrkuskens berättelser", 1863, "noveller"),
        ("Anne Charlotte Leffler", "Ur lifvet", 1882, "noveller"),
        ("Alfhild Agrell", "Räddad", 1883, "drama"),
        ("Gustaf Fröding", "Gitarr och dragharmonika", 1891, "lyrik"),
        ("Gustaf Fröding", "Stänk och flikar", 1896, "lyrik"),
        ("Erik Axel Karlfeldt", "Fridolins visor", 1898, "lyrik"),
        ("Dan Andersson", "Kolarhistorier", 1914, "noveller"),
        ("Dan Andersson", "De tre hemlösa", 1918, "roman"),
        ("Elin Wägner", "Norrtullsligan", 1908, "roman"),
        ("Elin Wägner", "Pennskaftet", 1910, "roman"),
        ("Elin Wägner", "Åsa-Hanna", 1918, "roman"),
        ("Agnes von Krusenstjerna", "Tony växer upp", 1922, "roman"),
        ("Birger Sjöberg", "Kvartetten som sprängdes", 1924, "roman"),
        ("Birger Sjöberg", "Fridas bok", 1922, "lyrik"),
        ("Frans G. Bengtsson", "Röde Orm", 1941, "roman"),
        ("Pelle Molin", "Ådalens poesi", 1897, "noveller"),
        ("Ola Hansson", "Sensitiva amorosa", 1887, "noveller"),
        ("Martin Koch", "Arbetare", 1912, "roman"),
        ("Gustaf af Geijerstam", "Boken om lille-bror", 1900, "roman"),
        ("Axel Munthe", "Boken om San Michele", 1929, "biografi"),
        ("Runar Schildt", "Regnbågen", 1916, "noveller"),
        ("Karl August Tavaststjerna", "Barndomsvänner", 1886, "roman"),
    ],
    "nb": [
        ("Henrik Ibsen", "Et dukkehjem", 1879, "drama"),
        ("Henrik Ibsen", "Peer Gynt", 1867, "drama"),
        ("Henrik Ibsen", "Hedda Gabler", 1890, "drama"),
        ("Henrik Ibsen", "Vildanden", 1884, "drama"),
        ("Henrik Ibsen", "Gengangere", 1881, "drama"),
        ("Henrik Ibsen", "En folkefiende", 1882, "drama"),
        ("Henrik Ibsen", "Brand", 1866, "drama"),
        ("Henrik Ibsen", "Rosmersholm", 1886, "drama"),
        ("Henrik Ibsen", "Fruen fra havet", 1888, "drama"),
        ("Henrik Ibsen", "Bygmester Solness", 1892, "drama"),
        ("Henrik Ibsen", "John Gabriel Borkman", 1896, "drama"),
        ("Henrik Ibsen", "Når vi døde vågner", 1899, "drama"),
        ("Henrik Ibsen", "Samfundets støtter", 1877, "drama"),
        ("Henrik Ibsen", "Kongs-Emnerne", 1863, "drama"),
        ("Henrik Ibsen", "Terje Vigen", 1862, "lyrik"),
        ("Knut Hamsun", "Sult", 1890, "roman"),
        ("Knut Hamsun", "Pan", 1894, "roman"),
        ("Knut Hamsun", "Victoria", 1898, "roman"),
        ("Knut Hamsun", "Mysterier", 1892, "roman"),
        ("Knut Hamsun", "Markens Grøde", 1917, "roman"),
        ("Knut Hamsun", "Benoni", 1908, "roman"),
        ("Knut Hamsun", "Rosa", 1908, "roman"),
        ("Knut Hamsun", "Under Høststjærnen", 1906, "roman"),
        ("Knut Hamsun", "En Vandrer spiller med Sordin", 1909, "roman"),
        ("Knut Hamsun", "Landstrykere", 1927, "roman"),
        ("Knut Hamsun", "Sværmere", 1904, "roman"),
        ("Knut Hamsun", "Segelfoss By", 1915, "roman"),
        ("Bjørnstjerne Bjørnson", "Synnøve Solbakken", 1857, "roman"),
        ("Bjørnstjerne Bjørnson", "Arne", 1859, "roman"),
        ("Bjørnstjerne Bjørnson", "En glad gut", 1860, "roman"),
        ("Bjørnstjerne Bjørnson", "Fiskerjenten", 1868, "roman"),
        ("Bjørnstjerne Bjørnson", "En fallit", 1875, "drama"),
        ("Bjørnstjerne Bjørnson", "Over ævne", 1883, "drama"),
        ("Bjørnstjerne Bjørnson", "Paa Guds veje", 1889, "roman"),
        ("Alexander Kielland", "Garman & Worse", 1880, "roman"),
        ("Alexander Kielland", "Skipper Worse", 1882, "roman"),
        ("Alexander Kielland", "Gift", 1883, "roman"),
        ("Alexander Kielland", "Fortuna", 1884, "roman"),
        ("Alexander Kielland", "Arbeidsfolk", 1881, "roman"),
        ("Alexander Kielland", "Sne", 1886, "roman"),
        ("Alexander Kielland", "Sankt Hans Fest", 1887, "roman"),
        ("Alexander Kielland", "Jacob", 1891, "roman"),
        ("Alexander Kielland", "Novelletter", 1879, "noveller"),
        ("Jonas Lie", "Familien paa Gilje", 1883, "roman"),
        ("Jonas Lie", "Den Fremsynte", 1870, "roman"),
        ("Jonas Lie", "Lodsen og hans Hustru", 1874, "roman"),
        ("Jonas Lie", "Kommandørens Døtre", 1886, "roman"),
        ("Jonas Lie", "Gaa paa!", 1882, "roman"),
        ("Jonas Lie", "Trold", 1891, "noveller"),
        ("Jonas Lie", "Et Samliv", 1887, "roman"),
        ("Jonas Lie", "Onde Magter", 1890, "roman"),
        ("Amalie Skram", "Constance Ring", 1885, "roman"),
        ("Amalie Skram", "Hellemyrsfolket", 1887, "roman"),
        ("Amalie Skram", "Forraadt", 1892, "roman"),
        ("Amalie Skram", "Lucie", 1888, "roman"),
        ("Amalie Skram", "Professor Hieronimus", 1895, "roman"),
        ("Amalie Skram", "Paa St. Jørgen", 1895, "roman"),
        ("Camilla Collett", "Amtmandens Døtre", 1854, "roman"),
        ("Sigrid Undset", "Kristin Lavransdatter: Kransen", 1920, "roman"),
        ("Sigrid Undset", "Kristin Lavransdatter: Husfrue", 1921, "roman"),
        ("Sigrid Undset", "Kristin Lavransdatter: Korset", 1922, "roman"),
        ("Sigrid Undset", "Jenny", 1911, "roman"),
        ("Sigrid Undset", "Fru Marta Oulie", 1907, "roman"),
        ("Sigrid Undset", "Viga-Ljot og Vigdis", 1909, "roman"),
        ("Arne Garborg", "Trætte Mænd", 1891, "roman"),
        ("Peter Christen Asbjørnsen", "Norske Folkeeventyr", 1841, "eventyr"),
        ("Peter Christen Asbjørnsen", "Norske Huldre-Eventyr og Folkesagn", 1845, "eventyr"),
        ("Henrik Wergeland", "Jan van Huysums Blomsterstykke", 1840, "lyrik"),
        ("Henrik Wergeland", "Hassel-Nødder", 1845, "biografi"),
        ("Johan Sebastian Welhaven", "Norges Dæmring", 1834, "lyrik"),
        ("Sigbjørn Obstfelder", "Digte", 1893, "lyrik"),
        ("Sigbjørn Obstfelder", "Korset", 1896, "roman"),
        ("Sigbjørn Obstfelder", "En præsts dagbog", 1900, "roman"),
        ("Christian Krohg", "Albertine", 1886, "roman"),
        ("Hans Jæger", "Fra Kristiania-Bohêmen", 1885, "roman"),
        ("Gunnar Heiberg", "Balkonen", 1894, "drama"),
        ("Gunnar Heiberg", "Kjærlighedens tragedie", 1904, "drama"),
        ("Sven Elvestad", "Jernvognen", 1909, "roman"),
        ("Sven Elvestad", "Mysteriet paa Bergensbanen", 1907, "roman"),
        ("Maurits Hansen", "Mordet paa Maskinbygger Roolfsen", 1839, "roman"),
        ("Maurits Hansen", "Luren", 1819, "noveller"),
        ("Johan Herman Wessel", "Kierlighed uden Strømper", 1772, "drama"),
        ("Petter Dass", "Nordlands Trompet", 1739, "lyrik"),
        ("Tryggve Andersen", "I Cancelliraadens Dage", 1897, "roman"),
        ("Tryggve Andersen", "Mod Kvæld", 1900, "roman"),
        ("Nini Roll Anker", "Det svake kjøn", 1915, "roman"),
        ("Nini Roll Anker", "Huset i Søgaten", 1923, "roman"),
        ("Oskar Braaten", "Ulvehiet", 1919, "roman"),
        ("Oskar Braaten", "Ungen", 1911, "drama"),
        ("Kristian Elster d.e.", "Farlige Folk", 1881, "roman"),
        ("Kristian Elster d.e.", "Tora Trondal", 1879, "roman"),
        ("Hans E. Kinck", "Flaggermus-vinger", 1895, "noveller"),
        ("Hans E. Kinck", "Sneskavlen brast", 1918, "roman"),
        ("Nordahl Grieg", "Skibet gaar videre", 1924, "roman"),
        ("Nordahl Grieg", "Vår ære og vår makt", 1935, "drama"),
        ("Fridtjof Nansen", "Fram over Polhavet", 1897, "biografi"),
        ("Roald Amundsen", "Sydpolen", 1912, "biografi"),
        ("Dikken Zwilgmeyer", "Vi barn", 1890, "noveller"),
        ("Regine Normann", "Krabvaag", 1905, "roman"),
        ("Barbra Ring", "Peik", 1909, "roman"),
        ("Hans Aanrud", "Sidsel Sidsærk", 1903, "roman"),
        ("Jacob Breda Bull", "Glomdalsbruden", 1908, "roman"),
        ("Vilhelm Krag", "Isaac Seehuusen", 1900, "roman"),
    ],
}

# Odhadovaný počet slov podle žánru (pokud zatím nemáme přesný počet z textu)
GENRE_ESTIMATED_WORDS: dict[str, int] = {
    "roman": 55000,
    "biografi": 65000,
    "filosofi": 45000,
    "essay": 45000,
    "noveller": 30000,
    "eventyr": 30000,
    "drama": 18000,
    "lyrik": 12000,
    "neznamy": 40000,
}

# =============================================================================
# Normalizace a pomocné funkce
# =============================================================================


def load_trhy() -> dict[str, Any]:
    """Načte konfiguraci trhů z `trhy.toml`."""
    if not TRHY_TOML.exists():
        sys.exit(f"Chyba: konfigurační soubor neexistuje: {TRHY_TOML}")
    return tomllib.loads(TRHY_TOML.read_text(encoding="utf-8"))


def strip_diacritics(text: str) -> str:
    """Převede severské i běžné znaky na ASCII pro porovnávání a slugy."""
    repl = {
        "æ": "ae", "Æ": "ae", "ø": "o", "Ø": "o", "å": "a", "Å": "a",
        "ä": "a", "Ä": "a", "ö": "o", "Ö": "o", "ü": "u", "Ü": "u",
        "ß": "ss", "ð": "d", "Ð": "d", "þ": "th", "Þ": "th", "ł": "l", "Ł": "l",
    }
    out = "".join(repl.get(ch, ch) for ch in (text or ""))
    out = unicodedata.normalize("NFKD", out)
    out = "".join(c for c in out if not unicodedata.combining(c))
    return out


def norm(text: str) -> str:
    """Normalizovaný řetězec bez diakritiky a interpunkce pro deduplikaci a shody."""
    s = strip_diacritics(text).lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_core_title(title: str) -> str:
    """Normalizovaný hlavní název díla (bez podtitulu po `:` nebo ` – `)."""
    core = re.split(r"\s*[:;]\s*|\s+[–—-]\s+", title or "", maxsplit=1)[0]
    core = re.sub(r"\([^)]*\)", "", core)
    return norm(core)


def extract_surname(author: str) -> str:
    """Vrátí normalizované příjmení autora (zvládá 'Příjmení, Jméno' i 'Jméno Příjmení')."""
    if not author:
        return ""
    clean = re.sub(r"\b\d{3,4}\??\s*-\s*\d{0,4}\??\b", "", author)
    clean = re.sub(r"\b(?:d\.e\.|d\.y\.|jr\.?|sr\.?)\b", "", clean, flags=re.I)
    clean = clean.strip(" ,.;()")
    if "," in clean:
        part = clean.split(",", 1)[0].strip()
    else:
        tokens = clean.split()
        part = tokens[-1] if tokens else ""
    return norm(part)


def make_slug(author: str, title: str) -> str:
    """Vytvoří čistý ASCII slug ve formátu `prijmeni-nazev`."""
    sur = extract_surname(author).replace(" ", "-")
    tit = norm_core_title(title).replace(" ", "-")
    raw = f"{sur}-{tit}" if sur else tit
    raw = re.sub(r"-+", "-", raw).strip("-")
    return raw[:72].rstrip("-") or "neznamy-titul"


def format_author_display(raw_author: str) -> str:
    """Převede 'Příjmení, Jméno, 1808-1845' na čitelné 'Jméno Příjmení'."""
    s = html.unescape(raw_author or "").strip()
    # Odstranit data narození/úmrtí
    s = re.sub(r",?\s*\b\d{3,4}\??\s*[-–]\s*\d{0,4}\??\b", "", s)
    s = re.sub(r"\s*\[[^\]]*\]", "", s).strip(" ,.;")
    if ";" in s:
        s = s.split(";", 1)[0].strip()
    if "," in s:
        parts = [p.strip() for p in s.split(",", 1)]
        if parts[1] and not re.match(r"^(?:d\.e\.|d\.y\.)$", parts[1], re.I):
            return f"{parts[1]} {parts[0]}".strip()
    return re.sub(r"\s+", " ", s).strip()


def dedup_key(author: str, title: str) -> tuple[str, str]:
    """Klíč pro deduplikaci stejného díla v rámci jednoho jazyka."""
    return (extract_surname(author), norm_core_title(title))


def is_junk_work(title: str, subjects: str = "") -> str | None:
    """Vrátí důvod vyřazení, pokud jde o balast / vícesvazkové vydání / slovník, jinak None."""
    t = (title or "").strip()
    if len(t) < 2:
        return "prazdny_nazev"
    if MULTIVOL_RE.search(t):
        return "vicesvazkovy_balast"
    if JUNK_TITLE_RE.search(t):
        return "neknizni_nebo_slovnik"
    if subjects and JUNK_SUBJECT_RE.search(subjects):
        return "neknizni_predmet"
    return None


def build_kanon_author_lookup() -> dict[str, tuple[str, int, int, str]]:
    """Index známých PD autorů podle normalizovaného celého jména i příjmení+iniciály."""
    lookup: dict[str, tuple[str, int, int, str]] = {}
    for name, (birth, death, trh) in KANON_AUTORI.items():
        n = norm(name)
        lookup[n] = (name, birth, death, trh)
        parts = n.split()
        if len(parts) >= 2:
            # také varianta 'prijmeni jmeno'
            lookup[f"{parts[-1]} {' '.join(parts[:-1])}"] = (name, birth, death, trh)
            # a varianta 'prijmeni prvni_jmeno'
            lookup[f"{parts[-1]} {parts[0]}"] = (name, birth, death, trh)
            lookup[f"{parts[0]} {parts[-1]}"] = (name, birth, death, trh)
    return lookup


KANON_AUTHOR_LOOKUP = build_kanon_author_lookup()


def lookup_kanon_author(raw_author: str) -> tuple[str, int, int, str] | None:
    """Dohledá autora v kurátorovaném PD seznamu."""
    disp = format_author_display(raw_author)
    n = norm(disp)
    if n in KANON_AUTHOR_LOOKUP:
        return KANON_AUTHOR_LOOKUP[n]
    parts = n.split()
    if len(parts) >= 2:
        key = f"{parts[0]} {parts[-1]}"
        if key in KANON_AUTHOR_LOOKUP:
            return KANON_AUTHOR_LOOKUP[key]
    return None


def parse_pg_years(authors_field: str) -> tuple[int | None, int | None]:
    """Vytáhne (narození, úmrtí) z pole Authors v `pg_catalog.csv`.

    Pokud je v poli více autorů/překladatelů, bere NEJVYŠŠÍ rok úmrtí (konzervativní PD).
    """
    if not authors_field:
        return (None, None)
    births: list[int] = []
    deaths: list[int] = []
    for m in re.finditer(r"\b(\d{4})\??\s*-\s*(\d{4})?\b", authors_field):
        b = int(m.group(1))
        d = int(m.group(2)) if m.group(2) else None
        births.append(b)
        if d is not None:
            deaths.append(d)
    if not deaths:
        return (min(births) if births else None, None)
    return (min(births) if births else None, max(deaths))


# =============================================================================
# Načtení všech existujících katalogů pro přísnou deduplikaci
# =============================================================================


_VYLOUCENI = None


class WorkspaceDedupIndex:
    """Index všech existujících děl a autorů napříč celým pracovním prostorem."""

    def __init__(self) -> None:
        # same-language keys: lang -> set[(surname, core_title)]
        self.by_lang_work: dict[str, set[tuple[str, str]]] = {}
        # same-language normalized full titles: lang -> set[core_title]
        self.by_lang_title: dict[str, set[str]] = {}
        # all authors across any language: surname -> set["lang:source"]
        self.author_overlap: dict[str, set[str]] = {}
        # existing vendor_ids across workspace
        self.existing_vendor_ids: set[str] = set()
        self.sources_loaded: dict[str, int] = {}

    def _add(self, lang: str, author: str, title: str, source_tag: str) -> None:
        lang = (lang or "unknown").lower()
        sur = extract_surname(author)
        ct = norm_core_title(title)
        if ct:
            self.by_lang_title.setdefault(lang, set()).add(ct)
            if sur:
                self.by_lang_work.setdefault(lang, set()).add((sur, ct))
        if sur and len(sur) >= 3:
            self.author_overlap.setdefault(sur, set()).add(f"{lang}:{source_tag}")

    def _add_slug_entry(self, lang: str, slug_str: str, source_tag: str) -> None:
        """Parsuje klíče typu `0042-bronte-jane-eyre` nebo `el/0001-tolstoy-воина-и-мир`."""
        s = slug_str.strip()
        if "/" in s:
            prefix, rest = s.split("/", 1)
            if len(prefix) in (2, 3) and prefix.isalpha():
                lang = prefix.lower()
            s = rest
        s = re.sub(r"^\d+-", "", s)
        parts = s.split("-", 1)
        if len(parts) == 2:
            sur, rest_title = parts[0], parts[1].replace("-", " ")
            self._add(lang, sur, rest_title, source_tag)
        elif parts:
            self._add(lang, "", parts[0].replace("-", " "), source_tag)

    def load_all(self) -> None:
        # 1. ceny*.json
        for p in sorted(WORKSPACE_45.glob("ceny*.json")):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            m = re.match(r"ceny-([a-z]{2,3})\.json$", p.name)
            lang = m.group(1) if m else "cs"
            cnt = 0
            if isinstance(data, dict):
                for k in data.keys():
                    self._add_slug_entry(lang, k, p.name)
                    cnt += 1
            self.sources_loaded[p.name] = cnt

        # 2. vendor-id.json
        if VENDOR_ID_JSON.exists():
            try:
                data = json.loads(VENDOR_ID_JSON.read_text(encoding="utf-8"))
                cnt = 0
                if isinstance(data, dict):
                    for k, vid in data.items():
                        self._add_slug_entry("cs", k, "vendor-id.json")
                        if isinstance(vid, str):
                            self.existing_vendor_ids.add(vid)
                        cnt += 1
                self.sources_loaded["vendor-id.json"] = cnt
            except Exception:
                pass

        # 3. 5 - eshop/katalog/vyber.toml
        if VYBER_TOML.exists():
            try:
                vt = tomllib.loads(VYBER_TOML.read_text(encoding="utf-8"))
                cnt = 0
                for item in vt.get("knihy", []):
                    if not isinstance(item, dict):
                        continue
                    kniha = item.get("kniha", "")
                    autor_id = item.get("autor_id", "").replace("-", " ")
                    adresa = item.get("adresa", "").replace("-", " ")
                    if kniha:
                        self._add_slug_entry("cs", kniha, "vyber.toml")
                    if autor_id:
                        self._add("cs", autor_id, adresa, "vyber.toml")
                    cnt += 1
                self.sources_loaded["vyber.toml"] = cnt
            except Exception:
                pass

        # 4. jiujirka2/rozhodnuti.tsv (obsahuje i 23 švédských knih!)
        if ROZHODNUTI_TSV.exists():
            try:
                cnt = 0
                with ROZHODNUTI_TSV.open(newline="", encoding="utf-8") as fh:
                    for row in csv.DictReader(fh, delimiter="\t"):
                        akce = (row.get("akce_rucne") or row.get("akce") or "").strip()
                        if akce == "STAHNOUT":
                            continue
                        lang = (row.get("jazyk") or "").strip().lower()
                        # normalizovat no -> nb
                        if lang == "no":
                            lang = "nb"
                        nazev = row.get("nazev") or ""
                        autor = row.get("autor") or ""
                        vid = row.get("vendor_id") or ""
                        if vid:
                            self.existing_vendor_ids.add(vid)
                        self._add(lang, autor, nazev, "rozhodnuti.tsv")
                        cnt += 1
                self.sources_loaded["rozhodnuti.tsv"] = cnt
            except Exception:
                pass

        # 5. rozbory-jiujirka/{mapa.json, nove.json, obalky-starych.json}
        for fname in ("mapa.json", "nove.json", "obalky-starych.json"):
            p = ROZBORY_DIR / fname
            if not p.exists():
                continue
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                cnt = 0
                if isinstance(data, dict):
                    for k, val in data.items():
                        if isinstance(val, dict):
                            nazev = val.get("nazev") or val.get("nazev_v_obchode") or k
                            autor = val.get("autor") or ""
                            vid = val.get("vendor_id") or ""
                            if vid:
                                self.existing_vendor_ids.add(vid)
                            self._add("cs", autor, nazev, f"rozbory/{fname}")
                            cnt += 1
                self.sources_loaded[f"rozbory/{fname}"] = cnt
            except Exception:
                pass

    def is_same_lang_duplicate(self, lang: str, author: str, title: str) -> bool:
        """True, pokud je dílo ve stejném jazyce na účtech Libri Perennes nebo v plánu (vylouceni.py, verdikt VYLOUCIT).

        Od 10. 12. 2026 rozhoduje vylouceni.py: původní zdroje níže (ceny*.json, vendor-id.json, rozhodnuti.tsv…)
        se po přesunu složky z 4.5-…/expanze-katalog nenačítají (cesty vedou do prázdna). Shody k ruční kontrole
        (RUCNE) zachytí až `vylouceni.py kontrola --zapsat`, které se pouští po každém discover / vyber.py.
        """
        global _VYLOUCENI
        if _VYLOUCENI is None:
            import vylouceni
            _VYLOUCENI = vylouceni.Index()
        if any(n["verdikt"] == "VYLOUCIT" for n in _VYLOUCENI.najdi(lang, author, title)):
            return True
        lang = lang.lower()
        key = dedup_key(author, title)
        if key in self.by_lang_work.get(lang, set()):
            return True
        # Zkontrolovat i částečnou shodu delšího názvu se stejným příjmením
        sur, ct = key
        if sur and len(ct) >= 5:
            for ex_sur, ex_ct in self.by_lang_work.get(lang, set()):
                if ex_sur == sur and (ex_ct == ct or (len(ex_ct) >= 5 and (ct in ex_ct or ex_ct in ct))):
                    return True
        return False

    def get_cross_lang_overlap(self, lang: str, author: str) -> list[str]:
        """Vrátí seznam jiných jazyků/zdrojů, kde již autora prodáváme."""
        sur = extract_surname(author)
        if not sur or len(sur) < 3:
            return []
        hits = self.author_overlap.get(sur, set())
        return sorted(h for h in hits if not h.startswith(f"{lang.lower()}:"))


# =============================================================================
# Zdroj 1: Project Gutenberg (`pg_catalog.csv`)
# =============================================================================


def discover_from_gutenberg(target_langs: set[str]) -> list[dict[str, Any]]:
    """Načte a PD-ověří kandidáty z lokálního `pg_catalog.csv`."""
    if not PG_CATALOG_CSV.exists():
        print(f"Upozornění: PG katalog nenalezen ({PG_CATALOG_CSV})", file=sys.stderr)
        return []

    pg_lang_map = {"de": "de", "pt": "pt", "da": "da", "nl": "nl", "es": "es", "sv": "sv", "no": "nb", "nb": "nb"}
    out: list[dict[str, Any]] = []

    with PG_CATALOG_CSV.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if (row.get("Type") or "").strip() != "Text":
                continue
            raw_lang = (row.get("Language") or "").strip().lower()
            # Některé PG záznamy mají více jazyků oddělených středníkem – vyžadujeme jednojazyčné
            if raw_lang not in pg_lang_map:
                continue
            trh = pg_lang_map[raw_lang]
            if trh not in target_langs:
                continue

            title = re.sub(r"\s+", " ", (row.get("Title") or "").replace("\r", " ").replace("\n", " ")).strip()
            # Očistit typické Gutenberg ediční přílepky ("Terceira Edição", "Quinta edição", tečka na konci)
            title = re.sub(
                r"\s+(?:Primeira|Segunda|Terceira|Quarta|Quinta|Sexta|Sétima|Oitava)\s+[Ee]diç[ãa]o\b\.?$",
                "",
                title,
            ).strip()
            title = re.sub(r"\.$", "", title).strip()
            subjects = row.get("Subjects") or ""
            if is_junk_work(title, subjects):
                continue

            authors_raw = (row.get("Authors") or "").strip()
            if not authors_raw:
                continue
            # Vyřadit sešitové brakové série (např. Kurt Matull / Lord Lister v NL)
            if "matull" in authors_raw.lower() or "blankensee" in authors_raw.lower():
                continue

            # Zjistit úmrtí autora z PG pole nebo z kurátorovaného seznamu
            birth, death = parse_pg_years(authors_raw)
            kanon_hit = lookup_kanon_author(authors_raw)
            if kanon_hit:
                author_name, k_birth, k_death, k_trh = kanon_hit
                birth = birth or k_birth
                death = max(death, k_death) if death is not None else k_death
                is_native_kanon = (k_trh == trh)
            else:
                author_name = format_author_display(authors_raw)
                is_native_kanon = False

            # Přísná PD kontrola: bez ověřeného roku úmrtí <= 1955 nepustíme dál
            if death is None or death > MAX_DEATH_YEAR:
                continue

            # Odhad žánru ze Subjects
            subj_l = subjects.lower()
            if "drama" in subj_l or "plays" in subj_l:
                genre = "drama"
            elif "poetry" in subj_l:
                genre = "lyrik"
            elif "fairy tales" in subj_l or "folklore" in subj_l:
                genre = "eventyr"
            elif "short stories" in subj_l:
                genre = "noveller"
            elif "fiction" in subj_l:
                genre = "roman"
            else:
                genre = "neznamy"

            pg_id = (row.get("Text#") or "").strip()
            # Prioritní skóre: kanonický domácí autor > ostatní ověření PD autoři
            priority = 80 if is_native_kanon else 45
            if genre in ("roman", "drama", "noveller", "eventyr"):
                priority += 10

            out.append({
                "trh": trh,
                "author": author_name,
                "author_birth": birth,
                "author_death": death,
                "title": title,
                "pub_year": None,
                "genre": genre,
                "sources": ["gutenberg"],
                "pg_id": pg_id,
                "runeberg_url": None,
                "priority": priority,
            })

    return out


# =============================================================================
# Zdroj 2: Project Runeberg (`https://runeberg.org/katalog.html`)
# =============================================================================


def fetch_url_text(url: str, timeout: int = 25) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    for enc in ("utf-8", "iso-8859-1", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def load_runeberg_html(offline: bool = False, refresh_cache: bool = False) -> str | None:
    """Načte HTML katalogu Project Runeberg (z keše nebo ze sítě)."""
    if RUNEBERG_CACHE_HTML.exists() and not refresh_cache:
        return RUNEBERG_CACHE_HTML.read_text(encoding="utf-8", errors="replace")
    if offline:
        return None
    try:
        print(f"Stahuji katalog Project Runeberg ({RUNEBERG_KATALOG_URL})...", file=sys.stderr)
        text = fetch_url_text(RUNEBERG_KATALOG_URL, timeout=30)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        RUNEBERG_CACHE_HTML.write_text(text, encoding="utf-8")
        return text
    except Exception as exc:
        print(f"Upozornění: nepodařilo se stáhnout Runeberg katalog ({exc})", file=sys.stderr)
        return None


def load_runeberg_author_cache() -> dict[str, dict[str, Any]]:
    if RUNEBERG_AUTHORS_CACHE.exists():
        try:
            return json.loads(RUNEBERG_AUTHORS_CACHE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_runeberg_author_cache(cache: dict[str, dict[str, Any]]) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    RUNEBERG_AUTHORS_CACHE.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def fetch_runeberg_author_years(
    author_slug: str,
    cache: dict[str, dict[str, Any]],
    offline: bool = False,
) -> tuple[int | None, int | None]:
    """Zjistí rok narození a úmrtí autora z jeho stránky na runeberg.org/authors/."""
    if author_slug in cache:
        rec = cache[author_slug]
        return (rec.get("birth"), rec.get("death"))
    if offline:
        return (None, None)
    url = f"https://runeberg.org/authors/{author_slug}"
    try:
        time.sleep(RUNEBERG_PAUSE_SEC)
        page = fetch_url_text(url, timeout=15)
        m_born = re.search(r"search\.pl\?born=(\d{4})", page)
        m_dead = re.search(r"search\.pl\?dead=(\d{4})", page)
        birth = int(m_born.group(1)) if m_born else None
        death = int(m_dead.group(1)) if m_dead else None
        cache[author_slug] = {"birth": birth, "death": death}
        return (birth, death)
    except Exception:
        cache[author_slug] = {"birth": None, "death": None}
        return (None, None)


def discover_from_runeberg(
    target_langs: set[str],
    offline: bool = False,
    refresh_cache: bool = False,
    max_author_lookups: int = 80,
) -> list[dict[str, Any]]:
    """Parsuje `runeberg.org/katalog.html` a vrací PD-ověřené severské knihy."""
    page = load_runeberg_html(offline=offline, refresh_cache=refresh_cache)
    if not page:
        return []

    flag_map = {"dk": "da", "se": "sv", "no": "nb"}
    row_re = re.compile(r'<tr bgcolor="#(?:E8E8E8|FFFFFF)">(.*?)</tr>', re.S)
    book_icon_re = re.compile(r'alt="Book"', re.I)
    flag_re = re.compile(r'/img/icons/flags/([a-z]{2})\.gif', re.I)
    work_re = re.compile(r'<a href="(/[a-z0-9_-]+/)">([^<]+)</a>', re.I)
    author_re = re.compile(r'<a href="/authors/([^"]+)">([^<]+)</a>', re.I)
    year_re = re.compile(r'<td valign=top>(\d{4})(?:-\d{4})?</td>')

    author_cache = load_runeberg_author_cache()
    author_cache_dirty = False
    lookups_done = 0

    out: list[dict[str, Any]] = []
    deferred_unknown: list[dict[str, Any]] = []

    for m in row_re.finditer(page):
        row_html = m.group(1)
        if not book_icon_re.search(row_html):
            continue
        mf = flag_re.search(row_html)
        if not mf:
            continue
        trh = flag_map.get(mf.group(1).lower())
        if not trh or trh not in target_langs:
            continue

        mw = work_re.search(row_html)
        ma = author_re.search(row_html)
        if not mw or not ma:
            continue

        work_path = mw.group(1).strip()
        title = html.unescape(mw.group(2)).replace("\xa0", " ").strip()
        title = re.sub(r"\s*\.\.\.\s*$", "", title).strip()
        author_slug = ma.group(1).strip()
        raw_author = html.unescape(ma.group(2)).strip()

        if is_junk_work(title):
            continue

        my = year_re.search(row_html)
        pub_year = int(my.group(1)) if my else None
        # Vynechat knihy vydané po roce 1955 (s vysokou pravděpodobností nejsou PD)
        if pub_year and pub_year > MAX_DEATH_YEAR:
            continue

        kanon_hit = lookup_kanon_author(raw_author)
        if kanon_hit:
            author_name, birth, death, k_trh = kanon_hit
            priority = 85 if k_trh == trh else 60
            out.append({
                "trh": trh,
                "author": author_name,
                "author_birth": birth,
                "author_death": death,
                "title": title,
                "pub_year": pub_year,
                "genre": "roman",
                "sources": ["runeberg"],
                "pg_id": None,
                "runeberg_url": f"https://runeberg.org{work_path}",
                "priority": priority,
            })
        elif pub_year and pub_year <= 1925:
            # Slibní starší autoři pro volitelné ověření úmrtí z Runeberg author stránky
            deferred_unknown.append({
                "trh": trh,
                "raw_author": raw_author,
                "author_slug": author_slug,
                "title": title,
                "pub_year": pub_year,
                "work_path": work_path,
            })

    # Ověřit rok úmrtí u části neznámých autorů (zejména pro trhy s menším počtem PG děl, např. da/nb)
    by_trh_count = {t: sum(1 for x in out if x["trh"] == t) for t in target_langs}
    # Upřednostnit trhy, které mají méně kandidátů
    deferred_unknown.sort(key=lambda x: (by_trh_count.get(x["trh"], 0), x["pub_year"] or 9999))

    for item in deferred_unknown:
        slug = item["author_slug"]
        if slug not in author_cache:
            if offline or lookups_done >= max_author_lookups:
                continue
            lookups_done += 1
            author_cache_dirty = True
        birth, death = fetch_runeberg_author_years(slug, author_cache, offline=offline)
        if death is None or death > MAX_DEATH_YEAR:
            continue
        out.append({
            "trh": item["trh"],
            "author": format_author_display(item["raw_author"]),
            "author_birth": birth,
            "author_death": death,
            "title": item["title"],
            "pub_year": item["pub_year"],
            "genre": "roman",
            "sources": ["runeberg"],
            "pg_id": None,
            "runeberg_url": f"https://runeberg.org{item['work_path']}",
            "priority": 50,
        })

    if author_cache_dirty:
        save_runeberg_author_cache(author_cache)

    return out


# =============================================================================
# Zdroj 3: Kurátorovaný kánon severských klasiků
# =============================================================================


def discover_from_kanon(target_langs: set[str]) -> list[dict[str, Any]]:
    """Vrátí kurátorovaný seznam klíčových severských klasiků (úmrtí <= 1955)."""
    out: list[dict[str, Any]] = []
    for trh in sorted(target_langs):
        for rank, (author, title, pub_year, genre) in enumerate(KANON_DILA.get(trh, []), start=1):
            birth, death, _ = KANON_AUTORI[author]
            assert death <= MAX_DEATH_YEAR, f"Autor {author} zemřel {death} > {MAX_DEATH_YEAR}"
            out.append({
                "trh": trh,
                "author": author,
                "author_birth": birth,
                "author_death": death,
                "title": title,
                "pub_year": pub_year,
                "genre": genre,
                "sources": ["kanon"],
                "pg_id": None,
                "runeberg_url": None,
                "priority": 120 - min(rank, 30) * 0.5,
            })
    return out


# =============================================================================
# Ukládání a načítání katalogu (idempotentní)
# =============================================================================

TSV_COLUMNS = [
    "vendor_id",
    "trh",
    "slug",
    "author",
    "author_death",
    "title",
    "pub_year",
    "genre",
    "sources",
    "pg_id",
    "runeberg_url",
    "cross_lang_overlap",
    "status",
    "free_count",
    "paid_count",
    "min_paid",
    "median_paid",
    "price_tier",
    "price_local",
    "currency",
]


def load_existing_katalog() -> list[dict[str, Any]]:
    if not KATALOG_JSON.exists():
        return []
    try:
        data = json.loads(KATALOG_JSON.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_katalog(entries: list[dict[str, Any]], meta: dict[str, Any] | None = None) -> None:
    """Uloží `data/katalog.json`, `data/katalog.tsv` a volitelně `data/katalog_meta.json`."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # Seřadit stabilně podle trhu a vendor_id
    entries_sorted = sorted(entries, key=lambda e: (e.get("trh", ""), e.get("vendor_id", "")))
    KATALOG_JSON.write_text(
        json.dumps(entries_sorted, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    with KATALOG_TSV.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=TSV_COLUMNS, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        for e in entries_sorted:
            row = dict(e)
            row["sources"] = ",".join(e.get("sources") or [])
            row["cross_lang_overlap"] = ",".join(e.get("cross_lang_overlap") or [])
            writer.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in TSV_COLUMNS})

    if meta is not None:
        KATALOG_META_JSON.write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


def next_vendor_num(existing_entries: list[dict[str, Any]], prefix: str, code: str) -> int:
    """Najde další volné pořadové číslo pro `NP_DA_0001`."""
    pat = re.compile(rf"^{re.escape(prefix)}_{re.escape(code)}_(\d+)$")
    max_n = 0
    for e in existing_entries:
        m = pat.match(e.get("vendor_id") or "")
        if m:
            max_n = max(max_n, int(m.group(1)))
    return max_n + 1


# =============================================================================
# Subcommand: discover
# =============================================================================


def cmd_discover(args: argparse.Namespace) -> int:
    cfg = load_trhy()
    trhy_cfg = cfg["trhy"]
    vendor_prefix = cfg["ucet"]["vendor_prefix"]

    target_langs = [t.lower() for t in args.trhy]
    for t in target_langs:
        if t not in trhy_cfg:
            sys.exit(f"Neznámý trh '{t}'. Povolené: {', '.join(trhy_cfg.keys())}")
    target_set = set(target_langs)

    # 1. Načíst deduplační index celého workspace
    dedup_idx = WorkspaceDedupIndex()
    dedup_idx.load_all()

    # 2. Načíst existující katalog pro idempotenci (zachovat vendor_id a výsledky konkurence)
    existing = load_existing_katalog()
    existing_by_key: dict[tuple[str, str, str], dict[str, Any]] = {}
    used_slugs: dict[str, set[str]] = {}
    for e in existing:
        t = e["trh"]
        k = (t, *dedup_key(e["author"], e["title"]))
        existing_by_key[k] = e
        used_slugs.setdefault(t, set()).add(e["slug"])

    # 3. Shromáždit kandidáty ze všech 3 zdrojů
    raw_candidates: list[dict[str, Any]] = []
    raw_candidates.extend(discover_from_kanon(target_set))
    raw_candidates.extend(discover_from_gutenberg(target_set))
    if not args.no_runeberg:
        raw_candidates.extend(
            discover_from_runeberg(
                target_set,
                offline=args.offline,
                refresh_cache=args.refresh_cache,
                max_author_lookups=args.max_runeberg_lookups,
            )
        )

    # 4. Sloučit duplicitní kandidáty mezi zdroji (např. kanon + gutenberg + runeberg)
    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    dedup_stats: dict[str, dict[str, int]] = {
        t: {"raw": 0, "workspace_dup": 0, "pd_rejected": 0, "merged_unique": 0, "selected": 0}
        for t in target_langs
    }

    for cand in raw_candidates:
        t = cand["trh"]
        dedup_stats[t]["raw"] += 1

        # Finální pojistka PD
        if cand.get("author_death") is None or cand["author_death"] > MAX_DEATH_YEAR:
            dedup_stats[t]["pd_rejected"] += 1
            continue

        # Přísná deduplikace proti existujícím katalogům ve stejném jazyce
        if dedup_idx.is_same_lang_duplicate(t, cand["author"], cand["title"]):
            dedup_stats[t]["workspace_dup"] += 1
            continue

        k = (t, *dedup_key(cand["author"], cand["title"]))
        if k not in merged:
            merged[k] = dict(cand)
        else:
            prev = merged[k]
            # Sloučit zdroje a obohatit o pg_id / runeberg_url / pub_year
            for s in cand["sources"]:
                if s not in prev["sources"]:
                    prev["sources"].append(s)
            if cand.get("pg_id") and not prev.get("pg_id"):
                prev["pg_id"] = cand["pg_id"]
            if cand.get("runeberg_url") and not prev.get("runeberg_url"):
                prev["runeberg_url"] = cand["runeberg_url"]
            if cand.get("pub_year") and not prev.get("pub_year"):
                prev["pub_year"] = cand["pub_year"]
            # Upřednostnit prioritu a přesnější název z kánonu
            if cand["priority"] > prev["priority"]:
                prev["title"] = cand["title"]
                prev["author"] = cand["author"]
                prev["genre"] = cand["genre"]
                prev["priority"] = cand["priority"]
            # Bonus za dostupnost zdroje textu (PG / Runeberg)
            if prev.get("pg_id") or prev.get("runeberg_url"):
                prev["priority"] = max(prev["priority"], prev["priority"] + 5)

    # 5. Pro každý trh seřadit a vybrat top `--cil` děl (se zachováním existujících položek)
    final_entries: list[dict[str, Any]] = [e for e in existing if e["trh"] not in target_set]
    next_nums = {
        t: next_vendor_num(existing, vendor_prefix, trhy_cfg[t]["vendor_code"])
        for t in target_langs
    }

    for t in target_langs:
        market_cands = [v for (mt, _, _), v in merged.items() if mt == t]
        dedup_stats[t]["merged_unique"] = len(market_cands)

        # Bonus, pokud má dílo přímý zdroj textu (PG nebo Runeberg)
        def sort_key(item: dict[str, Any]) -> tuple[int, float, str, str]:
            has_text = 1 if (item.get("pg_id") or item.get("runeberg_url")) else 0
            in_existing = 1 if (t, *dedup_key(item["author"], item["title"])) in existing_by_key else 0
            return (-in_existing, -(item["priority"] + has_text * 8), item["author"], item["title"])

        market_cands.sort(key=sort_key)

        # Zachovat všechny dříve přidané knihy pro tento trh + doplnit do `--cil`
        kept_keys: set[tuple[str, str, str]] = set()
        market_selected: list[dict[str, Any]] = []

        # Nejprve zachovat existující položky pro tento trh (idempotence!)
        for e in existing:
            if e["trh"] != t:
                continue
            k = (t, *dedup_key(e["author"], e["title"]))
            # Aktualizovat jen případné nově nalezené pg_id / runeberg_url / overlap
            if k in merged:
                m_item = merged[k]
                if m_item.get("pg_id") and not e.get("pg_id"):
                    e["pg_id"] = m_item["pg_id"]
                if m_item.get("runeberg_url") and not e.get("runeberg_url"):
                    e["runeberg_url"] = m_item["runeberg_url"]
                for s in m_item["sources"]:
                    if s not in (e.get("sources") or []):
                        e.setdefault("sources", []).append(s)
            e["cross_lang_overlap"] = dedup_idx.get_cross_lang_overlap(t, e["author"])
            market_selected.append(e)
            kept_keys.add(k)

        # Doplnit novými kandidáty až do `--cil`
        currency = trhy_cfg[t]["currency"]
        vcode = trhy_cfg[t]["vendor_code"]
        slug_set = used_slugs.setdefault(t, set())

        for cand in market_cands:
            if len(market_selected) >= args.cil:
                break
            k = (t, *dedup_key(cand["author"], cand["title"]))
            if k in kept_keys:
                continue

            # Přidělit unikátní vendor_id a slug
            vid = f"{vendor_prefix}_{vcode}_{next_nums[t]:04d}"
            while vid in dedup_idx.existing_vendor_ids:
                next_nums[t] += 1
                vid = f"{vendor_prefix}_{vcode}_{next_nums[t]:04d}"
            next_nums[t] += 1

            base_slug = make_slug(cand["author"], cand["title"])
            slug = base_slug
            suffix = 2
            while slug in slug_set:
                slug = f"{base_slug}-{suffix}"
                suffix += 1
            slug_set.add(slug)

            entry = {
                "vendor_id": vid,
                "trh": t,
                "slug": slug,
                "author": cand["author"],
                "author_birth": cand.get("author_birth"),
                "author_death": cand["author_death"],
                "title": cand["title"],
                "pub_year": cand.get("pub_year"),
                "genre": cand.get("genre") or "neznamy",
                "estimated_words": GENRE_ESTIMATED_WORDS.get(cand.get("genre") or "neznamy", 40000),
                "sources": cand["sources"],
                "pg_id": cand.get("pg_id"),
                "runeberg_url": cand.get("runeberg_url"),
                "cross_lang_overlap": dedup_idx.get_cross_lang_overlap(t, cand["author"]),
                "status": "CEKA",
                "free_count": None,
                "paid_count": None,
                "min_paid": None,
                "median_paid": None,
                "price_tier": None,
                "price_local": None,
                "currency": currency,
            }
            market_selected.append(entry)
            kept_keys.add(k)

        dedup_stats[t]["selected"] = len(market_selected)
        final_entries.extend(market_selected)

    meta = {
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "max_death_year": MAX_DEATH_YEAR,
        "workspace_sources": dedup_idx.sources_loaded,
        "dedup_stats": dedup_stats,
    }
    save_katalog(final_entries, meta=meta)

    print(f"Katalog uložen: {KATALOG_JSON} ({len(final_entries)} knih celkem)")
    print(f"TSV export:     {KATALOG_TSV}")
    for t in target_langs:
        st = dedup_stats[t]
        print(
            f"  [{t}] vybráno: {st['selected']:>3} | unikátních kandidátů: {st['merged_unique']:>4} "
            f"| vyřazeno duplicit: {st['workspace_dup']:>3} | raw: {st['raw']:>4}"
        )
    return 0


# =============================================================================
# Subcommand: konkurence (iTunes Search API + doporučení cen)
# =============================================================================


def query_itunes_ebooks(term: str, country: str, limit: int = 50) -> list[dict[str, Any]] | None:
    """Dotaz na veřejné iTunes Search API s exponenciálním backoffem při 403/429.

    Vrací `None`, pokud dotaz selhal i po opakování (rate limit / síť) — volající
    takový výsledek NESMÍ uložit do keše jako OK!
    """
    url = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": term, "country": country, "media": "ebook", "limit": limit}
    )
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    retry_waits = (60, 120, 180)
    for attempt in range(len(retry_waits) + 1):
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                return payload.get("results", [])
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429, 503):
                if attempt >= len(retry_waits):
                    return None
                wait = retry_waits[attempt]
                print(f"  HTTP {exc.code} pro '{term}' ({country}), čekám {wait}s...", file=sys.stderr, flush=True)
                time.sleep(wait)
            else:
                print(f"  HTTP {exc.code} pro '{term}' ({country})", file=sys.stderr, flush=True)
                return None
        except Exception as exc:
            if attempt >= len(retry_waits):
                return None
            wait = 10 * (attempt + 1)
            print(f"  chyba '{exc}' pro '{term}' ({country}), čekám {wait}s...", file=sys.stderr, flush=True)
            time.sleep(wait)
    return None


def is_result_in_language(trh: str, item: dict[str, Any]) -> bool:
    """Ověří, zda nalezená e-kniha v Apple Books odpovídá cílovému jazyku."""
    title = item.get("trackName") or ""
    desc = re.sub(r"<[^>]+>", " ", item.get("description") or "")
    text = f"{title} {desc}"

    if trh not in LANG_WORDS:  # hu/ro/fi: bez slovníku, ber vše (konzervativně = víc konkurence)
        return True
    # Pokud popis jasně dominuje cizí jazyk, vyřadit
    target_hits = len(LANG_WORDS[trh].findall(text))
    for flang, fre in FOREIGN_STRONG_WORDS.items():
        if flang == trh:
            continue
        fhits = len(fre.findall(text))
        if fhits >= 4 and fhits > target_hits * 1.5:
            return False

    if trh == "de":
        de_chars = len(re.findall(r"[äöüßÄÖÜ]", text))
        if target_hits >= 2 or de_chars >= 1:
            return True
        return len(desc.strip()) < 25

    if trh == "pt":
        pt_chars = len(re.findall(r"[ãõçáéíóúâêôÃÕÇÁÉÍÓÚÂÊÔ]", text))
        if target_hits >= 2 or pt_chars >= 2:
            return True
        return len(desc.strip()) < 25

    if trh == "nl":
        if target_hits >= 2:
            return True
        return len(desc.strip()) < 25

    if trh == "es":
        pt_only = len(re.findall(r"[ãõçÃÕÇ]", text))
        es_only = len(re.findall(r"[ñ¿¡Ñ]", text))
        if pt_only >= 2 and es_only == 0:
            return False
        es_chars = len(re.findall(r"[ñ¿¡áéíóúÑÁÉÍÓÚ]", text))
        if target_hits >= 2 or es_chars >= 2:
            return True
        return len(desc.strip()) < 25

    if trh in ("et", "sl", "lt"):
        znaky = {"et": r"[õäöüÕÄÖÜ]", "sl": r"[čšžČŠŽ]", "lt": r"[ąčęėįšųūžĄČĘĖĮŠŲŪŽ]"}[trh]
        en_hits = len(FOREIGN_STRONG_WORDS["en"].findall(text))
        z = len(re.findall(znaky, text))
        if target_hits >= 3 and target_hits >= en_hits:
            return True
        if z >= 2 and en_hits < 4:
            return True
        return len(desc.strip()) < 25 and z >= 1

    if trh == "ca":
        # katalánské vydání v ES obchodě: „l·l“, slova katalánštiny; španělské ñ/¿/¡ a slova = jiné vydání
        es_hits = len(FOREIGN_STRONG_WORDS["es"].findall(text)) if "es" in FOREIGN_STRONG_WORDS else 0
        es_only = len(re.findall(r"[ñ¿¡Ñ]", text))
        if "·" in text and es_only == 0:
            return True
        if target_hits >= 3 and target_hits > es_hits:
            return True
        if es_only >= 1 or es_hits > target_hits:
            return False
        return len(desc.strip()) < 25

    if trh == "sv":
        # Švédština má ä/ö, nikoli dánsko-norské æ/ø
        ae_oe = len(re.findall(r"[æøÆØ]", text))
        a_o_sv = len(re.findall(r"[äöÄÖ]", text))
        if ae_oe >= 2 and a_o_sv == 0:
            return False
        if target_hits >= 2 or a_o_sv >= 2:
            return True
        return len(desc.strip()) < 25  # krátký/prázdný popis u přesné shody názvu

    if trh in ("da", "nb"):
        # Švédská edice v DK/NO obchodě (silné ä/ö bez æ/ø)
        ae_oe = len(re.findall(r"[æøÆØ]", text))
        a_o_sv = len(re.findall(r"[äöÄÖ]", text))
        if a_o_sv >= 3 and ae_oe == 0:
            return False
        if target_hits >= 2 or ae_oe >= 1:
            return True
        return len(desc.strip()) < 25

    return True


def match_competitor(entry: dict[str, Any], result: dict[str, Any]) -> str | None:
    """Vrátí 'presne', 'podobne' nebo None, pokud výsledek není konkurence stejného díla."""
    artist_norm = norm(result.get("artistName") or "")
    track_raw = result.get("trackName") or ""
    track_norm = norm(track_raw)

    # Vyřadit vlastní tituly a rozbory/shrnutí
    if any(v in artist_norm for v in VLASTNI_VYDAVATELE):
        return None
    if any(bad in track_norm for bad in NE_KNIHA_SLOVA):
        return None

    # Shoda příjmení autora
    surname = extract_surname(entry["author"])
    if not surname or surname[:4] not in artist_norm:
        return None

    # Shoda jazyka
    if not is_result_in_language(entry["trh"], result):
        return None

    # Shoda názvu díla
    our_core = norm_core_title(entry["title"])
    res_core = norm_core_title(track_raw)
    if not our_core:
        return None
    if track_norm == our_core or res_core == our_core:
        return "presne"
    if len(our_core) >= 4 and re.search(rf"\b{re.escape(our_core)}\b", track_norm):
        return "podobne"
    return None


def default_tier_by_words(market_cfg: dict[str, Any], words: int) -> int:
    """Výchozí cenová úroveň podle délky díla z `trhy.toml`."""
    tbw = market_cfg["tiers_by_words"]
    if words <= 5000:
        return int(tbw["do_5000"])
    if words <= 25000:
        return int(tbw["do_25000"])
    if words <= 60000:
        return int(tbw["do_60000"])
    if words <= 110000:
        return int(tbw["do_110000"])
    return int(tbw["vic"])


def recommend_price(
    market_cfg: dict[str, Any],
    free_count: int,
    min_paid: float | None,
    median_paid: float | None,
    estimated_words: int,
) -> tuple[int | None, float | None]:
    """Vypočítá doporučený `(price_tier, price_local)` dle `trhy.toml` a konkurence.

    Pravidlo (shodné s `ceny.py` / `ceny_lp.py` + minimální cenové dno pro redakční edici):
      - Pokud existuje bezplatná konkurence (`free_count > 0`) -> `(None, None)`.
      - Základ (strop) = `default_tier_by_words(market_cfg, estimated_words)`.
      - Dno = `market_cfg.get("min_tier", 1)`.
      - Pokud existuje placená konkurence: o 1 cenovou úroveň níž než nejlevnější cizí
        konkurent, nikdy nad strop (`base`), nikdy pod dno (`min_tier`).
      - Bez placené konkurence: `max(min_tier, base)`.
    """
    if free_count > 0:
        return (None, None)

    tiers: list[tuple[int, float]] = sorted(
        ((int(k), float(v)) for k, v in market_cfg["price_tiers"].items()),
        key=lambda kv: kv[0],
    )
    tier_map = dict(tiers)
    max_tier = tiers[-1][0]
    min_tier = max(1, min(int(market_cfg.get("min_tier", 1)), max_tier))

    base_t = default_tier_by_words(market_cfg, estimated_words)
    base_t = min(max(base_t, min_tier), max_tier)

    if min_paid is not None and min_paid > 0:
        # Největší tier, jehož cena je ostře pod min_paid
        pod = max((t_num for t_num, t_price in tiers if t_price < min_paid), default=1)
        chosen = min(pod, base_t)
        chosen = max(min_tier, chosen)
        return (chosen, tier_map[chosen])

    return (base_t, tier_map[base_t])


def load_konkurence_cache() -> dict[str, Any]:
    if not KONKURENCE_JSON.exists():
        return {}
    try:
        data = json.loads(KONKURENCE_JSON.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_konkurence_cache(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    KONKURENCE_JSON.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _evaluate_entry_against_results(
    entry: dict[str, Any],
    results: list[dict[str, Any]],
    m_cfg: dict[str, Any],
    country: str,
    query_label: str,
    konk_cache: dict[str, Any],
    checked_now: int,
) -> tuple[int, dict[str, Any]]:
    """Vyhodnotí konkurenci pro jedno dílo proti seznamu výsledků z iTunes a zapíše do keše."""
    vid = entry["vendor_id"]
    matched: list[dict[str, Any]] = []
    free_count = 0
    paid_prices: list[float] = []

    for r in results:
        mtype = match_competitor(entry, r)
        if not mtype:
            continue
        price = r.get("price")
        if price is None:
            continue
        price_f = float(price)
        if price_f <= 0.0:
            free_count += 1
        else:
            paid_prices.append(price_f)
        matched.append({
            "track_id": r.get("trackId"),
            "title": r.get("trackName"),
            "author": r.get("artistName"),
            "price": price_f,
            "currency": r.get("currency") or m_cfg["currency"],
            "match": mtype,
        })

    min_paid = round(min(paid_prices), 2) if paid_prices else None
    median_paid = round(float(statistics.median(paid_prices)), 2) if paid_prices else None
    status = "ZDARMA_VYNECHAT" if free_count > 0 else "OK"
    tier, local_price = recommend_price(
        m_cfg,
        free_count=free_count,
        min_paid=min_paid,
        median_paid=median_paid,
        estimated_words=int(entry.get("estimated_words") or 40000),
    )

    rec = {
        "vendor_id": vid,
        "trh": entry["trh"],
        "country": country,
        "query": query_label,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "free_count": free_count,
        "paid_count": len(paid_prices),
        "min_paid": min_paid,
        "median_paid": median_paid,
        "status": status,
        "price_tier": tier,
        "price_local": local_price,
        "currency": m_cfg["currency"],
        "competitors": matched[:15],
    }
    konk_cache[vid] = rec

    entry["free_count"] = free_count
    entry["paid_count"] = len(paid_prices)
    entry["min_paid"] = min_paid
    entry["median_paid"] = median_paid
    entry["status"] = status
    entry["price_tier"] = tier
    entry["price_local"] = local_price

    checked_now += 1
    price_str = f"T{tier} ({local_price:g} {m_cfg['currency']})" if tier else "-"
    print(
        f"[{checked_now:>3}] {vid} | {entry['author']} – {entry['title'][:38]:<38} "
        f"| free={free_count} paid={len(paid_prices)} min={min_paid} -> {status} {price_str}",
        flush=True,
    )
    return checked_now, rec


def _clean_book_query(entry: dict[str, Any]) -> str:
    core_q = re.split(r"[:(;,]", entry["title"])[0].strip()
    core_q = " ".join(core_q.split()[:6]) or entry["title"]
    return f"{core_q} {extract_surname(entry['author'])}".strip()


def cmd_konkurence(args: argparse.Namespace) -> int:
    cfg = load_trhy()
    trhy_cfg = cfg["trhy"]
    entries = load_existing_katalog()
    if not entries:
        sys.exit(f"Katalog je prázdný ({KATALOG_JSON}). Spusťte nejprve: python3 katalog.py discover")

    if args.trh and args.trh not in trhy_cfg:
        sys.exit(f"Neznámý trh '{args.trh}'. Povolené: {', '.join(trhy_cfg.keys())}")

    konk_cache = load_konkurence_cache()
    checked_now = 0
    consec_errors = 0

    def _reached_max_ok() -> bool:
        if getattr(args, "max_ok", None) and args.trh:
            ok_so_far = sum(1 for e in entries if e["trh"] == args.trh and e.get("status") == "OK")
            if ok_so_far >= args.max_ok:
                print(f"Dosažen cíl --max-ok={args.max_ok} pro trh {args.trh} ({ok_so_far} OK).", flush=True)
                return True
        return False

    # 1. Nejprve synchronizovat všechny již ověřené položky z keše do katalogu
    for entry in entries:
        if args.trh and entry["trh"] != args.trh:
            continue
        vid = entry["vendor_id"]
        if vid in konk_cache and not args.force:
            rec = konk_cache[vid]
            entry["free_count"] = rec["free_count"]
            entry["paid_count"] = rec["paid_count"]
            entry["min_paid"] = rec["min_paid"]
            entry["median_paid"] = rec["median_paid"]
            entry["status"] = rec["status"]
            entry["price_tier"] = rec["price_tier"]
            entry["price_local"] = rec["price_local"]

    if _reached_max_ok():
        save_katalog(entries)
        return 0

    # 2. Vybrat čekající stažitelné položky
    if args.trh:
        pending = [
            e for e in entries
            if e["trh"] == args.trh
            and (args.force or e["vendor_id"] not in konk_cache)
            and (e.get("pg_id") or e.get("runeberg_url") or getattr(args, "i_bez_zdroje", False))
            and e.get("status") in ("CEKA", None)  # VYLOUCENO / KONTROLA_VYLOUCENI se neověřují (vylouceni.py)
        ]
        # Seskupit podle autora a seřadit od autorů s nejvíce knihami (1 dotaz limit=200 ověří až 25 knih)
        by_author: dict[str, list[dict[str, Any]]] = {}
        for e in pending:
            by_author.setdefault(e["author"], []).append(e)
        author_groups = sorted(by_author.items(), key=lambda kv: -len(kv[1]))
        for _, grp in author_groups:
            grp.sort(key=lambda e: 0 if e.get("pg_id") else 1)

        m_cfg = trhy_cfg[args.trh]
        country = m_cfg["country"]
        stop_all = False

        for author, grp in author_groups:
            if stop_all or _reached_max_ok():
                break
            if args.limit is not None and checked_now >= args.limit:
                break

            if len(grp) >= 2:
                clean_author = re.sub(r"[?]", "", author).split(",")[0].strip()
                author_results = query_itunes_ebooks(clean_author, country, limit=200)
                time.sleep(ITUNES_PAUSE_SEC)
                if author_results is None:
                    print(
                        f"  [SKIP-ERR-AUTHOR] {author} ({len(grp)} knih) — iTunes API selhalo.",
                        file=sys.stderr,
                        flush=True,
                    )
                    consec_errors += 1
                    if consec_errors >= 3:
                        print("  [STOP] 3 chyby iTunes API po sobě, přerušuji běh (uložený postup zachován).", file=sys.stderr, flush=True)
                        break
                    continue
                consec_errors = 0
                exhaustive = len(author_results) < 190
                print(
                    f"[AUTHOR-BATCH] {author} ({len(grp)} knih) -> {len(author_results)} výsledků z iTunes"
                    f" ({'úplný' if exhaustive else 'limit 200 -> fallback pro free=0'})",
                    flush=True,
                )

                for entry in grp:
                    if args.limit is not None and checked_now >= args.limit:
                        stop_all = True
                        break
                    if _reached_max_ok():
                        stop_all = True
                        break

                    if exhaustive:
                        checked_now, _ = _evaluate_entry_against_results(
                            entry, author_results, m_cfg, country, f"author:{clean_author}", konk_cache, checked_now
                        )
                    else:
                        # Nejprve zkontrolovat, zda v 200 výsledcích už není bezplatná konkurence
                        has_free = any(
                            match_competitor(entry, r) and r.get("price") is not None and float(r["price"]) <= 0.0
                            for r in author_results
                        )
                        if has_free:
                            checked_now, _ = _evaluate_entry_against_results(
                                entry, author_results, m_cfg, country, f"author:{clean_author}", konk_cache, checked_now
                            )
                        else:
                            term = _clean_book_query(entry)
                            results = query_itunes_ebooks(term, country, limit=50)
                            time.sleep(ITUNES_PAUSE_SEC)
                            if results is None:
                                print(f"  [SKIP-ERR] {entry['vendor_id']} ({entry['title'][:40]}) — iTunes API selhalo.", file=sys.stderr, flush=True)
                                consec_errors += 1
                                if consec_errors >= 3:
                                    print("  [STOP] 3 chyby iTunes API po sobě, přerušuji běh (uložený postup zachován).", file=sys.stderr, flush=True)
                                    stop_all = True
                                    break
                                continue
                            consec_errors = 0
                            checked_now, _ = _evaluate_entry_against_results(
                                entry, results, m_cfg, country, term, konk_cache, checked_now
                            )

                save_konkurence_cache(konk_cache)
                save_katalog(entries)
            else:
                entry = grp[0]
                term = _clean_book_query(entry)
                results = query_itunes_ebooks(term, country, limit=50)
                time.sleep(ITUNES_PAUSE_SEC)
                if results is None:
                    print(f"  [SKIP-ERR] {entry['vendor_id']} ({entry['title'][:40]}) — iTunes API selhalo.", file=sys.stderr, flush=True)
                    consec_errors += 1
                    if consec_errors >= 3:
                        print("  [STOP] 3 chyby iTunes API po sobě, přerušuji běh (uložený postup zachován).", file=sys.stderr, flush=True)
                        break
                    continue
                consec_errors = 0
                checked_now, _ = _evaluate_entry_against_results(
                    entry, results, m_cfg, country, term, konk_cache, checked_now
                )
                if checked_now % 2 == 0:
                    save_konkurence_cache(konk_cache)
                    save_katalog(entries)
    else:
        # Round-robin napříč trhy bez --trh
        by_market: dict[str, list[dict[str, Any]]] = {}
        for e in entries:
            if ((args.force or e["vendor_id"] not in konk_cache)
                    and (e.get("pg_id") or e.get("runeberg_url") or getattr(args, "i_bez_zdroje", False))
                    and e.get("status") in ("CEKA", None)):
                by_market.setdefault(e["trh"], []).append(e)
        ordered_entries: list[dict[str, Any]] = []
        markets_order = list(trhy_cfg.keys())
        max_len = max((len(v) for v in by_market.values()), default=0)
        for i in range(max_len):
            for m in markets_order:
                bucket = by_market.get(m, [])
                if i < len(bucket):
                    ordered_entries.append(bucket[i])

        for entry in ordered_entries:
            if args.limit is not None and checked_now >= args.limit:
                break
            m_cfg = trhy_cfg[entry["trh"]]
            country = m_cfg["country"]
            term = _clean_book_query(entry)
            results = query_itunes_ebooks(term, country, limit=50)
            time.sleep(ITUNES_PAUSE_SEC)
            if results is None:
                print(f"  [SKIP-ERR] {entry['vendor_id']} ({entry['title'][:40]}) — iTunes API selhalo.", file=sys.stderr, flush=True)
                consec_errors += 1
                if consec_errors >= 3:
                    print("  [STOP] 3 chyby iTunes API po sobě, přerušuji běh (uložený postup zachován).", file=sys.stderr, flush=True)
                    break
                continue
            consec_errors = 0
            checked_now, _ = _evaluate_entry_against_results(
                entry, results, m_cfg, country, term, konk_cache, checked_now
            )
            if checked_now % 2 == 0:
                save_konkurence_cache(konk_cache)
                save_katalog(entries)

    save_konkurence_cache(konk_cache)
    save_katalog(entries)
    print(f"\nHotovo. Nově ověřeno: {checked_now}, celkem v keši: {len(konk_cache)}.")
    return 0


# =============================================================================
# Subcommand: ceny (přepočet cen po stažení textů podle skutečného počtu slov)
# =============================================================================


def cmd_ceny(args: argparse.Namespace) -> int:
    cfg = load_trhy()
    trhy_cfg = cfg["trhy"]
    entries = load_existing_katalog()
    if not entries:
        sys.exit(f"Katalog je prázdný ({KATALOG_JSON}).")

    zdroje_dir = ZDE / "zdroje"
    updated = 0
    by_market: dict[str, list[float]] = {}

    for entry in entries:
        trh = entry["trh"]
        if args.trh and trh != args.trh:
            continue
        if trh not in trhy_cfg:
            continue
        if entry.get("status") != "OK":
            continue

        m_cfg = trhy_cfg[trh]
        src_path = zdroje_dir / f"{entry['slug']}.json"
        if src_path.is_file():
            try:
                wc = int(json.loads(src_path.read_text(encoding="utf-8")).get("word_count") or 0)
            except Exception:
                wc = 0
            if wc > 0:
                entry["word_count"] = wc
        words = int(entry.get("word_count") or 40000)

        tier, local_price = recommend_price(
            m_cfg,
            free_count=int(entry.get("free_count") or 0),
            min_paid=entry.get("min_paid"),
            median_paid=entry.get("median_paid"),
            estimated_words=words,
        )
        entry["price_tier"] = tier
        entry["price_local"] = local_price
        if local_price is not None:
            by_market.setdefault(trh, []).append(float(local_price))
        updated += 1

    save_katalog(entries)
    print(f"Přepočteno cen (z reálného počtu slov + min_tier/strop): {updated} OK knih.")
    for trh, prices in sorted(by_market.items()):
        curr = trhy_cfg[trh]["currency"]
        print(f"  [{trh}] {len(prices):>3} knih | min {min(prices):g} | med {statistics.median(prices):g} | max {max(prices):g} {curr}")
    return 0


# =============================================================================
# Subcommand: stav
# =============================================================================


def cmd_stav(args: argparse.Namespace) -> int:
    cfg = load_trhy()
    trhy_cfg = cfg["trhy"]
    entries = load_existing_katalog()
    meta = {}
    if KATALOG_META_JSON.exists():
        try:
            meta = json.loads(KATALOG_META_JSON.read_text(encoding="utf-8"))
        except Exception:
            meta = {}

    if not entries:
        print(f"Katalog zatím neexistuje ({KATALOG_JSON}). Spusťte: python3 katalog.py discover")
        return 0

    dedup_stats = meta.get("dedup_stats", {})
    header = (
        f"{'Trh':<5} {'Měna':<5} {'Objeveno':>8} {'Dupl.vyř.':>9} "
        f"{'Ověřeno':>8} {'OK':>6} {'Zdarma':>7} {'Čeká':>6} {'Med.cena':>10}"
    )
    print(header)
    print("-" * len(header))

    tot_disc = tot_dup = tot_chk = tot_ok = tot_free = tot_wait = 0
    for t, m_cfg in trhy_cfg.items():
        sub = [e for e in entries if e["trh"] == t]
        n_disc = len(sub)
        n_dup = int(dedup_stats.get(t, {}).get("workspace_dup", 0))
        n_ok = sum(1 for e in sub if e.get("status") == "OK")
        n_free = sum(1 for e in sub if e.get("status") == "ZDARMA_VYNECHAT")
        n_chk = n_ok + n_free
        n_wait = n_disc - n_chk
        prices = [float(e["price_local"]) for e in sub if e.get("status") == "OK" and e.get("price_local")]
        med_str = f"{statistics.median(prices):.0f} {m_cfg['currency']}" if prices else "-"

        print(
            f"{t:<5} {m_cfg['currency']:<5} {n_disc:>8} {n_dup:>9} "
            f"{n_chk:>8} {n_ok:>6} {n_free:>7} {n_wait:>6} {med_str:>10}"
        )
        tot_disc += n_disc
        tot_dup += n_dup
        tot_chk += n_chk
        tot_ok += n_ok
        tot_free += n_free
        tot_wait += n_wait

    print("-" * len(header))
    print(
        f"{'CELK':<5} {'-':<5} {tot_disc:>8} {tot_dup:>9} "
        f"{tot_chk:>8} {tot_ok:>6} {tot_free:>7} {tot_wait:>6} {'-':>10}"
    )
    return 0


# =============================================================================
# CLI rozhraní
# =============================================================================


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="katalog.py",
        description=(
            "Objevování, deduplikace, PD verifikace (úmrtí <= 1955) a kontrola konkurence "
            "v Apple Books pro severské trhy (da / sv / nb)."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_disc = sub.add_parser(
        "discover",
        help="Objevit, deduplikovat a PD-ověřit katalog děl z kánonu, Gutenberg a Runeberg.",
    )
    p_disc.add_argument(
        "--trhy",
        nargs="+",
        default=["de", "pt", "da"],
        help="Seznam trhů ke zpracování (výchozí: de pt da).",
    )
    p_disc.add_argument(
        "--cil",
        type=int,
        default=120,
        help="Cílový počet děl na jeden trh (výchozí: 120).",
    )
    p_disc.add_argument(
        "--offline",
        action="store_true",
        help="Nestahovat ze sítě (použít jen lokální keš, PG katalog a kánon).",
    )
    p_disc.add_argument(
        "--no-runeberg",
        action="store_true",
        help="Přeskočit Project Runeberg.",
    )
    p_disc.add_argument(
        "--refresh-cache",
        action="store_true",
        help="Znovu stáhnout katalog Project Runeberg.",
    )
    p_disc.add_argument(
        "--max-runeberg-lookups",
        type=int,
        default=80,
        help="Max. počet HTTP dotazů na ověření úmrtí autorů z Runeberg (výchozí: 80).",
    )
    p_disc.set_defaults(func=cmd_discover)

    p_konk = sub.add_parser(
        "konkurence",
        help="Zkontrolovat konkurenci v Apple Books (iTunes Search API) a navrhnout ceny.",
    )
    p_konk.add_argument(
        "--trh",
        choices=["de", "pt", "da", "nl", "es", "sv", "nb", "fi", "hu", "ro", "ca", "sk", "et", "sl", "lt"],
        default=None,
        help="Omezit kontrolu na jediný trh (de, pt, nebo da).",
    )
    p_konk.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximální počet nově kontrolovaných knih v tomto běhu.",
    )
    p_konk.add_argument(
        "--max-ok",
        type=int,
        default=None,
        help="Zastavit kontrolu daného trhu, jakmile dosáhne N knih se stavem OK.",
    )
    p_konk.add_argument(
        "--i-bez-zdroje",
        action="store_true",
        help="Ověřit i položky bez pg_id/runeberg_url (zdroj se najde až pro díla, která konkurencí projdou).",
    )
    p_konk.add_argument(
        "--force",
        action="store_true",
        help="Znovu zkontrolovat i knihy už uložené v data/konkurence.json.",
    )
    p_konk.set_defaults(func=cmd_konkurence)

    p_ceny = sub.add_parser(
        "ceny",
        help="Přepočítat finální price_tier z reálného počtu slov (zdroje/*.json), stropu a min_tier.",
    )
    p_ceny.add_argument(
        "--trh",
        choices=["de", "pt", "da", "nl", "es", "sv", "nb", "fi", "hu", "ro", "ca", "sk", "et", "sl", "lt"],
        default=None,
        help="Omezit přepočet na jediný trh.",
    )
    p_ceny.set_defaults(func=cmd_ceny)

    p_stav = sub.add_parser(
        "stav",
        help="Vypsat přehlednou tabulku stavu katalogu podle trhů.",
    )
    p_stav.set_defaults(func=cmd_stav)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

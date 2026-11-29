"""Lidl Croatia public price lists (legally required daily CSV per store).

Source page: https://www.lidl.hr/c/cijene/s10073252 links one CSV per store per day,
named e.g. "Supermarket 269_Ulica Julija Knifera_10_10020_Zagreb_1_29.11.2026_7.15h.csv".
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import logging
import re
import urllib.parse
from dataclasses import dataclass, field

import httpx

log = logging.getLogger(__name__)

INDEX_URL = "https://www.lidl.hr/c/cijene/s10073252"
BASE_URL = "https://www.lidl.hr"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; fooder-meal-planner/1.0)"}

FILE_RE = re.compile(
    r"^Supermarket\s+(\d+)_(.+?)_(\d{5})_(.+?)_\d+_(\d{1,2})\.(\d{1,2})\.(\d{4})_", re.UNICODE
)

# Column aliases: Lidl has renamed columns several times (2025-2026).
COLS = {
    "name": ("NAZIV_ROBE", "NAZIV"),
    "code": ("SIFRA_ROBE", "ŠIFRA", "SIFRA"),
    "brand": ("MARKA_ROBE", "MARKA"),
    "qty": ("NETO_KOLICINA", "NETO_KOLIČINA"),
    "unit": ("JEDINICA_MJERE",),
    "price": ("MALOPRODAJNA_CIJENA_ROBE", "MALOPRODAJNA_CIJENA"),
    "special": ("MPC_ZA_VRIJEME_POSEBNOG_OBLIKA_PRODAJE",),
    "lowest30": ("NAJNIZA_CIJENA_U_POSLJ_30_DANA", "NAJNIZA_CIJENA_U_POSLJ._30_DANA"),
    "unit_price": ("CIJENA_ZA_JEDINICIN_MJERE_ROBE", "CIJENA_ZA_JEDINICU_MJERE", "CIJENA_ZA_JEDINICIN_MJERE"),
    "barcode": ("BARKOD_ROBE", "BARKOD", "EAN_BARKOD_ROBE"),
    "base": ("BAZNA_CIJENA_ROBE", "SIDRENA_CIJENA", "Sidrena_cijena_na_02.05.2025"),
}


@dataclass
class StoreFile:
    store_id: str
    street: str
    number: str
    zip: str
    city: str
    date: dt.date
    url: str


@dataclass
class Product:
    code: str
    name: str
    brand: str
    price: float  # what you pay now (discount price if discounted)
    regular_price: float | None  # reference price if discounted (lowest 30 days / base price)
    is_discount: bool
    unit_raw: str
    qty_raw: float | None
    unit_price: float | None
    barcode: str = ""
    # derived
    kind: str = "g"  # g | ml | pc
    size: float = 0.0  # grams / ml / pieces in one pack
    pack_price: float = 0.0
    loose: bool = False  # sold by weight (price is per kg)
    extra: dict = field(default_factory=dict)


def parse_filename(name: str) -> tuple[str, str, str, str, str, dt.date] | None:
    m = FILE_RE.match(name)
    if not m:
        return None
    sid, addr, zipc, city, d, mth, y = m.groups()
    parts = addr.split("_")
    try:
        date = dt.date(int(y), int(mth), int(d))
    except ValueError:
        return None
    return sid, parts[0].strip(), " ".join(p.strip() for p in parts[1:]).strip(), zipc, city.replace("_", " "), date


def fetch_index(client: httpx.Client | None = None) -> list[StoreFile]:
    own = client is None
    client = client or httpx.Client(headers=HEADERS, timeout=60, follow_redirects=True)
    try:
        html = client.get(INDEX_URL).text
    finally:
        if own:
            client.close()
    files: dict[tuple[str, dt.date], StoreFile] = {}
    for href in set(re.findall(r'href="([^"]+\.csv)"', html)):
        raw = urllib.parse.unquote(href)
        fname = raw.rsplit("/", 1)[-1]
        parsed = parse_filename(fname)
        if not parsed:
            continue
        sid, street, number, zipc, city, date = parsed
        url = urllib.parse.urljoin(BASE_URL, urllib.parse.quote(raw))
        files[(sid, date)] = StoreFile(sid, street, number, zipc, city, date, url)
    return list(files.values())


def latest_file_for_store(files: list[StoreFile], store_id: str, today: dt.date | None = None) -> StoreFile | None:
    cands = [f for f in files if f.store_id == store_id and (today is None or f.date <= today)]
    return max(cands, key=lambda f: f.date) if cands else None


def download_csv(url: str, client: httpx.Client | None = None) -> str:
    own = client is None
    client = client or httpx.Client(headers=HEADERS, timeout=90, follow_redirects=True)
    try:
        r = client.get(url)
        r.raise_for_status()
        data = r.content
    finally:
        if own:
            client.close()
    for enc in ("utf-8-sig", "windows-1250"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _num(s: str | None) -> float | None:
    if s is None:
        return None
    s = s.strip().replace("€", "").replace("EUR", "").strip()
    if not s:
        return None
    s = s.replace(" ", "")
    if "," in s and "." in s:
        s = s.replace(".", "")
    s = s.replace(",", ".")
    if s.endswith("."):
        s += "0"
    try:
        return float(s)
    except ValueError:
        return None


_BASE_VAL = re.compile(r"(\d+)\s*[.,]\s*(\d{1,2})?\s*(?:€|EUR)?\s*$")


def _base_price(s: str | None) -> float | None:
    if not s:
        return None
    s = s.split("|")[0]
    s = re.sub(r"^.*?\d{1,2}\.\s*\d{1,2}\.\s*(\d{4}|\d{2})?\.?\s*[:.]*", "", s)
    m = _BASE_VAL.search(s.strip())
    if not m:
        return _num(s)
    whole, frac = m.groups()
    return float(f"{whole}.{frac or '0'}")


def _get(row: dict, key: str) -> str:
    for c in COLS[key]:
        if c in row and row[c] is not None:
            return row[c]
    return ""


NAME_SIZE_RE = re.compile(r"(?<![\d,.])(\d+(?:[.,]\d+)?)\s*(kg|g|gr|l|ml|dl)\b", re.I)
NAME_COUNT_RE = re.compile(r"(\d+)\s*(?:x\s*)?(kom|komada|kom\.|pcs|jaja)\b", re.I)


def _derive(p: Product) -> None:
    unit = p.unit_raw.lower()
    qty = p.qty_raw or 0.0
    name = p.name
    if unit.startswith(("g", "kg")):
        p.kind = "g"
    elif unit.startswith(("ml", "l")):
        p.kind = "ml"
    else:
        p.kind = "pc"

    name_size = None
    m = None
    for m in NAME_SIZE_RE.finditer(name):
        pass  # take the last size mention (e.g. "cca. 500g")
    if m:
        val = float(m.group(1).replace(",", "."))
        u = m.group(2).lower()
        mult = {"kg": 1000, "g": 1, "gr": 1, "l": 1000, "ml": 1, "dl": 100}[u]
        name_size = val * mult

    if p.kind in ("g", "ml"):
        qty_size = qty * 1000 if qty else None  # NETO_KOLICINA is in kg / L
        per_kg = (
            p.unit_price is not None
            and abs((p.unit_price or 0) - p.price) < 0.011
            and abs(qty - 1.0) < 1e-6
        )
        if per_kg and name_size and abs(name_size - 1000) > 1:
            # Variable-weight pack priced per kg, e.g. "Pileća prsa, cca 500g" @ 5.99 €/kg
            p.size = name_size
            p.pack_price = round(p.price * name_size / 1000, 2)
        elif per_kg and not name_size:
            p.size = 1000
            p.pack_price = p.price
            p.loose = True
        else:
            p.size = qty_size or name_size or 0
            p.pack_price = p.price
    else:
        count = None
        mc = NAME_COUNT_RE.search(name)
        if mc:
            count = int(mc.group(1))
        elif p.unit_price and p.unit_price > 0 and p.price / p.unit_price >= 1.5:
            count = round(p.price / p.unit_price)
        p.size = float(count or 1)
        p.pack_price = p.price
        if qty and qty < 50:
            p.extra["weight_g"] = qty * 1000


def parse_csv(text: str) -> list[Product]:
    first = text.splitlines()[0] if text else ""
    delim = "\t" if "\t" in first else (";" if ";" in first else ",")
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    if reader.fieldnames:
        reader.fieldnames = [f.strip().lstrip("﻿") for f in reader.fieldnames]
    out: dict[str, Product] = {}
    for row in reader:
        code = _get(row, "code").strip()
        name = re.sub(r"\s+", " ", _get(row, "name")).strip()
        if not code or not name or code in out:
            continue
        price = _num(_get(row, "price"))
        special = _num(_get(row, "special"))
        if special is not None and special > 0:
            now = special
            ref = price if price and price > special else None
            if ref is None:
                low30 = _num(_get(row, "lowest30"))
                base = _base_price(_get(row, "base"))
                ref_c = [v for v in (low30, base) if v and v > special]
                ref = max(ref_c) if ref_c else None
            is_disc = True
        elif price is not None and price > 0:
            now, ref, is_disc = price, None, False
        else:
            continue
        p = Product(
            code=code,
            name=name,
            brand=_get(row, "brand").strip().strip("-").strip(),
            price=now,
            regular_price=ref,
            is_discount=is_disc,
            unit_raw=_get(row, "unit").strip(),
            qty_raw=_num(_get(row, "qty")),
            unit_price=_num(_get(row, "unit_price")),
            barcode=_get(row, "barcode").strip(),
        )
        _derive(p)
        if p.size <= 0 or p.pack_price <= 0:
            continue
        out[code] = p
    return list(out.values())

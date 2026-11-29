"""Import Lidl price lists into the database and keep them fresh."""
from __future__ import annotations

import datetime as dt
import json
import logging
import threading
import time
import urllib.parse
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import delete, insert, select

from . import lidl_prices
from .catalog import match_ingredient
from .config import settings
from .db import PriceImport, Product, Store, session, utcnow

log = logging.getLogger(__name__)
TZ = ZoneInfo(settings.timezone)
_lock = threading.Lock()


def now_local() -> dt.datetime:
    return dt.datetime.now(TZ)


def today_local() -> dt.date:
    return now_local().date()


def import_status(store_id: str) -> dict:
    with session() as s:
        imp = s.get(PriceImport, store_id)
        if not imp:
            return {"store_id": store_id, "price_date": None, "count": 0, "error": None, "stale": True}
        return {
            "store_id": store_id,
            "price_date": imp.price_date.isoformat() if imp.price_date else None,
            "imported_at": imp.imported_at.isoformat() + "Z" if imp.imported_at else None,
            "count": imp.count,
            "error": imp.error,
            "stale": is_stale(store_id),
        }


def is_stale(store_id: str) -> bool:
    with session() as s:
        imp = s.get(PriceImport, store_id)
        if not imp or not imp.price_date or imp.count == 0:
            recent_fail = imp and imp.last_attempt and (utcnow() - imp.last_attempt) < dt.timedelta(minutes=2)
            return not recent_fail
        now = now_local()
        if imp.price_date >= now.date():
            return False
        # Lidl publishes new files around 07:15 every day.
        if now.hour * 60 + now.minute < 7 * 60 + 30:
            return imp.price_date < now.date() - dt.timedelta(days=1)
        if imp.last_attempt and (utcnow() - imp.last_attempt) < dt.timedelta(minutes=30):
            return False
        return True


def import_store(store_id: str, force: bool = False) -> dict:
    """Download the newest price list for a store and replace its products."""
    with _lock:
        with session() as s:
            imp = s.get(PriceImport, store_id) or PriceImport(store_id=store_id)
            imp.last_attempt = utcnow()
            s.merge(imp)
        try:
            with httpx.Client(headers=lidl_prices.HEADERS, timeout=90, follow_redirects=True) as client:
                files = lidl_prices.fetch_index(client)
                _upsert_stores(files)
                f = lidl_prices.latest_file_for_store(files, store_id, today_local())
                if not f:
                    raise RuntimeError(f"No price list found for store {store_id}")
                with session() as s:
                    imp = s.get(PriceImport, store_id)
                    if imp and imp.price_date == f.date and imp.count > 0 and not force:
                        imp.error = None
                        return import_status(store_id)
                text = lidl_prices.download_csv(f.url, client)
            products = lidl_prices.parse_csv(text)
            if len(products) < 100:
                raise RuntimeError(f"Price list for store {store_id} looks incomplete ({len(products)} products)")
            rows = [
                {
                    "store_id": store_id, "code": p.code, "name": p.name, "brand": p.brand, "price": p.price,
                    "regular_price": p.regular_price, "is_discount": p.is_discount, "kind": p.kind,
                    "size": p.size, "pack_price": p.pack_price, "loose": p.loose, "unit_raw": p.unit_raw,
                    "extra": p.extra, "ingredient_id": match_ingredient(p.name), "price_date": f.date,
                }
                for p in products
            ]
            with session() as s:
                s.execute(delete(Product).where(Product.store_id == store_id))
                for i in range(0, len(rows), 1000):
                    s.execute(insert(Product), rows[i:i + 1000])
                imp = s.get(PriceImport, store_id)
                imp.price_date = f.date
                imp.imported_at = utcnow()
                imp.count = len(rows)
                imp.error = None
            log.info("Imported %d products for store %s (%s)", len(rows), store_id, f.date)
        except Exception as e:  # keep old prices on failure
            log.exception("Price import failed for %s", store_id)
            with session() as s:
                imp = s.get(PriceImport, store_id)
                if imp:
                    imp.error = str(e)[:500]
        return import_status(store_id)


def ensure_fresh(store_id: str) -> dict:
    if is_stale(store_id):
        return import_store(store_id)
    return import_status(store_id)


def _upsert_stores(files: list[lidl_prices.StoreFile]) -> None:
    new = []
    with session() as s:
        have = set(s.scalars(select(Store.id)))
        seen = set()
        for f in files:
            if f.store_id in have or f.store_id in seen:
                continue
            seen.add(f.store_id)
            st = Store(id=f.store_id, street=f.street, number=f.number, zip=f.zip, city=f.city)
            s.add(st)
            new.append((f.store_id, f.street, f.number, f.zip, f.city))
    if new:
        threading.Thread(target=_geocode, args=(new,), daemon=True).start()


def _geocode(items: list[tuple[str, str, str, str, str]]) -> None:
    """Look up coordinates for stores that are not in the bundled list (OpenStreetMap Nominatim)."""
    with httpx.Client(headers={"User-Agent": "fooder-meal-planner/1.0"}, timeout=20) as c:
        for sid, street, number, zipc, city in items:
            queries = [
                {"street": f"{number} {street}".strip(), "postalcode": zipc, "city": city},
                {"street": street, "city": city},
                {"q": f"{zipc} {city}"},
            ]
            for q in queries:
                try:
                    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
                        {**q, "format": "json", "limit": 1, "countrycodes": "hr"})
                    r = c.get(url).json()
                except Exception:
                    r = []
                time.sleep(1.1)
                if r:
                    with session() as s:
                        st = s.get(Store, sid)
                        if st:
                            st.lat, st.lon = float(r[0]["lat"]), float(r[0]["lon"])
                    break


def products_for_store(store_id: str, ingredient_ids: set[str] | None = None) -> list[dict]:
    with session() as s:
        q = select(Product).where(Product.store_id == store_id)
        if ingredient_ids is not None:
            q = q.where(Product.ingredient_id.in_(ingredient_ids))
        else:
            q = q.where(Product.ingredient_id.is_not(None))
        return [p.as_dict() for p in s.scalars(q)]


def search_products(store_id: str, query: str, limit: int = 30) -> list[dict]:
    terms = [t for t in query.lower().split() if t]
    if not terms:
        return []
    with session() as s:
        q = select(Product).where(Product.store_id == store_id)
        for t in terms:
            q = q.where(Product.name.ilike(f"%{t}%"))
        rows = list(s.scalars(q.limit(200)))
    rows.sort(key=lambda p: (not p.is_discount, len(p.name)))
    return [p.as_dict() for p in rows[:limit]]


def product_by_code(store_id: str, code: str) -> dict | None:
    with session() as s:
        p = s.scalars(select(Product).where(Product.store_id == store_id, Product.code == code)).first()
        return p.as_dict() if p else None


def discounted_food(store_id: str, limit: int = 120) -> list[dict]:
    """Discounted products, food-matched ones first, ranked by saving."""
    with session() as s:
        rows = list(s.scalars(select(Product).where(Product.store_id == store_id, Product.is_discount.is_(True))))
    def saving(p: Product) -> float:
        return ((p.regular_price or p.price) - p.price) / max(p.regular_price or p.price, 0.01)
    rows.sort(key=lambda p: (p.ingredient_id is None, -saving(p)))
    return [p.as_dict() | {"saving_pct": round(saving(p) * 100)} for p in rows[:limit]]

from __future__ import annotations

import datetime as dt
import json
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import (
    JSON, Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, create_engine, select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


class Store(Base):
    __tablename__ = "stores"
    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    street: Mapped[str] = mapped_column(String(200))
    number: Mapped[str] = mapped_column(String(50), default="")
    zip: Mapped[str] = mapped_column(String(10))
    city: Mapped[str] = mapped_column(String(100))
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lon: Mapped[float | None] = mapped_column(Float, nullable=True)


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[str] = mapped_column(String(16), index=True)
    code: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(300))
    brand: Mapped[str] = mapped_column(String(200), default="")
    price: Mapped[float] = mapped_column(Float)
    regular_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_discount: Mapped[bool] = mapped_column(Boolean, default=False)
    kind: Mapped[str] = mapped_column(String(4))
    size: Mapped[float] = mapped_column(Float)
    pack_price: Mapped[float] = mapped_column(Float)
    loose: Mapped[bool] = mapped_column(Boolean, default=False)
    unit_raw: Mapped[str] = mapped_column(String(40), default="")
    extra: Mapped[dict] = mapped_column(JSON, default=dict)
    ingredient_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    price_date: Mapped[dt.date] = mapped_column(Date)

    __table_args__ = (Index("ix_products_store_code", "store_id", "code"),)

    def as_dict(self) -> dict:
        return {
            "code": self.code, "name": self.name, "brand": self.brand, "price": self.price,
            "regular_price": self.regular_price, "is_discount": self.is_discount, "kind": self.kind,
            "size": self.size, "pack_price": self.pack_price, "loose": self.loose, "unit_raw": self.unit_raw,
            "extra": self.extra or {}, "ingredient_id": self.ingredient_id,
        }


class PriceImport(Base):
    __tablename__ = "price_imports"
    store_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    price_date: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    imported_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    last_attempt: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class KV(Base):
    __tablename__ = "kv"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[dict | list | str | None] = mapped_column(JSON, nullable=True)


class Coupon(Base):
    __tablename__ = "coupons"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(16), default="manual")  # manual | lidlplus
    external_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    product_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    product_name: Mapped[str | None] = mapped_column(String(300), nullable=True)
    kind: Mapped[str] = mapped_column(String(10), default="percent")  # percent | price | amount
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    valid_until: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    raw: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Extra(Base):
    __tablename__ = "extras"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(300))
    product_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    qty: Mapped[int] = mapped_column(Integer, default=1)
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_discount: Mapped[bool] = mapped_column(Boolean, default=False)
    checked: Mapped[bool] = mapped_column(Boolean, default=False)
    created: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Plan(Base):
    __tablename__ = "plans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    title: Mapped[str] = mapped_column(String(200), default="")
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    checked: Mapped[list] = mapped_column(JSON, default=list)


class AIRecipe(Base):
    __tablename__ = "ai_recipes"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    context_key: Mapped[str] = mapped_column(String(64), index=True)
    created: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    kept: Mapped[bool] = mapped_column(Boolean, default=False)
    data: Mapped[dict] = mapped_column(JSON)


def _url(url: str) -> str:
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


engine = create_engine(_url(settings.database_url), pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


@contextmanager
def session() -> Session:
    s = SessionLocal()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def init_db() -> None:
    Base.metadata.create_all(engine)
    seed = Path(__file__).parent / "data" / "stores.json"
    with session() as s:
        have = set(s.scalars(select(Store.id)))
        for st in json.loads(seed.read_text(encoding="utf-8")):
            if st["id"] not in have:
                s.add(Store(**{k: st[k] for k in ("id", "street", "number", "zip", "city", "lat", "lon")}))


def kv_get(s: Session, key: str, default=None):
    row = s.get(KV, key)
    return row.value if row is not None and row.value is not None else default


def kv_set(s: Session, key: str, value) -> None:
    row = s.get(KV, key)
    if row is None:
        s.add(KV(key=key, value=value))
    else:
        row.value = value

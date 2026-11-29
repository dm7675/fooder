"""Ingredient catalog + matching Lidl products to ingredients."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data"

CATEGORY_LABELS = {
    "produce": {"hr": "Voće i povrće", "en": "Fruit & vegetables"},
    "meat": {"hr": "Meso", "en": "Meat"},
    "fish": {"hr": "Riba", "en": "Fish"},
    "dairy": {"hr": "Mliječni proizvodi i jaja", "en": "Dairy & eggs"},
    "bakery": {"hr": "Pekara", "en": "Bakery"},
    "dry": {"hr": "Suhi proizvodi", "en": "Pantry & dry goods"},
    "canned": {"hr": "Konzerve i umaci", "en": "Cans, jars & sauces"},
    "frozen": {"hr": "Smrznuto", "en": "Frozen"},
    "spices": {"hr": "Začini", "en": "Spices"},
    "oils": {"hr": "Ulja", "en": "Oils"},
    "other": {"hr": "Ostalo", "en": "Other"},
}
CATEGORY_ORDER = list(CATEGORY_LABELS)


@dataclass
class Ingredient:
    id: str
    hr: str
    en: str
    cat: str
    unit: str  # g | ml | pc
    kcal: float
    p: float
    c: float
    f: float
    shelf: int
    flags: list[str]
    inc: re.Pattern | None
    exc: re.Pattern | None
    pc_g: float = 0
    loose_step: float = 0
    default_pack: float = 0
    pantry_default: bool = False
    product_code: str | None = None  # for AI "product ingredients" bound to one Lidl product

    def grams(self, amount: float) -> float:
        return amount * (self.pc_g or 60) if self.unit == "pc" else amount

    def to_public(self) -> dict:
        return {
            "id": self.id, "hr": self.hr, "en": self.en, "cat": self.cat, "unit": self.unit,
            "kcal": self.kcal, "p": self.p, "c": self.c, "f": self.f, "shelf": self.shelf,
            "flags": self.flags, "pantry_default": self.pantry_default,
        }


def _rx(s: str | None) -> re.Pattern | None:
    return re.compile(s, re.I | re.U) if s else None


@lru_cache(maxsize=1)
def ingredients() -> dict[str, Ingredient]:
    raw = json.loads((DATA / "ingredients.json").read_text(encoding="utf-8"))
    out = {}
    for r in raw:
        out[r["id"]] = Ingredient(
            id=r["id"], hr=r["hr"], en=r["en"], cat=r["cat"], unit=r["unit"],
            kcal=r["kcal"], p=r["p"], c=r["c"], f=r["f"], shelf=r["shelf"], flags=r.get("flags", []),
            inc=_rx(r.get("inc")), exc=_rx(r.get("exc")), pc_g=r.get("pc_g", 0),
            loose_step=r.get("loose_step", 0), default_pack=r.get("default_pack", 0),
            pantry_default=r.get("pantry_default", False),
        )
    return out


# Flavoured snacks, sweets and drinks never count as a cooking ingredient ("Snack s okusom slanine").
NOT_INGREDIENT = re.compile(r"okus|snack|grickal|čips|chips|bombon|napitak|pločic|desert|puding|sladoled|na mlijeku|lisnat|panir|pohan|pizz|burek|štrudl", re.I | re.U)


def match_ingredient(name: str) -> str | None:
    n = name.strip()
    if NOT_INGREDIENT.search(n):
        return None
    for ing in ingredients().values():
        if ing.inc and ing.inc.search(n) and not (ing.exc and ing.exc.search(n)):
            return ing.id
    return None


@dataclass
class Option:
    """One buyable pack for an ingredient, expressed in the ingredient's unit."""
    code: str
    name: str
    brand: str
    amount: float  # grams / ml / pieces in one pack (ingredient unit)
    price: float  # price of one pack (after coupons)
    shelf_price: float  # price before coupon
    regular_price: float | None  # reference price if discounted
    is_discount: bool
    loose: bool
    coupon: str | None = None


def product_amount(ing: Ingredient, prod: dict) -> tuple[float, float] | None:
    """Return (amount in ingredient unit, pack price) for a product row dict."""
    size, price, kind = prod["size"], prod["pack_price"], prod["kind"]
    if prod.get("loose"):
        step = ing.loose_step or ing.default_pack or 500
        if ing.unit == "pc":
            step = ing.pc_g or step
        per_g = prod["price"] / 1000.0
        price = round(per_g * step, 2)
        size, kind = step, "g"
    if ing.unit in ("g", "ml"):
        if kind == "pc":
            w = (prod.get("extra") or {}).get("weight_g") or ing.pc_g
            if not w:
                return None
            return size * w, price
        return size, price
    # ingredient counted in pieces
    if kind == "pc":
        return size, price
    if not ing.pc_g:
        return None
    return max(1.0, round(size / ing.pc_g, 1)), price

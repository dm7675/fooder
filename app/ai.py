"""Claude-generated recipes built around this week's Lidl discounts."""
from __future__ import annotations

import hashlib
import json
import logging

import anthropic

from .catalog import CATEGORY_LABELS, ingredients
from .config import settings
from .planner import DIET_EXCLUDES

log = logging.getLogger(__name__)

FLAGS = ["meat", "pork", "beef", "poultry", "fish", "dairy", "egg", "gluten", "nuts", "soy"]

SCHEMA = {
    "type": "object",
    "properties": {
        "recipes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "hr": {"type": "string", "description": "Recipe name in Croatian"},
                    "en": {"type": "string", "description": "Recipe name in English"},
                    "meals": {"type": "array", "items": {"type": "string", "enum": ["breakfast", "lunch", "dinner"]}},
                    "time": {"type": "integer", "description": "Total minutes"},
                    "rating": {"type": "integer", "description": "Expected tastiness 1-5"},
                    "ingredients": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "ref": {"type": "string", "description": "Catalog ingredient id, or p:<code> for a listed discounted product"},
                                "amount": {"type": "number", "description": "Amount for ONE serving in the ingredient's unit (g, ml or pieces)"},
                            },
                            "required": ["ref", "amount"],
                            "additionalProperties": False,
                        },
                    },
                    "steps_hr": {"type": "array", "items": {"type": "string"}},
                    "steps_en": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["hr", "en", "meals", "time", "rating", "ingredients", "steps_hr", "steps_en"],
                "additionalProperties": False,
            },
        },
        "products": {
            "type": "array",
            "description": "One entry for every p:<code> reference used in recipes",
            "items": {
                "type": "object",
                "properties": {
                    "ref": {"type": "string"},
                    "hr": {"type": "string", "description": "Short generic Croatian ingredient name"},
                    "en": {"type": "string", "description": "Short generic English ingredient name"},
                    "cat": {"type": "string", "enum": list(CATEGORY_LABELS)},
                    "unit": {"type": "string", "enum": ["g", "ml", "pc"]},
                    "pc_g": {"type": "number", "description": "Grams per piece if unit is pc, else 0"},
                    "kcal": {"type": "number", "description": "kcal per 100 g"},
                    "p": {"type": "number", "description": "protein g per 100 g"},
                    "shelf": {"type": "integer", "description": "Days it keeps in the fridge/pantry after purchase"},
                    "flags": {"type": "array", "items": {"type": "string", "enum": FLAGS}},
                },
                "required": ["ref", "hr", "en", "cat", "unit", "pc_g", "kcal", "p", "shelf", "flags"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["recipes", "products"],
    "additionalProperties": False,
}

SYSTEM = """You plan home-cooked meals for someone who shops at Lidl in Zagreb, Croatia.
You write practical, tasty everyday recipes (Croatian and international home cooking) that a person can cook in an ordinary kitchen.
Write names and steps in natural Croatian (hr) and natural English (en). Steps are short imperative sentences, 3-6 per recipe.
Amounts are per ONE serving, realistic for an adult, in the unit given for each ingredient.
Use only ingredients from the provided catalog (by id) or from the provided discounted products (as p:<code>). Never invent ids or codes.
Salt and pepper are allowed as catalog ids "salt" and "pepper". Do not use non-food products."""


def enabled() -> bool:
    return bool(settings.anthropic_api_key)


def context_key(store_id: str, price_date: str | None, profile: dict, n: int) -> str:
    key = json.dumps({
        "s": store_id, "d": price_date, "diet": profile.get("diet"), "avoid": sorted(profile.get("avoid_flags") or []),
        "dis": sorted(profile.get("dislikes") or []), "t": profile.get("max_time"), "n": n,
    }, sort_keys=True)
    return hashlib.sha256(key.encode()).hexdigest()[:32]


def generate(profile: dict, discounted: list[dict], n: int, slots: list[str],
             client: anthropic.Anthropic | None = None) -> list[dict]:
    """Ask Claude for n recipes. Returns recipe dicts in planner format (source='ai')."""
    if not enabled() and client is None:
        return []
    banned = set(DIET_EXCLUDES.get(profile.get("diet") or "omnivore", set())) | set(profile.get("avoid_flags") or [])
    dislikes = set(profile.get("dislikes") or [])
    catalog = [
        f'{i.id}: {i.en} / {i.hr} [{i.unit}]'
        for i in ingredients().values()
        if not (banned & set(i.flags)) and i.id not in dislikes
    ]
    deals = [
        f'p:{d["code"]}: {d["name"]} {d.get("brand") or ""} — {d["price"]:.2f} € '
        f'(was {d["regular_price"]:.2f} €)' if d.get("regular_price") else f'p:{d["code"]}: {d["name"]} — {d["price"]:.2f} €'
        for d in discounted[:90]
    ]
    breakfasts = max(1, n // 3) if "breakfast" in slots else 0
    want = f"{n} recipes: {breakfasts} breakfast recipes and {n - breakfasts} lunch/dinner main dishes." if breakfasts else f"{n} lunch/dinner main dishes."
    constraints = []
    if banned:
        constraints.append("Must NOT contain anything that is: " + ", ".join(sorted(banned)) + ".")
    if dislikes:
        constraints.append("Avoid these ingredients: " + ", ".join(sorted(dislikes)) + ".")
    if profile.get("max_time"):
        constraints.append(f"Each recipe must take at most {int(profile['max_time'])} minutes.")
    if profile.get("protein_target"):
        constraints.append(f"The person aims for about {profile['protein_target']} g protein per day; favour protein-rich meals.")
    user = (
        f"Create {want}\n"
        "Build each recipe around one or two of this week's discounted products where it makes sense, "
        "and fill the rest from the catalog. Prefer recipes that share ingredients so whole packs get used up.\n"
        + ("\n".join(constraints) + "\n" if constraints else "")
        + "\nDISCOUNTED PRODUCTS THIS WEEK (Lidl Zagreb):\n" + "\n".join(deals)
        + "\n\nCATALOG INGREDIENTS (id: name [unit]):\n" + "\n".join(catalog)
        + "\n\nFor every p:<code> you use, add an entry to `products` with its nutrition and shelf life."
    )

    client = client or anthropic.Anthropic(api_key=settings.anthropic_api_key)
    try:
        resp = client.beta.messages.create(
            model=settings.claude_model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            system=SYSTEM,
            messages=[{"role": "user", "content": user}],
        )
    except anthropic.AuthenticationError as e:
        raise RuntimeError("Claude API key is invalid") from e
    except anthropic.RateLimitError as e:
        raise RuntimeError("Claude API rate limit reached, try again in a minute") from e
    except anthropic.APIStatusError as e:
        raise RuntimeError(f"Claude API error ({e.status_code})") from e
    except anthropic.APIConnectionError as e:
        raise RuntimeError("Could not reach the Claude API") from e

    if resp.stop_reason == "refusal":
        raise RuntimeError("Claude declined to generate recipes")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("Claude's answer was cut off; try fewer AI recipes")
    text = next((b.text for b in resp.content if getattr(b, "type", "") == "text"), "")
    data = json.loads(text)
    return _validate(data, discounted, banned, dislikes)


def _validate(data: dict, discounted: list[dict], banned: set[str], dislikes: set[str]) -> list[dict]:
    cat = ingredients()
    deal_codes = {f'p:{d["code"]}': d for d in discounted}
    prods = {}
    for p in data.get("products", []):
        ref = p.get("ref", "")
        if ref in deal_codes:
            flags = [f for f in p.get("flags", []) if f in FLAGS]
            if banned & set(flags):
                continue
            prods[ref] = {
                "hr": p["hr"], "en": p["en"], "cat": p["cat"], "unit": p["unit"], "pc_g": p.get("pc_g") or 0,
                "kcal": p.get("kcal") or 0, "p": p.get("p") or 0, "shelf": max(1, int(p.get("shelf") or 3)),
                "flags": flags, "product_code": ref[2:],
            }
    out = []
    for r in data.get("recipes", []):
        ing, custom, ok = [], {}, True
        for it in r.get("ingredients", []):
            ref, amt = it.get("ref", ""), float(it.get("amount") or 0)
            if amt <= 0:
                continue
            if ref in cat:
                if ref in dislikes or banned & set(cat[ref].flags):
                    ok = False
                    break
                ing.append([ref, amt])
            elif ref in prods:
                ing.append([ref, amt])
                custom[ref] = prods[ref]
            else:
                ok = False  # unknown ingredient -> drop the whole recipe
                break
        meals = [m for m in r.get("meals", []) if m in ("breakfast", "lunch", "dinner")]
        if not ok or len(ing) < 2 or not meals:
            continue
        rid = "ai_" + hashlib.sha1((r["hr"] + json.dumps(ing)).encode()).hexdigest()[:12]
        out.append({
            "id": rid, "hr": r["hr"].strip(), "en": r["en"].strip(), "meals": meals,
            "time": max(5, int(r.get("time") or 30)), "rating": min(5, max(1, int(r.get("rating") or 4))),
            "ing": ing, "steps_hr": r.get("steps_hr") or [], "steps_en": r.get("steps_en") or [],
            "source": "ai", "custom": custom,
        })
    return out

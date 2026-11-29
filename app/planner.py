"""Meal plan optimizer.

Model (integer program, solved with CBC via PuLP):
  c[r,t]  how many times recipe r is eaten in meal slot type t (breakfast/lunch/dinner)
  n[o]    how many packs of product option o are bought
Constraints: every slot filled, whole packs cover all ingredient needs (leftovers are shared
between meals automatically), perishability (fresh items only early in the plan), max repeats,
budget, optional nutrition targets. Then the counts are spread over days.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from dataclasses import dataclass, field
from functools import lru_cache

import pulp

from .catalog import CATEGORY_LABELS, CATEGORY_ORDER, DATA, Ingredient, Option, ingredients, product_amount

SLOT_TYPES = ("breakfast", "lunch", "dinner")
KCAL_SHARE = {"breakfast": 0.25, "lunch": 0.40, "dinner": 0.35}
DEFAULT_SLOTS = {"1": ["lunch"], "2": ["breakfast", "lunch"], "3": ["breakfast", "lunch", "dinner"]}

DIET_EXCLUDES = {
    "omnivore": set(),
    "pescatarian": {"meat"},
    "vegetarian": {"meat", "fish"},
    "vegan": {"meat", "fish", "dairy", "egg"},
}

DEFAULT_PROFILE = {
    "people": 1,
    "diet": "omnivore",
    "avoid_flags": [],
    "dislikes": [],
    "pantry": ["salt", "pepper"],
    "kcal_target": None,
    "protein_target": None,
    "max_time": None,
    "max_repeat": 3,
    "meal_slots": DEFAULT_SLOTS,
    "max_budget": 60,
    "lang": "hr",
    "store_id": None,
    "recipe_mode": "mix",
    "ai_count": 6,
    "extras_in_budget": False,
}


class PlanError(Exception):
    pass


@dataclass
class Recipe:
    id: str
    hr: str
    en: str
    meals: list[str]
    time: int
    rating: float
    ing: list[tuple[str, float]]
    steps_hr: list[str]
    steps_en: list[str]
    source: str = "library"  # library | ai
    custom: dict = field(default_factory=dict)  # AI: {"p:<code>": ingredient def}
    tags: list[str] = field(default_factory=list)

    @staticmethod
    def from_dict(d: dict, source: str = "library") -> "Recipe":
        return Recipe(
            id=d["id"], hr=d["hr"], en=d["en"], meals=d["meals"], time=int(d.get("time") or 30),
            rating=float(d.get("rating") or 3), ing=[(i, float(a)) for i, a in d["ing"]],
            steps_hr=d.get("steps_hr") or [], steps_en=d.get("steps_en") or [], source=d.get("source", source),
            custom=d.get("custom") or {}, tags=d.get("tags") or [],
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id, "hr": self.hr, "en": self.en, "meals": self.meals, "time": self.time,
            "rating": self.rating, "ing": [[i, a] for i, a in self.ing], "steps_hr": self.steps_hr,
            "steps_en": self.steps_en, "source": self.source, "custom": self.custom, "tags": self.tags,
        }


@lru_cache(maxsize=1)
def library_recipes() -> tuple[Recipe, ...]:
    raw = json.loads((DATA / "recipes.json").read_text(encoding="utf-8"))
    return tuple(Recipe.from_dict(r) for r in raw)


def custom_ingredient(iid: str, d: dict) -> Ingredient:
    return Ingredient(
        id=iid, hr=d.get("hr") or d.get("name") or iid, en=d.get("en") or d.get("name") or iid,
        cat=d.get("cat") if d.get("cat") in CATEGORY_LABELS else "other", unit=d.get("unit") if d.get("unit") in ("g", "ml", "pc") else "g",
        kcal=float(d.get("kcal") or 0), p=float(d.get("p") or 0), c=float(d.get("c") or 0), f=float(d.get("f") or 0),
        shelf=int(d.get("shelf") or 3), flags=list(d.get("flags") or []), inc=None, exc=None,
        pc_g=float(d.get("pc_g") or 0), product_code=d.get("product_code") or iid.split(":", 1)[-1],
    )


def ingredient_for(iid: str, recipe: Recipe | None = None, extra: dict[str, Ingredient] | None = None) -> Ingredient | None:
    if iid in ingredients():
        return ingredients()[iid]
    if extra and iid in extra:
        return extra[iid]
    if recipe and iid in recipe.custom:
        return custom_ingredient(iid, recipe.custom[iid])
    return None


# ---------------------------------------------------------------- pricing

def build_options(products: list[dict], ing_map: dict[str, Ingredient], coupons: list[dict]) -> dict[str, list[Option]]:
    """Buyable packs per ingredient (Pareto-filtered: no pack that is both smaller-value and pricier)."""
    by_code = {}
    today = dt.date.today()
    for c in coupons:
        if not c.get("active", True) or not c.get("product_code"):
            continue
        vu = c.get("valid_until")
        if vu and dt.date.fromisoformat(str(vu)[:10]) < today:
            continue
        by_code.setdefault(c["product_code"], []).append(c)

    opts: dict[str, list[Option]] = {}
    code_to_ing = {ing.product_code: iid for iid, ing in ing_map.items() if ing.product_code}
    for p in products:
        iid = p.get("ingredient_id")
        targets = []
        if iid and iid in ing_map:
            targets.append(iid)
        if p["code"] in code_to_ing:
            targets.append(code_to_ing[p["code"]])
        for t in targets:
            ing = ing_map[t]
            got = product_amount(ing, p)
            if not got:
                continue
            amount, price = got
            if amount <= 0 or price <= 0:
                continue
            shelf_price = price
            coupon_label = None
            for c in by_code.get(p["code"], []):
                v = float(c.get("value") or 0)
                if c.get("kind") == "percent" and 0 < v < 100:
                    np_ = round(shelf_price * (1 - v / 100), 2)
                elif c.get("kind") == "price" and v > 0:
                    np_ = round(v * (price / p["pack_price"]) if p["pack_price"] else v, 2)
                elif c.get("kind") == "amount" and v > 0:
                    np_ = round(max(0.01, shelf_price - v), 2)
                else:
                    continue
                if np_ < price:
                    price, coupon_label = np_, c.get("title") or "kupon"
            opts.setdefault(t, []).append(Option(
                code=p["code"], name=p["name"], brand=p.get("brand") or "", amount=amount, price=price,
                shelf_price=shelf_price, regular_price=p.get("regular_price"), is_discount=bool(p.get("is_discount")),
                loose=bool(p.get("loose")), coupon=coupon_label,
            ))
    for iid, lst in opts.items():
        lst.sort(key=lambda o: (o.price / o.amount, o.price))
        keep: list[Option] = []
        for o in sorted(lst, key=lambda o: (o.amount, o.price)):
            # drop if some option is at least as big and not more expensive
            if any(k.amount >= o.amount and k.price <= o.price for k in keep):
                continue
            keep = [k for k in keep if not (o.amount >= k.amount and o.price <= k.price)]
            keep.append(o)
        keep.sort(key=lambda o: o.price / o.amount)
        opts[iid] = keep[:4]
    return opts


def cover_cost(need: float, options: list[Option]) -> tuple[float, dict[str, int]]:
    """Cheapest combination of packs whose total amount >= need. Returns (cost, {code: packs})."""
    if need <= 1e-9:
        return 0.0, {}
    if not options:
        return math.inf, {}
    step = max(1.0, min(o.amount for o in options) / 40.0)
    N = int(math.ceil(need / step - 1e-9))
    sizes = [max(1, int(math.floor(o.amount / step + 1e-9))) for o in options]  # round down: never under-cover
    best = [0.0] + [math.inf] * N
    choice = [-1] * (N + 1)
    for x in range(1, N + 1):
        for j, o in enumerate(options):
            prev = max(0, x - sizes[j])
            v = best[prev] + o.price
            if v < best[x] - 1e-12:
                best[x], choice[x] = v, j
    packs: dict[str, int] = {}
    x = N
    while x > 0 and choice[x] >= 0:
        j = choice[x]
        packs[options[j].code] = packs.get(options[j].code, 0) + 1
        x = max(0, x - sizes[j])
    return round(best[N], 2), packs


# ---------------------------------------------------------------- recipe filtering

def allowed(recipe: Recipe, profile: dict, ing_map: dict[str, Ingredient]) -> bool:
    banned = set(DIET_EXCLUDES.get(profile.get("diet") or "omnivore", set())) | set(profile.get("avoid_flags") or [])
    dislikes = set(profile.get("dislikes") or [])
    if profile.get("max_time") and recipe.time > int(profile["max_time"]):
        return False
    for iid, _ in recipe.ing:
        if iid in dislikes:
            return False
        ing = ing_map.get(iid)
        if ing is None:
            return False
        if banned & set(ing.flags):
            return False
    return True


def recipe_nutrition(recipe: Recipe, ing_map: dict[str, Ingredient]) -> dict:
    kcal = prot = 0.0
    for iid, amt in recipe.ing:
        ing = ing_map[iid]
        g = ing.grams(amt)
        kcal += g * ing.kcal / 100
        prot += g * ing.p / 100
    return {"kcal": round(kcal), "protein": round(prot, 1)}


def recipe_shelf(recipe: Recipe, ing_map: dict[str, Ingredient], pantry: set[str]) -> int:
    vals = [ing_map[i].shelf for i, _ in recipe.ing if i not in pantry]
    return min(vals) if vals else 365


# ---------------------------------------------------------------- main solve

@dataclass
class Context:
    profile: dict
    days: int
    slots: list[str]
    people: int
    recipes: list[Recipe]
    ing_map: dict[str, Ingredient]
    options: dict[str, list[Option]]
    pantry: set[str]
    nutrition: dict[str, dict]
    shelf: dict[str, int]
    relaxed: bool = False  # perishability/repeat limits loosened because no strict plan exists


def make_context(profile: dict, days: int, meals_per_day: int, products: list[dict], coupons: list[dict],
                 extra_recipes: list[Recipe]) -> Context:
    prof = {**DEFAULT_PROFILE, **(profile or {})}
    slots_cfg = {**DEFAULT_SLOTS, **(prof.get("meal_slots") or {})}
    slots = [s for s in slots_cfg.get(str(meals_per_day), DEFAULT_SLOTS[str(meals_per_day)]) if s in SLOT_TYPES]
    if not slots:
        slots = DEFAULT_SLOTS[str(meals_per_day)]
    people = max(1, int(prof.get("people") or 1))
    pantry = set(prof.get("pantry") or [])

    mode = prof.get("recipe_mode") or "mix"
    pool: list[Recipe] = []
    if mode in ("mix", "library"):
        pool += list(library_recipes())
    pool += [r for r in extra_recipes if mode in ("mix", "ai") or r.source == "kept"]
    if mode == "ai" and len(pool) < 6:
        pool += list(library_recipes())  # never leave the optimizer with nothing

    ing_map: dict[str, Ingredient] = dict(ingredients())
    for r in pool:
        for iid, d in r.custom.items():
            ing_map.setdefault(iid, custom_ingredient(iid, d))

    options = build_options(products, ing_map, coupons)

    usable: list[Recipe] = []
    for r in pool:
        if not any(m in slots for m in r.meals):
            continue
        if not allowed(r, prof, ing_map):
            continue
        if any(i not in pantry and not options.get(i) for i, _ in r.ing):
            continue  # an ingredient is not sold in this store right now
        usable.append(r)
    seen, dedup = set(), []
    for r in usable:
        if r.id not in seen:
            seen.add(r.id)
            dedup.append(r)
    nutrition = {r.id: recipe_nutrition(r, ing_map) for r in dedup}
    shelf = {r.id: recipe_shelf(r, ing_map, pantry) for r in dedup}
    return Context(prof, days, slots, people, dedup, ing_map, options, pantry, nutrition, shelf)


def _score(r: Recipe, ctx: Context) -> float:
    s = r.rating
    if r.source in ("ai", "kept"):
        s += 0.4
    # bonus for using discounted products
    disc = sum(1 for i, _ in r.ing if ctx.options.get(i) and ctx.options[i][0].is_discount)
    s += 0.3 * min(disc, 3)
    pt = ctx.profile.get("protein_target")
    if pt:
        s += min(ctx.nutrition[r.id]["protein"] / 30.0, 1.0) * 0.5
    return s


def solve(ctx: Context, budget: float | None = None, time_limit: int = 10, forbid: dict | None = None,
          warm: dict | None = None) -> dict:
    D, P = ctx.days, ctx.people
    max_rep = max(1, min(int(ctx.profile.get("max_repeat") or 3), D))
    prob = pulp.LpProblem("mealplan", pulp.LpMinimize if budget is None else pulp.LpMaximize)

    elig = {t: [r for r in ctx.recipes if t in r.meals] for t in ctx.slots}
    for t, lst in elig.items():
        if not lst:
            raise PlanError(f"no_recipes:{t}")

    rid_idx = {r.id: i for i, r in enumerate(ctx.recipes)}
    c = {}
    for t in ctx.slots:
        for r in elig[t]:
            c[(r.id, t)] = pulp.LpVariable(f"c_{rid_idx[r.id]}_{t}", 0, min(max_rep, D), cat="Integer")

    for t in ctx.slots:
        prob += pulp.lpSum(c[(r.id, t)] for r in elig[t]) == D
        # perishability (Hall condition for deadline scheduling)
        thresholds = sorted({ctx.shelf[r.id] for r in elig[t] if ctx.shelf[r.id] < D})
        for k in thresholds:
            prob += pulp.lpSum(c[(r.id, t)] for r in elig[t] if ctx.shelf[r.id] <= k) <= k

    recipe_vars: dict[str, list] = {}
    for (rid, t), v in c.items():
        recipe_vars.setdefault(rid, []).append(v)
    for rid, vs in recipe_vars.items():
        prob += pulp.lpSum(vs) <= min(max_rep, D)
    if forbid:
        for (rid, t), mx in forbid.items():
            if (rid, t) in c:
                prob += c[(rid, t)] <= mx

    # ingredient needs and packs
    rec = {r.id: r for r in ctx.recipes}
    needs: dict[str, list] = {}
    for (rid, t), v in c.items():
        for iid, amt in rec[rid].ing:
            if iid in ctx.pantry:
                continue
            needs.setdefault(iid, []).append(v * (amt * P))
    n = {}
    cost_terms = []
    for iid, terms in needs.items():
        opts = ctx.options[iid]
        nv = []
        for j, o in enumerate(opts):
            var = pulp.LpVariable(f"n_{len(n)}", 0, None, cat="Integer")
            n[(iid, j)] = var
            nv.append(var * o.amount)
            cost_terms.append(var * o.price)
        prob += pulp.lpSum(nv) >= pulp.lpSum(terms)
    cost = pulp.lpSum(cost_terms)

    y = {rid: pulp.LpVariable(f"y_{rid_idx[rid]}", 0, 1, cat="Binary") for rid in recipe_vars}
    for rid, vs in recipe_vars.items():
        prob += y[rid] <= pulp.lpSum(vs)

    # nutrition (per person)
    pen = []
    kcal_t = ctx.profile.get("kcal_target")
    if kcal_t:
        share = sum(KCAL_SHARE[t] for t in ctx.slots)
        target = float(kcal_t) * share * D
        tot = pulp.lpSum(v * ctx.nutrition[rid]["kcal"] for (rid, t), v in c.items())
        dev = pulp.LpVariable("kcal_dev", 0)
        prob += dev >= tot - target
        prob += dev >= target - tot
        pen.append(dev * (1.0 / max(target, 1)) * 30)  # 10% off target ~ 3 points
    prot_t = ctx.profile.get("protein_target")
    if prot_t:
        share = sum(KCAL_SHARE[t] for t in ctx.slots)
        target = float(prot_t) * share * D
        totp = pulp.lpSum(v * ctx.nutrition[rid]["protein"] for (rid, t), v in c.items())
        short = pulp.LpVariable("prot_short", 0)
        prob += short >= target - totp
        pen.append(short * (1.0 / max(target, 1)) * 30)

    if budget is None:
        # cheapest plan; nutrition penalties expressed as euros, tiny variety tie-break
        prob += cost + 0.05 * pulp.lpSum(pen) * D - 0.01 * pulp.lpSum(y.values())
    else:
        prob += cost <= budget + 1e-6
        quality = pulp.lpSum(v * _score(rec[rid], ctx) for (rid, t), v in c.items())
        prob += quality + 2.0 * pulp.lpSum(y.values()) - pulp.lpSum(pen) - 0.02 * cost

    if warm:
        _warm_start(ctx, c, n, y, warm)
    prob.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=time_limit, gapRel=0.02, warmStart=bool(warm)))
    # 1 = optimal, 2 = integer-feasible (time limit hit with a valid solution)
    if prob.sol_status not in (pulp.LpSolutionOptimal, pulp.LpSolutionIntegerFeasible):
        if warm:
            _, _, wc = purchases(ctx, warm)
            return {"counts": warm, "cost": wc, "fallback": True}
        raise PlanError("infeasible")

    counts: dict[str, dict[str, int]] = {}
    for (rid, t), v in c.items():
        k = int(round(v.value() or 0))
        if k > 0:
            counts.setdefault(rid, {})[t] = k
    return {"counts": counts, "cost": round(sum((var.value() or 0) * ctx.options[iid][j].price for (iid, j), var in n.items()), 2)}


def _warm_start(ctx: Context, c: dict, n: dict, y: dict, counts: dict[str, dict[str, int]]) -> None:
    """Seed CBC with a known-feasible plan (e.g. the cheapest one) so it never starts empty-handed."""
    for (rid, t), v in c.items():
        v.setInitialValue(counts.get(rid, {}).get(t, 0))
    for rid, v in y.items():
        v.setInitialValue(1 if counts.get(rid) else 0)
    need, buys, _ = purchases(ctx, counts)
    for (iid, j), v in n.items():
        code = ctx.options[iid][j].code
        v.setInitialValue(buys.get(iid, {}).get(code, 0))


# ---------------------------------------------------------------- schedule + purchases

def schedule(ctx: Context, counts: dict[str, dict[str, int]]) -> list[dict[str, str]]:
    """Spread recipe counts over days, respecting shelf life; avoid same dish twice a day / two days running."""
    D = ctx.days
    plan: list[dict[str, str]] = [dict() for _ in range(D)]
    for t in ctx.slots:
        pool = []
        for rid, per in counts.items():
            pool += [rid] * per.get(t, 0)
        for d in range(D):
            remaining = sorted(pool, key=lambda r: ctx.shelf[r])

            def feasible_after(pick: str) -> bool:
                rest = list(remaining)
                rest.remove(pick)
                rest.sort(key=lambda r: ctx.shelf[r])
                return all(ctx.shelf[r] > d + 1 + i for i, r in enumerate(rest))

            today = set(plan[d].values())
            yesterday = set(plan[d - 1].values()) if d > 0 else set()
            cands = [r for r in dict.fromkeys(remaining) if ctx.shelf[r] > d]
            cands.sort(key=lambda r: (r in today, r in yesterday, ctx.shelf[r] if ctx.shelf[r] <= D else 999, -remaining.count(r)))
            pick = next((r for r in cands if feasible_after(r)), cands[0] if cands else remaining[0])
            plan[d][t] = pick
            pool.remove(pick)
    return plan


def purchases(ctx: Context, counts: dict[str, dict[str, int]]) -> tuple[dict[str, float], dict[str, dict[str, int]], float]:
    rec = {r.id: r for r in ctx.recipes}
    need: dict[str, float] = {}
    for rid, per in counts.items():
        k = sum(per.values())
        for iid, amt in rec[rid].ing:
            if iid in ctx.pantry:
                continue
            need[iid] = need.get(iid, 0) + amt * ctx.people * k
    buys, total = {}, 0.0
    for iid, q in need.items():
        cst, packs = cover_cost(q, ctx.options[iid])
        buys[iid] = packs
        total += cst
    return need, buys, round(total, 2)


def build_plan(ctx: Context, counts: dict[str, dict[str, int]], days_plan: list[dict[str, str]], budget: float | None,
               min_budget: float | None, extras: list[dict], lang: str = "hr") -> dict:
    rec = {r.id: r for r in ctx.recipes}
    need, buys, food_total = purchases(ctx, counts)

    # shopping list
    sections: dict[str, list] = {}
    savings = 0.0
    unit_cost: dict[str, float] = {}
    leftovers = []
    for iid, packs in buys.items():
        ing = ctx.ing_map[iid]
        opt_by_code = {o.code: o for o in ctx.options[iid]}
        bought_amt = 0.0
        spent = 0.0
        for code, k in packs.items():
            o = opt_by_code[code]
            bought_amt += o.amount * k
            spent += o.price * k
            ref = o.regular_price if (o.is_discount and o.regular_price) else o.shelf_price
            save = (ref - o.price) * k if ref and ref > o.price else 0.0
            savings += save
            sections.setdefault(ing.cat, []).append({
                "key": f"{iid}:{code}", "code": code, "name": o.name, "brand": o.brand, "ingredient_id": iid,
                "ingredient_hr": ing.hr, "ingredient_en": ing.en, "packs": k, "pack_amount": round(o.amount, 1),
                "unit": ing.unit, "pack_price": o.price, "total": round(o.price * k, 2), "is_discount": o.is_discount,
                "regular_price": o.regular_price, "coupon": o.coupon, "loose": o.loose,
                "need": round(need[iid], 1),
            })
        unit_cost[iid] = spent / bought_amt if bought_amt else 0
        left = bought_amt - need[iid]
        if left > (1 if ing.unit == "pc" else 30):
            leftovers.append({"ingredient_id": iid, "hr": ing.hr, "en": ing.en, "amount": round(left, 1), "unit": ing.unit})
    shopping = []
    for cat in CATEGORY_ORDER:
        if cat in sections:
            shopping.append({"cat": cat, "hr": CATEGORY_LABELS[cat]["hr"], "en": CATEGORY_LABELS[cat]["en"],
                             "items": sorted(sections[cat], key=lambda x: x["name"])})

    recipes_out = {}
    for rid in counts:
        r = rec[rid]
        ings = []
        serving_cost = 0.0
        for iid, amt in r.ing:
            ing = ctx.ing_map[iid]
            ings.append({"id": iid, "hr": ing.hr, "en": ing.en, "amount": round(amt * ctx.people, 2), "unit": ing.unit,
                         "pantry": iid in ctx.pantry})
            serving_cost += unit_cost.get(iid, 0) * amt
        recipes_out[rid] = {
            "id": rid, "hr": r.hr, "en": r.en, "time": r.time, "rating": r.rating, "source": r.source,
            "steps_hr": r.steps_hr, "steps_en": r.steps_en, "ingredients": ings, "servings": ctx.people,
            "kcal": ctx.nutrition[rid]["kcal"], "protein": ctx.nutrition[rid]["protein"],
            "cost_per_serving": round(serving_cost, 2), "times": sum(counts[rid].values()),
        }

    kcal = sum(ctx.nutrition[rid]["kcal"] * k for rid, per in counts.items() for k in per.values())
    prot = sum(ctx.nutrition[rid]["protein"] * k for rid, per in counts.items() for k in per.values())
    extras_total = round(sum((e.get("price") or 0) * (e.get("qty") or 1) for e in extras), 2)

    warnings = []
    if budget is not None and food_total > budget + 0.01:
        warnings.append("over_budget")
    if ctx.relaxed:
        warnings.append("freeze")
    return {
        "days": [{"day": d + 1, "meals": [{"slot": t, "recipe_id": dp[t]} for t in ctx.slots if t in dp]}
                 for d, dp in enumerate(days_plan)],
        "slots": ctx.slots,
        "recipes": recipes_out,
        "counts": counts,
        "shopping": shopping,
        "leftovers": sorted(leftovers, key=lambda x: x["hr"]),
        "totals": {
            "food": food_total, "savings": round(savings, 2), "extras": extras_total,
            "total": round(food_total + extras_total, 2), "budget": budget, "min_budget": min_budget,
        },
        "nutrition": {"kcal_per_day": round(kcal / ctx.days), "protein_per_day": round(prot / ctx.days, 1)},
        "people": ctx.people,
        "warnings": warnings,
    }


class _Evaluator:
    """Exact plan cost/quality for given recipe counts, with cached package-cover costs."""

    def __init__(self, ctx: Context):
        self.ctx = ctx
        self.rec = {r.id: r for r in ctx.recipes}
        self.cache: dict[tuple[str, float], float] = {}
        self.score = {r.id: _score(r, ctx) for r in ctx.recipes}
        share = sum(KCAL_SHARE[t] for t in ctx.slots)
        kt, pt = ctx.profile.get("kcal_target"), ctx.profile.get("protein_target")
        self.kcal_target = float(kt) * share * ctx.days if kt else None
        self.prot_target = float(pt) * share * ctx.days if pt else None

    def ing_cost(self, iid: str, need: float) -> float:
        key = (iid, round(need, 1))
        v = self.cache.get(key)
        if v is None:
            v = cover_cost(need, self.ctx.options[iid])[0]
            self.cache[key] = v
        return v

    def needs(self, counts: dict[str, dict[str, int]]) -> dict[str, float]:
        need: dict[str, float] = {}
        for rid, per in counts.items():
            k = sum(per.values())
            for iid, amt in self.rec[rid].ing:
                if iid not in self.ctx.pantry:
                    need[iid] = need.get(iid, 0) + amt * self.ctx.people * k
        return need

    def cost(self, counts) -> float:
        return round(sum(self.ing_cost(i, q) for i, q in self.needs(counts).items()), 2)

    def quality(self, counts, cost: float) -> float:
        q = sum(self.score[rid] * k for rid, per in counts.items() for k in per.values())
        q += 2.0 * len(counts)
        if self.kcal_target:
            tot = sum(self.ctx.nutrition[rid]["kcal"] * k for rid, per in counts.items() for k in per.values())
            q -= abs(tot - self.kcal_target) / self.kcal_target * 30
        if self.prot_target:
            totp = sum(self.ctx.nutrition[rid]["protein"] * k for rid, per in counts.items() for k in per.values())
            q -= max(0.0, self.prot_target - totp) / self.prot_target * 30
        return q - 0.02 * cost

    def feasible(self, counts) -> bool:
        ctx = self.ctx
        max_rep = max(1, min(int(ctx.profile.get("max_repeat") or 3), ctx.days))
        for rid, per in counts.items():
            if sum(per.values()) > max_rep:
                return False
        for t in ctx.slots:
            shelves = sorted(ctx.shelf[rid] for rid, per in counts.items() for _ in range(per.get(t, 0)))
            if any(s <= i for i, s in enumerate(shelves)):
                return False
        return True


def improve(ctx: Context, counts: dict[str, dict[str, int]], budget: float, time_limit: float = 8.0) -> dict[str, dict[str, int]]:
    """Best-improvement local search: replace one meal at a time while cost stays within budget."""
    import time as _time

    ev = _Evaluator(ctx)
    cur = {k: dict(v) for k, v in counts.items()}
    cur_cost = ev.cost(cur)
    cur_q = ev.quality(cur, cur_cost)
    elig = {t: [r.id for r in ctx.recipes if t in r.meals] for t in ctx.slots}
    deadline = _time.monotonic() + time_limit
    while _time.monotonic() < deadline:
        best = None
        for rid, per in list(cur.items()):
            for t, k in per.items():
                if k <= 0:
                    continue
                for nr in elig[t]:
                    if nr == rid:
                        continue
                    trial = {a: dict(b) for a, b in cur.items()}
                    trial[rid][t] -= 1
                    if trial[rid][t] == 0:
                        del trial[rid][t]
                        if not trial[rid]:
                            del trial[rid]
                    trial.setdefault(nr, {})[t] = trial.get(nr, {}).get(t, 0) + 1
                    if not ev.feasible(trial):
                        continue
                    c = ev.cost(trial)
                    if c > budget + 1e-6:
                        continue
                    q = ev.quality(trial, c)
                    if q > cur_q + 1e-6 and (best is None or q > best[0]):
                        best = (q, c, trial)
                if _time.monotonic() > deadline:
                    break
        if best is None:
            break
        cur_q, cur_cost, cur = best
    return cur


def relax(ctx: Context) -> None:
    """No strict plan exists (e.g. long plan, few long-lasting recipes): assume fresh items get frozen."""
    ctx.relaxed = True
    ctx.profile = {**ctx.profile, "max_repeat": ctx.days}
    ctx.shelf = {k: max(v, ctx.days + 1) for k, v in ctx.shelf.items()}


def min_budget(ctx: Context) -> tuple[float, dict]:
    try:
        res = solve(ctx, budget=None)
    except PlanError as e:
        if str(e).startswith("no_recipes") or ctx.relaxed:
            raise
        relax(ctx)
        res = solve(ctx, budget=None)
    _, _, total = purchases(ctx, res["counts"])
    return total, res


def alternatives(ctx: Context, plan: dict, day: int, slot: str, budget: float | None, limit: int = 8) -> list[dict]:
    """Recipes that could replace plan[day][slot], with exact price difference."""
    counts = {k: dict(v) for k, v in plan["counts"].items()}
    cur = plan["days"][day]["meals"]
    cur_rid = next(m["recipe_id"] for m in cur if m["slot"] == slot)
    _, _, base_total = purchases(ctx, counts)
    max_rep = max(1, int(ctx.profile.get("max_repeat") or 3))
    today = {m["recipe_id"] for m in cur}
    out = []
    for r in ctx.recipes:
        if r.id == cur_rid or slot not in r.meals or ctx.shelf[r.id] <= day:
            continue
        if sum(counts.get(r.id, {}).values()) >= max_rep:
            continue
        trial = {k: dict(v) for k, v in counts.items()}
        trial[cur_rid][slot] -= 1
        if trial[cur_rid][slot] == 0:
            del trial[cur_rid][slot]
            if not trial[cur_rid]:
                del trial[cur_rid]
        trial.setdefault(r.id, {})[slot] = trial.get(r.id, {}).get(slot, 0) + 1
        _, _, total = purchases(ctx, trial)
        out.append({
            "recipe_id": r.id, "hr": r.hr, "en": r.en, "source": r.source, "rating": r.rating, "time": r.time,
            "kcal": ctx.nutrition[r.id]["kcal"], "protein": ctx.nutrition[r.id]["protein"],
            "delta": round(total - base_total, 2), "new_total": total,
            "within_budget": budget is None or total <= budget + 0.01, "same_day": r.id in today,
        })
    out.sort(key=lambda a: (not a["within_budget"], a["same_day"], -a["rating"], a["delta"]))
    return out[:limit]


def apply_swap(ctx: Context, plan: dict, day: int, slot: str, new_rid: str, extras: list[dict], lang: str) -> dict:
    counts = {k: dict(v) for k, v in plan["counts"].items()}
    days_plan = [{m["slot"]: m["recipe_id"] for m in d["meals"]} for d in plan["days"]]
    old = days_plan[day][slot]
    counts[old][slot] -= 1
    if counts[old][slot] == 0:
        del counts[old][slot]
        if not counts[old]:
            del counts[old]
    counts.setdefault(new_rid, {})[slot] = counts.get(new_rid, {}).get(slot, 0) + 1
    days_plan[day][slot] = new_rid
    return build_plan(ctx, counts, days_plan, plan["totals"].get("budget"), plan["totals"].get("min_budget"), extras, lang)


def plan_for_budget(ctx: Context, budget: float, cheapest: dict[str, dict[str, int]], time_limit: int = 6) -> dict[str, dict[str, int]]:
    """Best plan within budget: MILP (warm-started) then local-search polish; never worse than the cheapest plan."""
    ev = _Evaluator(ctx)
    candidates = [cheapest]
    try:
        res = solve(ctx, budget=budget, time_limit=time_limit, warm=cheapest)
        if not res.get("fallback"):
            candidates.append(res["counts"])
    except PlanError:
        pass
    best, best_q = cheapest, -math.inf
    for cand in candidates:
        if not ev.feasible(cand):
            continue
        polished = improve(ctx, cand, budget, time_limit=4.0)
        c = ev.cost(polished)
        if c <= budget + 1e-6:
            q = ev.quality(polished, c)
            if q > best_q:
                best, best_q = polished, q
    return best

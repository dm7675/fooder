from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import logging
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select
from starlette.middleware.sessions import SessionMiddleware

from . import ai, coupons as coupons_mod, planner, prices
from .catalog import ingredients
from .config import settings
from .db import AIRecipe, Coupon, Extra, Plan, Store, init_db, kv_get, kv_set, session

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("fooder")

STATIC = Path(__file__).resolve().parent.parent / "static"

@asynccontextmanager
async def lifespan(_app):
    init_db()
    store = get_profile()["store_id"]

    def warm():
        try:
            prices.ensure_fresh(store)
        except Exception:
            log.exception("initial price import failed")
    threading.Thread(target=warm, daemon=True).start()
    yield


app = FastAPI(title="Fooder", docs_url=None, redoc_url=None, lifespan=lifespan)


# ---------------------------------------------------------------- auth

PUBLIC = {"/api/login", "/api/me", "/api/health"}


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path not in PUBLIC:
        if not _auth_ok(request):
            return JSONResponse({"detail": "auth"}, status_code=401)
    return await call_next(request)


app.add_middleware(
    SessionMiddleware, secret_key=settings.secret_key, session_cookie="fooder", max_age=60 * 60 * 24 * 120,
    same_site="lax", https_only=settings.secure_cookies,
)


def _auth_ok(request: Request) -> bool:
    if not settings.app_password:
        return not _on_render()
    return bool(request.session.get("ok"))


def _on_render() -> bool:
    import os
    return bool(os.environ.get("RENDER"))


class LoginIn(BaseModel):
    password: str


@app.post("/api/login")
def login(body: LoginIn, request: Request):
    if not settings.app_password:
        if _on_render():
            raise HTTPException(500, "APP_PASSWORD is not set on the server")
        return {"ok": True}
    if not hmac.compare_digest(body.password.encode(), settings.app_password.encode()):
        time.sleep(1.0)
        raise HTTPException(401, "wrong_password")
    request.session["ok"] = True
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


@app.get("/api/me")
def me(request: Request):
    return {"auth": _auth_ok(request), "password_required": bool(settings.app_password) or _on_render()}


@app.get("/api/health")
def health():
    return {"ok": True}


# ---------------------------------------------------------------- profile

def get_profile() -> dict:
    with session() as s:
        p = kv_get(s, "profile", {}) or {}
    prof = {**planner.DEFAULT_PROFILE, **p}
    if not prof.get("store_id"):
        prof["store_id"] = settings.default_store_id
    prof["meal_slots"] = {**planner.DEFAULT_SLOTS, **(prof.get("meal_slots") or {})}
    return prof


class ProfileIn(BaseModel):
    people: int | None = Field(None, ge=1, le=12)
    diet: str | None = None
    avoid_flags: list[str] | None = None
    dislikes: list[str] | None = None
    pantry: list[str] | None = None
    kcal_target: float | None = Field(None, ge=0, le=6000)
    protein_target: float | None = Field(None, ge=0, le=400)
    max_time: int | None = Field(None, ge=0, le=300)
    max_repeat: int | None = Field(None, ge=1, le=14)
    meal_slots: dict[str, list[str]] | None = None
    max_budget: float | None = Field(None, ge=1, le=5000)
    lang: str | None = None
    store_id: str | None = None
    recipe_mode: str | None = None
    ai_count: int | None = Field(None, ge=0, le=12)
    extras_in_budget: bool | None = None


NULLABLE = {"kcal_target", "protein_target", "max_time"}


@app.put("/api/profile")
def put_profile(body: ProfileIn):
    patch = body.model_dump(exclude_unset=True)
    for k in NULLABLE:
        if k in patch and not patch[k]:
            patch[k] = None
    if "diet" in patch and patch["diet"] not in planner.DIET_EXCLUDES:
        raise HTTPException(400, "bad diet")
    if "recipe_mode" in patch and patch["recipe_mode"] not in ("mix", "library", "ai"):
        raise HTTPException(400, "bad recipe_mode")
    if "lang" in patch and patch["lang"] not in ("hr", "en"):
        raise HTTPException(400, "bad lang")
    if patch.get("meal_slots"):
        for k, v in patch["meal_slots"].items():
            if k not in ("1", "2", "3") or len(v) != int(k) or any(x not in planner.SLOT_TYPES for x in v):
                raise HTTPException(400, "bad meal_slots")
    with session() as s:
        cur = kv_get(s, "profile", {}) or {}
        old_store = cur.get("store_id")
        cur.update({k: v for k, v in patch.items() if k in ProfileIn.model_fields})
        kv_set(s, "profile", cur)
    prof = get_profile()
    if patch.get("store_id") and patch["store_id"] != old_store:
        threading.Thread(target=prices.ensure_fresh, args=(prof["store_id"],), daemon=True).start()
    _MIN_CACHE.clear()
    return prof


@app.get("/api/bootstrap")
def bootstrap():
    prof = get_profile()
    with session() as s:
        stores = [{"id": st.id, "street": st.street, "number": st.number, "zip": st.zip, "city": st.city,
                   "lat": st.lat, "lon": st.lon} for st in s.scalars(select(Store))]
    return {
        "profile": prof,
        "stores": stores,
        "prices": prices.import_status(prof["store_id"]),
        "ingredients": [i.to_public() for i in ingredients().values()],
        "ai_enabled": ai.enabled(),
        "lidlplus_connected": coupons_mod.load_token() is not None,
        "default_store_id": settings.default_store_id,
    }


# ---------------------------------------------------------------- prices / products

class RefreshIn(BaseModel):
    force: bool = False


@app.post("/api/prices/refresh")
def refresh_prices(body: RefreshIn):
    store = get_profile()["store_id"]
    st = prices.import_store(store, force=body.force) if body.force else prices.ensure_fresh(store)
    _MIN_CACHE.clear()
    return st


@app.get("/api/prices/status")
def price_status():
    return prices.import_status(get_profile()["store_id"])


@app.get("/api/products/search")
def product_search(q: str = ""):
    if len(q.strip()) < 2:
        return []
    return prices.search_products(get_profile()["store_id"], q)


@app.get("/api/deals")
def deals(food_only: bool = True):
    rows = prices.discounted_food(get_profile()["store_id"], limit=400)
    if food_only:
        rows = [r for r in rows if r["ingredient_id"]]
    return rows


# ---------------------------------------------------------------- planning

class PlanParams(BaseModel):
    days: int = Field(..., ge=1, le=14)
    meals_per_day: int = Field(..., ge=1, le=3)
    budget: float | None = Field(None, ge=0)
    new_ai: bool = False
    title: str | None = None


_MIN_CACHE: dict[str, tuple[float, dict, bool]] = {}
_AI_LOCK = threading.Lock()


def _extras() -> list[dict]:
    with session() as s:
        return [_extra_dict(e) for e in s.scalars(select(Extra).order_by(Extra.created))]


def _ai_recipes(prof: dict, slots: list[str], force: bool) -> tuple[list[planner.Recipe], str | None]:
    """Kept AI recipes + this week's generated ones (cached per store/price date/diet)."""
    out: list[planner.Recipe] = []
    with session() as s:
        for row in s.scalars(select(AIRecipe).where(AIRecipe.kept.is_(True))):
            out.append(planner.Recipe.from_dict({**row.data, "source": "kept"}))
    if prof.get("recipe_mode") == "library" or not ai.enabled() or not prof.get("ai_count"):
        return out, None
    st = prices.import_status(prof["store_id"])
    key = ai.context_key(prof["store_id"], st.get("price_date"), prof, int(prof.get("ai_count") or 6))
    with _AI_LOCK:
        with session() as s:
            rows = list(s.scalars(select(AIRecipe).where(AIRecipe.context_key == key)))
        if rows and not force:
            out += [planner.Recipe.from_dict(r.data) for r in rows if not r.kept]
            return out, None
        try:
            discounted = prices.discounted_food(prof["store_id"], limit=150)
            gen = ai.generate(prof, discounted, int(prof.get("ai_count") or 6), slots)
        except Exception as e:
            log.warning("AI recipe generation failed: %s", e)
            out += [planner.Recipe.from_dict(r.data) for r in rows if not r.kept]
            return out, str(e)
        with session() as s:
            for r in s.scalars(select(AIRecipe).where(AIRecipe.context_key == key, AIRecipe.kept.is_(False))):
                s.delete(r)
            for r in gen:
                if not s.get(AIRecipe, r["id"]):
                    s.add(AIRecipe(id=r["id"], context_key=key, data=r))
        out += [planner.Recipe.from_dict(r) for r in gen]
        return out, None


def _products_for(prof: dict, recipes: list[planner.Recipe]) -> list[dict]:
    prods = prices.products_for_store(prof["store_id"])
    codes = {i.split(":", 1)[1] for r in recipes for i in r.custom}
    have = {p["code"] for p in prods}
    for code in codes - have:
        p = prices.product_by_code(prof["store_id"], code)
        if p:
            prods.append(p)
    return prods


def _context(prof: dict, days: int, mpd: int, extra_recipes: list[planner.Recipe]) -> planner.Context:
    prods = _products_for(prof, extra_recipes)
    if not prods:
        raise HTTPException(409, "no_prices")
    return planner.make_context(prof, days, mpd, prods, coupons_mod.active_coupons(), extra_recipes)


def _sig(prof: dict, days: int, mpd: int, recipes: list[planner.Recipe]) -> str:
    st = prices.import_status(prof["store_id"])
    raw = json.dumps([prof, days, mpd, st.get("price_date"), st.get("imported_at"), sorted(r.id for r in recipes),
                      coupons_mod.active_coupons()], sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def _cheapest(ctx: planner.Context, sig: str) -> tuple[float, dict]:
    if sig in _MIN_CACHE:
        mb, counts, relaxed = _MIN_CACHE[sig]
        if relaxed:
            planner.relax(ctx)
        return mb, counts
    try:
        mb, res = planner.min_budget(ctx)
    except planner.PlanError as e:
        raise HTTPException(422, str(e))
    if len(_MIN_CACHE) > 50:
        _MIN_CACHE.clear()
    _MIN_CACHE[sig] = (mb, res["counts"], ctx.relaxed)
    return mb, res["counts"]


@app.post("/api/plan/min")
def plan_min(body: PlanParams):
    prof = get_profile()
    prices.ensure_fresh(prof["store_id"])
    slots = planner.DEFAULT_SLOTS | prof["meal_slots"]
    extra, ai_error = _ai_recipes(prof, slots[str(body.meals_per_day)], body.new_ai)
    ctx = _context(prof, body.days, body.meals_per_day, extra)
    mb, _ = _cheapest(ctx, _sig(prof, body.days, body.meals_per_day, extra))
    ex = _extras()
    ex_total = round(sum((e["price"] or 0) * e["qty"] for e in ex), 2)
    offset = ex_total if prof.get("extras_in_budget") else 0
    return {
        "min_budget": round(mb + offset, 2), "max_budget": float(prof.get("max_budget") or 60),
        "extras_total": ex_total, "extras_in_budget": bool(prof.get("extras_in_budget")),
        "recipes_available": len(ctx.recipes), "ai_recipes": sum(1 for r in ctx.recipes if r.source in ("ai", "kept")),
        "ai_error": ai_error,
    }


@app.post("/api/plan")
def make_plan(body: PlanParams):
    prof = get_profile()
    slots = planner.DEFAULT_SLOTS | prof["meal_slots"]
    extra, ai_error = _ai_recipes(prof, slots[str(body.meals_per_day)], False)
    ctx = _context(prof, body.days, body.meals_per_day, extra)
    mb, cheapest = _cheapest(ctx, _sig(prof, body.days, body.meals_per_day, extra))
    ex = _extras()
    ex_total = round(sum((e["price"] or 0) * e["qty"] for e in ex), 2)
    offset = ex_total if prof.get("extras_in_budget") else 0
    budget = body.budget if body.budget is not None else mb + offset
    food_budget = max(mb, budget - offset)
    counts = cheapest if food_budget <= mb + 0.01 else planner.plan_for_budget(ctx, food_budget, cheapest)
    days_plan = planner.schedule(ctx, counts)
    data = planner.build_plan(ctx, counts, days_plan, round(budget, 2), round(mb + offset, 2), ex, prof["lang"])
    used = set(counts)
    data["ai_recipes"] = [r.to_dict() for r in ctx.recipes if r.id in used and r.source in ("ai", "kept")]
    data["store_id"] = prof["store_id"]
    data["price_date"] = prices.import_status(prof["store_id"]).get("price_date")
    data["ai_error"] = ai_error
    params = {"days": body.days, "meals_per_day": body.meals_per_day, "budget": round(budget, 2), "profile": prof}
    today = prices.today_local()
    title = body.title or f"{today.strftime('%d.%m.')} · {body.days}d × {body.meals_per_day}"
    with session() as s:
        p = Plan(title=title, params=params, data=data, checked=[])
        s.add(p)
        s.flush()
        pid = p.id
    return {"id": pid, "title": title, "params": params, "data": data, "checked": []}


def _plan_row(pid: int) -> Plan:
    with session() as s:
        p = s.get(Plan, pid)
        if not p:
            raise HTTPException(404, "plan not found")
        return p


@app.get("/api/plans")
def list_plans():
    with session() as s:
        rows = list(s.scalars(select(Plan).order_by(Plan.created.desc()).limit(50)))
        return [{"id": p.id, "title": p.title, "created": p.created.isoformat() + "Z", "params": {k: v for k, v in p.params.items() if k != "profile"},
                 "total": p.data.get("totals", {}).get("food")} for p in rows]


@app.get("/api/plans/{pid}")
def get_plan(pid: int):
    p = _plan_row(pid)
    return {"id": p.id, "title": p.title, "params": p.params, "data": p.data, "checked": p.checked or []}


@app.delete("/api/plans/{pid}")
def delete_plan(pid: int):
    with session() as s:
        p = s.get(Plan, pid)
        if p:
            s.delete(p)
    return {"ok": True}


class CheckIn(BaseModel):
    key: str
    checked: bool


@app.post("/api/plans/{pid}/check")
def check_item(pid: int, body: CheckIn):
    with session() as s:
        p = s.get(Plan, pid)
        if not p:
            raise HTTPException(404)
        cur = set(p.checked or [])
        (cur.add if body.checked else cur.discard)(body.key)
        p.checked = sorted(cur)
        return {"checked": p.checked}


def _plan_ctx(p: Plan) -> planner.Context:
    prof = {**get_profile(), **(p.params.get("profile") or {})}
    prof["store_id"] = p.data.get("store_id") or prof["store_id"]
    extra = [planner.Recipe.from_dict(r) for r in p.data.get("ai_recipes", [])]
    extra_ids = {r.id for r in extra}
    with session() as s:
        for row in s.scalars(select(AIRecipe)):
            if row.id not in extra_ids:
                extra.append(planner.Recipe.from_dict({**row.data, "source": "kept" if row.kept else "ai"}))
    ctx = _context(prof, p.params["days"], p.params["meals_per_day"], extra)
    if "freeze" in (p.data.get("warnings") or []):
        planner.relax(ctx)
    return ctx


@app.get("/api/plans/{pid}/alternatives")
def alternatives(pid: int, day: int, slot: str):
    p = _plan_row(pid)
    ctx = _plan_ctx(p)
    _ensure_plan_recipes(ctx, p)
    if not (0 <= day < len(p.data["days"])):
        raise HTTPException(400, "bad day")
    ex_total = p.data["totals"].get("extras", 0) if (p.params.get("profile") or {}).get("extras_in_budget") else 0
    budget = p.data["totals"].get("budget")
    return planner.alternatives(ctx, p.data, day, slot, (budget - ex_total) if budget is not None else None)


def _ensure_plan_recipes(ctx: planner.Context, p: Plan) -> None:
    have = {r.id for r in ctx.recipes}
    missing = [rid for rid in p.data["counts"] if rid not in have]
    if missing:
        # e.g. a library recipe's ingredient is no longer sold, or diet changed since the plan was made
        lib = {r.id: r for r in planner.library_recipes()}
        for rid in missing:
            r = lib.get(rid)
            if r and all(i in ctx.pantry or ctx.options.get(i) for i, _ in r.ing):
                ctx.recipes.append(r)
                ctx.nutrition[rid] = planner.recipe_nutrition(r, ctx.ing_map)
                ctx.shelf[rid] = planner.recipe_shelf(r, ctx.ing_map, ctx.pantry)
            else:
                raise HTTPException(409, "plan_outdated")


class SwapIn(BaseModel):
    day: int
    slot: str
    recipe_id: str


@app.post("/api/plans/{pid}/swap")
def swap(pid: int, body: SwapIn):
    p = _plan_row(pid)
    ctx = _plan_ctx(p)
    _ensure_plan_recipes(ctx, p)
    if body.recipe_id not in {r.id for r in ctx.recipes}:
        raise HTTPException(400, "unknown recipe")
    data = planner.apply_swap(ctx, p.data, body.day, body.slot, body.recipe_id, _extras(), get_profile()["lang"])
    used = set(data["counts"])
    data["ai_recipes"] = [r.to_dict() for r in ctx.recipes if r.id in used and r.source in ("ai", "kept")]
    for k in ("store_id", "price_date"):
        data[k] = p.data.get(k)
    with session() as s:
        row = s.get(Plan, pid)
        row.data = data
        keys = {f'{it["ingredient_id"]}:{it["code"]}' for sec in data["shopping"] for it in sec["items"]}
        row.checked = [k for k in (row.checked or []) if k in keys]
        checked = row.checked
    return {"id": pid, "title": p.title, "params": p.params, "data": data, "checked": checked}


# ---------------------------------------------------------------- recipes

@app.get("/api/recipes")
def recipes():
    ing = ingredients()
    out = []
    for r in planner.library_recipes():
        d = r.to_dict()
        d["nutrition"] = planner.recipe_nutrition(r, ing)
        out.append(d)
    with session() as s:
        for row in s.scalars(select(AIRecipe).order_by(AIRecipe.created.desc())):
            r = planner.Recipe.from_dict(row.data)
            m = dict(ing)
            for iid, cd in r.custom.items():
                m[iid] = planner.custom_ingredient(iid, cd)
            d = r.to_dict() | {"source": "ai", "kept": row.kept}
            try:
                d["nutrition"] = planner.recipe_nutrition(r, m)
            except KeyError:
                d["nutrition"] = None
            out.append(d)
    return out


class KeepIn(BaseModel):
    kept: bool


@app.post("/api/recipes/{rid}/keep")
def keep_recipe(rid: str, body: KeepIn):
    with session() as s:
        row = s.get(AIRecipe, rid)
        if not row:
            raise HTTPException(404)
        row.kept = body.kept
    _MIN_CACHE.clear()
    return {"ok": True}


# ---------------------------------------------------------------- extras (non-food & anything else)

def _extra_dict(e: Extra) -> dict:
    return {"id": e.id, "name": e.name, "product_code": e.product_code, "qty": e.qty, "price": e.price,
            "is_discount": e.is_discount, "checked": e.checked}


class ExtraIn(BaseModel):
    name: str | None = None
    product_code: str | None = None
    qty: int | None = Field(None, ge=1, le=99)
    price: float | None = Field(None, ge=0)
    checked: bool | None = None


@app.get("/api/extras")
def list_extras():
    store = get_profile()["store_id"]
    out = []
    with session() as s:
        for e in s.scalars(select(Extra).order_by(Extra.created)):
            if e.product_code:
                p = prices.product_by_code(store, e.product_code)
                if p and (p["price"] != e.price or p["is_discount"] != e.is_discount):
                    e.price, e.is_discount = p["price"], p["is_discount"]
            out.append(_extra_dict(e))
    return out


@app.post("/api/extras")
def add_extra(body: ExtraIn):
    store = get_profile()["store_id"]
    name, price, disc = (body.name or "").strip(), body.price, False
    if body.product_code:
        p = prices.product_by_code(store, body.product_code)
        if not p:
            raise HTTPException(404, "product not found")
        name, price, disc = p["name"], p["price"], p["is_discount"]
    if not name:
        raise HTTPException(400, "name required")
    with session() as s:
        ex = s.scalars(select(Extra).where(Extra.product_code == body.product_code)).first() if body.product_code else None
        if ex:
            ex.qty = min(99, ex.qty + (body.qty or 1))
        else:
            ex = Extra(name=name[:300], product_code=body.product_code, qty=body.qty or 1, price=price, is_discount=disc)
            s.add(ex)
        s.flush()
        return _extra_dict(ex)


@app.patch("/api/extras/{eid}")
def update_extra(eid: int, body: ExtraIn):
    with session() as s:
        e = s.get(Extra, eid)
        if not e:
            raise HTTPException(404)
        for k, v in body.model_dump(exclude_unset=True).items():
            if k in ("qty", "checked", "name", "price") and v is not None:
                setattr(e, k, v)
        return _extra_dict(e)


@app.delete("/api/extras/{eid}")
def delete_extra(eid: int):
    with session() as s:
        e = s.get(Extra, eid)
        if e:
            s.delete(e)
    return {"ok": True}


@app.post("/api/extras/clear_checked")
def clear_checked_extras():
    with session() as s:
        for e in s.scalars(select(Extra).where(Extra.checked.is_(True))):
            s.delete(e)
    return {"ok": True}


# ---------------------------------------------------------------- coupons

class CouponIn(BaseModel):
    title: str | None = None
    product_code: str | None = None
    kind: str | None = None
    value: float | None = Field(None, ge=0)
    valid_until: dt.date | None = None
    active: bool | None = None


@app.get("/api/coupons")
def list_coupons():
    return coupons_mod.all_coupons()


@app.post("/api/coupons")
def add_coupon(body: CouponIn):
    if body.kind not in ("percent", "price", "amount"):
        raise HTTPException(400, "bad kind")
    store = get_profile()["store_id"]
    pname = None
    if body.product_code:
        p = prices.product_by_code(store, body.product_code)
        if not p:
            raise HTTPException(404, "product not found")
        pname = p["name"]
    with session() as s:
        c = Coupon(source="manual", title=(body.title or pname or "Kupon")[:300], product_code=body.product_code,
                   product_name=pname, kind=body.kind, value=body.value, valid_until=body.valid_until, active=True)
        s.add(c)
        s.flush()
        out = coupons_mod.coupon_to_dict(c)
    _MIN_CACHE.clear()
    return out


@app.patch("/api/coupons/{cid}")
def update_coupon(cid: int, body: CouponIn):
    store = get_profile()["store_id"]
    patch = body.model_dump(exclude_unset=True)
    with session() as s:
        c = s.get(Coupon, cid)
        if not c:
            raise HTTPException(404)
        if "product_code" in patch:
            if patch["product_code"]:
                p = prices.product_by_code(store, patch["product_code"])
                if not p:
                    raise HTTPException(404, "product not found")
                c.product_code, c.product_name = p["code"], p["name"]
            else:
                c.product_code, c.product_name = None, None
        if "kind" in patch and patch["kind"] in ("percent", "price", "amount"):
            c.kind = patch["kind"]
        for k in ("value", "valid_until", "active", "title"):
            if k in patch and (patch[k] is not None or k in ("value", "valid_until")):
                setattr(c, k, patch[k])
        out = coupons_mod.coupon_to_dict(c)
    _MIN_CACHE.clear()
    return out


@app.delete("/api/coupons/{cid}")
def delete_coupon(cid: int):
    with session() as s:
        c = s.get(Coupon, cid)
        if c:
            s.delete(c)
    _MIN_CACHE.clear()
    return {"ok": True}


class TokenIn(BaseModel):
    refresh_token: str = Field(..., min_length=10)


@app.post("/api/lidlplus/token")
def lidl_token(body: TokenIn):
    coupons_mod.save_token(body.refresh_token)
    try:
        res = coupons_mod.sync_lidlplus(get_profile()["store_id"])
    except Exception as e:
        coupons_mod.delete_token()
        raise HTTPException(400, f"Lidl Plus login failed: {e}")
    _MIN_CACHE.clear()
    return res


@app.delete("/api/lidlplus/token")
def lidl_logout():
    coupons_mod.delete_token()
    return {"ok": True}


@app.post("/api/lidlplus/sync")
def lidl_sync():
    try:
        res = coupons_mod.sync_lidlplus(get_profile()["store_id"])
    except RuntimeError as e:
        raise HTTPException(400, str(e))
    _MIN_CACHE.clear()
    return res


@app.post("/api/lidlplus/activate/{cid}")
def lidl_activate(cid: int):
    try:
        return coupons_mod.activate_lidlplus(cid)
    except RuntimeError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, f"Lidl Plus: {e}")


# ---------------------------------------------------------------- static / PWA

@app.get("/sw.js")
def sw():
    return FileResponse(STATIC / "sw.js", media_type="application/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(STATIC / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/static", StaticFiles(directory=STATIC), name="static")

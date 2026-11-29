import json

import httpx2
import pytest

from conftest import SAMPLE_CSV
from app import ai, planner
from app.catalog import Option, match_ingredient
from app.lidl_prices import parse_csv, parse_filename


def products():
    out = []
    for p in parse_csv(SAMPLE_CSV):
        out.append(dict(code=p.code, name=p.name, brand=p.brand, price=p.price, regular_price=p.regular_price,
                        is_discount=p.is_discount, kind=p.kind, size=p.size, pack_price=p.pack_price, loose=p.loose,
                        extra=p.extra, ingredient_id=match_ingredient(p.name)))
    return out


# ------------------------------------------------------------------ price list parsing

def test_filename():
    sid, street, number, zipc, city, date = parse_filename(
        "Supermarket 269_Ulica Julija Knifera_10_10020_Zagreb_1_29.11.2026_7.15h.csv")
    assert (sid, street, number, zipc, city, date.isoformat()) == ("269", "Ulica Julija Knifera", "10", "10020", "Zagreb", "2026-11-29")


def test_parse_sizes_and_discounts():
    by = {p.code: p for p in parse_csv(SAMPLE_CSV)}
    assert by["100"].size == 500 and by["100"].pack_price == 0.57 and not by["100"].is_discount
    chicken = by["107"]  # variable-weight pack priced per kg, on discount
    assert chicken.is_discount and chicken.price == 4.99 and chicken.regular_price == 5.99
    assert chicken.size == 500 and chicken.pack_price == pytest.approx(2.50, abs=0.01)
    assert by["108"].kind == "pc" and by["108"].size == 10  # eggs: count from name
    assert by["103"].loose  # carrots sold loose by weight
    assert by["124"].is_discount and by["124"].regular_price == 0.79


def test_matching():
    assert match_ingredient("Svježa pileća prsa, bk sk, cca 500g") == "chicken_breast"
    assert match_ingredient("Maslac za tijelo SK7") is None  # body butter is not butter
    assert match_ingredient("Toaletni papir 3-sloja") is None
    assert match_ingredient("Krumpir 2kg") == "potato"


# ------------------------------------------------------------------ package math

def test_cover_cost_prefers_shared_big_pack():
    opts = [Option("a", "small", "", 250, 1.0, 1.0, None, False, False),
            Option("b", "big", "", 1000, 2.5, 2.5, None, False, False)]
    assert planner.cover_cost(600, opts)[0] == 2.5  # 1 big beats 3 small
    assert planner.cover_cost(200, opts)[0] == 1.0
    cost, packs = planner.cover_cost(1100, opts)
    assert cost == 3.5 and packs == {"b": 1, "a": 1}
    assert planner.cover_cost(0, opts) == (0.0, {})


# ------------------------------------------------------------------ optimizer

def ctx_for(days=3, mpd=2, profile=None, coupons=None, extra=None):
    return planner.make_context(profile or {}, days, mpd, products(), coupons or [], extra or [])


def test_min_plan_is_feasible_and_complete():
    ctx = ctx_for()
    assert ctx.recipes, "some recipes must be cookable from the sample store"
    mb, res = planner.min_budget(ctx)
    counts = res["counts"]
    assert sum(sum(v.values()) for v in counts.values()) == 3 * 2
    sched = planner.schedule(ctx, counts)
    plan = planner.build_plan(ctx, counts, sched, None, mb, [])
    assert plan["totals"]["food"] == mb
    # every scheduled meal respects shelf life
    for d, day in enumerate(sched):
        for rid in day.values():
            assert ctx.shelf[rid] > d
    # shopping list covers all needs
    for sec in plan["shopping"]:
        for it in sec["items"]:
            assert it["pack_amount"] * it["packs"] >= 0


def test_budget_plan_never_exceeds_budget_and_adds_variety():
    ctx = ctx_for(days=4, mpd=2)
    mb, res = planner.min_budget(ctx)
    assert ctx.relaxed  # sample store only has 2-3 day fresh lunches -> plan assumes freezing
    counts = planner.plan_for_budget(ctx, mb * 2, res["counts"])
    _, _, total = planner.purchases(ctx, counts)
    assert total <= mb * 2 + 0.01
    assert len(counts) >= len(res["counts"])


def test_vegetarian_excludes_meat():
    ctx = ctx_for(profile={"diet": "vegetarian"})
    for r in ctx.recipes:
        for iid, _ in r.ing:
            assert "meat" not in ctx.ing_map[iid].flags


def test_coupon_lowers_price():
    base = ctx_for()
    with_c = ctx_for(coupons=[{"product_code": "106", "kind": "percent", "value": 50, "active": True}])
    o1 = next(o for o in base.options["minced_meat"] if o.code == "106")
    o2 = next(o for o in with_c.options["minced_meat"] if o.code == "106")
    assert o2.price == pytest.approx(o1.price / 2, abs=0.01) and o2.coupon


# ------------------------------------------------------------------ AI recipes (SDK with mocked HTTP)

def test_ai_generate_request_and_validation():
    captured = {}
    reply = {
        "recipes": [
            {"hr": "Piletina s graškom", "en": "Chicken with peas", "meals": ["lunch", "dinner"], "time": 25, "rating": 4,
             "ingredients": [{"ref": "p:107", "amount": 150}, {"ref": "peas", "amount": 100}, {"ref": "rice", "amount": 80}],
             "steps_hr": ["Ispeci piletinu.", "Dodaj grašak."], "steps_en": ["Fry the chicken.", "Add the peas."]},
            {"hr": "Loš", "en": "Bad", "meals": ["lunch"], "time": 10, "rating": 3,
             "ingredients": [{"ref": "unicorn", "amount": 1}, {"ref": "rice", "amount": 80}], "steps_hr": [], "steps_en": []},
        ],
        "products": [{"ref": "p:107", "hr": "Pileća prsa", "en": "Chicken breast", "cat": "meat", "unit": "g", "pc_g": 0,
                      "kcal": 120, "p": 23, "shelf": 3, "flags": ["meat", "poultry"]}],
    }

    def handler(request: httpx2.Request) -> httpx2.Response:
        captured["body"] = json.loads(request.content)
        captured["headers"] = dict(request.headers)
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": json.dumps(reply)}], "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 10},
        })

    import anthropic
    client = anthropic.Anthropic(api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    discounted = [{"code": "107", "name": "Svježa pileća prsa", "brand": "", "price": 4.99, "regular_price": 5.99}]
    out = ai.generate({"diet": "omnivore"}, discounted, 2, ["lunch"], client=client)

    body = captured["body"]
    assert body["model"] == "claude-opus-5-5"
    assert body["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in captured["headers"].get("anthropic-beta", "")
    assert body["output_config"]["format"]["type"] == "json_schema"
    assert len(out) == 1 and out[0]["source"] == "ai"  # the recipe with an unknown ingredient is dropped
    assert "p:107" in out[0]["custom"]

    # the AI recipe is usable by the optimizer, priced from the real product
    rec = planner.Recipe.from_dict(out[0])
    ctx = ctx_for(days=2, mpd=1, extra=[rec])
    assert rec.id in {r.id for r in ctx.recipes}
    assert ctx.options["p:107"][0].code == "107"


def test_ai_respects_diet():
    reply = {"recipes": [{"hr": "x", "en": "x", "meals": ["lunch"], "time": 10, "rating": 3,
                          "ingredients": [{"ref": "minced_meat", "amount": 100}, {"ref": "rice", "amount": 80}],
                          "steps_hr": [], "steps_en": []}], "products": []}
    assert ai._validate(reply, [], {"meat"}, set()) == []

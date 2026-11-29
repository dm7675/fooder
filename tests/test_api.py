import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, insert

from conftest import SAMPLE_CSV


@pytest.fixture(scope="module")
def client(monkeypatch_module):
    from app import main, prices
    from app.catalog import match_ingredient
    from app.db import PriceImport, Product, init_db, session, utcnow
    from app.lidl_prices import parse_csv

    # no network: pretend prices are fresh and load the sample price list for the default store
    monkeypatch_module.setattr(prices, "ensure_fresh", lambda store_id: prices.import_status(store_id))
    monkeypatch_module.setattr(prices, "is_stale", lambda store_id: False)
    init_db()
    today = dt.date.today()
    with session() as s:
        s.execute(delete(Product))
        rows = [dict(store_id="269", code=p.code, name=p.name, brand=p.brand, price=p.price, regular_price=p.regular_price,
                     is_discount=p.is_discount, kind=p.kind, size=p.size, pack_price=p.pack_price, loose=p.loose,
                     unit_raw=p.unit_raw, extra=p.extra, ingredient_id=match_ingredient(p.name), price_date=today)
                for p in parse_csv(SAMPLE_CSV)]
        s.execute(insert(Product), rows)
        s.merge(PriceImport(store_id="269", price_date=today, imported_at=utcnow(), count=len(rows)))
    with TestClient(main.app) as c:
        yield c


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def test_auth_required(client):
    assert client.get("/api/bootstrap").status_code == 401
    assert client.post("/api/login", json={"password": "nope"}).status_code == 401
    assert client.post("/api/login", json={"password": "pw"}).status_code == 200
    assert client.get("/api/bootstrap").status_code == 200


def test_full_flow(client):
    client.post("/api/login", json={"password": "pw"})
    boot = client.get("/api/bootstrap").json()
    assert boot["profile"]["store_id"] == "269"
    assert any(s["id"] == "269" and s["lat"] for s in boot["stores"])

    mi = client.post("/api/plan/min", json={"days": 3, "meals_per_day": 2}).json()
    assert mi["min_budget"] > 0

    r = client.post("/api/plan", json={"days": 3, "meals_per_day": 2, "budget": mi["min_budget"] * 1.5})
    assert r.status_code == 200, r.text
    plan = r.json()
    assert len(plan["data"]["days"]) == 3
    assert plan["data"]["totals"]["food"] <= mi["min_budget"] * 1.5 + 0.01
    pid = plan["id"]

    alts = client.get(f"/api/plans/{pid}/alternatives", params={"day": 0, "slot": plan["data"]["slots"][-1]}).json()
    if alts:
        sw = client.post(f"/api/plans/{pid}/swap", json={"day": 0, "slot": plan["data"]["slots"][-1], "recipe_id": alts[0]["recipe_id"]})
        assert sw.status_code == 200, sw.text
        assert sw.json()["data"]["days"][0]["meals"][-1]["recipe_id"] == alts[0]["recipe_id"]

    key = plan["data"]["shopping"][0]["items"][0]["key"]
    assert key in client.post(f"/api/plans/{pid}/check", json={"key": key, "checked": True}).json()["checked"]


def test_extras_and_coupons(client):
    client.post("/api/login", json={"password": "pw"})
    found = client.get("/api/products/search", params={"q": "toaletni"}).json()
    assert found and found[0]["code"] == "120"
    e = client.post("/api/extras", json={"product_code": "120", "qty": 2}).json()
    assert e["price"] == 2.59 and e["qty"] == 2
    free = client.post("/api/extras", json={"name": "Baterije"}).json()
    assert free["price"] is None
    assert len(client.get("/api/extras").json()) == 2

    c = client.post("/api/coupons", json={"product_code": "106", "kind": "percent", "value": 20}).json()
    assert c["product_name"].startswith("Mljeveno")
    assert client.patch(f"/api/coupons/{c['id']}", json={"active": False}).json()["active"] is False

    client.put("/api/profile", json={"extras_in_budget": True})
    mi = client.post("/api/plan/min", json={"days": 2, "meals_per_day": 1}).json()
    assert mi["extras_total"] == round(2 * 2.59, 2)


def test_profile_validation(client):
    client.post("/api/login", json={"password": "pw"})
    assert client.put("/api/profile", json={"diet": "carnivore"}).status_code == 400
    assert client.put("/api/profile", json={"meal_slots": {"2": ["breakfast"]}}).status_code == 400
    ok = client.put("/api/profile", json={"meal_slots": {"2": ["lunch", "dinner"]}, "people": 2}).json()
    assert ok["meal_slots"]["2"] == ["lunch", "dinner"] and ok["people"] == 2
    client.put("/api/profile", json={"people": 1})

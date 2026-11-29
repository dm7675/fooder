"""Coupons: manual entry + Lidl Plus (unofficial API via the community `lidl-plus` package)."""
from __future__ import annotations

import base64
import datetime as dt
import difflib
import hashlib
import logging
import re

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select

from .config import settings
from .db import Coupon, KV, Product, kv_get, kv_set, session

log = logging.getLogger(__name__)
TOKEN_KEY = "lidlplus_token"


def _fernet() -> Fernet:
    key = base64.urlsafe_b64encode(hashlib.sha256(("lidlplus:" + settings.secret_key).encode()).digest())
    return Fernet(key)


def save_token(token: str) -> None:
    with session() as s:
        kv_set(s, TOKEN_KEY, _fernet().encrypt(token.strip().encode()).decode())


def load_token() -> str | None:
    with session() as s:
        enc = kv_get(s, TOKEN_KEY)
    if not enc:
        return None
    try:
        return _fernet().decrypt(enc.encode()).decode()
    except InvalidToken:
        return None  # SECRET_KEY changed


def delete_token() -> None:
    with session() as s:
        row = s.get(KV, TOKEN_KEY)
        if row:
            s.delete(row)


def coupon_to_dict(c: Coupon) -> dict:
    return {
        "id": c.id, "source": c.source, "external_id": c.external_id, "title": c.title, "description": c.description,
        "product_code": c.product_code, "product_name": c.product_name, "kind": c.kind, "value": c.value,
        "valid_until": c.valid_until.isoformat() if c.valid_until else None, "active": c.active,
        "activated": bool((c.raw or {}).get("_activated") or (c.raw or {}).get("isActivated")),
    }


def all_coupons() -> list[dict]:
    with session() as s:
        return [coupon_to_dict(c) for c in s.scalars(select(Coupon).order_by(Coupon.valid_until.is_(None), Coupon.valid_until))]


def active_coupons() -> list[dict]:
    today = dt.date.today()
    return [c for c in all_coupons() if c["active"] and c["product_code"] and (not c["valid_until"] or c["valid_until"] >= today.isoformat())]


# ------------------------------------------------------------ Lidl Plus

def _api(token: str):
    from lidlplus import LidlPlusApi  # imported lazily: optional integration
    return LidlPlusApi("hr", "HR", refresh_token=token)


def _walk(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def _date(v) -> dt.date | None:
    if not v:
        return None
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


PCT = re.compile(r"(\d{1,2})\s*%")
EUR = re.compile(r"(\d+[.,]\d{2})\s*(?:€|eur)", re.I)


def parse_lidl_coupons(data) -> list[dict]:
    """Pull coupon-like objects out of the Lidl Plus response (its shape changes between app versions)."""
    out, seen = [], set()
    for d in _walk(data):
        cid = d.get("id") or d.get("couponId") or d.get("promotionId")
        title = d.get("title") or d.get("offerTitle") or d.get("name")
        if not cid or not isinstance(title, str) or cid in seen:
            continue
        seen.add(cid)
        desc = " ".join(str(d.get(k) or "") for k in ("offerDescriptionShort", "offerDescription", "description", "subtitle", "discount", "discountText")).strip()
        text = f"{title} {desc}"
        kind, value = "percent", None
        if isinstance(d.get("discount"), dict):
            dv = d["discount"]
            value = dv.get("value") or dv.get("amount")
            if str(dv.get("type", "")).lower().startswith(("abs", "amount", "fix")):
                kind = "amount"
        if value is None:
            m = PCT.search(text)
            if m:
                kind, value = "percent", float(m.group(1))
            else:
                m = EUR.search(text)
                if m:
                    kind, value = "price", float(m.group(1).replace(",", "."))
        end = None
        for k in ("endValidityDate", "validityEnd", "endDate", "validTo", "expirationDate"):
            if d.get(k):
                end = _date(d[k])
                break
        if not end and isinstance(d.get("validity"), dict):
            end = _date(d["validity"].get("end") or d["validity"].get("endDate"))
        out.append({
            "external_id": str(cid), "title": title.strip(), "description": desc[:500], "kind": kind,
            "value": float(value) if value is not None else None, "valid_until": end,
            "raw": {k: v for k, v in d.items() if isinstance(v, (str, int, float, bool)) or v is None},
        })
    return out


STOP = {"popust", "popusta", "lidl", "plus", "kupon", "na", "za", "od", "do", "sve", "svi", "kod", "uz", "the", "and",
        "kupnju", "kupnje", "kom", "pakiranje", "artikle", "proizvode", "eur"}


def best_product_match(store_id: str, title: str) -> tuple[str, str] | None:
    words = [w for w in re.findall(r"[a-zčćžšđ]{3,}", title.lower()) if w not in STOP]
    if not words:
        return None
    with session() as s:
        cands = []
        for w in words[:4]:
            cands += list(s.scalars(select(Product).where(Product.store_id == store_id, Product.name.ilike(f"%{w[:6]}%")).limit(80)))
    if not cands:
        return None
    best = max(cands, key=lambda p: (sum(w[:6] in p.name.lower() for w in words),
                                    difflib.SequenceMatcher(None, title.lower(), p.name.lower()).ratio()))
    score = sum(w[:6] in best.name.lower() for w in words)
    return (best.code, best.name) if score >= 1 else None


def sync_lidlplus(store_id: str) -> dict:
    token = load_token()
    if not token:
        raise RuntimeError("not_connected")
    api = _api(token)
    try:
        data = api.coupons()
    except KeyError as e:
        # token endpoint answered without an access token -> refresh token rejected
        log.warning("Lidl Plus token rejected (%s)", e)
        raise RuntimeError("token invalid or expired – run `lidl-plus auth` again") from e
    except Exception as e:
        log.exception("Lidl Plus sync failed")
        raise RuntimeError(f"Lidl Plus: {e}") from e
    if api.refresh_token and api.refresh_token != token:
        save_token(api.refresh_token)  # tokens rotate
    items = parse_lidl_coupons(data)
    added = updated = 0
    with session() as s:
        existing = {c.external_id: c for c in s.scalars(select(Coupon).where(Coupon.source == "lidlplus"))}
        for it in items:
            c = existing.get(it["external_id"])
            if c is None:
                c = Coupon(source="lidlplus", external_id=it["external_id"], title=it["title"])
                s.add(c)
                added += 1
                m = best_product_match(store_id, it["title"])
                if m:
                    c.product_code, c.product_name = m
            else:
                updated += 1
            c.title, c.description, c.raw = it["title"], it["description"], it["raw"]
            c.valid_until = it["valid_until"]
            if it["value"] is not None:
                c.kind, c.value = it["kind"], it["value"]
    return {"found": len(items), "added": added, "updated": updated}


def activate_lidlplus(coupon_id: int) -> dict:
    token = load_token()
    if not token:
        raise RuntimeError("not_connected")
    with session() as s:
        c = s.get(Coupon, coupon_id)
        if not c or c.source != "lidlplus":
            raise RuntimeError("not_found")
        ext = c.external_id
    api = _api(token)
    res = api.activate_coupon(ext)
    if api.refresh_token and api.refresh_token != token:
        save_token(api.refresh_token)
    with session() as s:
        c = s.get(Coupon, coupon_id)
        c.raw = {**(c.raw or {}), "_activated": True}
    return {"ok": True, "response": res if isinstance(res, (dict, list)) else str(res)}

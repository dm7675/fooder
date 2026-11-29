# Fooder

Personal meal planner built on **real Lidl Croatia prices**. Pick 1–3 meals a day and a number of days. The app works out the cheapest possible plan (the minimum budget), and you choose any budget between that and your own maximum. It returns a day-by-day meal plan, recipes in Croatian and English, and a shopping list with exact packs and prices from your store. Phone-first PWA: add it to your home screen.

## How it works

| Part | What it does |
|---|---|
| **Prices** (`app/lidl_prices.py`, `app/prices.py`) | Croatian law (NN 75/2025) requires Lidl to publish a daily price list per store. The app downloads the CSV for your store from `lidl.hr/c/cijene/s10073252` once a day, around 07:30. It gets every product, regular and discount price, and the real pack size; per-kg packs like "cca 500g" are converted to the pack price. |
| **Ingredients** (`app/data/ingredients.json`) | 86 ingredients with HR/EN names, nutrition, shelf life and rules that match real Lidl product names. Flavoured snacks, pastries and the like are filtered out. |
| **Recipes** (`app/data/recipes.json` + `app/ai.py`) | 52 real everyday recipes (Croatian and international), plus **Claude-generated recipes** built around this week's discounts (optional). AI recipes you like can be saved to your library. |
| **Optimizer** (`app/planner.py`) | An integer program (PuLP/CBC) picks recipes and whole packs together, so leftovers get reused across meals. It respects diet and allergies, freshness (fresh meat early in the plan), max repeats, and optional calorie and protein targets. A local-search pass then improves the plan within your budget. More budget means more variety and better-rated dishes. |
| **Shopping list** | Grouped by store section, with checkboxes that keep working offline. Shows discounts, coupons and leftovers. You can add **any other Lidl product** (toilet paper, detergent…) or a free-text item. Whether those count toward the budget is a toggle. |
| **Coupons** (`app/coupons.py`) | Manual coupons (−%, new price, € off) linked to a product. **Lidl Plus** (optional, unofficial) imports your personal coupons and can activate them. |
| **Store** | Map of all Croatian Lidl stores (OpenStreetMap). Default: **Lidl Ulica Julija Knifera 10, Novi Zagreb (Središće)**, store 269. |

## Run locally

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # Windows (Linux/macOS: .venv/bin/pip)
cp .env.example .env                                # set APP_PASSWORD, optionally ANTHROPIC_API_KEY
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000. Without `DATABASE_URL`, data is stored in `fooder.db` (SQLite).

Tests: `.venv/Scripts/python -m pytest -q`

## Deploy to Render

1. **Database:** create a free Postgres at [neon.tech](https://neon.tech) and copy the connection string (`postgresql://…`). Render's own free Postgres expires, so Neon is the better choice.
2. **Push this repo to GitHub.**
3. In Render: **New → Blueprint**, select the repo. `render.yaml` sets everything up. Fill in:
   - `APP_PASSWORD`: your app password
   - `DATABASE_URL`: the Neon string
   - `ANTHROPIC_API_KEY`: optional, from console.anthropic.com; enables AI recipes. Each new set of AI recipes is one Claude call, cached per store, price date and diet, so it costs a few cents a week.
4. Open the URL on your phone → browser menu → **Add to Home Screen**.

Notes for the free plan: the service sleeps after about 15 minutes, so the first open takes up to a minute. It also has little CPU, so building a plan can take 20–40 seconds; the solver has time limits, so it never hangs. The $7/month instance removes both problems.

## Lidl Plus (optional, unofficial)

Lidl has no public API. The app uses the community [`lidl-plus`](https://pypi.org/project/lidl-plus/) package, which talks to the same servers as the Lidl Plus phone app. This is against Lidl's terms of use and can stop working whenever Lidl changes their app; everything else in Fooder works without it.

Get a refresh token once, on a computer with Chrome or Firefox:

```bash
pip install "lidl-plus[auth]"
lidl-plus --language=hr --country=HR auth
```

Log in when the browser opens, copy the printed refresh token, and paste it into **Coupons → Lidl Plus** in the app. It is stored encrypted with `SECRET_KEY`. If you change `SECRET_KEY` you'll need to paste it again.

Coupons that can't be matched to a product automatically can be linked by hand (**Link to product**). A coupon only affects prices once it is linked.

## Settings you can change

People in the household (all quantities scale), diet (everything / vegetarian / pescatarian / vegan), things you don't eat (pork, beef, gluten, dairy, eggs, fish, nuts, soy), disliked ingredients, pantry items you already have (not bought), calorie and protein targets, max cooking time, max repeats of a dish, maximum budget, which meals count for 1 or 2 meals a day, recipe source (recipes + AI / recipes only / more AI), language (HR/EN).

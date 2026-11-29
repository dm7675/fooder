/* Fooder – meal planner on Lidl Croatia prices. Vanilla JS, no build step. */
(() => {
"use strict";

// ------------------------------------------------------------------ i18n
const T = {
  hr: {
    appName: "Fooder", plan: "Plan", list: "Popis", recipes: "Recepti", coupons: "Kuponi", settings: "Postavke",
    login: "Prijava", password: "Lozinka", enter: "Uđi", wrongPw: "Pogrešna lozinka",
    newPlan: "Novi plan", myPlans: "Moji planovi", mealsPerDay: "Obroka dnevno", days: "Broj dana",
    calcMin: "Izračunaj minimalni budžet", minBudget: "Minimalni budžet", yourBudget: "Tvoj budžet",
    maxBudget: "Maksimalni budžet", makePlan: "Napravi plan", newAi: "Nove AI ideje",
    minAboveMax: "Najjeftiniji plan je skuplji od tvog maksimalnog budžeta ({max}). Smanji broj dana ili obroka, ili povećaj maksimum u postavkama.",
    calcHint: "Prvo izračunam najjeftiniji mogući plan iz trenutnih cijena i akcija, a onda biraš budžet između minimuma i svog maksimuma.",
    morebudget: "Više budžeta = više raznolikosti i boljih jela.",
    working: "Računam najbolji plan…", workingAi: "Claude smišlja recepte prema ovotjednim akcijama… (do 1 min)",
    importing: "Preuzimam današnje cijene iz Lidla…",
    total: "Ukupno", savings: "Ušteda", kcalDay: "kcal / dan", proteinDay: "g proteina / dan",
    day: "Dan", breakfast: "Doručak", lunch: "Ručak", dinner: "Večera",
    leftovers: "Ostaje nakon plana", swap: "Zamijeni jelo", alternatives: "Zamjene", noAlt: "Nema prikladnih zamjena.",
    perServing: "po porciji", minutes: "min", servings: "porcija", ingredients: "Sastojci", steps: "Priprema",
    inPantry: "imaš doma", aiTag: "AI", libTag: "Recept", keptTag: "Spremljeno",
    keepRecipe: "Spremi u moje recepte", unkeep: "Makni iz spremljenih",
    shoppingList: "Popis za kupnju", noPlan: "Još nemaš plan. Napravi ga na kartici Plan.",
    forIng: "za", packs: "kom", extras: "Ostale stvari (nejestivo i ostalo)", extrasHint: "Dodaj papirnate ručnike, deterdžent, bilo što iz Lidla – s pravom cijenom.",
    searchLidl: "Traži u Lidlu (npr. toaletni papir)", addFree: "Ili upiši vlastitu stavku", add: "Dodaj",
    extrasInBudget: "Uračunaj ostale stvari u budžet", food: "Hrana", other: "Ostalo", remaining: "Preostalo za kupiti",
    clearChecked: "Makni kupljene", copyList: "Kopiraj popis", copied: "Popis kopiran",
    allRecipes: "Svi", mains: "Glavna jela", aiRecipes: "AI", saved: "Spremljeni", search: "Traži…",
    lidlPlus: "Lidl Plus", lidlConnected: "Povezano s Lidl Plus računom.", sync: "Osvježi kupone", disconnect: "Odspoji",
    lidlHowto: "Lidl nema javni API, pa se spajanje radi preko neslužbenog alata. Na računalu jednom pokreni:",
    lidlHowto2: "Prijavi se u otvoreni preglednik, a alat će ispisati refresh token. Zalijepi ga ovdje. Token se sprema šifriran.",
    lidlRisk: "Neslužbeno: Lidl to može promijeniti ili zabraniti u bilo kojem trenutku.",
    token: "Refresh token", connect: "Poveži", addCoupon: "Dodaj kupon ručno", couponList: "Tvoji kuponi", noCoupons: "Nema kupona.",
    linkProduct: "Poveži s proizvodom", linked: "Vrijedi za", activate: "Aktiviraj u Lidl Plus", activated: "Aktiviran",
    validUntil: "Vrijedi do", kind: "Vrsta", percent: "Postotak (%)", newPrice: "Nova cijena (€)", amountOff: "Popust u € ",
    value: "Vrijednost", product: "Proizvod", save: "Spremi", cancel: "Odustani", delete: "Obriši", active: "Aktivan",
    deals: "Ovotjedne akcije u tvom Lidlu", language: "Jezik", store: "Tvoj Lidl", storeHint: "Dodirni trgovinu na karti.",
    choose: "Odaberi", selected: "Odabrano", prices: "Cijene", priceDate: "Cijene od", refresh: "Osvježi cijene", products: "proizvoda",
    household: "Broj osoba", diet: "Prehrana", omnivore: "Sve", vegetarian: "Vegetarijanska", pescatarian: "Peskaterijanska", vegan: "Veganska",
    avoid: "Ne jedem / alergije", pork: "Svinjetina", beef: "Junetina", gluten: "Gluten", dairy: "Mliječno", egg: "Jaja", fish: "Riba", nuts: "Orašasti", soy: "Soja",
    dislikes: "Ne volim", pantry: "Imam doma (ne kupuj)", addIng: "Dodaj sastojak…",
    nutrition: "Prehrambeni ciljevi (neobavezno)", kcalTarget: "Kalorije dnevno", proteinTarget: "Proteini dnevno (g)",
    maxTime: "Najdulje vrijeme kuhanja", noLimit: "Bez ograničenja", maxRepeat: "Isto jelo najviše puta", maxBudgetLbl: "Maksimalni budžet (€)",
    slots: "Koji obroci", slots1: "Kad je 1 obrok", slots2: "Kad su 2 obroka",
    source: "Izvor jela", mix: "Recepti + AI", library: "Samo recepti", aiOnly: "Više AI", aiCount: "Broj AI recepata po tjednu",
    aiOff: "AI je isključen: na serveru nije postavljen ANTHROPIC_API_KEY.", logout: "Odjava",
    offline: "Offline – prikazujem zadnji spremljeni plan.", errorGeneric: "Nešto je pošlo po zlu.",
    over: "preko budžeta", ofBudget: "od budžeta", recipesAvail: "jela dostupno", aiAvail: "AI", deletePlan: "Obriši plan",
    noPrices: "Cijene još nisu preuzete. Pričekaj trenutak pa pokušaj ponovno.", planOutdated: "Plan je zastario (sastojak više nije u ponudi). Napravi novi plan.",
    aiFailed: "AI recepti nisu uspjeli: {e}. Plan je napravljen od postojećih recepata.", none: "—",
    freeze: "Za ovako dug plan neke svježe namirnice (meso, riba) treba zamrznuti odmah nakon kupnje.",
    people1: "osoba", sameDay: "već danas", within: "u budžetu", outside: "preko budžeta",
  },
  en: {
    appName: "Fooder", plan: "Plan", list: "List", recipes: "Recipes", coupons: "Coupons", settings: "Settings",
    login: "Sign in", password: "Password", enter: "Enter", wrongPw: "Wrong password",
    newPlan: "New plan", myPlans: "My plans", mealsPerDay: "Meals per day", days: "Number of days",
    calcMin: "Calculate minimum budget", minBudget: "Minimum budget", yourBudget: "Your budget",
    maxBudget: "Maximum budget", makePlan: "Create plan", newAi: "New AI ideas",
    minAboveMax: "The cheapest plan costs more than your maximum budget ({max}). Reduce days or meals, or raise the maximum in Settings.",
    calcHint: "First I find the cheapest possible plan from today's prices and deals, then you pick a budget between that minimum and your maximum.",
    morebudget: "More budget = more variety and better dishes.",
    working: "Finding the best plan…", workingAi: "Claude is creating recipes from this week's deals… (up to 1 min)",
    importing: "Downloading today's Lidl prices…",
    total: "Total", savings: "Saved", kcalDay: "kcal / day", proteinDay: "g protein / day",
    day: "Day", breakfast: "Breakfast", lunch: "Lunch", dinner: "Dinner",
    leftovers: "Left over after the plan", swap: "Swap meal", alternatives: "Alternatives", noAlt: "No suitable alternatives.",
    perServing: "per serving", minutes: "min", servings: "servings", ingredients: "Ingredients", steps: "Method",
    inPantry: "you have it", aiTag: "AI", libTag: "Recipe", keptTag: "Saved",
    keepRecipe: "Save to my recipes", unkeep: "Remove from saved",
    shoppingList: "Shopping list", noPlan: "No plan yet. Create one on the Plan tab.",
    forIng: "for", packs: "×", extras: "Other items (non-food and anything else)", extrasHint: "Add paper towels, detergent, anything from Lidl – with its real price.",
    searchLidl: "Search Lidl (e.g. toilet paper)", addFree: "Or type your own item", add: "Add",
    extrasInBudget: "Count other items in the budget", food: "Food", other: "Other", remaining: "Still to buy",
    clearChecked: "Remove bought", copyList: "Copy list", copied: "List copied",
    allRecipes: "All", mains: "Mains", aiRecipes: "AI", saved: "Saved", search: "Search…",
    lidlPlus: "Lidl Plus", lidlConnected: "Connected to your Lidl Plus account.", sync: "Refresh coupons", disconnect: "Disconnect",
    lidlHowto: "Lidl has no public API, so this uses an unofficial tool. On a computer, run once:",
    lidlHowto2: "Log in in the browser that opens; the tool prints a refresh token. Paste it here. It is stored encrypted.",
    lidlRisk: "Unofficial: Lidl may change or block this at any time.",
    token: "Refresh token", connect: "Connect", addCoupon: "Add a coupon manually", couponList: "Your coupons", noCoupons: "No coupons.",
    linkProduct: "Link to product", linked: "Applies to", activate: "Activate in Lidl Plus", activated: "Activated",
    validUntil: "Valid until", kind: "Type", percent: "Percent (%)", newPrice: "New price (€)", amountOff: "€ off",
    value: "Value", product: "Product", save: "Save", cancel: "Cancel", delete: "Delete", active: "Active",
    deals: "This week's deals at your Lidl", language: "Language", store: "Your Lidl", storeHint: "Tap a store on the map.",
    choose: "Choose", selected: "Selected", prices: "Prices", priceDate: "Prices from", refresh: "Refresh prices", products: "products",
    household: "People", diet: "Diet", omnivore: "Everything", vegetarian: "Vegetarian", pescatarian: "Pescatarian", vegan: "Vegan",
    avoid: "I don't eat / allergies", pork: "Pork", beef: "Beef", gluten: "Gluten", dairy: "Dairy", egg: "Eggs", fish: "Fish", nuts: "Nuts", soy: "Soy",
    dislikes: "I dislike", pantry: "I have at home (don't buy)", addIng: "Add ingredient…",
    nutrition: "Nutrition goals (optional)", kcalTarget: "Calories per day", proteinTarget: "Protein per day (g)",
    maxTime: "Max cooking time", noLimit: "No limit", maxRepeat: "Same dish at most", maxBudgetLbl: "Maximum budget (€)",
    slots: "Which meals", slots1: "With 1 meal", slots2: "With 2 meals",
    source: "Meal source", mix: "Recipes + AI", library: "Recipes only", aiOnly: "More AI", aiCount: "AI recipes per week",
    aiOff: "AI is off: ANTHROPIC_API_KEY is not set on the server.", logout: "Sign out",
    offline: "Offline – showing your last saved plan.", errorGeneric: "Something went wrong.",
    over: "over budget", ofBudget: "of budget", recipesAvail: "dishes available", aiAvail: "AI", deletePlan: "Delete plan",
    noPrices: "Prices are not downloaded yet. Wait a moment and try again.", planOutdated: "This plan is outdated (an ingredient is no longer sold). Create a new plan.",
    aiFailed: "AI recipes failed: {e}. The plan uses existing recipes.", none: "—",
    freeze: "For a plan this long, freeze some fresh items (meat, fish) right after shopping.",
    people1: "people", sameDay: "already today", within: "within budget", outside: "over budget",
  },
};
const t = (k, vars) => {
  let s = (T[S.lang] && T[S.lang][k]) || T.en[k] || k;
  if (vars) for (const [a, b] of Object.entries(vars)) s = s.replace(`{${a}}`, b);
  return s;
};

// ------------------------------------------------------------------ state
const LS = {
  get(k, d) { try { const v = localStorage.getItem("fooder." + k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem("fooder." + k, JSON.stringify(v)); } catch { /* storage unavailable */ } },
};
const S = {
  lang: LS.get("lang", (navigator.language || "hr").startsWith("en") ? "en" : "hr"),
  tab: LS.get("tab", "plan"),
  authed: false, boot: null, profile: null,
  plan: LS.get("plan", null), planView: null, plans: [],
  form: LS.get("form", { days: 7, mpd: 3 }), minInfo: null, budget: null,
  extras: [], coupons: [], recipes: null, deals: null,
  recipeFilter: "all", recipeQuery: "",
  busy: null, offline: false, modal: null,
};

// ------------------------------------------------------------------ helpers
const $ = (sel, el = document) => el.querySelector(sel);
const root = () => document.getElementById("root");
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const eur = (v) => v == null || isNaN(v) ? "—" : new Intl.NumberFormat(S.lang === "hr" ? "hr-HR" : "en-IE", { style: "currency", currency: "EUR" }).format(v);
const nm = (o) => (o ? (S.lang === "hr" ? o.hr : o.en) || o.hr || o.en || o.name : "");
const steps = (r) => (S.lang === "hr" ? r.steps_hr : r.steps_en) || r.steps_hr || [];
function amt(v, unit) {
  if (unit === "pc") return `${+(+v).toFixed(v < 1 ? 2 : 1)} ${S.lang === "hr" ? "kom" : "pc"}`;
  if (v >= 1000) return `${+(v / 1000).toFixed(2)} ${unit === "ml" ? "L" : "kg"}`;
  return `${Math.round(v)} ${unit}`;
}
let toastTimer;
function toast(msg) {
  let el = $(".toast");
  if (!el) { el = document.createElement("div"); el.className = "toast"; document.body.appendChild(el); }
  el.textContent = msg; el.classList.remove("hidden");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.add("hidden"), 3200);
}
const ICON = {
  plan: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="17" rx="3"/><path d="M8 2v4M16 2v4M3 10h18"/></svg>',
  list: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6h11M9 12h11M9 18h11"/><path d="m3 6 1.5 1.5L7 5M3 12l1.5 1.5L7 11M3 18l1.5 1.5L7 17"/></svg>',
  recipes: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 13h16a8 8 0 0 1-16 0Z"/><path d="M9 9c0-2 2-2 2-4M14 9c0-2 2-2 2-4"/></svg>',
  coupons: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8a2 2 0 0 0 2-2h14a2 2 0 0 0 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 0-2 2H5a2 2 0 0 0-2-2v-2a2 2 0 0 0 0-4Z"/><path d="m9 15 6-6M9.5 9.5h.01M14.5 14.5h.01"/></svg>',
  settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/></svg>',
  swap: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 3l4 4-4 4M20 7H4M8 21l-4-4 4-4M4 17h16"/></svg>',
  trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/></svg>',
  close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>',
  minus: "−", plus: "+",
};

// ------------------------------------------------------------------ API
class ApiError extends Error { constructor(status, detail) { super(detail); this.status = status; this.detail = detail; } }
async function api(method, path, body) {
  let res;
  try {
    res = await fetch(path, {
      method, credentials: "same-origin",
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    S.offline = true;
    throw new ApiError(0, "offline");
  }
  S.offline = false;
  if (res.status === 401) { S.authed = false; render(); throw new ApiError(401, "auth"); }
  let data = null;
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) throw new ApiError(res.status, (data && data.detail) || res.statusText);
  return data;
}
function errMsg(e) {
  if (!e) return t("errorGeneric");
  if (e.detail === "no_prices") return t("noPrices");
  if (e.detail === "plan_outdated") return t("planOutdated");
  if (typeof e.detail === "string") return e.detail;
  if (Array.isArray(e.detail)) return e.detail.map((d) => d.msg).join(", ");
  return t("errorGeneric");
}
async function withBusy(msg, fn) {
  S.busy = msg; render();
  try { return await fn(); }
  catch (e) { if (e.status !== 401) toast(errMsg(e)); throw e; }
  finally { S.busy = null; render(); }
}

// offline queue for shopping-list checks
async function flushPending() {
  const q = LS.get("pending", []);
  if (!q.length) return;
  const rest = [];
  for (const op of q) {
    try { await api("POST", `/api/plans/${op.pid}/check`, { key: op.key, checked: op.checked }); }
    catch (e) { if (e.status === 0) rest.push(op); }
  }
  LS.set("pending", rest);
}

// ------------------------------------------------------------------ boot
async function boot() {
  try {
    const me = await api("GET", "/api/me");
    S.authed = me.auth;
  } catch (e) {
    if (e.status === 0 && S.plan) { S.authed = true; S.offline = true; render(); return; }
  }
  if (!S.authed) { render(); return; }
  await loadAll();
}
async function loadAll() {
  try {
    S.boot = await api("GET", "/api/bootstrap");
    S.profile = S.boot.profile;
    if (!LS.get("lang", null) && S.profile.lang) S.lang = S.profile.lang;
    render();
    flushPending();
    const st = S.boot.prices;
    if (!st.price_date || st.stale) {
      await withBusy(t("importing"), async () => { S.boot.prices = await api("POST", "/api/prices/refresh", { force: false }); }).catch(() => {});
    }
    const [extras, plans] = await Promise.all([api("GET", "/api/extras"), api("GET", "/api/plans")]);
    S.extras = extras; S.plans = plans;
    if (S.plan && S.plan.id) {
      try { S.plan = await api("GET", `/api/plans/${S.plan.id}`); LS.set("plan", S.plan); }
      catch (e) { if (e.status === 404) { S.plan = null; LS.set("plan", null); } }
    } else if (!S.plan && plans.length) {
      S.plan = await api("GET", `/api/plans/${plans[0].id}`); LS.set("plan", S.plan);
    }
    render();
  } catch (e) {
    if (e.status === 0) { S.offline = true; render(); }
  }
}

// ------------------------------------------------------------------ render
function render() {
  const el = root();
  if (!S.authed) { el.innerHTML = viewLogin(); return; }
  const tabs = ["plan", "list", "recipes", "coupons", "settings"];
  const store = S.boot && S.boot.stores.find((s) => s.id === (S.profile && S.profile.store_id));
  const listCount = S.plan ? S.plan.data.shopping.reduce((a, s) => a + s.items.filter((i) => !(S.plan.checked || []).includes(i.key)).length, 0) : 0;
  el.innerHTML = `
    <div class="app">
      <header class="top">
        <h1>${esc(t(S.tab === "plan" ? "plan" : S.tab))}</h1>
        <div class="store">${store ? `Lidl ${esc(store.street)} ${esc(store.number)}<br>${esc(store.city)}` : ""}</div>
      </header>
      ${S.offline ? `<div class="card warn small">${esc(t("offline"))}</div>` : ""}
      <main>${S.busy ? viewBusy() : viewTab()}</main>
    </div>
    <nav class="tabs"><div class="inner">
      ${tabs.map((k) => `<button data-act="tab" data-tab="${k}" class="${S.tab === k ? "on" : ""}">${ICON[k]}${k === "list" && listCount ? `<span class="badge">${listCount}</span>` : ""}<span>${esc(t(k))}</span></button>`).join("")}
    </div></nav>
    ${S.modal ? `<div class="modal-bg" data-act="closeModal"><div class="modal" data-stop="1"><div class="grab"></div>${S.modal()}</div></div>` : ""}`;
  if (S.tab === "settings" && !S.busy) setTimeout(initMap, 0);
}
function viewBusy() { return `<div class="loading"><div class="spinner"></div><div>${esc(S.busy)}</div></div>`; }
function viewTab() {
  if (!S.boot && !S.offline) return viewBusy();
  switch (S.tab) {
    case "list": return viewList();
    case "recipes": return viewRecipes();
    case "coupons": return viewCoupons();
    case "settings": return viewSettings();
    default: return viewPlan();
  }
}

function viewLogin() {
  return `<form class="login" data-submit="login">
    <h1>Fooder</h1>
    <p class="muted">${S.lang === "hr" ? "Plan obroka iz tvog Lidla." : "Meal plans from your Lidl."}</p>
    <label class="field"><span>${esc(t("password"))}</span><input type="password" name="password" autocomplete="current-password" required autofocus></label>
    <button class="btn primary block">${esc(t("enter"))}</button>
  </form>`;
}

// ---------- plan tab
function viewPlan() {
  const showForm = S.planView === "form" || !S.plan;
  return showForm ? viewPlanForm() : viewPlanResult();
}
function viewPlanForm() {
  const f = S.form;
  const mi = S.minInfo;
  let budgetBlock = `<p class="small muted">${esc(t("calcHint"))}</p>
    <button class="btn primary block" data-act="calcMin">${esc(t("calcMin"))}</button>`;
  if (mi) {
    const max = Math.max(mi.max_budget, mi.min_budget);
    const sliderMax = mi.min_budget > mi.max_budget ? Math.ceil(mi.min_budget * 1.5) : max;
    const val = Math.min(Math.max(S.budget ?? mi.min_budget, mi.min_budget), sliderMax);
    budgetBlock = `
      <div class="row between"><span class="muted small">${esc(t("minBudget"))}</span><b>${eur(mi.min_budget)}</b></div>
      <div class="row between"><span class="muted small">${esc(t("maxBudget"))}</span><b>${eur(mi.max_budget)}</b></div>
      ${mi.min_budget > mi.max_budget ? `<div class="card warn small">${esc(t("minAboveMax", { max: eur(mi.max_budget) }))}</div>` : ""}
      <div class="divider"></div>
      <div class="muted small">${esc(t("yourBudget"))}</div>
      <div class="budget-val" id="budgetVal">${eur(val)}</div>
      <input type="range" id="budget" min="${mi.min_budget}" max="${sliderMax}" step="0.5" value="${val}" data-input="budget">
      <div class="row between tiny muted"><span>${eur(mi.min_budget)}</span><span>${eur(sliderMax)}</span></div>
      <p class="tiny muted">${esc(t("morebudget"))} · ${mi.recipes_available} ${esc(t("recipesAvail"))}${mi.ai_recipes ? ` · ${mi.ai_recipes} ${esc(t("aiAvail"))}` : ""}${mi.extras_in_budget && mi.extras_total ? ` · ${esc(t("other"))} ${eur(mi.extras_total)}` : ""}</p>
      ${mi.ai_error ? `<div class="card warn small">${esc(t("aiFailed", { e: mi.ai_error }))}</div>` : ""}
      <button class="btn primary block" data-act="makePlan">${esc(t("makePlan"))}</button>
      ${S.boot && S.boot.ai_enabled && S.profile.recipe_mode !== "library" ? `<button class="btn ghost block small" data-act="newAi">✨ ${esc(t("newAi"))}</button>` : ""}`;
  }
  return `
    ${S.plan ? `<div class="row between"><button class="btn small" data-act="showPlan">← ${esc(t("plan"))}</button><button class="btn small" data-act="openPlans">${esc(t("myPlans"))}</button></div>` : (S.plans.length ? `<div class="right"><button class="btn small" data-act="openPlans">${esc(t("myPlans"))}</button></div>` : "")}
    <div class="card">
      <h3 style="margin-top:0">${esc(t("mealsPerDay"))}</h3>
      <div class="seg">${[1, 2, 3].map((n) => `<button data-act="setMpd" data-v="${n}" class="${f.mpd === n ? "on" : ""}">${n}</button>`).join("")}</div>
      <div class="tiny muted" style="margin-top:6px">${esc(((S.profile && S.profile.meal_slots[String(f.mpd)]) || []).map((s) => t(s)).join(" · "))}</div>
      <h3>${esc(t("days"))}</h3>
      <div class="stepper">
        <button class="iconbtn" data-act="days" data-d="-1">${ICON.minus}</button>
        <div class="val">${f.days}</div>
        <button class="iconbtn" data-act="days" data-d="1">${ICON.plus}</button>
        <span class="muted small">${f.days * f.mpd} ${S.lang === "hr" ? "obroka" : "meals"}${S.profile && S.profile.people > 1 ? ` × ${S.profile.people} ${esc(t("people1"))}` : ""}</span>
      </div>
    </div>
    <div class="card">${budgetBlock}</div>
    ${viewDeals()}`;
}
function viewDeals() {
  if (!S.deals) return `<details data-toggle="deals"><summary>${esc(t("deals"))}</summary><div class="loading"><div class="spinner"></div></div></details>`;
  const items = S.deals.slice(0, 40);
  return `<details open data-toggle="deals"><summary>${esc(t("deals"))} (${S.deals.length})</summary>
    <div class="card tight">${items.map((d) => `
      <div class="list-item"><div class="body grow"><div class="nm">${esc(d.name)}</div><div class="tiny muted">${esc(d.brand || "")}</div></div>
      <div class="right"><div class="price">${eur(d.price)}</div>${d.regular_price ? `<s class="old">${eur(d.regular_price)}</s> <span class="tag deal">−${d.saving_pct}%</span>` : `<span class="tag deal">${S.lang === "hr" ? "akcija" : "deal"}</span>`}</div></div>`).join("") || `<div class="empty">—</div>`}
    </div></details>`;
}
function viewPlanResult() {
  const p = S.plan, d = p.data, tt = d.totals;
  // budget covers food, plus the extra items only when the user chose to count them
  const exTotal = S.extras.reduce((a, e) => a + (e.price || 0) * e.qty, 0);
  const spent = tt.food + (S.profile && S.profile.extras_in_budget ? exTotal : 0);
  const over = tt.budget != null && spent > tt.budget + 0.01;
  return `
    <div class="row between">
      <div class="grow"><div class="small muted">${esc(p.title)}${d.price_date ? ` · ${esc(t("priceDate"))} ${esc(d.price_date.split("-").reverse().join("."))}` : ""}</div></div>
      <button class="btn small" data-act="openPlans">${esc(t("myPlans"))}</button>
      <button class="btn small primary" data-act="newPlan">${esc(t("newPlan"))}</button>
    </div>
    <div class="stats" style="margin-top:10px">
      <div class="stat"><b>${eur(spent)}</b><span>${esc(t(S.profile && S.profile.extras_in_budget ? "total" : "food"))}${tt.budget != null ? ` · ${over ? esc(t("over")) : `${Math.round(spent / tt.budget * 100)}% ${esc(t("ofBudget"))}`}` : ""}</span></div>
      <div class="stat"><b>${eur(tt.savings)}</b><span>${esc(t("savings"))}</span></div>
      <div class="stat"><b>${d.nutrition.kcal_per_day}</b><span>${esc(t("kcalDay"))} · ${d.nutrition.protein_per_day} g P</span></div>
    </div>
    ${d.ai_error ? `<div class="card warn small">${esc(t("aiFailed", { e: d.ai_error }))}</div>` : ""}
    ${(d.warnings || []).includes("freeze") ? `<div class="card warn small">❄️ ${esc(t("freeze"))}</div>` : ""}
    ${d.days.map((day, di) => `
      <div class="card day">
        <h3>${esc(t("day"))} ${day.day}</h3>
        ${day.meals.map((m) => { const r = d.recipes[m.recipe_id]; return `
          <div class="meal" data-act="openMeal" data-day="${di}" data-slot="${m.slot}">
            <div class="slot">${esc(t(m.slot))}</div>
            <div class="grow"><div class="name">${esc(nm(r))} ${r.source !== "library" ? `<span class="tag ai">${esc(t("aiTag"))}</span>` : ""}</div>
            <div class="meta">${r.time} ${esc(t("minutes"))} · ${r.kcal} kcal · ${eur(r.cost_per_serving * (d.people || 1))}</div></div>
            <span class="muted">›</span>
          </div>`; }).join("")}
      </div>`).join("")}
    ${d.leftovers.length ? `<details class="card"><summary>${esc(t("leftovers"))} (${d.leftovers.length})</summary>
      ${d.leftovers.map((l) => `<div class="ing-row"><span>${esc(nm(l))}</span><span class="muted">${esc(amt(l.amount, l.unit))}</span></div>`).join("")}</details>` : ""}`;
}

function recipeModal(r, opts = {}) {
  const people = opts.people || r.servings || 1;
  const nutr = r.kcal != null ? { kcal: r.kcal, protein: r.protein } : r.nutrition;
  const ings = r.ingredients || (r.ing || []).map(([id, a]) => {
    const ing = ingIndex()[id] || (r.custom && r.custom[id]) || { hr: id, en: id, unit: "g" };
    return { id, hr: ing.hr, en: ing.en, amount: a, unit: ing.unit || "g" };
  });
  const src = r.source === "library" || !r.source ? `<span class="tag lib">${esc(t("libTag"))}</span>` : `<span class="tag ai">${esc(t("aiTag"))}</span>${r.kept || r.source === "kept" ? ` <span class="tag lib">${esc(t("keptTag"))}</span>` : ""}`;
  return `
    <div class="row between"><div>${src}</div><button class="iconbtn" data-act="closeModal">${ICON.close}</button></div>
    <h2>${esc(nm(r))}</h2>
    <div class="small muted">${r.time} ${esc(t("minutes"))}${nutr ? ` · ${nutr.kcal} kcal · ${nutr.protein} g ${S.lang === "hr" ? "proteina" : "protein"}` : ""}${r.cost_per_serving != null ? ` · ${eur(r.cost_per_serving)} ${esc(t("perServing"))}` : ""}${people > 1 ? ` · ${people} ${esc(t("servings"))}` : ""}</div>
    ${opts.swap ? `<div class="row" style="margin-top:12px"><button class="btn small" data-act="loadAlts" data-day="${opts.day}" data-slot="${opts.slot}">${ICON.swap} ${esc(t("swap"))}</button></div><div id="alts"></div>` : ""}
    ${r.source === "ai" || r.source === "kept" || r.kept != null ? `<div style="margin-top:10px"><button class="btn small" data-act="keep" data-id="${esc(r.id)}" data-kept="${r.kept || r.source === "kept" ? 1 : 0}">${esc(t(r.kept || r.source === "kept" ? "unkeep" : "keepRecipe"))}</button></div>` : ""}
    <h3>${esc(t("ingredients"))}</h3>
    ${ings.map((i) => `<div class="ing-row"><span>${esc(nm(i))}${i.pantry ? ` <span class="tiny muted">(${esc(t("inPantry"))})</span>` : ""}</span><span class="muted nowrap">${esc(amt(i.amount * (r.ingredients ? 1 : people), i.unit))}</span></div>`).join("")}
    <h3>${esc(t("steps"))}</h3>
    <ol>${steps(r).map((s) => `<li>${esc(s)}</li>`).join("")}</ol>`;
}
let _ingIndex = null;
function ingIndex() {
  if (!_ingIndex && S.boot) { _ingIndex = {}; for (const i of S.boot.ingredients) _ingIndex[i.id] = i; }
  return _ingIndex || {};
}

function plansModal() {
  return `<div class="row between"><h2 style="margin:0">${esc(t("myPlans"))}</h2><button class="iconbtn" data-act="closeModal">${ICON.close}</button></div>
    ${S.plans.length ? S.plans.map((p) => `
      <div class="result" data-act="loadPlan" data-id="${p.id}">
        <div class="grow"><div class="nm">${esc(p.title)}</div><div class="tiny muted">${new Date(p.created).toLocaleDateString(S.lang === "hr" ? "hr-HR" : "en-GB")} · ${p.params.days} × ${p.params.meals_per_day} · ${eur(p.params.budget)}</div></div>
        <b>${eur(p.total)}</b>
        <button class="iconbtn" data-act="deletePlan" data-id="${p.id}" title="${esc(t("deletePlan"))}">${ICON.trash}</button>
      </div>`).join("") : `<div class="empty">—</div>`}`;
}

// ---------- list tab
function viewList() {
  const p = S.plan;
  const checked = new Set((p && p.checked) || []);
  let food = 0, foodLeft = 0;
  let html = "";
  if (!p) html += `<div class="empty">${esc(t("noPlan"))}</div>`;
  else {
    for (const sec of p.data.shopping) {
      html += `<h3>${esc(nm(sec))}</h3><div class="card tight">`;
      for (const it of sec.items) {
        const done = checked.has(it.key);
        food += it.total; if (!done) foodLeft += it.total;
        const packTxt = it.loose ? amt(it.pack_amount * it.packs, it.unit) : `${it.packs} × ${amt(it.pack_amount, it.unit)}`;
        html += `<div class="list-item ${done ? "done" : ""}">
          <div class="check" data-act="check" data-key="${esc(it.key)}"></div>
          <div class="body grow" data-act="check" data-key="${esc(it.key)}">
            <div class="nm">${esc(it.name)}</div>
            <div class="tiny muted">${esc(packTxt)}${it.brand ? ` · ${esc(it.brand)}` : ""} · ${esc(t("forIng"))} ${esc(S.lang === "hr" ? it.ingredient_hr : it.ingredient_en)} (${esc(amt(it.need, it.unit))})</div>
          </div>
          <div class="right"><div class="price">${eur(it.total)}</div>
            ${it.is_discount ? `${it.regular_price ? `<s class="old">${eur(it.regular_price * it.packs)}</s> ` : ""}<span class="tag deal">${S.lang === "hr" ? "akcija" : "deal"}</span>` : ""}
            ${it.coupon ? `<div><span class="tag coupon">${esc(t("coupons"))}</span></div>` : ""}</div>
        </div>`;
      }
      html += `</div>`;
    }
  }
  // extras
  let ex = 0, exLeft = 0;
  html += `<h3>${esc(t("extras"))}</h3><div class="card">
    <p class="tiny muted" style="margin-top:0">${esc(t("extrasHint"))}</p>
    <input type="search" id="extraSearch" placeholder="${esc(t("searchLidl"))}" data-input="extraSearch" autocomplete="off">
    <div id="extraResults" class="search-results"></div>
    <form class="row" style="margin-top:8px" data-submit="addFree"><input type="text" name="name" placeholder="${esc(t("addFree"))}" class="grow"><button class="btn small">${esc(t("add"))}</button></form>
    ${S.extras.length ? `<div class="divider"></div>` : ""}
    ${S.extras.map((e) => {
      const tot = (e.price || 0) * e.qty; ex += tot; if (!e.checked) exLeft += tot;
      return `<div class="list-item ${e.checked ? "done" : ""}">
        <div class="check" data-act="checkExtra" data-id="${e.id}"></div>
        <div class="body grow"><div class="nm">${esc(e.name)}</div>
          <div class="qty tiny"><button data-act="qty" data-id="${e.id}" data-d="-1">−</button><span>${e.qty}</span><button data-act="qty" data-id="${e.id}" data-d="1">+</button>
          ${e.price != null ? `<span class="muted">× ${eur(e.price)}</span>` : ""} ${e.is_discount ? `<span class="tag deal">${S.lang === "hr" ? "akcija" : "deal"}</span>` : ""}</div></div>
        <div class="right"><div class="price">${e.price != null ? eur(tot) : "—"}</div><button class="iconbtn" data-act="delExtra" data-id="${e.id}" style="margin-top:4px">${ICON.trash}</button></div>
      </div>`; }).join("")}
    <label class="row small" style="margin-top:10px"><input type="checkbox" data-change="extrasInBudget" ${S.profile && S.profile.extras_in_budget ? "checked" : ""}> ${esc(t("extrasInBudget"))}</label>
  </div>`;
  html += `<div class="card accent sticky-total">
    <div class="row between small"><span>${esc(t("food"))}</span><b>${eur(food)}</b></div>
    <div class="row between small"><span>${esc(t("other"))}</span><b>${eur(ex)}</b></div>
    <div class="row between"><span><b>${esc(t("total"))}</b></span><b>${eur(food + ex)}</b></div>
    <div class="row between small muted"><span>${esc(t("remaining"))}</span><span>${eur(foodLeft + exLeft)}</span></div>
    <div class="row" style="margin-top:8px"><button class="btn small grow" data-act="copyList">${esc(t("copyList"))}</button>${S.extras.some((e) => e.checked) ? `<button class="btn small" data-act="clearExtras">${esc(t("clearChecked"))}</button>` : ""}</div>
  </div>`;
  return html;
}

// ---------- recipes tab
function viewRecipes() {
  if (!S.recipes) { loadRecipes(); return viewBusy(); }
  const q = S.recipeQuery.toLowerCase();
  const f = S.recipeFilter;
  const list = S.recipes.filter((r) => {
    if (f === "breakfast" && !r.meals.includes("breakfast")) return false;
    if (f === "mains" && !r.meals.some((m) => m !== "breakfast")) return false;
    if (f === "ai" && r.source !== "ai") return false;
    if (f === "saved" && !r.kept) return false;
    return !q || (r.hr + " " + r.en).toLowerCase().includes(q);
  });
  return `
    <input type="search" placeholder="${esc(t("search"))}" value="${esc(S.recipeQuery)}" data-input="recipeQuery">
    <div class="chips" style="margin:10px 0">${["all", "breakfast", "mains", "ai", "saved"].map((k) => `<button class="chip ${f === k ? "on" : ""}" data-act="recipeFilter" data-v="${k}">${esc(t(k === "all" ? "allRecipes" : k === "ai" ? "aiRecipes" : k))}</button>`).join("")}</div>
    <div id="recipeList">${recipeCards(list)}</div>`;
}
function recipeCards(list) {
  return list.map((r) => `<div class="card tight result" data-act="openRecipe" data-id="${esc(r.id)}">
    <div class="grow"><div class="nm">${esc(nm(r))} ${r.source === "ai" ? `<span class="tag ai">AI</span>` : ""} ${r.kept ? `<span class="tag lib">${esc(t("keptTag"))}</span>` : ""}</div>
    <div class="tiny muted">${r.meals.map((m) => t(m)).join(" · ")} · ${r.time} ${esc(t("minutes"))}${r.nutrition ? ` · ${r.nutrition.kcal} kcal` : ""}</div></div><span class="muted">›</span></div>`).join("") || `<div class="empty">—</div>`;
}
async function loadRecipes() {
  try { S.recipes = await api("GET", "/api/recipes"); } catch { S.recipes = []; }
  render();
}

// ---------- coupons tab
function couponValue(c) {
  if (c.value == null) return "";
  if (c.kind === "percent") return `−${c.value}%`;
  if (c.kind === "price") return eur(c.value);
  return `−${eur(c.value)}`;
}
function viewCoupons() {
  const connected = S.boot && S.boot.lidlplus_connected;
  return `
    <div class="card">
      <h3 style="margin-top:0">${esc(t("lidlPlus"))}</h3>
      ${connected ? `<p class="small">${esc(t("lidlConnected"))}</p>
        <div class="row"><button class="btn small primary" data-act="lidlSync">${esc(t("sync"))}</button><button class="btn small danger" data-act="lidlDisconnect">${esc(t("disconnect"))}</button></div>`
      : `<p class="small">${esc(t("lidlHowto"))}</p>
        <p><code>pip install "lidl-plus[auth]"</code><br><code>lidl-plus --language=hr --country=HR auth</code></p>
        <p class="small">${esc(t("lidlHowto2"))}</p>
        <p class="tiny muted">${esc(t("lidlRisk"))}</p>
        <form data-submit="lidlToken"><label class="field"><span>${esc(t("token"))}</span><textarea name="token" required minlength="10" autocomplete="off" spellcheck="false"></textarea></label>
        <button class="btn primary">${esc(t("connect"))}</button></form>`}
    </div>
    <div class="row between"><h2>${esc(t("couponList"))}</h2><button class="btn small" data-act="addCoupon">+ ${esc(t("addCoupon"))}</button></div>
    ${S.coupons.length ? S.coupons.map((c) => `
      <div class="card tight">
        <div class="row between"><div class="grow"><div class="nm"><b>${esc(c.title)}</b> ${c.value != null ? `<span class="tag coupon">${esc(couponValue(c))}</span>` : ""} ${c.source === "lidlplus" ? `<span class="tag lib">Lidl Plus</span>` : ""}</div>
          ${c.description ? `<div class="tiny muted">${esc(c.description)}</div>` : ""}
          <div class="tiny muted">${c.valid_until ? `${esc(t("validUntil"))} ${esc(c.valid_until.split("-").reverse().join("."))}` : ""}</div>
          <div class="small" style="margin-top:4px">${c.product_name ? `${esc(t("linked"))}: <b>${esc(c.product_name)}</b>` : ""} <button class="btn small ghost" data-act="linkCoupon" data-id="${c.id}">${esc(t("linkProduct"))}</button></div></div>
        </div>
        <div class="row wrap" style="margin-top:6px">
          <label class="row small"><input type="checkbox" data-change="couponActive" data-id="${c.id}" ${c.active ? "checked" : ""}> ${esc(t("active"))}</label>
          ${c.source === "lidlplus" ? (c.activated ? `<span class="tag deal">${esc(t("activated"))}</span>` : `<button class="btn small" data-act="activateCoupon" data-id="${c.id}">${esc(t("activate"))}</button>`) : ""}
          <span class="grow"></span>
          <button class="iconbtn" data-act="delCoupon" data-id="${c.id}">${ICON.trash}</button>
        </div>
      </div>`).join("") : `<div class="empty">${esc(t("noCoupons"))}</div>`}`;
}
function productPickerModal(title, onPick) {
  S._pick = onPick;
  return `<div class="row between"><h2 style="margin:0">${esc(title)}</h2><button class="iconbtn" data-act="closeModal">${ICON.close}</button></div>
    <input type="search" id="pickSearch" placeholder="${esc(t("searchLidl"))}" data-input="pickSearch" autocomplete="off" style="margin-top:12px">
    <div id="pickResults" class="search-results"></div>`;
}
function couponFormModal() {
  const f = S._cf || {};
  return `<div class="row between"><h2 style="margin:0">${esc(t("addCoupon"))}</h2><button class="iconbtn" data-act="closeModal">${ICON.close}</button></div>
    <form data-submit="saveCoupon">
      <label class="field"><span>${esc(t("product"))}</span>
        <div class="row"><div class="grow small">${f.product_name ? `<b>${esc(f.product_name)}</b>` : `<span class="muted">—</span>`}</div><button type="button" class="btn small" data-act="cfPick">${esc(t("linkProduct"))}</button></div></label>
      <label class="field"><span>${esc(t("kind"))}</span><select name="kind">
        <option value="percent">${esc(t("percent"))}</option><option value="price">${esc(t("newPrice"))}</option><option value="amount">${esc(t("amountOff"))}</option></select></label>
      <label class="field"><span>${esc(t("value"))}</span><input type="number" name="value" step="0.01" min="0" required></label>
      <label class="field"><span>${esc(t("validUntil"))}</span><input type="date" name="valid_until"></label>
      <button class="btn primary block" ${f.product_code ? "" : "disabled"}>${esc(t("save"))}</button>
    </form>`;
}

// ---------- settings tab
function viewSettings() {
  const p = S.profile; if (!p) return viewBusy();
  const st = S.boot.prices;
  const store = S.boot.stores.find((s) => s.id === p.store_id);
  const ingIdx = ingIndex();
  const chooser = (field) => `
    <div class="chips">${(p[field] || []).map((id) => `<button class="chip on x" data-act="rmIng" data-field="${field}" data-id="${id}">${esc(nm(ingIdx[id] || { hr: id, en: id }))}</button>`).join("")}</div>
    <input type="search" placeholder="${esc(t("addIng"))}" data-input="ingSearch" data-field="${field}" style="margin-top:8px" autocomplete="off">
    <div class="chips" id="ingRes-${field}" style="margin-top:8px"></div>`;
  const flags = ["pork", "beef", "gluten", "dairy", "egg", "fish", "nuts", "soy"];
  const pairOpts = [["breakfast", "lunch"], ["breakfast", "dinner"], ["lunch", "dinner"]];
  return `
    <div class="card"><h3 style="margin-top:0">${esc(t("language"))}</h3>
      <div class="seg"><button data-act="lang" data-v="hr" class="${S.lang === "hr" ? "on" : ""}">Hrvatski</button><button data-act="lang" data-v="en" class="${S.lang === "en" ? "on" : ""}">English</button></div></div>

    <div class="card"><h3 style="margin-top:0">${esc(t("store"))}</h3>
      <div class="small">${store ? `<b>Lidl ${esc(store.street)} ${esc(store.number)}, ${esc(store.zip)} ${esc(store.city)}</b>` : ""}</div>
      <div class="tiny muted" style="margin-bottom:8px">${esc(t("storeHint"))}</div>
      <div id="map"></div>
      <div class="row between small" style="margin-top:10px">
        <span class="muted">${esc(t("prices"))}: ${st.price_date ? `${esc(st.price_date.split("-").reverse().join("."))} · ${st.count} ${esc(t("products"))}` : "—"}${st.error ? ` · <span style="color:var(--deal)">${esc(st.error)}</span>` : ""}</span>
        <button class="btn small" data-act="refreshPrices">${esc(t("refresh"))}</button></div>
    </div>

    <div class="card">
      <h3 style="margin-top:0">${esc(t("household"))}</h3>
      <div class="stepper"><button class="iconbtn" data-act="people" data-d="-1">${ICON.minus}</button><div class="val">${p.people}</div><button class="iconbtn" data-act="people" data-d="1">${ICON.plus}</button></div>
      <h3>${esc(t("diet"))}</h3>
      <div class="chips">${["omnivore", "vegetarian", "pescatarian", "vegan"].map((d) => `<button class="chip ${p.diet === d ? "on" : ""}" data-act="setProf" data-k="diet" data-v="${d}">${esc(t(d))}</button>`).join("")}</div>
      <h3>${esc(t("avoid"))}</h3>
      <div class="chips">${flags.map((f) => `<button class="chip ${(p.avoid_flags || []).includes(f) ? "on" : ""}" data-act="toggleFlag" data-v="${f}">${esc(t(f))}</button>`).join("")}</div>
      <h3>${esc(t("dislikes"))}</h3>${chooser("dislikes")}
      <h3>${esc(t("pantry"))}</h3>${chooser("pantry")}
    </div>

    <div class="card">
      <h3 style="margin-top:0">${esc(t("nutrition"))}</h3>
      <div class="row"><label class="field grow"><span>${esc(t("kcalTarget"))}</span><input type="number" min="0" step="50" value="${p.kcal_target ?? ""}" data-change="num" data-k="kcal_target" placeholder="${esc(t("none"))}"></label>
      <label class="field grow"><span>${esc(t("proteinTarget"))}</span><input type="number" min="0" step="5" value="${p.protein_target ?? ""}" data-change="num" data-k="protein_target" placeholder="${esc(t("none"))}"></label></div>
      <label class="field"><span>${esc(t("maxTime"))}</span><select data-change="num" data-k="max_time">
        ${[["", t("noLimit")], [15, "15 min"], [20, "20 min"], [30, "30 min"], [45, "45 min"], [60, "60 min"]].map(([v, l]) => `<option value="${v}" ${String(p.max_time ?? "") === String(v) ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>
      <div class="row"><label class="field grow"><span>${esc(t("maxRepeat"))}</span><input type="number" min="1" max="14" value="${p.max_repeat}" data-change="num" data-k="max_repeat"></label>
      <label class="field grow"><span>${esc(t("maxBudgetLbl"))}</span><input type="number" min="1" step="1" value="${p.max_budget}" data-change="num" data-k="max_budget"></label></div>
    </div>

    <div class="card">
      <h3 style="margin-top:0">${esc(t("slots"))}</h3>
      <label class="field"><span>${esc(t("slots1"))}</span><select data-change="slots" data-n="1">${["lunch", "dinner", "breakfast"].map((s) => `<option value="${s}" ${p.meal_slots["1"][0] === s ? "selected" : ""}>${esc(t(s))}</option>`).join("")}</select></label>
      <label class="field"><span>${esc(t("slots2"))}</span><select data-change="slots" data-n="2">${pairOpts.map((pr) => `<option value="${pr.join(",")}" ${p.meal_slots["2"].join(",") === pr.join(",") ? "selected" : ""}>${esc(pr.map((s) => t(s)).join(" + "))}</option>`).join("")}</select></label>
      <h3>${esc(t("source"))}</h3>
      <div class="seg">${[["mix", "mix"], ["library", "library"], ["ai", "aiOnly"]].map(([v, l]) => `<button data-act="setProf" data-k="recipe_mode" data-v="${v}" class="${p.recipe_mode === v ? "on" : ""}">${esc(t(l))}</button>`).join("")}</div>
      ${S.boot.ai_enabled ? `<label class="field"><span>${esc(t("aiCount"))}</span><input type="number" min="0" max="12" value="${p.ai_count}" data-change="num" data-k="ai_count"></label>` : `<p class="tiny muted">${esc(t("aiOff"))}</p>`}
    </div>
    <button class="btn block danger" data-act="logout">${esc(t("logout"))}</button>`;
}

let map = null;
function initMap() {
  const el = document.getElementById("map");
  if (!el || !window.L || !S.boot) return;
  if (map) { map.remove(); map = null; }
  const p = S.profile;
  const sel = S.boot.stores.find((s) => s.id === p.store_id);
  map = L.map(el, { zoomControl: true, attributionControl: true }).setView(sel && sel.lat ? [sel.lat, sel.lon] : [45.80, 15.97], 12);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, attribution: "&copy; OpenStreetMap" }).addTo(map);
  // Leaflet stops click propagation inside popups, so bind the "choose" button directly.
  map.on("popupopen", (e) => {
    const b = e.popup.getElement().querySelector('[data-act="pickStore"]');
    if (b) b.addEventListener("click", (ev) => { ev.stopPropagation(); actions.pickStore(b); });
  });
  const accent = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim() || "#1f7a4d";
  for (const s of S.boot.stores) {
    if (s.lat == null) continue;
    const on = s.id === p.store_id;
    const m = L.circleMarker([s.lat, s.lon], { radius: on ? 11 : 7, color: on ? "#000" : accent, weight: on ? 3 : 2, fillColor: on ? "#f4c400" : accent, fillOpacity: on ? 1 : 0.6 }).addTo(map);
    m.bindPopup(`<b>Lidl ${esc(s.street)} ${esc(s.number)}</b><br>${esc(s.zip)} ${esc(s.city)}<br>${on ? `<i>${esc(t("selected"))}</i>` : `<button class="btn small primary" style="margin-top:6px" data-act="pickStore" data-id="${s.id}">${esc(t("choose"))}</button>`}`);
  }
}

// ------------------------------------------------------------------ actions
async function saveProfile(patch, rerender = true) {
  Object.assign(S.profile, patch);
  if (rerender) render();
  try { S.profile = await api("PUT", "/api/profile", patch); S.minInfo = null; }
  catch (e) { toast(errMsg(e)); }
  if (rerender) render();
}
function setPlan(p) { S.plan = p; LS.set("plan", p); S.planView = "plan"; }

const actions = {
  tab(el) { S.tab = el.dataset.tab; LS.set("tab", S.tab); S.modal = null; render(); window.scrollTo(0, 0);
    if (S.tab === "coupons") api("GET", "/api/coupons").then((c) => { S.coupons = c; render(); }).catch(() => {});
    if (S.tab === "plan" && !S.deals) loadDeals(); },
  closeModal(el, ev) { if (ev && ev.target.closest("[data-stop]") && el.classList.contains("modal-bg")) return; S.modal = null; render(); },
  setMpd(el) { S.form.mpd = +el.dataset.v; LS.set("form", S.form); S.minInfo = null; render(); },
  days(el) { S.form.days = Math.min(14, Math.max(1, S.form.days + +el.dataset.d)); LS.set("form", S.form); S.minInfo = null; render(); },
  async calcMin() { await calcMin(false); },
  async newAi() { await calcMin(true); },
  async makePlan() {
    const b = S.budget ?? S.minInfo.min_budget;
    await withBusy(t("working"), async () => {
      const p = await api("POST", "/api/plan", { days: S.form.days, meals_per_day: S.form.mpd, budget: b });
      setPlan(p); S.plans = await api("GET", "/api/plans");
    }).catch(() => {});
    window.scrollTo(0, 0);
  },
  newPlan() { S.planView = "form"; render(); if (!S.deals) loadDeals(); },
  showPlan() { S.planView = "plan"; render(); },
  openPlans() { S.modal = plansModal; render(); },
  async loadPlan(el, ev) {
    if (ev.target.closest('[data-act="deletePlan"]')) return;
    const p = await api("GET", `/api/plans/${el.dataset.id}`); setPlan(p); S.modal = null; render();
  },
  async deletePlan(el) {
    const id = +el.dataset.id;
    if (!confirm(t("deletePlan") + "?")) return;
    await api("DELETE", `/api/plans/${id}`);
    S.plans = S.plans.filter((p) => p.id !== id);
    if (S.plan && S.plan.id === id) { S.plan = null; LS.set("plan", null); }
    render();
  },
  openMeal(el) {
    const d = S.plan.data, day = +el.dataset.day, slot = el.dataset.slot;
    const m = d.days[day].meals.find((x) => x.slot === slot);
    const r = d.recipes[m.recipe_id];
    S.modal = () => recipeModal(r, { swap: !S.offline, day, slot, people: d.people });
    render();
  },
  async loadAlts(el) {
    const box = document.getElementById("alts");
    box.innerHTML = `<div class="loading"><div class="spinner"></div></div>`;
    try {
      const alts = await api("GET", `/api/plans/${S.plan.id}/alternatives?day=${el.dataset.day}&slot=${el.dataset.slot}`);
      box.innerHTML = alts.length ? `<h3>${esc(t("alternatives"))}</h3>` + alts.map((a) => `
        <div class="result" data-act="doSwap" data-day="${el.dataset.day}" data-slot="${el.dataset.slot}" data-id="${esc(a.recipe_id)}">
          <div class="grow"><div class="nm">${esc(nm(a))} ${a.source !== "library" ? `<span class="tag ai">AI</span>` : ""}</div>
          <div class="tiny muted">${a.time} ${esc(t("minutes"))} · ${a.kcal} kcal${a.same_day ? ` · ${esc(t("sameDay"))}` : ""} · ${esc(t(a.within_budget ? "within" : "outside"))}</div></div>
          <b class="nowrap" style="color:${a.delta > 0 ? "var(--warn)" : "var(--accent)"}">${a.delta > 0 ? "+" : ""}${eur(a.delta)}</b></div>`).join("") : `<div class="empty">${esc(t("noAlt"))}</div>`;
    } catch (e) { box.innerHTML = `<div class="card warn small">${esc(errMsg(e))}</div>`; }
  },
  async doSwap(el) {
    S.modal = null;
    await withBusy(t("working"), async () => {
      const p = await api("POST", `/api/plans/${S.plan.id}/swap`, { day: +el.dataset.day, slot: el.dataset.slot, recipe_id: el.dataset.id });
      setPlan(p);
    }).catch(() => {});
  },
  async check(el) {
    const key = el.dataset.key, p = S.plan;
    const set = new Set(p.checked || []);
    const on = !set.has(key);
    on ? set.add(key) : set.delete(key);
    p.checked = [...set]; LS.set("plan", p); render();
    try { await api("POST", `/api/plans/${p.id}/check`, { key, checked: on }); }
    catch (e) { if (e.status === 0) { const q = LS.get("pending", []); q.push({ pid: p.id, key, checked: on }); LS.set("pending", q); } }
  },
  async checkExtra(el) {
    const e = S.extras.find((x) => x.id === +el.dataset.id); e.checked = !e.checked; render();
    await api("PATCH", `/api/extras/${e.id}`, { checked: e.checked }).catch(() => {});
  },
  async qty(el) {
    const e = S.extras.find((x) => x.id === +el.dataset.id);
    const q = e.qty + +el.dataset.d;
    if (q < 1) return actions.delExtra(el);
    e.qty = Math.min(99, q); render();
    await api("PATCH", `/api/extras/${e.id}`, { qty: e.qty }).catch(() => {});
  },
  async delExtra(el) {
    const id = +el.dataset.id; S.extras = S.extras.filter((x) => x.id !== id); render();
    await api("DELETE", `/api/extras/${id}`).catch(() => {});
  },
  async addExtraProduct(el) {
    const e = await api("POST", "/api/extras", { product_code: el.dataset.code, qty: 1 });
    const i = S.extras.findIndex((x) => x.id === e.id);
    i >= 0 ? (S.extras[i] = e) : S.extras.push(e);
    toast(`+ ${e.name}`); render();
  },
  async clearExtras() { await api("POST", "/api/extras/clear_checked"); S.extras = S.extras.filter((e) => !e.checked); render(); },
  async copyList() {
    const lines = [];
    if (S.plan) for (const sec of S.plan.data.shopping) {
      lines.push(`# ${nm(sec)}`);
      for (const it of sec.items) if (!(S.plan.checked || []).includes(it.key)) lines.push(`- ${it.packs}× ${it.name} (${eur(it.total)})`);
    }
    const ex = S.extras.filter((e) => !e.checked);
    if (ex.length) { lines.push(`# ${t("other")}`); for (const e of ex) lines.push(`- ${e.qty}× ${e.name}${e.price != null ? ` (${eur(e.price * e.qty)})` : ""}`); }
    const text = lines.join("\n");
    try {
      if (navigator.share) await navigator.share({ text });
      else { await navigator.clipboard.writeText(text); toast(t("copied")); }
    } catch { /* user cancelled */ }
  },
  recipeFilter(el) { S.recipeFilter = el.dataset.v; render(); },
  openRecipe(el) { const r = S.recipes.find((x) => x.id === el.dataset.id); S.modal = () => recipeModal(r); render(); },
  async keep(el) {
    const kept = el.dataset.kept !== "1";
    await api("POST", `/api/recipes/${el.dataset.id}/keep`, { kept });
    if (S.recipes) { const r = S.recipes.find((x) => x.id === el.dataset.id); if (r) r.kept = kept; }
    toast(kept ? t("keepRecipe") + " ✓" : "✓"); S.modal = null; S.recipes = null; render();
  },
  async lidlSync() {
    await withBusy("Lidl Plus…", async () => {
      const r = await api("POST", "/api/lidlplus/sync");
      S.coupons = await api("GET", "/api/coupons");
      toast(`Lidl Plus: ${r.found} (${r.added} new)`);
    }).catch(() => {});
  },
  async lidlDisconnect() { await api("DELETE", "/api/lidlplus/token"); S.boot.lidlplus_connected = false; render(); },
  addCoupon() { S._cf = {}; S.modal = couponFormModal; render(); },
  cfPick() {
    S.modal = () => productPickerModal(t("product"), (p) => { S._cf = { product_code: p.code, product_name: p.name }; S.modal = couponFormModal; render(); });
    render(); setTimeout(() => { const i = document.getElementById("pickSearch"); i && i.focus(); }, 50);
  },
  linkCoupon(el) {
    const id = +el.dataset.id;
    S.modal = () => productPickerModal(t("linkProduct"), async (p) => {
      const c = await api("PATCH", `/api/coupons/${id}`, { product_code: p.code });
      S.coupons = S.coupons.map((x) => (x.id === id ? c : x)); S.modal = null; render();
    });
    render(); setTimeout(() => { const i = document.getElementById("pickSearch"); i && i.focus(); }, 50);
  },
  pick(el) { const p = { code: el.dataset.code, name: el.dataset.name }; S._pick && S._pick(p); },
  async activateCoupon(el) {
    try { await api("POST", `/api/lidlplus/activate/${el.dataset.id}`); S.coupons = await api("GET", "/api/coupons"); render(); }
    catch (e) { toast(errMsg(e)); }
  },
  async delCoupon(el) { const id = +el.dataset.id; await api("DELETE", `/api/coupons/${id}`); S.coupons = S.coupons.filter((c) => c.id !== id); render(); },
  lang(el) { S.lang = el.dataset.v; LS.set("lang", S.lang); document.documentElement.lang = S.lang; saveProfile({ lang: S.lang }); },
  async pickStore(el) {
    map && map.closePopup();
    await saveProfile({ store_id: el.dataset.id });
    S.deals = null; S.minInfo = null;
    await withBusy(t("importing"), async () => { S.boot.prices = await api("POST", "/api/prices/refresh", { force: false }); }).catch(() => {});
  },
  async refreshPrices() { await withBusy(t("importing"), async () => { S.boot.prices = await api("POST", "/api/prices/refresh", { force: true }); S.deals = null; }).catch(() => {}); },
  people(el) { saveProfile({ people: Math.min(12, Math.max(1, S.profile.people + +el.dataset.d)) }); },
  setProf(el) { saveProfile({ [el.dataset.k]: el.dataset.v }); },
  toggleFlag(el) { const s = new Set(S.profile.avoid_flags || []); s.has(el.dataset.v) ? s.delete(el.dataset.v) : s.add(el.dataset.v); saveProfile({ avoid_flags: [...s] }); },
  rmIng(el) { const f = el.dataset.field; saveProfile({ [f]: (S.profile[f] || []).filter((x) => x !== el.dataset.id) }); },
  addIng(el) { const f = el.dataset.field; const s = new Set(S.profile[f] || []); s.add(el.dataset.id); saveProfile({ [f]: [...s] }); },
  async logout() { await api("POST", "/api/logout").catch(() => {}); S.authed = false; render(); },
};

async function calcMin(newAi) {
  const aiOn = S.boot && S.boot.ai_enabled && S.profile.recipe_mode !== "library";
  await withBusy(aiOn ? t("workingAi") : t("working"), async () => {
    S.minInfo = await api("POST", "/api/plan/min", { days: S.form.days, meals_per_day: S.form.mpd, new_ai: !!newAi });
    const mi = S.minInfo;
    S.budget = Math.round((mi.min_budget + Math.max(0, Math.min(mi.max_budget, mi.min_budget * 1.6) - mi.min_budget) * 0.5) * 2) / 2;
    if (S.budget < mi.min_budget) S.budget = mi.min_budget;
  }).catch(() => {});
}
async function loadDeals() {
  try { S.deals = await api("GET", "/api/deals"); } catch { S.deals = []; }
  if (S.tab === "plan") render();
}

// ------------------------------------------------------------------ inputs
let searchTimer;
const inputs = {
  budget(el) { S.budget = +el.value; const v = document.getElementById("budgetVal"); if (v) v.textContent = eur(S.budget); },
  recipeQuery(el) { S.recipeQuery = el.value; const box = document.getElementById("recipeList"); if (box) { const pos = el.selectionStart; render(); const ni = $('[data-input="recipeQuery"]'); if (ni) { ni.focus(); ni.setSelectionRange(pos, pos); } } },
  extraSearch(el) { debounceSearch(el.value, "extraResults", (p) => `
    <div class="result" data-act="addExtraProduct" data-code="${esc(p.code)}"><div class="grow"><div class="nm">${esc(p.name)}</div><div class="tiny muted">${esc(p.brand || "")}</div></div>
    <div class="right"><b>${eur(p.price)}</b>${p.is_discount ? ` <span class="tag deal">${S.lang === "hr" ? "akcija" : "deal"}</span>` : ""}</div><span class="btn small">+</span></div>`); },
  pickSearch(el) { debounceSearch(el.value, "pickResults", (p) => `
    <div class="result" data-act="pick" data-code="${esc(p.code)}" data-name="${esc(p.name)}"><div class="grow"><div class="nm">${esc(p.name)}</div><div class="tiny muted">${esc(p.brand || "")}</div></div><b>${eur(p.price)}</b></div>`); },
  ingSearch(el) {
    const q = el.value.trim().toLowerCase(), f = el.dataset.field, box = document.getElementById("ingRes-" + f);
    if (!box) return;
    if (q.length < 2) { box.innerHTML = ""; return; }
    const have = new Set(S.profile[f] || []);
    box.innerHTML = S.boot.ingredients.filter((i) => !have.has(i.id) && (i.hr + " " + i.en).toLowerCase().includes(q)).slice(0, 12)
      .map((i) => `<button class="chip" data-act="addIng" data-field="${f}" data-id="${i.id}">+ ${esc(nm(i))}</button>`).join("");
  },
};
function debounceSearch(q, boxId, row) {
  clearTimeout(searchTimer);
  const box = document.getElementById(boxId);
  if (!box) return;
  if (q.trim().length < 2) { box.innerHTML = ""; return; }
  searchTimer = setTimeout(async () => {
    try {
      const res = await api("GET", `/api/products/search?q=${encodeURIComponent(q.trim())}`);
      box.innerHTML = res.map(row).join("") || `<div class="empty small">—</div>`;
    } catch { box.innerHTML = ""; }
  }, 250);
}
const changes = {
  async extrasInBudget(el) { await saveProfile({ extras_in_budget: el.checked }); },
  num(el) { const v = el.value === "" ? null : +el.value; saveProfile({ [el.dataset.k]: v }, false); },
  slots(el) { const n = el.dataset.n; const v = el.value.split(","); saveProfile({ meal_slots: { ...S.profile.meal_slots, [n]: v } }, false); },
  async couponActive(el) {
    const c = await api("PATCH", `/api/coupons/${el.dataset.id}`, { active: el.checked });
    S.coupons = S.coupons.map((x) => (x.id === c.id ? c : x));
  },
};
const submits = {
  async login(form) {
    try { await api("POST", "/api/login", { password: form.password.value }); S.authed = true; await loadAll(); }
    catch (e) { if (e.status !== 401) toast(errMsg(e)); else toast(t("wrongPw")); S.authed = false; render(); }
  },
  async addFree(form) {
    const name = form.name.value.trim(); if (!name) return;
    const e = await api("POST", "/api/extras", { name, qty: 1 }); S.extras.push(e); render();
  },
  async lidlToken(form) {
    await withBusy("Lidl Plus…", async () => {
      const r = await api("POST", "/api/lidlplus/token", { refresh_token: form.token.value.trim() });
      S.boot.lidlplus_connected = true; S.coupons = await api("GET", "/api/coupons");
      toast(`Lidl Plus: ${r.found}`);
    }).catch(() => {});
  },
  async saveCoupon(form) {
    const f = S._cf || {};
    const c = await api("POST", "/api/coupons", { product_code: f.product_code, kind: form.kind.value, value: +form.value.value, valid_until: form.valid_until.value || null });
    S.coupons.push(c); S.modal = null; render();
  },
};

document.addEventListener("click", (ev) => {
  const el = ev.target.closest("[data-act]");
  if (!el) return;
  const act = el.dataset.act;
  if (act === "closeModal" && el.classList.contains("modal-bg") && ev.target !== el) return;
  const fn = actions[act];
  if (fn) { ev.preventDefault(); Promise.resolve(fn(el, ev)).catch((e) => { if (e && e.status !== 401) toast(errMsg(e)); }); }
});
document.addEventListener("input", (ev) => { const el = ev.target.closest("[data-input]"); if (el && inputs[el.dataset.input]) inputs[el.dataset.input](el); });
document.addEventListener("change", (ev) => { const el = ev.target.closest("[data-change]"); if (el && changes[el.dataset.change]) Promise.resolve(changes[el.dataset.change](el)).catch((e) => toast(errMsg(e))); });
document.addEventListener("submit", (ev) => { const f = ev.target.closest("[data-submit]"); if (f && submits[f.dataset.submit]) { ev.preventDefault(); Promise.resolve(submits[f.dataset.submit](f)).catch((e) => toast(errMsg(e))); } });
document.addEventListener("toggle", (ev) => { if (ev.target.dataset && ev.target.dataset.toggle === "deals" && ev.target.open && !S.deals) loadDeals(); }, true);
window.addEventListener("online", () => { S.offline = false; flushPending(); loadAll(); });

if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
document.documentElement.lang = S.lang;
render();
boot().then(() => { if (S.tab === "plan" && S.authed && !S.deals) loadDeals(); if (S.tab === "coupons" && S.authed) api("GET", "/api/coupons").then((c) => { S.coupons = c; render(); }).catch(() => {}); });
})();

# FitMatch AI

**Cross-brand clothing size and fit recommendation platform.**

[![CI](https://github.com/Mithun2911/Fitmatch-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Mithun2911/Fitmatch-AI/actions/workflows/ci.yml)
[![Live showcase](https://img.shields.io/badge/showcase-live%20site-black)](https://fitmatch-ai-49148f.freebuff.site)
![License](https://img.shields.io/github/license/Mithun2911/Fitmatch-AI?color=black)
![Python](https://img.shields.io/badge/python-3.11%2B-black)
![React](https://img.shields.io/badge/react-18-black)
![Tests](https://img.shields.io/badge/backend%20tests-54-black)

[**Live showcase**](https://fitmatch-ai-49148f.freebuff.site) ·
[How the engine decides](docs/recommendation-engine.md) ·
[API reference](docs/api.md) ·
[Architecture](docs/architecture.md)

A Medium at H&M is not a Medium at Zara. FitMatch AI takes your body
measurements and the fit you actually want, compares them against each brand's
**finished garment measurements**, and tells you which size to buy — with the
arithmetic, the alternatives and an honest confidence indicator.

> Recommendations are computed on the server from stored measurements. Nothing
> is hardcoded in the frontend, and nothing is random. Sizes are estimates, not
> a guarantee of fit.

![FitMatch AI landing page](docs/screenshots/landing.png)

## Free size check — no account

A visitor does not need an account to get an answer. The hero of the landing
page is a check with two inputs and a brand picker:

```http
POST /api/quick-fit
{ "brand_slug": "hm", "chest": 40, "waist": 34, "unit": "in" }
```

The answer names the size and the cut — *"H&M size L in Regular Fit suits a 40
inch chest"* — then shows the same brand's other cuts with their sizes, a plain
reason, the chart row it used, and a close-call note when the waist disagrees
with the chest. If no stored row sits close to the chest, it says so and reports
the nearest row instead of guessing.

![Free size check](docs/screenshots/free-size-check-result.png)

No token, no profile, no write: the endpoint reads chart rows and returns maths.
The detailed flow (saved history, cross-brand comparison, feedback) is still
available behind sign-in for anyone who wants it.

---

## The problem

- Clothing sizes are not standardised. Two brands label identical chest
  measurements differently, and the same brand can change its grading between
  seasons.
- Size charts publish **body** measurements or **garment** measurements, and
  rarely say which.
- Fit words — slim, regular, relaxed, oversized, boxy, athletic — describe how
  much room a garment leaves, but every brand means something slightly
  different.
- International sizing (US / UK / EU / IN) adds another layer of translation.

The result is the same story for every online shopper: order two sizes, keep
one, return the other.

## The solution

1. Collect the user's body measurements and preferred fit.
2. Store each brand's **finished garment measurements** per category, size and fit.
3. Compute the **ease** (garment minus body) at the chest, shoulder, waist and
   body length, and score each size against the tolerance band of the requested fit.
4. Return the best size, a second option, the size either side, a weighted
   compatibility score, and a written explanation of the decision.

The engine never compares one brand's *label* to another brand's *label*. Every
comparison goes **label → garment measurement → body measurement**.

## Features

| Area | What it does |
|---|---|
| **Auth** | Email + password registration and JWT sessions (HS256, PBKDF2 hashing, no third-party auth service) |
| **Measurements** | Chest, shoulder, waist, hip, neck, sleeve, height, weight · inches/cm entry · server-side conversion to centimetres · append-only history |
| **Fit profile** | Eight fit types with visual silhouettes, descriptions and ease ranges |
| **Find My Size** | Category + brand + optional product fit → scored recommendation, explanation, alternatives, full size ladder, and the size chart that produced it |
| **Compare My Size** | 2–8 brands side by side, best match highlighted, per-brand chest ease and confidence |
| **Reference sizes** | Save the brand + size you already wear; used as a small documented nudge, never as the deciding factor |
| **Estimate from a current size** | No measurements yet? Compare can invert a size you wear into estimated body measurements (clearly flagged, lower confidence) |
| **Recommendations** | Stored server-side with the exact inputs, alternatives and component scores; save/unsave and post-purchase fit feedback |
| **Admin** | Create brands, add/edit/delete size-chart rows, mark rows verified with a source URL and verification date, coverage and data-quality reporting |
| **Fit guide** | Public and in-app reference for all eight fits, including how each differs from the others |

## Showcase site

The [`site/`](site/) folder is a standalone, dependency-free case-study page:
what the product does, an interactive demo, the architecture and an honest list
of limitations. It is live at
**<https://fitmatch-ai-49148f.freebuff.site>**.

It is plain HTML/CSS/JS with no build step, so it also deploys as-is to GitHub
Pages, Netlify or any static host. The hosted copy is served by
[`site-worker.js`](site-worker.js) using the manifest in
[`deploy-manifest.json`](deploy-manifest.json), which serves `site/` and falls
back to `index.html` for pretty paths.

The demo on that page shows real engine output for 4 body shapes × 8 fits ×
8 brands. A static page cannot call FastAPI, so instead of re-implementing the
scoring in JavaScript, [`scripts/build_showcase_data.py`](scripts/build_showcase_data.py)
asks the running API and stores the answers in `site/data/demo.json`. To refresh
it after changing the engine or the catalog:

```bash
# with the API running on 127.0.0.1:8000
python scripts/build_showcase_data.py
```

Serve the page locally with any static server, for example
`python -m http.server 4321 --bind 127.0.0.1` from inside `site/`.

![Showcase site — interactive demo](docs/screenshots/showcase-demo.png)

> GitHub Pages is not an option while this repository is private — Pages on a
> private repository needs a paid plan. For a public code link as well, make the
> repository public and the existing `ci.yml` badge starts reporting too.

## Screenshots

**Find My Size** — the recommendation, the measurements behind it, and an explicit
confidence indicator. The chart rows it used are one click away.

![Find My Size](docs/screenshots/find-my-size.png)

**Compare My Size** — the same body across brands, with the best match highlighted.

![Compare My Size](docs/screenshots/compare.png)

**Dashboard** — measurements, profile completion and recent recommendations.

![Dashboard](docs/screenshots/dashboard.png)

## Tech stack

**Frontend** — React 18, Vite 5, TypeScript (strict), Tailwind CSS 3,
shadcn-style UI primitives (Radix-free, hand-built with CVA + tailwind-merge),
Lucide icons, React Router 6, Vitest.

**Backend** — Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Uvicorn,
Pytest.

**Database** — PostgreSQL in production (`psycopg`), SQLite by default for a
zero-config local run. One schema, defined once in SQLAlchemy models, mirrored in
[`database/schema.sql`](database/schema.sql) for manual PostgreSQL setup.

**Auth** — JWT issued by the API. Password hashing uses PBKDF2-HMAC-SHA256 with
a per-password salt (standard library only — no compiled dependencies).

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│  Browser — React SPA (Vite, TypeScript, Tailwind)                    │
│  Landing · Auth · Dashboard · Measurements · Find My Size            │
│  Compare · Fit Guide · Profile · Admin                               │
└───────────────────────────────┬──────────────────────────────────────┘
                                │  JSON over HTTPS (Bearer JWT)
┌───────────────────────────────▼──────────────────────────────────────┐
│  FastAPI                                                             │
│                                                                      │
│  api/routes/   auth · users · measurements · catalog                 │
│                recommendations · admin · health                      │
│                                                                      │
│  services/     units.py            inch ⇄ cm, validation ranges      │
│                fit_reference.py    fit guide + ease model (data)     │
│                engine.py           PURE scoring, no DB, no randomness │
│                recommendation_service.py  DB ⇄ engine orchestration  │
│                                                                      │
│  core/         security.py         PBKDF2 + HS256 JWT                │
│  models/       SQLAlchemy 2.0 ORM                                    │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────────┐
│  PostgreSQL (or SQLite)                                              │
│  users · user_measurements · measurement_history                     │
│  user_fit_preferences · saved_brands · saved_recommendations         │
│  brands · clothing_categories · products · brand_size_charts          │
│  recommendations · recommendation_feedback                           │
└──────────────────────────────────────────────────────────────────────┘
```

The recommendation engine is deliberately a pure function: it takes a body
profile plus chart rows and returns a payload. That makes it unit-testable
without a database and keeps every number explainable.

## Project structure

```
fitmatch-ai/
├── backend/
│   ├── app/
│   │   ├── api/routes/      auth, users, measurements, catalog, recommendations, admin
│   │   ├── core/            security (PBKDF2 + JWT)
│   │   ├── models/          SQLAlchemy models
│   │   ├── services/        engine, fit reference data, units, orchestration
│   │   ├── config.py        environment settings
│   │   ├── database.py      engine + session
│   │   ├── main.py          FastAPI app
│   │   └── seed.py          idempotent catalog seeding
│   ├── tests/               pytest: engine unit tests + API integration tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      ui primitives, shell, silhouettes, guards
│   │   ├── context/         auth provider
│   │   ├── lib/             api client, units, helpers
│   │   └── pages/           the eleven screens
│   └── package.json
├── database/
│   ├── schema.sql           PostgreSQL DDL
│   ├── seed/                illustrative sample catalog (JSON)
│   └── README.md
├── docs/                    architecture, API, engine, schema
└── scripts/                 reset database, reseed catalog
```

## Quickstart

Prerequisites: **Python 3.11+** and **Node 18+**.

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    |    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- API: <http://127.0.0.1:8000/api/health>
- Interactive docs: <http://127.0.0.1:8000/docs>

On first start the app creates the tables and seeds the sample catalog
(8 brands × 5 categories × 6 sizes × 2 fits = 480 rows, all flagged
`illustrative_sample`) plus an admin account.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api` to `127.0.0.1:8000`.

### 3. Sign in

| Account | Email | Password |
|---|---|---|
| Admin | `admin@fitmatch.ai` | `Admin@12345` |
| Yourself | register at `/register` | — |

Override the admin credentials with `FITMATCH_ADMIN_EMAIL` and
`FITMATCH_ADMIN_PASSWORD` **before** the first start on any shared machine.

### 4. Five-minute tour

1. **Register** → you land on *My measurements*.
2. Enter chest `38`, shoulder `17`, waist `32`, height `70` in inches → **Save**.
3. **Profile** → pick *Regular Fit*.
4. **Find my size** → T-Shirts → H&M → *Get my size* → size, confidence,
   measurement table and alternatives.
5. **Compare brands** → select H&M, Zara, Pepe Jeans, Levi's → compare.
6. **Admin** (sign in as admin) → add or verify a size-chart row.

## Configuration

Copy `.env.example` to `.env` at the project root (or inside `backend/`) and
adjust as needed. Every value has a working default.

| Variable | Default | Purpose |
|---|---|---|
| `FITMATCH_DATABASE_URL` | `sqlite:///backend/fitmatch.db` | Any SQLAlchemy URL |
| `FITMATCH_JWT_SECRET` | dev placeholder | **Set a real secret in production** |
| `FITMATCH_ACCESS_TOKEN_MINUTES` | `10080` (7 days) | Session length |
| `FITMATCH_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated |
| `FITMATCH_SEED_ON_START` | `true` | Seed the sample catalog on boot |
| `FITMATCH_AUTO_CREATE_TABLES` | `true` | Create missing tables |
| `FITMATCH_ADMIN_EMAIL` / `_PASSWORD` | see above | Bootstrapped admin |
| `FITMATCH_SERVE_FRONTEND` | `false` | Serve `frontend/dist` from FastAPI |
| `VITE_API_BASE_URL` | `/api` | Frontend → API base |

## API documentation

Full reference with payloads: **[docs/api.md](docs/api.md)**. OpenAPI at `/docs`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/health`, `/api/meta` | — | Liveness + catalog counts |
| `POST` | `/api/auth/register` | — | Create account, returns JWT |
| `POST` | `/api/auth/login` | — | Sign in |
| `GET` | `/api/auth/me` | user | Current user |
| `GET/PUT` | `/api/users/me` | user | Profile |
| `GET/PUT` | `/api/users/me/fit-preference` | user | Preferred fit |
| `GET` | `/api/users/me/dashboard` | user | Aggregated dashboard |
| `GET/POST` | `/api/users/me/saved-brands` | user | Reference brands |
| `DELETE` | `/api/users/me/saved-brands/{id}` | user | Remove |
| `GET/PUT` | `/api/measurements` | user | Read / upsert measurements |
| `GET` | `/api/measurements/history` | user | Snapshot history |
| `GET` | `/api/brands`, `/api/categories`, `/api/products` | — | Catalog |
| `GET` | `/api/brands/{id}/size-charts` | — | Grouped chart rows |
| `GET` | `/api/fit-guide` | — | All eight fits |
| `POST` | `/api/recommendations` | user | Compute + store a recommendation |
| `GET` | `/api/recommendations` | user | History |
| `GET` | `/api/recommendations/{id}` | user | One stored recommendation |
| `POST` | `/api/recommendations/{id}/save` | user | Toggle bookmark |
| `POST` | `/api/recommendations/{id}/feedback` | user | Report how it fitted |
| `POST` | `/api/compare` | user | Cross-brand comparison |
| `GET` | `/api/admin/summary`, `/api/admin/quality` | admin | Data quality |
| `POST/PUT/DELETE` | `/api/admin/brands` | admin | Brand CRUD |
| `POST/PUT/DELETE` | `/api/admin/size-charts` | admin | Chart CRUD + bulk |
| `POST/DELETE` | `/api/admin/products` | admin | Product CRUD |

## How the recommendation engine works

The full write-up is in [docs/recommendation-engine.md](docs/recommendation-engine.md).
The short version:

1. **Ease.** For each size row: `ease = garment measurement − body measurement`.
2. **Tolerance band.** Every fit has a band per dimension — e.g. Regular Fit chest
   ease is 9–18 cm (best at 13). Inside the band scores 1.0, decaying outside it.
3. **Weighted score.** Chest 35%, shoulder 25%, waist 15%, length 15%, fit
   preference 10% for T-shirts. Other categories weight differently; a hoodie
   weighs length at 20%.
4. **Missing data.** A dimension without data is dropped and its weight
   redistributed — and confidence drops with it.
5. **Confidence** blends the score with data quality (verified vs illustrative),
   the share of scored dimensions, and how complete the profile is. Sample data
   is capped at 88%, verified data at 98%.
6. **Explanation** is generated from the computed numbers, not from a template of
   adjectives.

Worked example — chest 96.5 cm, shoulder 43.2 cm, Regular Fit, H&M T-shirt:

- Size S gives ~3.5 cm of chest ease → below the 9–18 cm band → low score.
- Size M gives ~9.5 cm → inside the band → high score.
- Size L gives ~15.5 cm → inside but past the sweet spot → slightly lower.

Result: **M**, with the exact centimetres shown for every dimension.

## Database schema

Twelve tables, all with foreign keys and indexes where they matter. Full DDL in
[database/schema.sql](database/schema.sql) and notes in
[docs/database-schema.md](docs/database-schema.md).

| Table | Purpose |
|---|---|
| `users` | Account, country, unit, admin flag |
| `user_measurements` | One row per user, all values in cm |
| `measurement_history` | Append-only snapshot per change |
| `user_fit_preferences` | Preferred fit + optional custom ease |
| `brands` | Brand name, slug, country, website |
| `clothing_categories` | T-shirts, casual shirts, formal shirts, hoodies, sweatshirts |
| `products` | Product name, brand, category, fit type |
| `brand_size_charts` | The core data: finished measurements per brand + category + fit + size |
| `recommendations` | Stored result with full payload + inputs |
| `recommendation_feedback` | How the recommendation actually fitted |
| `saved_recommendations` | Bookmarks |
| `saved_brands` | Brands + sizes the user already wears |

Unique constraints protect the important invariants — one chart row per
`(brand, category, fit, size, gender)`, one measurement set per user, one saved
brand per `(user, brand, category)`.

## Data quality — read this

The catalog ships with **480 rows of illustrative sample data**, generated from a
documented base grid plus per-brand and per-fit offsets
([`database/seed/fitmatch_seed.json`](database/seed/fitmatch_seed.json)).

They are **not official brand size charts** and are labelled as such everywhere
in the UI (`Sample data` badge, explanation footnote, admin coverage report).
No official measurement has been invented or attributed to a brand.

To make a row authoritative: sign in as admin → Measurement rows → edit → set
quality to `verified`, add the source URL and the verification date. The UI then
shows `Verified source`, and confidence is allowed to rise.

## Tests

```bash
# Backend — 36 tests (engine unit tests + API integration tests)
cd backend
../.venv/Scripts/python -m pytest        # Windows
python -m pytest                         # macOS / Linux

# Frontend — unit tests for the unit-conversion layer
cd frontend
npm test
```

Coverage includes: registration/login/401/403, inch↔cm conversion, range
validation, measurement history, recommendation determinism, size monotonicity
with body size, missing-data confidence penalties, "no data" messaging,
cross-brand comparison, estimation from a current size, per-user data isolation,
feedback, bookmarks and admin CRUD.

## Deploying

**Single service (simplest).** Build the SPA and serve it from FastAPI:

```bash
cd frontend && npm ci && npm run build
cd ../backend
FITMATCH_SERVE_FRONTEND=true FITMATCH_ENV=production \
FITMATCH_JWT_SECRET='<long-random-string>' \
FITMATCH_DATABASE_URL='postgresql+psycopg://…' \
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Split services.** Frontend on Vercel/Netlify (`VITE_API_BASE_URL` pointing at
the API), backend on Render/Fly/Railway, PostgreSQL on Neon/Supabase/RDS. Add
the frontend origin to `FITMATCH_CORS_ORIGINS`.

Before going public: set a real `FITMATCH_JWT_SECRET`, change the admin password,
and replace the sample measurements with verified ones.

## Known limitations

- Women's chart support exists in the schema (`gender` on chart rows and
  products) but no women's measurements are loaded yet — the UI says so rather
  than guessing.
- Length scoring uses a height-based target because users do not supply a
  preferred body length; it is a heuristic and documented as one.
- Fit labels remain brand-dependent. The engine compensates by scoring the
  *measured* ease, and by showing when a label disagrees with the cut.
- The engine is rules-based and explainable, deliberately. There is no ML model
  claiming more than the data supports.

## Roadmap

Fit feedback already feeds a per-recommendation record; the next step is using
it to adjust brand-level grading offsets. Then: women's charts, more categories
(trousers, outerwear), product-URL measurement extraction, opt-in photo-based
measurement estimation, a natural-language size assistant and virtual try-on as
a separate module.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
Never commit `.env` files, API keys or real user measurements. Security issues go
through [SECURITY.md](SECURITY.md), not a public issue.

## License

MIT — see [LICENSE](LICENSE).

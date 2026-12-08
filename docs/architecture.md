# Architecture

## Shape of the system

A single-page React app talks JSON to a FastAPI service. The service owns all
business logic — including every recommendation — and persists to PostgreSQL
(SQLite in development).

```
React SPA ──/api──▶ FastAPI ──SQLAlchemy──▶ PostgreSQL
                      │
                      ├── api/routes/      transport: parse, authorise, serialise
                      ├── services/        logic: units, ease model, engine, orchestration
                      ├── models/          persistence
                      └── core/security    PBKDF2 hashing, HS256 JWT
```

## Layers and why they exist

| Layer | Responsibility | Rule |
|---|---|---|
| `api/routes/*` | HTTP concerns: auth dependency, request validation, status codes | No scoring maths, no direct query building beyond simple lookups |
| `services/recommendation_service.py` | Resolve brand/category, load measurements + chart rows, call the engine, persist the result | The only layer that knows about both the DB and the engine |
| `services/engine.py` | Pure scoring over `BodySnapshot` + `ChartRow` | **No** imports from `models`, no session, no randomness |
| `services/fit_reference.py` | Ease bands, weights, adjacency graph, fit-guide copy | Changing behaviour means changing data here |
| `models/*` | Tables, constraints, relationships | All measurements in cm |
| `core/security.py` | Password + token primitives | Standard library only |

The engine being pure is the central design decision: it makes the recommendation
testable without a database, deterministic, and auditable line by line. Ten of the
36 backend tests exercise it directly.

## Request lifecycle: `POST /api/recommendations`

1. `get_current_user` verifies the JWT and loads the `User` (`401` otherwise).
2. The route resolves brand + category (`404` if unknown).
3. `body_from_user` loads measurements and fit preference, raising `400` if there
   is nothing to compare.
4. `fetch_chart_rows` selects rows for that brand, category and gender
   (including `unisex`), optionally filtered to one fit type.
5. `engine.recommend` scores every row and returns the full payload.
6. If `save`, the payload **and** the inputs are stored on `recommendations`, so a
   past recommendation can be replayed even after measurements change.

Step 6 matters: recommendations are historical records, not live views. Editing
your measurements later does not rewrite what you were told last week.

## Frontend structure

```
src/
├── components/
│   ├── ui/            button, card, form fields, feedback (badge/progress/alert)
│   ├── AppShell       sidebar + mobile drawer for authenticated routes
│   ├── SiteHeader     public marketing navigation
│   ├── FitSilhouette  parametric SVG torso, one shape per fit
│   ├── ProtectedRoute / AdminRoute
│   └── shared         PageHeader, StatCard, ConfidenceMeter, EmptyState…
├── context/AuthContext  token in localStorage, bootstrapped via /auth/me
├── lib/                api client (single fetch wrapper), units, helpers
└── pages/              11 screens
```

Data fetching is plain `fetch` inside `useEffect` — no query library. The app has
ten endpoints in play and no cache-invalidation complexity, so a wrapper
(`lib/api.ts`) that attaches the token and normalises errors is enough.

No recommendation logic exists in the frontend. It renders whatever the API
returns, including the explanation lines and component scores.

## Security decisions

- **Passwords**: PBKDF2-HMAC-SHA256, 260,000 iterations, 16-byte random salt per
  password, constant-time comparison. Stored as
  `pbkdf2_sha256$iterations$salt$hash`.
- **Tokens**: HS256 JWT signed with `FITMATCH_JWT_SECRET`, 7-day default expiry,
  verified with `hmac.compare_digest`. The secret must be replaced in production.
- **Authorisation**: every recommendation, measurement and saved-brand query is
  scoped by `user_id` taken from the token — never from a request parameter.
  Reading someone else's recommendation returns `404`, not `403`, to avoid
  confirming existence.
- **Admin**: a single `is_admin` flag, checked by the `require_admin` dependency.
- **CORS**: explicit origin list; unnecessary when FastAPI serves the SPA.

## Failure behaviour

| Situation | Behaviour |
|---|---|
| Brand has no chart rows for the category | `200`, `data_available: false`, readable `message`; UI shows an empty state |
| User has no measurements | `400` with "add at least your chest measurement" |
| Only some measurements present | Recommendation still computed; the missing dimensions are reported and confidence drops |
| Chart row missing a dimension | That dimension is skipped, weight redistributed, coverage falls |
| Wrong gender charts | Explicit "women's charts are not loaded yet" message rather than men's data |

## Extending it

- **New category**: add it to `CATEGORY_WEIGHTS`, `CATEGORY_EASE_OFFSET`,
  `CATEGORY_LENGTH_FACTOR`, the seed JSON, and the DB. Nothing else.
- **New fit**: add a `FitBand` entry to the three ease tables, an adjacency entry,
  and a guide entry. The engine picks it up automatically.
- **New measurement dimension**: add the column, the `BodySnapshot` field, a band
  table and a weight. Existing recommendations stay valid because their payload
  is stored.
- **ML later**: the engine's output (component scores, alternatives, feedback
  verdicts) is the training signal. Swap `recommend()` for a model-backed
  implementation behind the same payload contract; the API and UI do not change.

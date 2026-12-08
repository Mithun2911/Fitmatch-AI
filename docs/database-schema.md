# Database schema

Canonical DDL: [`database/schema.sql`](../database/schema.sql).
ORM models: `backend/app/models/*.py`. The two are kept in sync manually — models
are the source of truth, the SQL file is for PostgreSQL setup and review.

**All measurements are centimetres.** Inches exist only at the API boundary.

## Entity relationship overview

```
users ──1:1── user_measurements
  │  ──1:1── user_fit_preferences
  │  ──1:N── measurement_history
  │  ──1:N── saved_brands ──N:1── brands
  │  ──1:N── recommendations ──N:1── brands / clothing_categories
  │            │                    └──N:1── products (optional)
  │            ├──1:N── recommendation_feedback
  │            └──1:1── saved_recommendations

brands ──1:N── brand_size_charts ──N:1── clothing_categories
       └──1:N── products
```

## Tables

### `users`
Account and preferences. `email` is unique and indexed case-insensitively
(logins and registration look up `lower(email)`).
`is_admin` gates the admin API. `preferred_unit` is `in` or `cm`.

### `user_measurements`
One row per user (unique `user_id`). Every column nullable — the product
deliberately allows partial profiles. CHECK constraints reject impossible values
(chest 50–200 cm, height 100–250 cm) which also catches unit mistakes.

### `measurement_history`
Append-only snapshot written on every change. Powers the history list and gives
future feedback analysis a timeline to work from.

### `user_fit_preferences`
`preferred_fit` (one of the eight keys) and an optional `preferred_ease_cm` that
overrides the band's ideal for the chest dimension.

### `brands`
`slug` unique and indexed — used as a stable reference in URLs and seed data.

### `clothing_categories`
`slug` is what the engine keys its weight and ease tables on, so **renaming a
category means updating `fit_reference.py`**. `measurement_note` explains how the
garment measurements were taken.

### `products`
Optional product-level metadata (name, fit, URL). A recommendation may point at a
product; the measurement comparison still uses the brand/category chart.

### `brand_size_charts` — the core table
One row = one size label for one brand + category + fit + gender.

```sql
UNIQUE (brand_id, category_id, fit_type, size_label, gender)
INDEX  (brand_id, category_id, gender)
```

| Column | Meaning |
|---|---|
| `chest_cm`, `waist_cm` | Full circumference of the finished garment |
| `shoulder_cm` | Seam-to-seam across the back |
| `sleeve_cm` | Shoulder seam to cuff |
| `garment_length_cm` | High point of shoulder to hem |
| `measurement_type` | `finished` (garment) or `body` |
| `data_quality` | `verified` / `illustrative_sample` / `unavailable` |
| `source_url`, `verified_at` | Required in practice for `verified` rows |
| `gender` | `men` / `women` / `unisex` — the schema is ready for women's charts |

The unique constraint is what makes the admin "add row" endpoint safe: a duplicate
returns `409` instead of quietly creating two competing measurements.

### `recommendations`
Stores the **decision**, not just the answer:

- `recommended_size`, `recommended_fit`, `compatibility_score`, `confidence`,
  `confidence_label`, `data_quality`, `explanation` — indexed fields for listing.
- `result_payload` (JSONB) — the entire engine response, including alternatives,
  the size ladder and per-dimension scores.
- `input_payload` (JSONB) — preferred fit, unit, body snapshot and any fit filter.

Because the inputs are stored, an old recommendation remains reproducible even
after the user edits their measurements or an admin edits the chart.

### `recommendation_feedback`
One row per report (`perfect`, `slightly_tight`, `too_tight`, `slightly_loose`,
`too_loose`). This is the dataset a future learning layer would train on; today it
is surfaced in the dashboard and admin statistics.

### `saved_recommendations`
Bookmarks, unique per user + recommendation.

### `saved_brands`
The brand/category/size the user already wears, with how it felt. Used by the
engine as a small ±0.03 score nudge and by *Compare* to estimate a body profile
when measurements are absent. Unique per `(user, brand, category)`.

## Conventions

- Timestamps are `TIMESTAMPTZ` with `now()` defaults; `updated_at` also has an
  `onupdate`.
- Deletions cascade from `users`, `brands`, `clothing_categories` and
  `recommendations`; `products` on a recommendation is `SET NULL` so deleting a
  product never destroys history.
- JSON columns exist only for engine payloads. Anything queried or filtered is a
  real column.
- No soft deletes: a user asking to remove something should actually remove it.

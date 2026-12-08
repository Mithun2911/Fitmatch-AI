# API reference

Base URL: `http://127.0.0.1:8000/api` · Interactive OpenAPI docs: `/docs`

Authentication: `Authorization: Bearer <jwt>` from `/auth/register` or `/auth/login`.
Errors return `{"detail": "readable message"}` — validation errors also include
`errors: string[]`.

## System

| Method | Path | Notes |
|---|---|---|
| `GET` | `/health` | status, version, database dialect |
| `GET` | `/meta` | brand/category/row counts, engine description |

## Auth

```http
POST /auth/register
{
  "name": "Alex Mehta", "email": "alex@example.com", "password": "Secret123",
  "country": "India", "preferred_unit": "in", "gender": "men", "age": 28
}
→ 201 { "access_token": "…", "token_type": "bearer", "user": { … } }
```

`409` if the email exists, `422` for a weak password (< 8 chars or no digit).

```http
POST /auth/login   { "email": "…", "password": "…" }   → 200 (same shape)
GET  /auth/me                                          → 200 UserResponse
```

`401` with `WWW-Authenticate: Bearer` when the token is missing, tampered with
or expired.

## Profile

```http
PUT /users/me                    { "name", "age", "country", "gender", "preferred_unit" }
GET /users/me/fit-preference     → { preferred_fit, preferred_fit_label, preferred_ease_cm }
PUT /users/me/fit-preference     { "preferred_fit": "relaxed", "preferred_ease_cm": 18 }
GET /users/me/dashboard          → { user, measurements, fit_preference, saved_brands,
                                     recent_recommendations, stats, profile_completion }
```

## Measurements

```http
GET /measurements
→ {
  "unit": "in",
  "values":    { "chest_cm": 38, "shoulder_cm": 17, … },   // in the user's unit
  "values_cm": { "chest_cm": 96.5, … },                    // canonical storage
  "completeness": 1.0,
  "missing": []
}

PUT /measurements
{ "unit": "in", "chest": 38, "shoulder": 17, "waist": 32, "height": 70 }
```

- Send any subset; fields you omit are left untouched, `null` clears a value.
- Values are converted to centimetres and range-checked (`422` if, say, a chest
  of 38 cm looks like a unit mistake).
- `weight` is always kilograms, regardless of `unit`.

```http
GET /measurements/history?limit=20
→ [{ id, recorded_at, source, values }]   // values in the user's unit
```

## Catalog (public)

```http
GET /brands                       → BrandSummary[] with row counts + data_quality
GET /categories                   → Category[]
GET /products?brand_id=&category_id=&fit_type=
GET /brands/{brand_id}/size-charts?category_slug=t-shirts&gender=men
→ { brand, category, data_available, message, groups: [{ fit_type, fit_label, rows }] }
GET /fit-guide                    → { fits: [...8], note, disclaimer }
```

## Recommendations

```http
POST /recommendations
{ "brand_id": 1, "category_slug": "t-shirts", "fit_type": null,
  "preferred_fit": "regular", "save": true }

→ {
  "brand": { "id": 1, "name": "H&M", "slug": "hm" },
  "category": { "id": 1, "name": "T-Shirts", "slug": "t-shirts" },
  "preferred_fit": "regular",
  "recommendation_id": 12,
  "result": {
    "data_available": true,
    "recommended_size": "M",
    "recommended_fit_label": "Regular Fit",
    "compatibility_score": 0.84,
    "confidence": 87,
    "confidence_label": "high",
    "data_quality": "illustrative_sample",
    "measurements": {
      "chest": { "body_cm": 96.5, "garment_cm": 106.0, "difference_cm": 9.5,
                 "band_cm": { "lo": 9, "ideal": 13, "hi": 18 } }, …
    },
    "components": [ { "key": "chest", "score": 0.92, "configured_weight": 0.35, … } ],
    "explanation_lines": [ "Your chest measures 38 in. …" ],
    "alternatives": [ { "size": "S", "direction": "tighter", … },
                      { "size": "L", "direction": "looser", … } ],
    "size_ladder": [ … ],
    "disclaimer": "…"
  }
}
```

Missing measurements → `400` with an actionable message. No chart rows →
`200` with `result.data_available: false` and a `message`, so the UI can render an
empty state instead of an error.

```http
GET  /recommendations?limit=12          → stored recommendations + result payload
GET  /recommendations/{id}              → 404 if not yours
POST /recommendations/{id}/save         → { "saved": true|false }  (toggle)
POST /recommendations/{id}/feedback     { "verdict": "slightly_tight", "notes": "…" }
DELETE /recommendations/{id}
```

## Compare

```http
POST /compare
{ "brand_ids": [1, 2, 5], "category_slug": "t-shirts", "preferred_fit": "regular",
  "current_brand_id": 1, "current_size": "M" }
```

`current_brand_id` + `current_size` are only used to estimate a body profile when
the user has no measurements; the response then sets
`body_source: "current_size"` and `measurements_estimated: true`.

Response includes `results[]` (size, fit, score, confidence, chest ease, data
quality per brand), `best_match_brand_id`, the body used, and the disclaimer.

## Admin (requires `is_admin`)

```http
GET    /admin/summary                 → counts, rows by quality, gaps
GET    /admin/quality                 → per-brand coverage
GET    /admin/size-charts?brand_id=&category_id=&data_quality=
POST   /admin/size-charts             { brand_id, category_id, size_label, fit_type,
                                        chest_cm, waist_cm, shoulder_cm,
                                        garment_length_cm, data_quality,
                                        source_url, verified_at }
POST   /admin/size-charts/bulk        [ …same shape… ]  → { created, skipped }
PUT    /admin/size-charts/{id}        partial update (measurements, quality, source)
DELETE /admin/size-charts/{id}
POST   /admin/brands                  { name, country, website }
PUT    /admin/brands/{id}
DELETE /admin/brands/{id}             cascades to charts and products
POST   /admin/products                { brand_id, category_id, name, fit_type }
DELETE /admin/products/{id}
```

`403` for a signed-in non-admin, `401` when unauthenticated.

## Status codes used

| Code | Meaning |
|---|---|
| `200` / `201` / `204` | Success |
| `400` | Request cannot be computed (e.g. no measurements yet) |
| `401` | Missing/invalid token |
| `403` | Authenticated but not allowed |
| `404` | Not found, or not owned by the caller |
| `409` | Duplicate email, duplicate chart row, duplicate brand |
| `422` | Validation error with a readable `detail` |

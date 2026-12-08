# Database

All body and garment measurements are stored in **centimetres**. Inches exist
only at the API boundary (`unit: "in"` on the measurements endpoint) and in the
UI.

## Files

| File | Purpose |
|---|---|
| `schema.sql` | PostgreSQL DDL matching the SQLAlchemy models. For manual setup or review. |
| `seed/fitmatch_seed.json` | The illustrative sample catalog: brands, categories, base grid, per-brand and per-fit offsets. |

## Development (SQLite)

Nothing to do. `FITMATCH_AUTO_CREATE_TABLES=true` (the default) creates the
tables on startup and `FITMATCH_SEED_ON_START=true` seeds the sample catalog.

## PostgreSQL

```bash
createdb fitmatch
psql -d fitmatch -f database/schema.sql
export FITMATCH_DATABASE_URL='postgresql+psycopg://user:pass@localhost:5432/fitmatch'
export FITMATCH_AUTO_CREATE_TABLES=false
```

Then start the API — seeding fills the catalog on first boot.

With `AUTO_CREATE_TABLES=false` the API expects the schema to exist. Leave it
true in development; use `schema.sql` in production where you want explicit
control.

## Measurement conventions

| Column | Unit | Meaning |
|---|---|---|
| `chest_cm`, `waist_cm` | cm | **Full circumference** of the finished garment (flat measurement × 2) |
| `shoulder_cm` | cm | Seam-to-seam across the back, flat |
| `sleeve_cm` | cm | Shoulder seam to cuff |
| `garment_length_cm` | cm | High point of shoulder to hem |
| `user_measurements.*` | cm | Body circumferences / lengths, never garment values |

Mixing these up is the single most common data error. A body chest of 96 cm and
a garment chest of 106 cm are normal; a garment chest of 96 cm would be skin
tight.

## Data quality

| `data_quality` | Meaning |
|---|---|
| `verified` | Checked against the brand's own published source; `source_url` and `verified_at` set |
| `illustrative_sample` | Generated from the documented base grid — **not** an official chart |
| `unavailable` | Known to be missing; excluded from confidence |

The seed file is entirely `illustrative_sample`, and every row carries a note
saying so.

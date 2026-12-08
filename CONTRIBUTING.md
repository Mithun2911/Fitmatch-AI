# Contributing to FitMatch AI

Thanks for helping. The project values **accuracy over features**: a wrong size
recommendation is worse than no recommendation.

## Getting set up

```bash
cd backend && python -m venv .venv && .venv/Scripts/activate   # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

cd ../frontend && npm install && npm run dev
```

## Before you open a pull request

```bash
cd backend  && python -m pytest          # all green
cd frontend && npm run build && npm test  # typecheck + build + unit tests
```

Keep the diff focused. If you change the engine, add or update a test in
`backend/tests/test_engine.py` that fails without your change.

## Adding real brand measurements

This is the most valuable contribution, and the one with the strictest rules:

1. Take measurements from the brand's **own** published size guide or a product
   page that lists finished garment measurements.
2. Add the rows through **Admin → Measurement rows**, or in bulk via
   `POST /api/admin/size-charts/bulk`.
3. Set `data_quality` to `verified`, `source_url` to the page you used, and
   `verified_at` to the date you checked it.
4. If a chart lists body measurements rather than garment measurements, either
   convert them honestly (and say so in `notes`) or leave the row as
   `illustrative_sample`.

**Never** invent a measurement, guess a brand's grading, or mark a row verified
without a source. Rows without a source stay `illustrative_sample`.

## Code conventions

- **Backend**: Python 3.11+, type hints on public functions, Pydantic for I/O,
  SQLAlchemy 2.0 style. Business logic belongs in `app/services/`; routes stay thin.
- **Engine**: keep `app/services/engine.py` pure — no database access, no I/O, no
  randomness. Anything that changes a score must be explainable in the response.
- **Frontend**: TypeScript strict mode, no `any`, shadcn-style primitives in
  `components/ui`, pages fetch through `lib/api`. Never compute a recommendation
  in the browser.
- **Styling**: neutral palette, rounded cards, generous whitespace. Avoid
  gradients, heavy shadows and decorative animation. Everything must work at
  360 px width and be keyboard reachable.

## Honesty rules

These are not style preferences:

- Do not present sample data as an official brand size chart.
- Do not describe the score as a probability.
- Do not hide missing data — surface it in `missing_measurements` and reduce
  confidence.
- Do not claim AI/ML capabilities the system does not have.

## Reporting a bad recommendation

Include: the brand, category, size, the user's measurements, the preferred fit,
and the full `result` payload from the API. Without the numbers it cannot be
reproduced.

## Secrets

`.env` is git-ignored. Do not commit tokens, keys, database dumps or any real
user data. Use obviously fake values in fixtures.

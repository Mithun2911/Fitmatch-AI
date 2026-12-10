"""Export the stored size charts for the static showcase site.

The public site is static: it has no Python process behind it. The no-signup
check on that site still has to answer from *the same stored chart rows* as the
API, so this script exports them, plus the ease bands the answer is judged
against, into ``site/data/charts.json``.

It also writes ``scripts/fixtures/quick_fit_parity.json``: a set of inputs with
the answer the real backend service gives. ``scripts/check_site_quick_fit.mjs``
then replays those inputs through the browser-side rules and fails if any answer
differs — so the static check cannot silently drift from the API.

Run from the repository root::

    python scripts/export_quick_fit_data.py
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

DB_PATH = pathlib.Path(tempfile.gettempdir()) / "fitmatch_export.db"
if DB_PATH.exists():
    DB_PATH.unlink()

os.environ["FITMATCH_DATABASE_URL"] = "sqlite:///" + DB_PATH.as_posix()
os.environ.setdefault("FITMATCH_JWT_SECRET", "export-only-not-a-secret")
os.environ.setdefault("FITMATCH_ADMIN_EMAIL", "export@fitmatch.test")
os.environ.setdefault("FITMATCH_ADMIN_PASSWORD", "ExportOnly123")

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Brand, BrandSizeChart, ClothingCategory  # noqa: E402
from app.seed import seed_all  # noqa: E402
from app.services.engine import BodySnapshot, ChartRow  # noqa: E402
from app.services.fit_reference import (  # noqa: E402
    CATEGORY_EASE_OFFSET,
    CHEST_EASE,
    FIT_LABELS,
    WAIST_EASE,
)
from app.services.quick_fit import quick_fit_answer  # noqa: E402

OUT = ROOT / "site" / "data" / "charts.json"
FIXTURE = ROOT / "scripts" / "fixtures" / "quick_fit_parity.json"

#: A grid broad enough to exercise every branch: inside a band, just outside it,
#: no match at all, and chest/waist disagreement.
CHESTS_IN = [32, 34, 36, 38, 39, 40, 41, 42, 44, 46, 48, 52]
WAISTS_IN = [None, 30, 32, 34, 36, 38, 42]
PARITY_CATEGORIES = ["t-shirts", "hoodies"]


def compact(payload: dict) -> dict:
    if not payload.get("matched"):
        return {"matched": False}
    best = payload["best"]
    close = payload.get("close_call")
    return {
        "matched": True,
        "size": best["size"],
        "fit": best["fit"],
        "garment_chest": best["garment_chest"],
        "room": best["room"],
        "within_band": best["within_band"],
        "close_call": [close["chest_size"], close["waist_size"]] if close else None,
        "other": [[entry["fit"], entry["size"], entry["matched"]] for entry in payload["other_fits"]],
    }


def main() -> int:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_all(db)

        brands = [
            {"slug": brand.slug, "name": brand.name}
            for brand in db.query(Brand).order_by(Brand.name).all()
        ]
        categories = [
            {"slug": category.slug, "name": category.name}
            for category in db.query(ClothingCategory).order_by(ClothingCategory.sort_order).all()
        ]

        by_slug = {brand["slug"]: brand for brand in brands}
        category_name = {category["slug"]: category["name"] for category in categories}

        rows = []
        orm_rows = db.query(BrandSizeChart).all()
        brand_name = {brand.id: brand.slug for brand in db.query(Brand).all()}
        cat_slug = {category.id: category.slug for category in db.query(ClothingCategory).all()}
        for row in orm_rows:
            rows.append(
                {
                    "b": brand_name[row.brand_id],
                    "c": cat_slug[row.category_id],
                    "s": row.size_label,
                    "o": row.size_order,
                    "f": row.fit_type,
                    "chest": row.chest_cm,
                    "waist": row.waist_cm,
                    "id": row.id,
                    "q": row.data_quality,
                }
            )

        charts = {
            "source": "database/seed/fitmatch_seed.json via app.seed",
            "note": (
                "Stored finished-garment measurements, exported from the FitMatch database. "
                "These rows are illustrative sample data, not official brand charts."
            ),
            "unit": "cm",
            "fits": {
                fit: {
                    "label": FIT_LABELS[fit],
                    "chest": [CHEST_EASE[fit].lo, CHEST_EASE[fit].ideal, CHEST_EASE[fit].hi],
                    "waist": [WAIST_EASE[fit].lo, WAIST_EASE[fit].ideal, WAIST_EASE[fit].hi],
                }
                for fit in FIT_LABELS
            },
            "categories": [
                {
                    "slug": category["slug"],
                    "name": category["name"],
                    "chest_offset": CATEGORY_EASE_OFFSET.get(category["slug"], 0.0),
                }
                for category in categories
            ],
            "brands": brands,
            "rows": rows,
            "row_count": len(rows),
        }

        # --- parity fixtures -------------------------------------------------
        cases = []
        for brand in brands:
            for category_slug in PARITY_CATEGORIES:
                chart_rows = [
                    ChartRow.from_orm(row)
                    for row in orm_rows
                    if brand_name[row.brand_id] == brand["slug"]
                    and cat_slug[row.category_id] == category_slug
                ]
                for chest in CHESTS_IN:
                    for waist in WAISTS_IN:
                        body = BodySnapshot(
                            chest_cm=round(chest * 2.54, 2),
                            waist_cm=round(waist * 2.54, 2) if waist else None,
                        )
                        payload = quick_fit_answer(
                            brand={"id": 0, "name": brand["name"], "slug": brand["slug"]},
                            category={
                                "id": 0,
                                "name": category_name[category_slug],
                                "slug": category_slug,
                            },
                            rows=chart_rows,
                            body=body,
                            unit="in",
                        )
                        cases.append(
                            {
                                "brand": brand["slug"],
                                "category": category_slug,
                                "chest": chest,
                                "waist": waist,
                                "unit": "in",
                                "expected": compact(payload),
                            }
                        )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(charts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps({"cases": cases}, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"wrote {OUT.relative_to(ROOT)} — {len(rows)} rows, {len(brands)} brands")
    print(f"wrote {FIXTURE.relative_to(ROOT)} — {len(cases)} parity cases")
    print(f"unused helper: {by_slug and ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

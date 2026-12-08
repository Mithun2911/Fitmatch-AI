"""Drop every table, recreate the schema and reseed the sample catalog.

Usage (from the repository root):
    python scripts/reset_db.py          # ask for confirmation
    python scripts/reset_db.py --yes    # no prompt

Development only — this destroys all data in the configured database.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.seed import seed_all  # noqa: E402
import app.models  # noqa: E402,F401  (registers the tables)


def main() -> int:
    parser = argparse.ArgumentParser(description="Reset the FitMatch database")
    parser.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    parser.add_argument("--no-seed", action="store_true", help="create empty tables only")
    args = parser.parse_args()

    print(f"Database: {settings.database_url}")
    if not args.yes:
        answer = input("This deletes every row. Continue? [y/N] ").strip().lower()
        if answer not in {"y", "yes"}:
            print("Cancelled.")
            return 1

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    print("Schema recreated.")

    if not args.no_seed:
        with SessionLocal() as db:
            summary = seed_all(db)
        print(
            "Seeded: "
            f"{summary.get('brands_created', 0)} brands, "
            f"{summary.get('chart_rows_created', 0)} size rows, "
            f"{summary.get('products_created', 0)} products."
        )
        print(f"Admin: {settings.admin_email} (change the password before deploying)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

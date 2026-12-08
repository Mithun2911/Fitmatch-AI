"""Capture real recommendation output for the static showcase site.

The showcase in ``site/`` is a static page: it cannot call the FastAPI backend.
Instead of re-implementing the scoring rules in JavaScript (which would drift
from the real engine and would be dishonest about which code produced the
numbers), this script asks the running API for real answers and writes them to
``site/data/demo.json``.

Every number the site shows is therefore genuine output of
``app/services/engine.py`` for the seeded catalog — only the transport is gone.

Usage (with the API running on http://127.0.0.1:8000)::

    python scripts/build_showcase_data.py

The demo account's measurements are restored when the script finishes.
"""

from __future__ import annotations

import json
import pathlib
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data" / "demo.json"

DEMO_EMAIL = "demo@fitmatch.ai"
DEMO_PASSWORD = "Demo12345"
RESTORE = {"chest": 38, "shoulder": 17, "waist": 32, "height": 70}

# Body shapes a shopper might realistically hold. All in inches.
PROFILES = [
    {"key": "slim", "label": "Slim build", "chest": 36, "shoulder": 16.5, "waist": 30, "height": 70},
    {"key": "medium", "label": "Medium build", "chest": 38, "shoulder": 17, "waist": 32, "height": 70},
    {"key": "broad", "label": "Broad chest", "chest": 41, "shoulder": 18, "waist": 35, "height": 71},
    {"key": "xl", "label": "Large build", "chest": 44, "shoulder": 19, "waist": 38, "height": 71},
]


def call(method: str, path: str, payload=None, token: str | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:400]
        raise SystemExit(f"{method} {path} -> {error.code}: {detail}")


def main() -> int:
    token = call("POST", "/api/auth/login",
                 {"email": DEMO_EMAIL, "password": DEMO_PASSWORD})["access_token"]

    brands = call("GET", "/api/brands")
    brand_ids = [brand["id"] for brand in brands]

    categories = call("GET", "/api/categories")
    tshirts = next(c for c in categories if c["slug"] == "t-shirts")

    fits = call("GET", "/api/fit-guide")["fits"]

    captured: dict[str, dict] = {}
    for profile in PROFILES:
        call("PUT", "/api/measurements",
             {
                 "unit": "in",
                 "chest": profile["chest"],
                 "shoulder": profile["shoulder"],
                 "waist": profile["waist"],
                 "height": profile["height"],
             },
             token)

        captured[profile["key"]] = {}
        for fit in fits:
            result = call(
                "POST",
                "/api/compare",
                {
                    "category_id": tshirts["id"],
                    "brand_ids": brand_ids,
                    "preferred_fit": fit["key"],
                },
                token,
            )
            rows = []
            for item in result.get("results", []):
                rows.append(
                    {
                        "brand": item["brand_name"],
                        "slug": item["brand_slug"],
                        "size": item.get("recommended_size"),
                        "score": item.get("score_percent"),
                        "confidence": item.get("confidence"),
                        "fit": item.get("recommended_fit_label"),
                        "ease_in": round(item["chest_ease_cm"] / 2.54, 1)
                        if item.get("chest_ease_cm") is not None else None,
                        "reason": item.get("reason_short"),
                        "available": bool(item.get("data_available")),
                    }
                )
            captured[profile["key"]][fit["key"]] = {
                "best_brand": result.get("best_match_brand_name"),
                "message": result.get("message"),
                "rows": rows,
            }

    # Leave the demo account exactly as we found it.
    call("PUT", "/api/measurements", {"unit": "in", **RESTORE}, token)

    payload = {
        "generated_from": "POST /api/compare against the seeded catalog",
        "note": (
            "Captured offline from the real FastAPI engine so the static page can "
            "show genuine output. Catalog measurements are illustrative sample data."
        ),
        "category": tshirts["name"],
        "profiles": [
            {key: profile[key] for key in ("key", "label", "chest", "shoulder", "waist", "height")}
            for profile in PROFILES
        ],
        "fits": [{"key": fit["key"], "label": fit["name"]} for fit in fits],
        "results": captured,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    size_kb = OUT.stat().st_size / 1024
    print(f"wrote {OUT.relative_to(ROOT)} ({size_kb:.1f} kB) — "
          f"{len(PROFILES)} profiles x {len(fits)} fits x {len(brands)} brands")
    return 0


if __name__ == "__main__":
    sys.exit(main())

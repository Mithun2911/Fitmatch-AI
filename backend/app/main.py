"""FitMatch AI — FastAPI application entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__, models  # noqa: F401  (models register their tables)
from app.api.routes import (
    admin,
    auth,
    catalog,
    health,
    measurements,
    quick_fit,
    recommendations,
    users,
)
from app.config import IS_PRODUCTION, USING_DEV_SECRET, settings
from app.database import Base, SessionLocal, engine
from app.seed import seed_all

logger = logging.getLogger("fitmatch")

DESCRIPTION = """
**FitMatch AI** — cross-brand clothing size and fit recommendations.

Every recommendation is computed here, on the server, by comparing a brand's
finished garment measurements against the user's body measurements and their
preferred fit. No recommendations are hardcoded in the frontend.

* Scores are a transparent weighted measurement match, not a probability.
* Confidence describes the completeness and trustworthiness of the data.
* Rows flagged `illustrative_sample` are clearly marked sample data.
"""


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    if settings.seed_on_start:
        try:
            with SessionLocal() as db:
                summary = seed_all(db)
                if summary.get("seeded"):
                    logger.info(
                        "Seed complete: %s brands, %s size-chart rows, %s products",
                        summary.get("brands_created"),
                        summary.get("chart_rows_created"),
                        summary.get("products_created"),
                    )
        except Exception:  # pragma: no cover - never block startup on seeding
            logger.exception("Seeding the sample catalog failed")
    if IS_PRODUCTION and USING_DEV_SECRET:
        logger.warning(
            "FITMATCH_JWT_SECRET is still the development default. Set a strong secret "
            "before exposing this deployment."
        )
    yield


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description=DESCRIPTION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Return one readable message instead of pydantic's nested error list."""
    errors = exc.errors()
    messages = []
    for error in errors:
        location = ".".join(str(part) for part in error.get("loc", ()) if part not in {"body", "query", "path"})
        message = str(error.get("msg", "Invalid value")).replace("Value error, ", "")
        messages.append(f"{location}: {message}" if location else message)
    return JSONResponse(
        status_code=422,
        content={
            "detail": messages[0] if messages else "Some fields are invalid.",
            "errors": messages,
        },
    )


for module in (health, auth, users, measurements, catalog, quick_fit, recommendations, admin):
    app.include_router(module.router, prefix=settings.api_prefix)


def _mount_frontend(application: FastAPI) -> None:
    """Serve the built SPA (single-service deployments) if it exists."""
    dist = Path(settings.frontend_dist)
    index_file = dist / "index.html"
    if not index_file.exists():
        return

    assets_dir = dist / "assets"
    if assets_dir.exists():
        application.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @application.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = dist / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index_file)


if settings.serve_frontend:
    _mount_frontend(app)


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {
        "app": settings.app_name,
        "version": __version__,
        "docs": "/docs",
        "api": settings.api_prefix,
        "hint": "Start the frontend with `npm run dev` inside frontend/.",
    }

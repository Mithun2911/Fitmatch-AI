"""Application settings, read from environment variables (see .env.example).

Every value has a working default, so the app runs with no .env at all.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:  # python-dotenv is convenient but optional
    from dotenv import load_dotenv
except Exception:  # pragma: no cover - only hit on a bare install
    def load_dotenv(*_args, **_kwargs):  # type: ignore[misc]
        return False


BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent

load_dotenv(PROJECT_DIR / ".env", override=False)
load_dotenv(BACKEND_DIR / ".env", override=False)


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    return default if value is None or value == "" else value


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _list_env(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = os.getenv(name)
    if not raw:
        return default
    return tuple(part.strip() for part in raw.split(",") if part.strip())


DEFAULT_DATABASE_URL = "sqlite:///" + (BACKEND_DIR / "fitmatch.db").as_posix()


@dataclass(frozen=True)
class Settings:
    app_name: str = _env("FITMATCH_APP_NAME", "FitMatch AI")
    environment: str = _env("FITMATCH_ENV", "development")
    api_prefix: str = _env("FITMATCH_API_PREFIX", "/api")
    debug: bool = _bool_env("FITMATCH_DEBUG", False)

    # Storage: any SQLAlchemy URL. SQLite by default so the project runs anywhere;
    # set FITMATCH_DATABASE_URL=postgresql+psycopg://... for PostgreSQL.
    database_url: str = _env("FITMATCH_DATABASE_URL", DEFAULT_DATABASE_URL)
    auto_create_tables: bool = _bool_env("FITMATCH_AUTO_CREATE_TABLES", True)
    seed_on_start: bool = _bool_env("FITMATCH_SEED_ON_START", True)

    # Authentication
    jwt_secret: str = _env("FITMATCH_JWT_SECRET", "dev-only-insecure-secret-change-me")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = int(_env("FITMATCH_ACCESS_TOKEN_MINUTES", "10080"))

    # CORS
    cors_origins: tuple[str, ...] = _list_env(
        "FITMATCH_CORS_ORIGINS",
        ("http://localhost:5173", "http://127.0.0.1:5173"),
    )

    # Bootstrapped admin account (change before deploying anywhere public)
    admin_email: str = _env("FITMATCH_ADMIN_EMAIL", "admin@fitmatch.ai")
    admin_password: str = _env("FITMATCH_ADMIN_PASSWORD", "Admin@12345")

    # Serve the built SPA from FastAPI (single-service deployments)
    serve_frontend: bool = _bool_env("FITMATCH_SERVE_FRONTEND", False)
    frontend_dist: Path = Path(_env("FITMATCH_FRONTEND_DIST", str(PROJECT_DIR / "frontend" / "dist")))


settings = Settings()

IS_PRODUCTION = settings.environment.lower() in {"production", "prod"}
USING_DEV_SECRET = settings.jwt_secret == "dev-only-insecure-secret-change-me"

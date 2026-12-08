"""Password hashing (PBKDF2-HMAC-SHA256) and HS256 JSON Web Tokens.

Implemented with the standard library only: no compiled dependencies, no
external auth service. Salted PBKDF2 with a per-password random salt and a
constant-time comparison is a sound choice for password storage.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from app.config import settings

PBKDF2_ITERATIONS = 260_000
SALT_BYTES = 16


class TokenError(Exception):
    """Raised when a token is missing, malformed, tampered with or expired."""


# --------------------------------------------------------------------------- #
# Passwords
# --------------------------------------------------------------------------- #
def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64d(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${_b64e(salt)}${_b64e(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_b64, digest_b64 = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        expected = _b64d(digest_b64)
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), _b64d(salt_b64), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, expected)


# --------------------------------------------------------------------------- #
# Tokens
# --------------------------------------------------------------------------- #
def _sign(message: bytes) -> bytes:
    return hmac.new(settings.jwt_secret.encode("utf-8"), message, hashlib.sha256).digest()


def create_access_token(subject: str | int, extra: dict[str, Any] | None = None,
                        expires_minutes: int | None = None) -> str:
    now = int(time.time())
    minutes = expires_minutes if expires_minutes is not None else settings.access_token_minutes
    payload: dict[str, Any] = {"sub": str(subject), "iat": now, "exp": now + minutes * 60}
    if extra:
        payload.update(extra)
    header = {"alg": settings.jwt_algorithm, "typ": "JWT"}
    segments = [
        _b64e(json.dumps(header, separators=(",", ":")).encode("utf-8")),
        _b64e(json.dumps(payload, separators=(",", ":")).encode("utf-8")),
    ]
    signing_input = ".".join(segments).encode("ascii")
    segments.append(_b64e(_sign(signing_input)))
    return ".".join(segments)


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except ValueError as exc:
        raise TokenError("Malformed token") from exc

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    try:
        provided = _b64d(signature_b64)
    except (ValueError, base64.binascii.Error) as exc:  # type: ignore[attr-defined]
        raise TokenError("Malformed token signature") from exc

    if not hmac.compare_digest(provided, _sign(signing_input)):
        raise TokenError("Invalid token signature")

    try:
        payload = json.loads(_b64d(payload_b64))
    except (ValueError, json.JSONDecodeError) as exc:
        raise TokenError("Malformed token payload") from exc

    if not isinstance(payload, dict):
        raise TokenError("Malformed token payload")
    if int(payload.get("exp", 0)) < int(time.time()):
        raise TokenError("Token has expired")
    if "sub" not in payload:
        raise TokenError("Token is missing a subject")
    return payload

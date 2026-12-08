# Security policy

## Reporting a vulnerability

Please report security issues **privately**, not in a public issue:

1. Open the repository's **Security** tab → **Advisories** → **Report a vulnerability**.
2. Include reproduction steps and the version or commit you tested.
3. Expect an initial reply within a few days.

Please do not include real body measurements, email addresses or credentials in a
report — the shapes are what matter.

## Scope

The application handles accounts and personal body measurements, so these classes
of issue are treated as in scope:

- Authentication or session flaws (JWT handling, password hashing, token lifetime)
- Access to another user's measurements, recommendations or saved brands
- Privilege escalation into `/api/admin/*`
- Injection through any request field
- Exposure of secrets through the API, logs or the frontend bundle

## What ships by default

The defaults are deliberately safe for a local run and **must** be changed before
any public deployment:

| Setting | Default | Before going public |
|---|---|---|
| `FITMATCH_JWT_SECRET` | development placeholder | set a long random value |
| `FITMATCH_ADMIN_PASSWORD` | `Admin@12345` | change it before first start |
| `FITMATCH_CORS_ORIGINS` | localhost origins | list only your real frontend origin |
| `FITMATCH_DATABASE_URL` | SQLite file | point at PostgreSQL with a scoped role |

Passwords are stored as PBKDF2-HMAC-SHA256 digests with a per-password salt.
Tokens are HS256 JWTs with a configurable lifetime; there is no refresh-token
rotation, which is a known limitation rather than an oversight — see the
limitations section of the README.

## Out of scope

- Findings that require a developer machine to already be compromised
- Missing rate limiting on the demo deployment (documented limitation)
- The accuracy of size recommendations — that is a modelling question, not a
  security one; open a regular issue for it.

# Store Backend (Flask)

Flask REST API for the online store.

## Requirements
- Python 3.11+
- PostgreSQL 14+

## Local setup

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set unique, random `SECRET_KEY` and `JWT_SECRET_KEY` values in `.env`. Set `DATABASE_URL` to your PostgreSQL database and set `CORS_ORIGINS` to the exact frontend origin(s), separated by commas. Never commit `.env`.

Create the database, then initialize migrations once:

```bash
flask --app run.py db upgrade
flask --app run.py run
```

Health check: `GET /api/v1/health`

## Authentication API

### Register
`POST /api/v1/auth/register`

```json
{ "email": "buyer@example.com", "password": "at-least-10-chars" }
```

Use `phone` instead of `email` to register with a phone number.

### Login
`POST /api/v1/auth/login`

```json
{ "identifier": "buyer@example.com", "password": "..." }
```

The identifier accepts an email address or phone number (including common spaces, parentheses, and hyphens). The response includes `access_token`, `refresh_token`, `token_type`, `expires_in`, and the public user profile.

### Current user
`GET /api/v1/auth/me`

Send `Authorization: Bearer <access_token>`.

### Refresh
`POST /api/v1/auth/refresh`

Send the current refresh token as a Bearer token. Refresh tokens rotate: the previous refresh token is revoked after use.

### Logout
`POST /api/v1/auth/logout`

Send the access token as Bearer and include the matching refresh token in the JSON body:

```json
{ "refresh_token": "..." }
```

Both tokens are revoked. The client should also clear any locally held tokens.

## Tests

```bash
pip install -r requirements.txt
pytest
```

The initial Alembic migration is included, so `flask db upgrade` creates the user and token-revocation tables. The test suite uses an isolated in-memory SQLite database. Production uses PostgreSQL.

## Production checklist

- Use HTTPS and strong unique secrets.
- Set `CORS_ORIGINS` to the exact deployed frontend origins.
- Set `RATELIMIT_STORAGE_URI` to a shared Redis URL for multi-instance deployments; the default in-memory store is only for local development.
- Run behind Gunicorn (`gunicorn --bind 0.0.0.0:$PORT "app:create_app()"`), not Flask's development server.
- Configure database backups, monitoring, and secret management.

## Deploy on Render

The repository includes a `render.yaml` Blueprint. In Render, create a new Blueprint from this repository and select the `backend-flask` branch. Provide:
- `DATABASE_URL`: the PostgreSQL connection string (use the internal connection string when the database is hosted in Render).
- `CORS_ORIGINS`: the exact public origin of the frontend, without a trailing slash.

Render generates `SECRET_KEY` and `JWT_SECRET_KEY`. The start command applies the committed Alembic migrations and starts Gunicorn. The included free web-service plan is suitable for initial testing; production traffic may require a paid instance and shared Redis rate-limit storage.

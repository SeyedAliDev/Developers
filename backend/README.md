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

Edit `.env` and set strong, unique `SECRET_KEY` and `JWT_SECRET_KEY` values plus your PostgreSQL connection string. Create the database named in `DATABASE_URL`, then run:

```bash
flask --app run.py db init
flask --app run.py db migrate -m "create users table"
flask --app run.py db upgrade
flask --app run.py run
```

Health check: `GET /api/v1/health`

## Authentication API

- `POST /api/v1/auth/register` JSON: `{ "email": "user@example.com", "password": "at-least-10-chars" }` or use `phone` instead of `email`.
- `POST /api/v1/auth/login` JSON: `{ "identifier": "user@example.com", "password": "..." }` (`identifier` accepts email or phone).
- `GET /api/v1/auth/me` header: `Authorization: Bearer <access_token>`

Responses use JSON. Do not commit `.env` or production secrets. Configure HTTPS, CORS allowlists, production WSGI serving, backups, and monitoring before deployment.

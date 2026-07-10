# Clash Clan Monitor Backend

FastAPI MVP for syncing Clash Royale clan members into PostgreSQL and detecting joined, left, and rejoined events.

## Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
```

Update `.env` with `DATABASE_URL`, `CLASH_ROYALE_API_TOKEN`, and optionally `DEFAULT_CLAN_TAG`.

## Database

The app reads the PostgreSQL connection string from `DATABASE_URL` in `.env`.

Your current error:

```text
FATAL: password authentication failed for user "postgres"
```

means Alembic reached PostgreSQL, but the username/password in `DATABASE_URL` did not match that server.

You have two good options:

1. Update `.env` to match your existing local PostgreSQL credentials.
2. Start the included local database, which matches `.env.example`.

The Docker database listens on container port `5432`, but is exposed on host port `5433` so it can run beside an existing local PostgreSQL server.

```powershell
docker compose up -d postgres
```

Then run:

```powershell
alembic upgrade head
```

## Run

```powershell
fastapi dev app/main.py
```

## Endpoints

- `GET /health`
- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`
- `GET /admin/users/pending`
- `POST /admin/users/{user_id}/approve`
- `POST /admin/users/{user_id}/reject`
- `POST /sync/clan-members`
- `GET /members/current`
- `GET /events/recent`
- `POST /admin/notes`
- `GET /members/{player_tag}/notes`
- `POST /admin/kick-records`
- `GET /members/{player_tag}/kick-records`

## Auth

Set a real `JWT_SECRET_KEY` in `.env` before using accounts outside local development.

Create the first owner account manually:

```powershell
.\.vev\Scripts\python.exe -m app.seed_user --player-tag "#YOURTAG" --username owner --password "change-this-password" --role owner
```

Login returns a bearer token:

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/auth/login `
  -ContentType "application/json" `
  -Body '{"username":"owner","password":"change-this-password"}'
```

Use that token for protected admin endpoints.

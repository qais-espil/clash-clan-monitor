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

```powershell
alembic upgrade head
```

## Run

```powershell
fastapi dev app/main.py
```

## Endpoints

- `GET /health`
- `POST /sync/clan-members`
- `GET /members/current`
- `GET /events/recent`

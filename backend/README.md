# Clan Monitor API

FastAPI serves the dashboard and handles registration, member history and roster syncs. SQLModel maps the tables. Alembic manages schema upgrades.

For sample data, follow the [demo instructions](../README.md#try-the-demo). The steps below connect one real clan.

## Connect a clan

Use Python 3.11+ and run these commands in `backend/`. Create a virtual environment if needed, then activate it.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

On macOS or Linux use `source .venv/bin/activate`. Copy `.env.example` to `.env` if you don't already have one. Keep local credentials out of Git.

| Setting | Purpose |
| --- | --- |
| `DATABASE_URL` | The example connects to the included PostgreSQL 16 container on host port 5433. |
| `DEFAULT_CLAN_TAG` | The clan shown in the dashboard. Keep the quotes around the tag, e.g. `"#YOURTAG"`. |
| `CLASH_ROYALE_API_TOKEN` | A key from the [Clash Royale developer portal](https://developer.clashroyale.com/). Only the backend needs it. |
| `JWT_SECRET_KEY` | Set a persistent random value to keep sign-ins valid across restarts. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. If omitted, the API generates one at startup. |
| `SYNC_INTERVAL_MINUTES` | Set to `15` for a sync on startup and every 15 minutes after the previous run. The default `0` leaves sync manual. |

### Start the database and API

```sh
docker compose up -d --wait postgres
python -m alembic upgrade head
python -m app.seed_user --player-tag "#YOUR_PLAYER_TAG" --username owner --role owner
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

Skip the Docker command if you have a separate PostgreSQL database. The seed command prompts for a password. Run it once per account. Use `--role admin` for a co-leader.

In a second terminal, start the [frontend](../README.md#try-the-demo) and sign in with the owner account. Select **Sync now** to import the first roster. The dashboard reads from the API at `http://127.0.0.1:8010`. Set `API_BASE_URL` in `frontend/.env.local` if the API runs elsewhere.

### Scheduled sync

Run one API worker when scheduling is enabled. The scheduler runs while the API is up and stops with it. Restart after changing the interval. A PostgreSQL transaction lock prevents a manual and scheduled sync from updating the same clan simultaneously. If a poll fails, the scheduler logs the failure and tries again at the next interval. The dashboard checks for updates once a minute while the tab is visible.

The charts use the latest observed roster for each UTC day, and the rejoin count covers today and the previous six UTC days. Donation totals sum the latest values reported by the game. The database retains every snapshot.

## API access

Open [interactive API docs](http://127.0.0.1:8010/docs) for request and response schemas. Direct API clients can post JSON with `username` and `password` to `/auth/login` and send `Authorization: Bearer <access_token>` on subsequent requests. The Next.js server keeps this token in an HTTP-only cookie for browser sessions.

| Who | Routes |
| --- | --- |
| Public | `GET /health`, `POST /auth/register`, `POST /auth/login` |
| Signed-in user | `GET /auth/me` |
| Admin or the player | `GET /members/{player_tag}/history`, `/notes` and `/kick-records` under the same player path |
| Owner or admin | `GET /clan/overview`, `GET /members/current`, `GET /events/recent`, `POST /sync/clan-members` |
| Owner or admin | `POST /admin/notes`, `POST /admin/kick-records` |
| Owner or admin | `GET /admin/users/pending`, `POST /admin/users/{user_id}/approve`, `POST /admin/users/{user_id}/reject` |

Send `{}` to sync the configured clan. In URL paths, omit the leading `#` on player tags or encode it as `%23`.

A pending request shows the username and claimed tag. Verify the player in the clan before approving it. Roles apply to the whole installation. This application is designed for one clan per installation.

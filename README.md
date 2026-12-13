# Clash Royale Clan Monitor

**Has this player been in our clan before?** Open a player's profile to see when they joined, when they left, and what happened on their last visit.

Clan Monitor compares Clash Royale rosters by player tag, so it recognizes returning players even after a name change. Clan leaders can record a decision alongside the event so the next admin has context.

[**Product overview and screenshots**](docs/clan-monitor-overview.md) · [**Source code**](https://github.com/qais-espil/clash-clan-monitor/tree/dev) · [**Try the demo**](#try-the-demo)

![Frostguard demo showing the roster, seven-day trends and recent membership changes](docs/dashboard.png)

## Try the demo

You'll need Python 3.11+ and Node.js 24 with npm. The demo uses a temporary SQLite database and a fictional clan. It runs without a Clash Royale key or Docker.

The application lives on the [`dev` branch](https://github.com/qais-espil/clash-clan-monitor/tree/dev). Clone that branch, then open two terminals in the repository root.

```sh
git clone --branch dev https://github.com/qais-espil/clash-clan-monitor.git
cd clash-clan-monitor
```

**Terminal 1 · API**

```sh
cd backend
python -m venv .venv
# macOS or Linux
source .venv/bin/activate
# In PowerShell, use .\.venv\Scripts\Activate.ps1 instead
python -m pip install -e ".[dev]"
python -m app.demo
```

**Terminal 2 · Dashboard**

```sh
cd frontend
npm ci
npm run dev
```

Open [localhost:3000](http://localhost:3000) and choose **Explore demo**. Select **Kairo** in the top five to see a departure, a kick record, and a return. Add a note, then sign out and log in as `Kairo` with `demo-clan` to see the member's view. Restarting the demo API resets all changes.

[Player history screenshot](docs/player-history.png) · [Mobile screenshot](docs/mobile.png) · [Connect a real clan](https://github.com/qais-espil/clash-clan-monitor/blob/dev/backend/README.md)

## What it tracks

- **Roster** — search by player name or tag, filter by role, and rank members by trophies or donations.
- **Activity** — filter the latest 200 changes by event type or player. Open a former member's profile directly from a departure.
- **Player history** — see a player's membership changes, notes and kick records together. Logging a kick only records an action taken in the game.
- **Access** — admins approve registration requests from current members. Members can read their own records, including notes.

## How it works

```mermaid
flowchart LR
    Browser -->|Session cookie| UI["Next.js · TypeScript"]
    UI -->|Bearer token| API[FastAPI]
    API -->|Manual refresh| Sync[Roster sync]
    Timer[Optional scheduler] --> Sync
    Sync -->|Fetch roster| CR[Clash Royale API]
    Sync -->|Snapshots and events| DB[(PostgreSQL)]
    API -->|Profiles and access| DB
```

Each successful sync stores a snapshot of every active player. An unseen tag creates a `joined` event. A missing active tag creates a `left` event. When that tag appears again, it creates a `rejoined` event. Repeated polls of the same roster add snapshots without duplicating events.

The first sync establishes the baseline and records everyone as joined. Times show when the app observed a change. Players who leave and return between two polls may go undetected.

## Tests

With the Python environment active, run `python -m pytest -q` in `backend/`. For the browser tests, run these commands in `frontend/` after installing the dependencies above.

```sh
npm run build
npx playwright install chromium
npm test
```

Playwright starts the production dashboard and a separate demo API on loopback ports 13100 and 18010. [GitHub Actions](https://github.com/qais-espil/clash-clan-monitor/blob/dev/.github/workflows/ci.yml) runs both suites on pushes and pull requests to the application branch, using PostgreSQL for the migration and sync test.

This is an unofficial fan project and is not affiliated with or endorsed by Supercell.

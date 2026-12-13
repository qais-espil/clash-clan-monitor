# Clash Royale Clan Monitor

## Product overview

When a player returns to a clan under a new name, the current roster gives a leader little context. Clan Monitor keeps a history for each player tag. A leader can open a profile to see previous visits, the most recent departure, and any notes other admins recorded at the time.

The dashboard combines roster data from the Clash Royale API with records entered by the clan's admins. It runs in a desktop or mobile browser. The screenshots below use **Frostguard**, a fictional clan with 47 active players.

[Explore the source code](https://github.com/qais-espil/clash-clan-monitor/tree/dev) · [Run the local demo](https://github.com/qais-espil/clash-clan-monitor/tree/dev#try-the-demo) · [View the mobile dashboard](mobile.png)

![Frostguard dashboard with 47 members, average trophies, donations, returning players, and recent activity](dashboard.png)

## A returning player's history

In the example above, **Kairo** appears both in the top five and in the activity feed. Selecting either entry opens the same profile.

1. Four days before the screenshot, a sync detected that Kairo had left the clan.
2. Nova recorded a kick for inactivity and noted that Kairo was welcome to return.
3. When Kairo's tag appeared on the roster again, the next sync recorded a rejoin.
4. Atlas added a note about Kairo helping three new players build their first decks.

A later reviewer can see both what changed and what the admins knew at the time. A departure alone cannot establish whether someone left voluntarily or was removed.

![Kairo's profile showing an admin note, a rejoin, a previous departure, and a kick record](player-history.png)

## What each view shows

| View | What a clan leader can do |
| --- | --- |
| **Overview** | Check roster size, average trophies, donations, and the number of rejoins over seven days. Open any of the top five players or the six latest events. |
| **Members** | Search by name or tag, filter by role, and sort by trophies or donations. |
| **Activity** | Search the 200 most recent changes, filter by event type, and inspect players who have already left. |
| **Player profile** | Read the player's membership timeline, add a note, or record the reason for a kick that happened in the game. |
| **Requests** | Review registrations, compare the claimed tag with the player's history, and approve or reject access. |

## How membership changes are detected

An admin can trigger a sync or configure automatic polling. Each successful poll stores the roster at that moment, including each player's name, role, trophies, and donations. The application compares player tags with stored membership records for the same clan.

| Previous observation | Current roster | Result |
| --- | --- | --- |
| No history | Present | **Joined** |
| Active | Present | Update the snapshot without repeating the join |
| Active | Absent | **Left** |
| Previously left | Present | **Rejoined** |
| Previously left | Absent | No new event |

The first poll establishes a baseline. Everyone on that roster appears as joined because the application has no earlier observations. Event timestamps indicate when the sync detected a change. A player who leaves and returns between polls may go undetected.

For the roster, trophy, and donation charts, the dashboard uses the last available snapshot of each UTC day. Polling more frequently therefore does not multiply the donation total. The rejoin chart counts events, so the same player can contribute more than one rejoin.

## Accounts and access

An owner creates the initial admin accounts. Players request access using an active player tag, a username, and a password. An admin verifies the claimed identity before approving the request. A tag on the roster is public information and cannot establish account ownership on its own.

Owners and admins can review the whole roster, run syncs, review requests, and write records. Approved members can view their own timeline, including notes and kick records. Admins should write notes with that audience in mind.

The application records management decisions. It cannot remove a player from the game.

## System architecture

| Component | Implementation |
| --- | --- |
| Dashboard | Next.js, TypeScript, and React. The Next.js server forwards authenticated requests to the API. |
| API | Python and FastAPI handle account workflows, permission checks, roster queries, and player history. |
| Persistence | PostgreSQL and SQLModel store clans, players, memberships, snapshots, events, accounts, and admin records. Alembic manages schema migrations. |
| Synchronization | An HTTPX client reads the Clash Royale API. Manual refresh and the optional background scheduler use the same comparison logic. |
| Authentication | Argon2 password hashes and signed bearer tokens. For the dashboard, the Next.js server sets an HTTP-only session cookie. |
| Local demo | A temporary SQLite database and a simulated clan feed exercise the same API and roster comparison logic without a live game key. |

A sync checks for missing rosters, duplicate tags, and mismatches between the reported member count and the list. It rejects those responses before updating membership records. PostgreSQL prevents overlapping syncs for the same clan through a transaction lock. If a scheduled request fails, the scheduler tries again at the next interval.

## Trying the demo

Follow the [setup guide](https://github.com/qais-espil/clash-clan-monitor/tree/dev#try-the-demo) and select **Explore demo**. Open Kairo's profile and add a note. Sign out, then sign in as `Kairo` with the demo password `demo-clan` to see which records the player can read. Restarting the demo API resets the sample data.

[Dashboard screenshot](dashboard.png) · [Player history screenshot](player-history.png) · [Phone screenshot](mobile.png)

## Validation and scope

The [backend tests](https://github.com/qais-espil/clash-clan-monitor/tree/dev/backend/tests) cover membership transitions, invalid API responses, migrations, permissions, and scheduled retry behavior. The [browser tests](https://github.com/qais-espil/clash-clan-monitor/tree/dev/frontend/tests) exercise the admin and member views, registration, and mobile navigation.

The dashboard is designed for one clan per installation. The live configuration requires a Clash Royale API key and a running backend. See the [configuration guide](https://github.com/qais-espil/clash-clan-monitor/blob/dev/backend/README.md) for database setup and polling options.

Clash Royale Clan Monitor is an independent fan project and is not affiliated with or endorsed by Supercell.

"""Local demo. No live credentials, persistent data or network requests required."""

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

import uvicorn
from sqlmodel import Session, SQLModel, create_engine

from app.config import Settings
from app.database import get_session
from app.main import create_app
from app.models import AdminNote, KickRecord, User, UserRole, UserStatus
from app.routes.sync import get_client
from app.security import hash_password
from app.services.clan_sync import sync_clan_members
from app.services.clash_api import ClashApiError

TAG = "#8Q2YPGV9"
NAMES = (
    "Atlas Nova Kairo Vesper Rook Ember Zenith Solstice Aster Flint Orion Sable "
    "Felix Lyra Gale Sol Echo Cassia Knox Vale Frost Luna Rowan Flintlock Arlo Onyx "
    "Ivy Falcon Koda Fern Dusk Jasper Cleo Ash Blaze Winter Silas Moss Bolt Ivyrose "
    "Storm Milo Sky Raven Alto Zephyr Niko Cinder Jade Axel Rune Nyx"
).split()


def player_tag(index: int) -> str:
    return f"#P{(index * 372541 + 8039427):07d}"


class SampleClan:
    def __init__(self):
        self.active = set(range(42))
        self.round = 0

    async def get_clan(self, clan_tag: str) -> dict:
        if clan_tag != TAG:
            raise ClashApiError(f"The demo only contains clan {TAG}.")
        members = []
        for i in sorted(self.active):
            role = {0: "leader", 1: "coLeader", 2: "elder", 4: "coLeader", 6: "elder", 10: "elder"}
            members.append({
                "tag": player_tag(i),
                "name": NAMES[i],
                "role": role.get(i, "member"),
                "trophies": 9784 - 73 * i - (i * 43 % 62) + [0, -89, 46, -26, 150, 67, 202, 249][self.round],
                "donations": (i * 169 + 312) % 476 + [0, 60, 72, 30, 65, 87, 47, 105][self.round],
            })
        return {"tag": TAG, "name": "Frostguard", "memberList": members, "members": len(members)}


async def seed_demo(session: Session, clan: SampleClan) -> None:
    now = datetime.now(timezone.utc)
    changes = [
        (timedelta(days=10), set(), set()),
        (timedelta(days=6), {42, 43}, {2, 13, 16, 20, 37}),
        (timedelta(days=5), {2, 13, 16, 44}, set()),
        (timedelta(days=4), {45, 46}, {2, 7, 10, 14}),
        (timedelta(days=3), {10, 14, 47, 48}, set()),
        (timedelta(days=2), {7}, {5, 22, 32, 8, 1, 39}),
        (timedelta(days=1), {1, 5, 8, 20, 49}, set()),
        (timedelta(hours=9), {22}, set()),
        (timedelta(hours=5), set(), {36}),
        (timedelta(hours=3), {50}, set()),
        (timedelta(minutes=54), set(), {45}),
        (timedelta(minutes=22), {2}, set()),
        (timedelta(minutes=4), {51}, set()),
    ]
    for step, (ago, joined, left) in enumerate(changes):
        clan.round = min(7, step)
        clan.active.update(joined)
        clan.active.difference_update(left)
        await sync_clan_members(session, clan, TAG, at=now - ago)

    sample_hash = hash_password("demo-clan")
    for i in (0, 2, 5, 7):
        session.add(User(
            player_tag=player_tag(i), username=NAMES[i], password_hash=sample_hash,
            role=UserRole.OWNER if i == 0 else UserRole.MEMBER,
            status=UserStatus.ACTIVE if i in (0, 2) else UserStatus.PENDING,
        ))
    session.add(AdminNote(
        clan_id=1, player_tag=player_tag(2), created_by="Atlas",
        note="Welcome back! Helped three new players build their first decks.",
        created_at=now - timedelta(minutes=12),
    ))
    session.add(KickRecord(
        clan_id=1, player_tag=player_tag(2), kicked_by="Nova", reason_category="Inactivity",
        reason_note="Away for the season. Welcome to return.", kicked_at=now - timedelta(days=4),
    ))
    session.commit()


def run(port: int) -> None:
    with TemporaryDirectory() as folder:
        database_url = f"sqlite:///{Path(folder).as_posix()}/demo.db"
        settings = Settings(
            _env_file=None, DATABASE_URL=database_url, DEFAULT_CLAN_TAG=TAG,
            JWT_SECRET_KEY=token_urlsafe(48), SYNC_INTERVAL_MINUTES=0,
        )
        engine = create_engine(database_url, connect_args={"check_same_thread": False})
        SQLModel.metadata.create_all(engine)
        clan = SampleClan()
        with Session(engine) as session:
            asyncio.run(seed_demo(session, clan))

        def demo_session():
            with Session(engine) as session:
                yield session

        api = create_app(settings, demo=True)
        api.dependency_overrides[get_session] = demo_session
        api.dependency_overrides[get_client] = lambda: clan
        try:
            uvicorn.run(api, host="127.0.0.1", port=port)
        finally:
            engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8010)
    run(parser.parse_args().port)

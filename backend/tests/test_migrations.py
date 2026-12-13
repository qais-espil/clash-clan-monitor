"""Exercise the actual Alembic schema with a disposable DB, including PostgreSQL in CI."""

import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import inspect
from sqlmodel import Session, create_engine, select

from app.config import Settings
from app.models import Clan, ClanMembership, MemberSnapshot, UserRole
from app.routes.clans import overview
from app.services.clan_sync import sync_clan_members
from tests.helpers import create_user
from tests.test_clan_sync import FakeClanClient, clan_payload


async def test_migrations_and_sync(tmp_path):
    url = os.getenv("CI_TEST_DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env={**os.environ, "DATABASE_URL": url},
        check=True,
    )
    engine = create_engine(url)
    try:
        assert "ix_snapshots_clan_time" in {i["name"] for i in inspect(engine).get_indexes("member_snapshots")}
        with Session(engine) as session:
            source = FakeClanClient([clan_payload(["#P1"]), clan_payload(["#P1", "#P2"])])
            start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=6)
            await sync_clan_members(session, source, "#CLAN", at=start - timedelta(seconds=1))
            result = await sync_clan_members(session, source, "#CLAN", at=start)
            assert result["joined"] == 1
            assert session.exec(select(Clan)).one().last_synced_at
            assert len(session.exec(select(ClanMembership)).all()) == 2
            assert len(session.exec(select(MemberSnapshot)).all()) == 3
            admin = create_user(session, "#ADMIN", "admin", UserRole.ADMIN)
            stats = overview("#CLAN", session, Settings(), admin)
            assert [day["date"] for day in stats["daily"]] == [start.date()]
            assert stats["daily"][0]["members"] == 2
    finally:
        engine.dispose()

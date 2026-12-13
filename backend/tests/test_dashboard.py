from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.config import Settings
from app.database import get_session
from app.main import create_app
from app.models import Clan, ClanMembership, MemberEvent, UserRole
from app.routes.sync import get_client
from app.services.clan_sync import sync_clan_members
from app.services.clash_api import ClashApiError
from app.services.scheduler import run_schedule
from tests.helpers import auth_headers, create_sqlite_engine, create_user
from tests.test_clan_sync import FakeClanClient, clan_payload


@pytest.mark.parametrize("bad_data", [
    {}, {"memberList": None}, {"members": 1, "memberList": []},
    clan_payload(["P1", "#P1"]), {"memberList": [{}]},
])
async def test_bad_payload_cannot_empty_the_clan(bad_data):
    with Session(create_sqlite_engine()) as session:
        client = FakeClanClient([clan_payload(["#P1"]), bad_data])
        await sync_clan_members(session, client, "clan")
        with pytest.raises(ClashApiError):
            await sync_clan_members(session, client, "clan")
        assert session.exec(select(ClanMembership)).one().status == "active"
        assert session.exec(select(MemberEvent)).one().event_type == "joined"


async def test_dashboard_daily_totals_and_access():
    settings = Settings(DEFAULT_CLAN_TAG="#CLAN", JWT_SECRET_KEY="test-secret")
    engine = create_sqlite_engine()
    api = create_app(settings)
    latest = clan_payload(["#P1"])
    latest["memberList"][0].update(trophies=7012, donations=42, role="elder")
    source = FakeClanClient([clan_payload(["#P1", "#P2"]), clan_payload(["#P2"]), latest, clan_payload([])])
    with Session(engine) as session:
        admin = create_user(session, "#ADMIN", "admin", UserRole.ADMIN)
        member = create_user(session, "#P1", "player")
        yesterday = datetime.now(timezone.utc) - timedelta(days=1)
        await sync_clan_members(session, source, "CLAN", at=yesterday)
        await sync_clan_members(session, source, "CLAN")
        api.dependency_overrides[get_client] = lambda: source
        api.dependency_overrides[get_session] = lambda: session
        client = TestClient(api)
        owner = auth_headers(admin, settings)
        headers = auth_headers(member, settings)
        assert client.get("/clan/overview", headers=headers).status_code == 403
        assert client.post("/sync/clan-members", headers=owner, json={}).json()["rejoined"] == 1
        stats = client.get("/clan/overview", headers=owner).json()
        assert stats["last_synced_at"]
        assert stats["rejoins"][-1] == 1
        assert len(stats["daily"]) == 2
        assert stats["daily"][-1]["donations"] == 42
        current = client.get("/members/current", headers=owner).json()
        assert len(current) == 1
        assert current[0]["trophies"] == 7012
        assert current[0]["role"] == "elder"
        history = client.get("/members/P1/history", headers=headers).json()
        assert [e["event_type"] for e in history["events"]] == ["rejoined", "left", "joined"]
        assert client.get("/members/P2/history", headers=headers).status_code == 403
        assert client.get("/members/P2/history", headers=owner).json()["status"] == "left"
        assert client.post(f"/admin/users/{admin.id}/reject", headers=owner).status_code == 409
        assert client.post("/sync/clan-members", headers=owner, json={}).json()["left"] == 1
        assert not client.get("/members/current", headers=owner).json()
        assert client.get("/clan/overview", headers=owner).json()["daily"][-1]["members"] == 0


async def test_schedule_recovers_after_failure(monkeypatch):
    engine = create_sqlite_engine()
    settings = Settings(DEFAULT_CLAN_TAG="#CLAN", SYNC_INTERVAL_MINUTES=15)
    fake = AsyncMock()
    fake.get_clan.side_effect = [ClashApiError("offline"), clan_payload(["#P1"])]
    monkeypatch.setattr("app.services.scheduler.engine", engine)
    monkeypatch.setattr("app.services.scheduler.ClashRoyaleClient", lambda settings: fake)
    with patch("app.services.scheduler.asyncio.sleep", side_effect=[None, StopAsyncIteration]) as sleep:
        with pytest.raises(StopAsyncIteration):
            await run_schedule(settings)
        sleep.assert_awaited_with(900)
    with Session(engine) as session:
        assert session.exec(select(Clan)).one().clan_tag == "#CLAN"
        assert session.exec(select(MemberEvent)).one().event_type == "joined"

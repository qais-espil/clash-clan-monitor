from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings, get_settings
from app.database import get_session
from app.main import app
from app.models import UserRole
from app.services.clan_sync import sync_clan_members
from tests.helpers import auth_headers, create_sqlite_engine, create_user, override_app_dependencies


class FakeClanClient:
    async def get_clan(self, clan_tag: str):
        return {
            "tag": "#CLAN",
            "name": "Test Clan",
            "memberList": [
                {
                    "tag": "#P1",
                    "name": "Player One",
                    "role": "member",
                    "trophies": 5000,
                    "donations": 10,
                }
            ],
        }


async def test_recent_events_include_player_name():
    engine = create_sqlite_engine()
    settings = Settings(DEFAULT_CLAN_TAG="#CLAN", JWT_SECRET_KEY="test-secret")

    with Session(engine) as seed_session:
        await sync_clan_members(seed_session, FakeClanClient(), "#CLAN")
        admin = create_user(seed_session, "#ADMIN", "admin", role=UserRole.ADMIN.value)

    override_app_dependencies(engine, settings)

    try:
        client = TestClient(app)
        response = client.get("/events/recent", headers=auth_headers(admin, settings))

        assert response.status_code == 200
        assert response.json()[0]["player_tag"] == "#P1"
        assert response.json()[0]["name"] == "Player One"
    finally:
        app.dependency_overrides.clear()

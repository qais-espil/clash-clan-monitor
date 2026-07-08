from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.config import Settings, get_settings
from app.database import get_session
from app.main import app
from app.services.clan_sync import sync_clan_members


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
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    with Session(engine) as seed_session:
        await sync_clan_members(seed_session, FakeClanClient(), "#CLAN")

    def override_session():
        with Session(engine) as session:
            yield session

    def override_settings():
        return Settings(DEFAULT_CLAN_TAG="#CLAN")

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_settings] = override_settings

    try:
        client = TestClient(app)
        response = client.get("/events/recent")

        assert response.status_code == 200
        assert response.json()[0]["player_tag"] == "#P1"
        assert response.json()[0]["name"] == "Player One"
    finally:
        app.dependency_overrides.clear()

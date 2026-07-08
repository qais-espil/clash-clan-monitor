from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app.config import Settings, get_settings
from app.database import get_session
from app.main import app
from app.models import Clan


def test_admin_notes_and_kick_records_round_trip():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    with Session(engine) as seed_session:
        seed_session.add(Clan(clan_tag="#CLAN", name="Test Clan"))
        seed_session.commit()

    def override_session():
        with Session(engine) as session:
            yield session

    def override_settings():
        return Settings(DEFAULT_CLAN_TAG="#CLAN")

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_settings] = override_settings

    try:
        client = TestClient(app)

        note_response = client.post(
            "/admin/notes",
            json={"player_tag": "P1", "note": "Helpful in chat", "created_by": "owner"},
        )
        assert note_response.status_code == 200
        assert note_response.json()["player_tag"] == "#P1"

        notes = client.get("/members/%23P1/notes")
        assert notes.status_code == 200
        assert notes.json()[0]["note"] == "Helpful in chat"

        kick_response = client.post(
            "/admin/kick-records",
            json={
                "player_tag": "#P1",
                "reason_category": "missed_requirements",
                "reason_note": "Below donation minimum",
                "kicked_by": "owner",
            },
        )
        assert kick_response.status_code == 200
        assert kick_response.json()["reason_category"] == "missed_requirements"

        kick_records = client.get("/members/%23P1/kick-records")
        assert kick_records.status_code == 200
        assert kick_records.json()[0]["reason_note"] == "Below donation minimum"
    finally:
        app.dependency_overrides.clear()

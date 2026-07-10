from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.main import app
from app.models import Clan, UserRole
from tests.helpers import auth_headers, create_sqlite_engine, create_user, override_app_dependencies


def test_admin_notes_and_kick_records_round_trip():
    engine = create_sqlite_engine()
    settings = Settings(DEFAULT_CLAN_TAG="#CLAN", JWT_SECRET_KEY="test-secret")

    with Session(engine) as seed_session:
        seed_session.add(Clan(clan_tag="#CLAN", name="Test Clan"))
        admin = create_user(seed_session, "#ADMIN", "admin", role=UserRole.ADMIN.value)
        seed_session.commit()

    override_app_dependencies(engine, settings)

    try:
        client = TestClient(app)
        headers = auth_headers(admin, settings)

        note_response = client.post(
            "/admin/notes",
            json={"player_tag": "P1", "note": "Helpful in chat", "created_by": "owner"},
            headers=headers,
        )
        assert note_response.status_code == 200
        assert note_response.json()["player_tag"] == "#P1"
        assert note_response.json()["created_by"] == "admin"

        notes = client.get("/members/%23P1/notes", headers=headers)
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
            headers=headers,
        )
        assert kick_response.status_code == 200
        assert kick_response.json()["reason_category"] == "missed_requirements"
        assert kick_response.json()["kicked_by"] == "admin"

        kick_records = client.get("/members/%23P1/kick-records", headers=headers)
        assert kick_records.status_code == 200
        assert kick_records.json()[0]["reason_note"] == "Below donation minimum"
    finally:
        app.dependency_overrides.clear()

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.main import app
from app.models import AdminNote, Clan, ClanMembership, KickRecord, MembershipStatus, UserRole
from tests.helpers import auth_headers, create_sqlite_engine, create_user, override_app_dependencies


def test_registration_login_and_admin_approval_flow():
    engine = create_sqlite_engine()
    settings = Settings(DEFAULT_CLAN_TAG="#CLAN", JWT_SECRET_KEY="test-secret")

    with Session(engine) as seed_session:
        seed_session.add(Clan(clan_tag="#CLAN", name="Test Clan"))
        seed_session.add(
            ClanMembership(
                clan_id=1,
                player_tag="#P1",
                status=MembershipStatus.ACTIVE.value,
            )
        )
        admin = create_user(seed_session, "#ADMIN", "admin", role=UserRole.ADMIN.value)

    override_app_dependencies(engine, settings)

    try:
        client = TestClient(app)

        outsider = client.post(
            "/auth/register",
            json={"player_tag": "#OUTSIDE", "username": "outside", "password": "password123"},
        )
        assert outsider.status_code == 400

        registered = client.post(
            "/auth/register",
            json={"player_tag": "P1", "username": "player1", "password": "password123"},
        )
        assert registered.status_code == 201
        assert registered.json()["player_tag"] == "#P1"
        assert registered.json()["status"] == "pending"

        pending_login = client.post("/auth/login", json={"username": "player1", "password": "password123"})
        assert pending_login.status_code == 403

        pending_users = client.get("/admin/users/pending", headers=auth_headers(admin, settings))
        assert pending_users.status_code == 200
        assert pending_users.json()[0]["username"] == "player1"

        approved = client.post(
            f"/admin/users/{registered.json()['id']}/approve",
            headers=auth_headers(admin, settings),
        )
        assert approved.status_code == 200
        assert approved.json()["status"] == "active"

        login = client.post("/auth/login", json={"username": "player1", "password": "password123"})
        assert login.status_code == 200
        token = login.json()["access_token"]

        me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["username"] == "player1"
    finally:
        app.dependency_overrides.clear()


def test_protected_endpoint_permissions():
    engine = create_sqlite_engine()
    settings = Settings(DEFAULT_CLAN_TAG="#CLAN", JWT_SECRET_KEY="test-secret")

    with Session(engine) as seed_session:
        seed_session.add(Clan(id=1, clan_tag="#CLAN", name="Test Clan"))
        admin = create_user(seed_session, "#ADMIN", "admin", role=UserRole.ADMIN.value)
        member = create_user(seed_session, "#P1", "member")
        other_member = create_user(seed_session, "#P2", "other-member")
        seed_session.add(AdminNote(clan_id=1, player_tag="#P1", note="Private note", created_by="admin"))
        seed_session.add(
            KickRecord(
                clan_id=1,
                player_tag="#P1",
                reason_category="missed_requirements",
                reason_note="Private kick record",
                kicked_by="admin",
            )
        )
        seed_session.commit()

    override_app_dependencies(engine, settings)

    try:
        client = TestClient(app)

        assert client.get("/members/current").status_code == 401
        assert client.post("/admin/notes", json={"player_tag": "#P1", "note": "Nope"}).status_code == 401

        member_headers = auth_headers(member, settings)
        other_headers = auth_headers(other_member, settings)
        admin_headers = auth_headers(admin, settings)

        assert client.get("/members/current", headers=member_headers).status_code == 403
        assert client.get("/events/recent", headers=member_headers).status_code == 403
        assert client.post(
            "/admin/notes",
            json={"player_tag": "#P1", "note": "Members cannot write admin notes"},
            headers=member_headers,
        ).status_code == 403

        own_notes = client.get("/members/%23P1/notes", headers=member_headers)
        assert own_notes.status_code == 200
        assert own_notes.json()[0]["note"] == "Private note"

        own_kick_records = client.get("/members/%23P1/kick-records", headers=member_headers)
        assert own_kick_records.status_code == 200
        assert own_kick_records.json()[0]["reason_note"] == "Private kick record"

        other_notes = client.get("/members/%23P1/notes", headers=other_headers)
        assert other_notes.status_code == 403
        other_kick_records = client.get("/members/%23P1/kick-records", headers=other_headers)
        assert other_kick_records.status_code == 403

        admin_notes = client.get("/members/%23P1/notes", headers=admin_headers)
        assert admin_notes.status_code == 200
        admin_kick_records = client.get("/members/%23P1/kick-records", headers=admin_headers)
        assert admin_kick_records.status_code == 200
    finally:
        app.dependency_overrides.clear()

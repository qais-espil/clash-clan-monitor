import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

from app.models import MemberEvent
from app.services.clan_sync import sync_clan_members


class FakeClanClient:
    def __init__(self, payloads):
        self.payloads = list(payloads)

    async def get_clan(self, clan_tag: str):
        return self.payloads.pop(0)


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def clan_payload(member_tags):
    return {
        "tag": "#CLAN",
        "name": "Test Clan",
        "memberList": [
            {
                "tag": tag,
                "name": f"Player {tag[-1]}",
                "role": "member",
                "trophies": 5000,
                "donations": 10,
            }
            for tag in member_tags
        ],
    }


async def test_sync_detects_joined_left_and_rejoined(session):
    client = FakeClanClient(
        [
            clan_payload(["#P1", "#P2"]),
            clan_payload(["#P2"]),
            clan_payload(["#P1", "#P2"]),
        ]
    )

    first_result = await sync_clan_members(session, client, "#CLAN")
    second_result = await sync_clan_members(session, client, "#CLAN")
    third_result = await sync_clan_members(session, client, "#CLAN")

    assert first_result["joined"] == 2
    assert second_result["left"] == 1
    assert third_result["rejoined"] == 1

    event_types = [event.event_type for event in session.exec(select(MemberEvent)).all()]
    assert event_types == ["joined", "joined", "left", "rejoined"]

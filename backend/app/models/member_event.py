from datetime import datetime, timezone
from enum import StrEnum

from sqlmodel import Field, SQLModel


class EventType(StrEnum):
    JOINED = "joined"
    LEFT = "left"
    REJOINED = "rejoined"


class MemberEvent(SQLModel, table=True):
    __tablename__ = "member_events"

    id: int | None = Field(default=None, primary_key=True)
    clan_id: int = Field(foreign_key="clans.id", index=True)
    player_tag: str = Field(index=True, max_length=32)
    event_type: str = Field(index=True, max_length=32)
    event_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
    source: str = Field(default="automatic", max_length=32)

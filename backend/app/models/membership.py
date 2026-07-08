from datetime import datetime, timezone
from enum import StrEnum

from sqlmodel import Field, SQLModel


class MembershipStatus(StrEnum):
    ACTIVE = "active"
    LEFT = "left"


class ClanMembership(SQLModel, table=True):
    __tablename__ = "clan_memberships"

    id: int | None = Field(default=None, primary_key=True)
    clan_id: int = Field(foreign_key="clans.id", index=True)
    player_tag: str = Field(index=True, max_length=32)
    status: str = Field(default=MembershipStatus.ACTIVE.value, index=True, max_length=32)
    first_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class MemberSnapshot(SQLModel, table=True):
    __tablename__ = "member_snapshots"

    id: int | None = Field(default=None, primary_key=True)
    clan_id: int = Field(foreign_key="clans.id", index=True)
    player_tag: str = Field(index=True, max_length=32)
    name: str = Field(max_length=128)
    role: str | None = Field(default=None, max_length=64)
    trophies: int | None = None
    donations: int | None = None
    snapshot_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)

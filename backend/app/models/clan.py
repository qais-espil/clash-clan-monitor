from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class Clan(SQLModel, table=True):
    __tablename__ = "clans"

    id: int | None = Field(default=None, primary_key=True)
    clan_tag: str = Field(index=True, unique=True, max_length=32)
    name: str = Field(max_length=128)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_synced_at: datetime | None = None

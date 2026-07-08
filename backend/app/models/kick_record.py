from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class KickRecord(SQLModel, table=True):
    __tablename__ = "kick_records"

    id: int | None = Field(default=None, primary_key=True)
    clan_id: int = Field(foreign_key="clans.id", index=True)
    player_tag: str = Field(index=True, max_length=32)
    reason_category: str = Field(max_length=128)
    reason_note: str | None = None
    kicked_by: str = Field(max_length=128)
    kicked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)

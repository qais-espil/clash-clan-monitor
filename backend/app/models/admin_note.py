from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class AdminNote(SQLModel, table=True):
    __tablename__ = "admin_notes"

    id: int | None = Field(default=None, primary_key=True)
    clan_id: int = Field(foreign_key="clans.id", index=True)
    player_tag: str = Field(index=True, max_length=32)
    note: str
    created_by: str = Field(max_length=128)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)

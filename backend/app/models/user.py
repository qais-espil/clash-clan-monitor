from datetime import datetime, timezone
from enum import StrEnum

from sqlmodel import Field, SQLModel


class UserRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class UserStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    REJECTED = "rejected"


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    player_tag: str = Field(index=True, unique=True, max_length=32)
    username: str = Field(index=True, unique=True, max_length=128)
    password_hash: str
    role: str = Field(default=UserRole.MEMBER.value, index=True, max_length=32)
    status: str = Field(default=UserStatus.PENDING.value, index=True, max_length=32)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)

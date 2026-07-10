from collections.abc import Generator

from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.config import Settings, get_settings
from app.database import get_session
from app.main import app
from app.models import User, UserRole, UserStatus
from app.security import create_access_token, hash_password


def create_sqlite_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return engine


def override_app_dependencies(engine, settings: Settings) -> None:
    def override_session() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    def override_settings() -> Settings:
        return settings

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_settings] = override_settings


def create_user(
    session: Session,
    player_tag: str,
    username: str,
    role: str = UserRole.MEMBER.value,
    status: str = UserStatus.ACTIVE.value,
    password: str = "password123",
) -> User:
    user = User(
        player_tag=player_tag,
        username=username,
        password_hash=hash_password(password),
        role=role,
        status=status,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    session.expunge(user)
    return user


def auth_headers(user: User, settings: Settings) -> dict[str, str]:
    token = create_access_token(user, settings)
    return {"Authorization": f"Bearer {token}"}

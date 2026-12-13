from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.config import Settings, get_settings
from app.database import get_session
from app.models import Clan, ClanMembership, MembershipStatus, User, UserRole, UserStatus
from app.security import create_access_token, get_current_user, hash_password, require_admin, verify_password
from app.services.clan_sync import normalize_tag


router = APIRouter(prefix="/auth", tags=["auth"])
admin_router = APIRouter(prefix="/admin/users", tags=["admin-users"])


class RegisterRequest(BaseModel):
    player_tag: str
    username: str = Field(min_length=3, max_length=128)
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    username: str
    password: str


def serialize_user(user: User) -> dict[str, int | str]:
    return {
        "id": user.id,
        "player_tag": user.player_tag,
        "username": user.username,
        "role": user.role,
        "status": user.status,
        "created_at": user.created_at.isoformat(),
    }


def active_membership_exists(session: Session, player_tag: str, clan_tag: str | None) -> bool:
    query = select(ClanMembership).where(
        ClanMembership.player_tag == player_tag,
        ClanMembership.status == MembershipStatus.ACTIVE.value,
    )
    if clan_tag:
        query = query.join(Clan).where(Clan.clan_tag == normalize_tag(clan_tag))
    return session.exec(query).first() is not None


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    request: RegisterRequest, session: Session = Depends(get_session), settings: Settings = Depends(get_settings)
) -> dict[str, int | str]:
    player_tag = normalize_tag(request.player_tag)
    if not active_membership_exists(session, player_tag, settings.default_clan_tag):
        raise HTTPException(status_code=400, detail="Player tag is not an active clan member.")

    existing_user = session.exec(
        select(User).where((User.player_tag == player_tag) | (User.username == request.username))
    ).first()
    if existing_user is not None:
        raise HTTPException(status_code=409, detail="A user with that player tag or username already exists.")

    user = User(
        player_tag=player_tag,
        username=request.username,
        password_hash=hash_password(request.password),
        role=UserRole.MEMBER.value,
        status=UserStatus.PENDING.value,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return serialize_user(user)


@router.post("/login")
def login(
    request: LoginRequest,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    user = session.exec(select(User).where(User.username == request.username)).first()
    if user is None or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password.")
    if user.status != UserStatus.ACTIVE.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is not active.")

    return {"access_token": create_access_token(user, settings), "token_type": "bearer"}


@router.get("/me")
def me(current_user: User = Depends(get_current_user)) -> dict[str, int | str]:
    return serialize_user(current_user)


@admin_router.get("/pending")
def pending_users(
    session: Session = Depends(get_session),
    current_user: User = Depends(require_admin),
) -> list[dict[str, int | str]]:
    users = session.exec(
        select(User).where(User.status == UserStatus.PENDING.value).order_by(User.created_at)
    ).all()
    return [serialize_user(user) for user in users]


def pending_member(session: Session, user_id: int) -> User:
    user = session.get(User, user_id, with_for_update=True)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.role != UserRole.MEMBER.value or user.status != UserStatus.PENDING.value:
        raise HTTPException(status_code=409, detail="Only pending member requests can be reviewed.")
    return user


@admin_router.post("/{user_id}/approve")
def approve_user(
    user_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_admin),
    settings: Settings = Depends(get_settings),
) -> dict[str, int | str]:
    user = pending_member(session, user_id)
    if not active_membership_exists(session, user.player_tag, settings.default_clan_tag):
        raise HTTPException(status_code=409, detail="This player is no longer an active member.")
    user.status = UserStatus.ACTIVE.value
    session.add(user)
    session.commit()
    session.refresh(user)
    return serialize_user(user)


@admin_router.post("/{user_id}/reject")
def reject_user(
    user_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_admin),
) -> dict[str, int | str]:
    user = pending_member(session, user_id)
    user.status = UserStatus.REJECTED.value
    session.add(user)
    session.commit()
    session.refresh(user)
    return serialize_user(user)

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.config import Settings, get_settings
from app.database import get_session
from app.models import AdminNote, Clan, KickRecord, User
from app.security import ensure_admin_or_self, get_current_user, require_admin
from app.services.clan_sync import normalize_tag


router = APIRouter(tags=["admin-history"])


class AdminNoteCreate(BaseModel):
    player_tag: str
    note: str = Field(min_length=1)
    created_by: str | None = None
    clan_tag: str | None = None


class KickRecordCreate(BaseModel):
    player_tag: str
    reason_category: str = Field(min_length=1)
    reason_note: str | None = None
    kicked_by: str | None = None
    kicked_at: datetime | None = None
    clan_tag: str | None = None


def resolve_clan(session: Session, settings: Settings, clan_tag: str | None) -> Clan:
    requested_tag = clan_tag or settings.default_clan_tag
    if not requested_tag:
        raise HTTPException(status_code=400, detail="Provide clan_tag or configure DEFAULT_CLAN_TAG.")

    clan = session.exec(select(Clan).where(Clan.clan_tag == normalize_tag(requested_tag))).first()
    if clan is None:
        raise HTTPException(status_code=404, detail="Clan has not been synced yet.")
    return clan


def serialize_note(note: AdminNote) -> dict[str, int | str]:
    return {
        "id": note.id,
        "clan_id": note.clan_id,
        "player_tag": note.player_tag,
        "note": note.note,
        "created_by": note.created_by,
        "created_at": note.created_at.isoformat(),
    }


def serialize_kick_record(record: KickRecord) -> dict[str, int | str | None]:
    return {
        "id": record.id,
        "clan_id": record.clan_id,
        "player_tag": record.player_tag,
        "reason_category": record.reason_category,
        "reason_note": record.reason_note,
        "kicked_by": record.kicked_by,
        "kicked_at": record.kicked_at.isoformat(),
    }


@router.post("/admin/notes")
def create_admin_note(
    request: AdminNoteCreate,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(require_admin),
) -> dict[str, int | str]:
    clan = resolve_clan(session, settings, request.clan_tag)
    note = AdminNote(
        clan_id=clan.id,
        player_tag=normalize_tag(request.player_tag),
        note=request.note,
        created_by=current_user.username,
    )
    session.add(note)
    session.commit()
    session.refresh(note)
    return serialize_note(note)


@router.get("/members/{player_tag}/notes")
def player_admin_notes(
    player_tag: str,
    clan_tag: str | None = Query(default=None),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(get_current_user),
) -> list[dict[str, int | str]]:
    ensure_admin_or_self(player_tag, current_user)
    clan = resolve_clan(session, settings, clan_tag)
    notes = session.exec(
        select(AdminNote)
        .where(
            AdminNote.clan_id == clan.id,
            AdminNote.player_tag == normalize_tag(player_tag),
        )
        .order_by(AdminNote.created_at.desc())
    ).all()
    return [serialize_note(note) for note in notes]


@router.post("/admin/kick-records")
def create_kick_record(
    request: KickRecordCreate,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(require_admin),
) -> dict[str, int | str | None]:
    clan = resolve_clan(session, settings, request.clan_tag)
    record = KickRecord(
        clan_id=clan.id,
        player_tag=normalize_tag(request.player_tag),
        reason_category=request.reason_category,
        reason_note=request.reason_note,
        kicked_by=current_user.username,
        kicked_at=request.kicked_at or datetime.now(timezone.utc),
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return serialize_kick_record(record)


@router.get("/members/{player_tag}/kick-records")
def player_kick_records(
    player_tag: str,
    clan_tag: str | None = Query(default=None),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(get_current_user),
) -> list[dict[str, int | str | None]]:
    ensure_admin_or_self(player_tag, current_user)
    clan = resolve_clan(session, settings, clan_tag)
    records = session.exec(
        select(KickRecord)
        .where(
            KickRecord.clan_id == clan.id,
            KickRecord.player_tag == normalize_tag(player_tag),
        )
        .order_by(KickRecord.kicked_at.desc())
    ).all()
    return [serialize_kick_record(record) for record in records]

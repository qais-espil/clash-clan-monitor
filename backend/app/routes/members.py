from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.config import Settings, get_settings
from app.database import get_session
from app.models import Clan, ClanMembership, MemberEvent, MembershipStatus, Player, User
from app.security import require_admin
from app.services.clan_sync import normalize_tag


router = APIRouter(tags=["members"])


def resolve_clan(session: Session, settings: Settings, clan_tag: str | None) -> Clan:
    requested_tag = clan_tag or settings.default_clan_tag
    if not requested_tag:
        raise HTTPException(status_code=400, detail="Provide clan_tag or configure DEFAULT_CLAN_TAG.")

    clan = session.exec(select(Clan).where(Clan.clan_tag == normalize_tag(requested_tag))).first()
    if clan is None:
        raise HTTPException(status_code=404, detail="Clan has not been synced yet.")
    return clan


@router.get("/members/current")
def current_members(
    clan_tag: str | None = Query(default=None),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(require_admin),
) -> list[dict[str, str]]:
    clan = resolve_clan(session, settings, clan_tag)
    rows = session.exec(
        select(ClanMembership, Player)
        .join(Player, Player.player_tag == ClanMembership.player_tag)
        .where(
            ClanMembership.clan_id == clan.id,
            ClanMembership.status == MembershipStatus.ACTIVE.value,
        )
        .order_by(Player.current_name)
    ).all()

    return [
        {
            "player_tag": membership.player_tag,
            "name": player.current_name,
            "status": membership.status,
            "first_seen_at": membership.first_seen_at.isoformat(),
            "last_seen_at": membership.last_seen_at.isoformat(),
        }
        for membership, player in rows
    ]


@router.get("/events/recent")
def recent_events(
    clan_tag: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(require_admin),
) -> list[dict[str, str]]:
    clan = resolve_clan(session, settings, clan_tag)
    rows = session.exec(
        select(MemberEvent, Player)
        .join(Player, Player.player_tag == MemberEvent.player_tag, isouter=True)
        .where(MemberEvent.clan_id == clan.id)
        .order_by(MemberEvent.event_time.desc())
        .limit(limit)
    ).all()

    return [
        {
            "player_tag": event.player_tag,
            "name": player.current_name if player else event.player_tag,
            "event_type": event.event_type,
            "event_time": event.event_time.isoformat(),
            "source": event.source,
        }
        for event, player in rows
    ]

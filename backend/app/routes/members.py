from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.config import Settings, get_settings
from app.database import get_session
from app.models import ClanMembership, MemberEvent, MemberSnapshot, MembershipStatus, Player, User
from app.routes.clans import resolve_clan
from app.security import ensure_admin_or_self, get_current_user, require_admin
from app.services.clan_sync import normalize_tag


router = APIRouter(tags=["members"])


@router.get("/members/current")
def current_members(
    clan_tag: str | None = Query(default=None),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(require_admin),
) -> list[dict[str, str | int | None]]:
    clan = resolve_clan(session, settings, clan_tag)
    rows = session.exec(
        select(ClanMembership, Player, MemberSnapshot)
        .join(Player, Player.player_tag == ClanMembership.player_tag)
        .outerjoin(
            MemberSnapshot,
            (MemberSnapshot.clan_id == ClanMembership.clan_id)
            & (MemberSnapshot.player_tag == ClanMembership.player_tag)
            & (MemberSnapshot.snapshot_time == ClanMembership.last_seen_at),
        )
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
            "role": snapshot.role if snapshot else None,
            "trophies": snapshot.trophies if snapshot else None,
            "donations": snapshot.donations if snapshot else None,
        }
        for membership, player, snapshot in rows
    ]


@router.get("/members/{player_tag}/history")
def player_history(
    player_tag: str,
    clan_tag: str | None = None,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(get_current_user),
):
    ensure_admin_or_self(player_tag, current_user)
    clan = resolve_clan(session, settings, clan_tag)
    tag = normalize_tag(player_tag)
    member = session.exec(select(ClanMembership).where(
        ClanMembership.clan_id == clan.id, ClanMembership.player_tag == tag
    )).first()
    if not member:
        raise HTTPException(status_code=404, detail="No membership history for this player.")
    latest = session.exec(
        select(MemberSnapshot)
        .where(MemberSnapshot.clan_id == clan.id, MemberSnapshot.player_tag == tag)
        .order_by(MemberSnapshot.snapshot_time.desc())
    ).first()
    events = session.exec(
        select(MemberEvent)
        .where(MemberEvent.clan_id == clan.id, MemberEvent.player_tag == tag)
        .order_by(MemberEvent.event_time.desc())
    ).all()
    return {
        "player_tag": tag,
        "name": latest.name if latest else tag,
        "role": latest.role if latest else None,
        "trophies": latest.trophies if latest else None,
        "donations": latest.donations if latest else None,
        "status": member.status,
        "first_seen_at": member.first_seen_at,
        "last_seen_at": member.last_seen_at,
        "events": [{"event_time": e.event_time, "event_type": e.event_type} for e in events],
    }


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
        .order_by(MemberEvent.event_time.desc(), MemberEvent.id.desc())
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

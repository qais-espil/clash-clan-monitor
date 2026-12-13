from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlmodel import Session, select

from app.config import Settings, get_settings
from app.database import get_session
from app.models import Clan, EventType, MemberEvent, MemberSnapshot, User
from app.security import require_admin
from app.services.clan_sync import normalize_tag

router = APIRouter(tags=["clan"])


def resolve_clan(session: Session, settings: Settings, clan_tag: str | None) -> Clan:
    requested_tag = clan_tag or settings.default_clan_tag
    if not requested_tag:
        raise HTTPException(status_code=400, detail="Provide clan_tag or configure DEFAULT_CLAN_TAG.")
    clan = session.exec(select(Clan).where(Clan.clan_tag == normalize_tag(requested_tag))).first()
    if clan is None:
        raise HTTPException(status_code=404, detail="Clan has not been synced yet.")
    return clan


@router.get("/clan/overview")
def overview(
    clan_tag: str | None = None,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(require_admin),
):
    clan = resolve_clan(session, settings, clan_tag)
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=6)
    window_start = datetime.combine(start, time.min, tzinfo=timezone.utc)
    # Compare one roster per UTC day. Frequent polls shouldn't inflate totals.
    latest = select(func.max(MemberSnapshot.snapshot_time)).where(
        MemberSnapshot.clan_id == clan.id,
        MemberSnapshot.snapshot_time >= window_start,
    ).group_by(func.date(MemberSnapshot.snapshot_time))
    daily = session.exec(
        select(
            MemberSnapshot.snapshot_time,
            func.count(MemberSnapshot.id),
            func.avg(MemberSnapshot.trophies),
            func.sum(MemberSnapshot.donations),
        )
        .where(MemberSnapshot.clan_id == clan.id, MemberSnapshot.snapshot_time.in_(latest))
        .group_by(MemberSnapshot.snapshot_time)
        .order_by(MemberSnapshot.snapshot_time)
    ).all()
    rejoins = session.exec(
        select(MemberEvent.event_time).where(
            MemberEvent.clan_id == clan.id,
            MemberEvent.event_type == EventType.REJOINED.value,
            MemberEvent.event_time >= window_start,
        )
    ).all()
    series = [
        {"date": stamp.date(), "members": count, "trophies": round(avg or 0), "donations": donations or 0}
        for stamp, count, avg, donations in daily
    ]
    # An empty roster has no per-player snapshots.
    if clan.last_synced_at and clan.last_synced_at.date() >= start:
        day = clan.last_synced_at.date()
        if not daily or daily[-1][0] < clan.last_synced_at:
            if series and series[-1]["date"] == day:
                series.pop()
            series.append({"date": day, "members": 0, "trophies": 0, "donations": 0})
    return {
        "name": clan.name,
        "clan_tag": clan.clan_tag,
        "last_synced_at": clan.last_synced_at,
        "sync_interval_minutes": settings.sync_interval_minutes,
        "daily": series,
        "rejoins": [
            sum(event.date() == start + timedelta(days=day) for event in rejoins)
            for day in range(7)
        ],
    }

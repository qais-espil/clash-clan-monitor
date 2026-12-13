from datetime import datetime, timezone
from typing import Any, Protocol

from sqlalchemy import or_, text
from sqlmodel import Session, select

from app.models import (
    Clan,
    ClanMembership,
    EventType,
    MemberEvent,
    MemberSnapshot,
    MembershipStatus,
    Player,
)
from app.services.clash_api import ClashApiError


class SyncInProgress(RuntimeError):
    pass


class ClanApiClient(Protocol):
    async def get_clan(self, clan_tag: str) -> dict[str, Any]:
        ...


def normalize_tag(tag: str) -> str:
    cleaned = tag.strip().upper()
    return cleaned if cleaned.startswith("#") else f"#{cleaned}"


def validate_roster(payload: dict[str, Any], clan_tag: str) -> list[dict[str, Any]]:
    # Never infer departures from an omitted, truncated or duplicated roster.
    error = ClashApiError("Clash Royale returned an incomplete clan roster. No changes were saved.")
    if not isinstance(payload, dict) or not isinstance(payload.get("memberList"), list):
        raise error
    members = payload["memberList"]
    if payload.get("members", len(members)) != len(members) or payload.get("tag", clan_tag) != clan_tag:
        raise error
    tags = set()
    for member in members:
        if not isinstance(member, dict) or not isinstance(member.get("tag"), str):
            raise error
        tag = normalize_tag(member["tag"])
        if tag == "#" or tag in tags:
            raise error
        tags.add(tag)
    return members


async def sync_clan_members(
    session: Session, api_client: ClanApiClient, clan_tag: str, *, at: datetime | None = None
) -> dict[str, int | str]:
    normalized_clan_tag = normalize_tag(clan_tag)
    if session.get_bind().dialect.name == "postgresql":
        # A manual refresh and a scheduled run can race, even across processes.
        acquired = session.scalar(
            text("SELECT pg_try_advisory_xact_lock(hashtext(:tag))"), {"tag": normalized_clan_tag}
        )
        if not acquired:
            raise SyncInProgress("A sync for this clan is already running.")
    clan_payload = await api_client.get_clan(normalized_clan_tag)
    members = validate_roster(clan_payload, normalized_clan_tag)
    now = at or datetime.now(timezone.utc)

    clan = session.exec(select(Clan).where(Clan.clan_tag == normalized_clan_tag)).first()
    if clan is None:
        clan = Clan(clan_tag=normalized_clan_tag, name=clan_payload.get("name", normalized_clan_tag), created_at=now)
        session.add(clan)
        session.flush()
    else:
        clan.name = clan_payload.get("name", clan.name)
        session.add(clan)
    clan.last_synced_at = now

    active_payload_tags = {normalize_tag(member["tag"]) for member in members}
    players = {
        p.player_tag: p
        for p in session.exec(select(Player).where(Player.player_tag.in_(active_payload_tags)))
    }
    # Include previously departed players only if they are back on this roster.
    memberships = {
        m.player_tag: m
        for m in session.exec(select(ClanMembership).where(
            ClanMembership.clan_id == clan.id,
            or_(
                ClanMembership.status == MembershipStatus.ACTIVE.value,
                ClanMembership.player_tag.in_(active_payload_tags),
            ),
        ))
    }
    joined = 0
    rejoined = 0
    left = 0

    for member in members:
        player_tag = normalize_tag(member["tag"])
        player = players.get(player_tag)
        if player is None:
            player = Player(
                player_tag=player_tag,
                current_name=member.get("name", player_tag),
                first_seen_at=now,
                last_seen_at=now,
            )
            session.add(player)
        else:
            player.current_name = member.get("name", player.current_name)
            player.last_seen_at = now
            session.add(player)

        membership = memberships.get(player_tag)

        if membership is None:
            membership = ClanMembership(
                clan_id=clan.id,
                player_tag=player_tag,
                status=MembershipStatus.ACTIVE.value,
                first_seen_at=now,
                last_seen_at=now,
            )
            session.add(membership)
            session.add(
                MemberEvent(clan_id=clan.id, player_tag=player_tag, event_type=EventType.JOINED.value, event_time=now)
            )
            joined += 1
        elif membership.status == MembershipStatus.LEFT.value:
            membership.status = MembershipStatus.ACTIVE.value
            membership.last_seen_at = now
            session.add(membership)
            session.add(
                MemberEvent(clan_id=clan.id, player_tag=player_tag, event_type=EventType.REJOINED.value, event_time=now)
            )
            rejoined += 1
        else:
            membership.last_seen_at = now
            session.add(membership)

        session.add(
            MemberSnapshot(
                clan_id=clan.id,
                player_tag=player_tag,
                name=member.get("name", player_tag),
                role=member.get("role"),
                trophies=member.get("trophies"),
                donations=member.get("donations"),
                snapshot_time=now,
            )
        )

    for membership in memberships.values():
        if membership.player_tag not in active_payload_tags:
            membership.status = MembershipStatus.LEFT.value
            membership.last_seen_at = now
            session.add(membership)
            session.add(
                MemberEvent(
                    clan_id=clan.id,
                    player_tag=membership.player_tag,
                    event_type=EventType.LEFT.value,
                    event_time=now,
                )
            )
            left += 1

    session.commit()

    return {
        "clan_tag": normalized_clan_tag,
        "members_seen": len(members),
        "joined": joined,
        "left": left,
        "rejoined": rejoined,
    }

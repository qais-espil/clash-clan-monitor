from datetime import datetime, timezone
from typing import Any, Protocol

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


class ClanApiClient(Protocol):
    async def get_clan(self, clan_tag: str) -> dict[str, Any]:
        ...


def normalize_tag(tag: str) -> str:
    cleaned = tag.strip().upper()
    return cleaned if cleaned.startswith("#") else f"#{cleaned}"


async def sync_clan_members(session: Session, api_client: ClanApiClient, clan_tag: str) -> dict[str, int | str]:
    now = datetime.now(timezone.utc)
    normalized_clan_tag = normalize_tag(clan_tag)
    clan_payload = await api_client.get_clan(normalized_clan_tag)
    members = clan_payload.get("memberList", [])

    clan = session.exec(select(Clan).where(Clan.clan_tag == normalized_clan_tag)).first()
    if clan is None:
        clan = Clan(clan_tag=normalized_clan_tag, name=clan_payload.get("name", normalized_clan_tag), created_at=now)
        session.add(clan)
        session.flush()
    else:
        clan.name = clan_payload.get("name", clan.name)
        session.add(clan)

    active_payload_tags = {normalize_tag(member["tag"]) for member in members}
    joined = 0
    rejoined = 0
    left = 0

    for member in members:
        player_tag = normalize_tag(member["tag"])
        player = session.exec(select(Player).where(Player.player_tag == player_tag)).first()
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

        membership = session.exec(
            select(ClanMembership).where(
                ClanMembership.clan_id == clan.id,
                ClanMembership.player_tag == player_tag,
            )
        ).first()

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

    active_memberships = session.exec(
        select(ClanMembership).where(
            ClanMembership.clan_id == clan.id,
            ClanMembership.status == MembershipStatus.ACTIVE.value,
        )
    ).all()

    for membership in active_memberships:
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

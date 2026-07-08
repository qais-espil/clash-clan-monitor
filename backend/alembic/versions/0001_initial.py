"""Initial clan monitor tables.

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-08
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "clans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clan_tag", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_clans_clan_tag"), "clans", ["clan_tag"], unique=True)

    op.create_table(
        "players",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_tag", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("current_name", sqlmodel.sql.sqltypes.AutoString(length=128), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_players_player_tag"), "players", ["player_tag"], unique=True)

    op.create_table(
        "clan_memberships",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clan_id", sa.Integer(), nullable=False),
        sa.Column("player_tag", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("status", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["clan_id"], ["clans.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_clan_memberships_clan_id"), "clan_memberships", ["clan_id"], unique=False)
    op.create_index(op.f("ix_clan_memberships_player_tag"), "clan_memberships", ["player_tag"], unique=False)
    op.create_index(op.f("ix_clan_memberships_status"), "clan_memberships", ["status"], unique=False)

    op.create_table(
        "member_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clan_id", sa.Integer(), nullable=False),
        sa.Column("player_tag", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("event_type", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("event_time", sa.DateTime(), nullable=False),
        sa.Column("source", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.ForeignKeyConstraint(["clan_id"], ["clans.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_member_events_clan_id"), "member_events", ["clan_id"], unique=False)
    op.create_index(op.f("ix_member_events_event_time"), "member_events", ["event_time"], unique=False)
    op.create_index(op.f("ix_member_events_event_type"), "member_events", ["event_type"], unique=False)
    op.create_index(op.f("ix_member_events_player_tag"), "member_events", ["player_tag"], unique=False)

    op.create_table(
        "member_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clan_id", sa.Integer(), nullable=False),
        sa.Column("player_tag", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(length=128), nullable=False),
        sa.Column("role", sqlmodel.sql.sqltypes.AutoString(length=64), nullable=True),
        sa.Column("trophies", sa.Integer(), nullable=True),
        sa.Column("donations", sa.Integer(), nullable=True),
        sa.Column("snapshot_time", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["clan_id"], ["clans.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_member_snapshots_clan_id"), "member_snapshots", ["clan_id"], unique=False)
    op.create_index(op.f("ix_member_snapshots_player_tag"), "member_snapshots", ["player_tag"], unique=False)
    op.create_index(op.f("ix_member_snapshots_snapshot_time"), "member_snapshots", ["snapshot_time"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_member_snapshots_snapshot_time"), table_name="member_snapshots")
    op.drop_index(op.f("ix_member_snapshots_player_tag"), table_name="member_snapshots")
    op.drop_index(op.f("ix_member_snapshots_clan_id"), table_name="member_snapshots")
    op.drop_table("member_snapshots")
    op.drop_index(op.f("ix_member_events_player_tag"), table_name="member_events")
    op.drop_index(op.f("ix_member_events_event_type"), table_name="member_events")
    op.drop_index(op.f("ix_member_events_event_time"), table_name="member_events")
    op.drop_index(op.f("ix_member_events_clan_id"), table_name="member_events")
    op.drop_table("member_events")
    op.drop_index(op.f("ix_clan_memberships_status"), table_name="clan_memberships")
    op.drop_index(op.f("ix_clan_memberships_player_tag"), table_name="clan_memberships")
    op.drop_index(op.f("ix_clan_memberships_clan_id"), table_name="clan_memberships")
    op.drop_table("clan_memberships")
    op.drop_index(op.f("ix_players_player_tag"), table_name="players")
    op.drop_table("players")
    op.drop_index(op.f("ix_clans_clan_tag"), table_name="clans")
    op.drop_table("clans")

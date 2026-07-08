"""Add manual admin history tables.

Revision ID: 0002_admin_history
Revises: 0001_initial
Create Date: 2026-07-08
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0002_admin_history"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "admin_notes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clan_id", sa.Integer(), nullable=False),
        sa.Column("player_tag", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("note", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("created_by", sqlmodel.sql.sqltypes.AutoString(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["clan_id"], ["clans.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_admin_notes_clan_id"), "admin_notes", ["clan_id"], unique=False)
    op.create_index(op.f("ix_admin_notes_created_at"), "admin_notes", ["created_at"], unique=False)
    op.create_index(op.f("ix_admin_notes_player_tag"), "admin_notes", ["player_tag"], unique=False)

    op.create_table(
        "kick_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("clan_id", sa.Integer(), nullable=False),
        sa.Column("player_tag", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("reason_category", sqlmodel.sql.sqltypes.AutoString(length=128), nullable=False),
        sa.Column("reason_note", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("kicked_by", sqlmodel.sql.sqltypes.AutoString(length=128), nullable=False),
        sa.Column("kicked_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["clan_id"], ["clans.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_kick_records_clan_id"), "kick_records", ["clan_id"], unique=False)
    op.create_index(op.f("ix_kick_records_kicked_at"), "kick_records", ["kicked_at"], unique=False)
    op.create_index(op.f("ix_kick_records_player_tag"), "kick_records", ["player_tag"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_kick_records_player_tag"), table_name="kick_records")
    op.drop_index(op.f("ix_kick_records_kicked_at"), table_name="kick_records")
    op.drop_index(op.f("ix_kick_records_clan_id"), table_name="kick_records")
    op.drop_table("kick_records")
    op.drop_index(op.f("ix_admin_notes_player_tag"), table_name="admin_notes")
    op.drop_index(op.f("ix_admin_notes_created_at"), table_name="admin_notes")
    op.drop_index(op.f("ix_admin_notes_clan_id"), table_name="admin_notes")
    op.drop_table("admin_notes")

"""Record the last successful sync, including empty rosters."""

import sqlalchemy as sa
from alembic import op

revision = "0004_clan_sync_time"
down_revision = "0003_auth_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("clans", sa.Column("last_synced_at", sa.DateTime(), nullable=True))
    op.execute(
        "UPDATE clans SET last_synced_at = "
        "(SELECT MAX(last_seen_at) FROM clan_memberships WHERE clan_id = clans.id)"
    )
    op.create_index("ix_snapshots_clan_time", "member_snapshots", ["clan_id", "snapshot_time"])


def downgrade() -> None:
    op.drop_index("ix_snapshots_clan_time", table_name="member_snapshots")
    op.drop_column("clans", "last_synced_at")

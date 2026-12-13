"""add seed_executions

The persistent marker of database seeding. Existing tables are not touched.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-13 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "seed_executions",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("dataset_version", sa.String(length=20), nullable=True),
        sa.Column(
            "executed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint("id = 1", name=op.f("ck_seed_executions_singleton")),
        sa.CheckConstraint(
            "status IN ('COMPLETED', 'SKIPPED_EXISTING_DATA')",
            name=op.f("ck_seed_executions_status_valid"),
        ),
        sa.CheckConstraint(
            "(status = 'COMPLETED') = (dataset_version IS NOT NULL)",
            name=op.f("ck_seed_executions_version_matches_status"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_seed_executions")),
    )


def downgrade() -> None:
    op.drop_table("seed_executions")

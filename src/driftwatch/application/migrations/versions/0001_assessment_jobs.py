"""Persist local assessment inputs, leased work and traceable outputs."""

import sqlalchemy as sa
from alembic import op

revision = "0001_assessment_jobs"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assessment_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("lease_token", sa.String(64)),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("result", sa.JSON()),
        sa.Column("error_code", sa.String(80)),
        sa.Column("error_message", sa.Text()),
        sa.UniqueConstraint("workspace_id", "idempotency_key", name="uq_job_idempotency"),
    )
    op.create_index("ix_assessment_jobs_workspace_id", "assessment_jobs", ["workspace_id"])
    op.create_index("ix_job_claim", "assessment_jobs", ["status", "lease_until", "created_at"])


def downgrade() -> None:
    op.drop_table("assessment_jobs")

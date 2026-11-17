"""Append-only source-span interpretations, labels and adjudication history."""

import sqlalchemy as sa
from alembic import op

revision = "0003_source_reviews"
down_revision = "0002_durable_operations"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "source_review_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False),
        sa.Column(
            "import_job_id",
            sa.String(36),
            sa.ForeignKey("assessment_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "claim_id", sa.String(36), sa.ForeignKey("source_review_records.id", ondelete="CASCADE")
        ),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("actor_label", sa.String(100), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("workspace_id", "idempotency_key", name="uq_review_request"),
        sa.UniqueConstraint("import_job_id", "sequence_number", name="uq_review_sequence"),
    )
    for column in ("workspace_id", "import_job_id", "claim_id"):
        op.create_index("ix_source_review_records_" + column, "source_review_records", [column])


def downgrade():
    # Operator-only destructive downgrade; startup always migrates forward.
    op.drop_table("source_review_records")

"""Keep archive reassessments separate from runtime verdicts."""

import sqlalchemy as sa
from alembic import op

revision = "0009_evidence_recovery"
down_revision = "0008_decision_reviews"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "runtime_recoveries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("verdict_id", sa.String(36), sa.ForeignKey("runtime_verdicts.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("requested_by", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
    )


def downgrade():
    op.drop_table("runtime_recoveries")

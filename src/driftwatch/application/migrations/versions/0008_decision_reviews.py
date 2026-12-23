"""Record human follow-up without altering verdicts or architectural decisions."""

import sqlalchemy as sa
from alembic import op

revision = "0008_decision_reviews"
down_revision = "0007_user_accounts"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "runtime_decision_reviews",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("verdict_id", sa.String(36), sa.ForeignKey("runtime_verdicts.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("reviewed_by", sa.String(100), nullable=False),
        sa.Column("outcome", sa.String(24), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("runtime_decision_reviews")

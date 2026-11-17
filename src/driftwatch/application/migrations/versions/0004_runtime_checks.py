"""Runtime assumption checks: assumptions, versioned check specs, verdict history."""

import sqlalchemy as sa
from alembic import op

revision = "0004_runtime_checks"
down_revision = "0003_source_reviews"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "runtime_assumptions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False, index=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("source_title", sa.String(300), nullable=False),
        sa.Column("source_url", sa.String(1000)),
        sa.Column("service", sa.String(100), nullable=False),
        sa.Column("environment", sa.String(100), nullable=False),
        sa.Column("context", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "runtime_check_specs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False, index=True),
        sa.Column(
            "assumption_id",
            sa.String(36),
            sa.ForeignKey("runtime_assumptions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("origin", sa.String(120), nullable=False),
        sa.Column("spec", sa.JSON()),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("approved_by", sa.String(100)),
    )
    op.create_index("ix_spec_assumption", "runtime_check_specs", ["assumption_id", "version"])
    op.create_table(
        "runtime_verdicts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False, index=True),
        sa.Column(
            "spec_id",
            sa.String(36),
            sa.ForeignKey("runtime_check_specs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("assumption_id", sa.String(36), nullable=False, index=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("reason", sa.String(60), nullable=False),
        sa.Column("previous_status", sa.String(20)),
        sa.Column("changed", sa.Boolean(), nullable=False),
        sa.Column("acknowledged", sa.Boolean(), nullable=False),
        sa.Column("detail", sa.JSON(), nullable=False),
    )
    op.create_index("ix_verdict_spec_time", "runtime_verdicts", ["spec_id", "evaluated_at"])


def downgrade():
    op.drop_index("ix_verdict_spec_time", table_name="runtime_verdicts")
    op.drop_table("runtime_verdicts")
    op.drop_index("ix_spec_assumption", table_name="runtime_check_specs")
    op.drop_table("runtime_check_specs")
    op.drop_table("runtime_assumptions")

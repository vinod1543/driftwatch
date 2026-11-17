"""Durable schedules, attempt history, outbox and process health."""

import sqlalchemy as sa
from alembic import op

revision = "0002_durable_operations"
down_revision = "0001_assessment_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "assessment_jobs",
        sa.Column("kind", sa.String(50), nullable=False, server_default="offline_assessment"),
    )
    op.add_column(
        "assessment_jobs",
        sa.Column("attempt_limit", sa.Integer(), nullable=False, server_default="3"),
    )
    op.add_column("assessment_jobs", sa.Column("last_replay_attempt", sa.Integer()))
    op.add_column("assessment_jobs", sa.Column("run_after", sa.DateTime(timezone=True)))
    op.execute("UPDATE assessment_jobs SET run_after = created_at")
    with op.batch_alter_table("assessment_jobs") as batch:
        batch.alter_column("run_after", existing_type=sa.DateTime(timezone=True), nullable=False)
    op.create_table(
        "job_attempts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "job_id",
            sa.String(36),
            sa.ForeignKey("assessment_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workspace_id", sa.String(100), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("error_code", sa.String(80)),
        sa.UniqueConstraint("job_id", "number", name="uq_job_attempt_number"),
    )
    op.create_table(
        "execution_schedules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("interval_seconds", sa.Integer(), nullable=False),
        sa.Column("catch_up_seconds", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("next_due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_execution_schedules_next_due_at", "execution_schedules", ["next_due_at"])
    op.create_table(
        "schedule_windows",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False),
        sa.Column(
            "schedule_id",
            sa.String(36),
            sa.ForeignKey("execution_schedules.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column("through", sa.DateTime(timezone=True), nullable=False),
        sa.Column("disposition", sa.String(20), nullable=False),
        sa.Column("slot_count", sa.Integer(), nullable=False),
        sa.Column(
            "job_id", sa.String(36), sa.ForeignKey("assessment_jobs.id", ondelete="SET NULL")
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("schedule_id", "scheduled_for", name="uq_schedule_window"),
    )
    op.create_table(
        "execution_outbox",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False),
        sa.Column(
            "job_id",
            sa.String(36),
            sa.ForeignKey("assessment_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("dedupe_key", sa.String(200), nullable=False),
        sa.Column("event_type", sa.String(80), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("attempt_limit", sa.Integer(), nullable=False),
        sa.Column("last_replay_attempt", sa.Integer()),
        sa.Column("run_after", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lease_token", sa.String(64)),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivered_at", sa.DateTime(timezone=True)),
        sa.Column("error_code", sa.String(80)),
        sa.UniqueConstraint("workspace_id", "dedupe_key", name="uq_outbox_dedupe"),
    )
    op.create_index("ix_execution_outbox_status", "execution_outbox", ["status"])
    op.create_table(
        "local_delivery_receipts",
        sa.Column(
            "event_id",
            sa.String(36),
            sa.ForeignKey("execution_outbox.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("workspace_id", sa.String(100), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "process_heartbeats",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
    )
    for table in (
        "job_attempts",
        "execution_schedules",
        "schedule_windows",
        "execution_outbox",
        "local_delivery_receipts",
        "process_heartbeats",
    ):
        op.create_index("ix_" + table + "_workspace_id", table, ["workspace_id"])
    for table, column in (
        ("job_attempts", "job_id"),
        ("schedule_windows", "schedule_id"),
        ("execution_outbox", "job_id"),
    ):
        op.create_index("ix_" + table + "_" + column, table, [column])


def downgrade() -> None:
    # An explicit operator downgrade discards operations history; never called
    # automatically by startup or recovery. Restore backups for rollback.
    for table in (
        "process_heartbeats",
        "local_delivery_receipts",
        "execution_outbox",
        "schedule_windows",
        "execution_schedules",
        "job_attempts",
    ):
        op.drop_table(table)
    with op.batch_alter_table("assessment_jobs") as batch:
        for name in ("run_after", "last_replay_attempt", "attempt_limit", "kind"):
            batch.drop_column(name)

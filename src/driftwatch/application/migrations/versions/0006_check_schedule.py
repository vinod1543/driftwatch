"""Per-check monitoring interval and unique spec versions."""

import sqlalchemy as sa
from alembic import op

revision = "0006_check_schedule"
down_revision = "0005_github_sources"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("runtime_check_specs") as batch:
        batch.add_column(sa.Column("interval_seconds", sa.Integer(), nullable=False, server_default="60"))
        batch.create_unique_constraint("uq_spec_version", ["assumption_id", "version"])


def downgrade():
    with op.batch_alter_table("runtime_check_specs") as batch:
        batch.drop_constraint("uq_spec_version", type_="unique")
        batch.drop_column("interval_seconds")

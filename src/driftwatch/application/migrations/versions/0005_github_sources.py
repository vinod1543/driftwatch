"""Read-only GitHub repositories and their ADR documents."""

import sqlalchemy as sa
from alembic import op

revision = "0005_github_sources"
down_revision = "0004_runtime_checks"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "github_repositories",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(100), nullable=False, index=True),
        sa.Column("owner", sa.String(100), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("default_branch", sa.String(200)),
        sa.Column("last_commit", sa.String(64)),
        sa.Column("last_synced_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("workspace_id", "owner", "name", name="uq_github_repo"),
    )
    op.create_table(
        "github_adr_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("repo_id", sa.String(36), sa.ForeignKey("github_repositories.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("path", sa.String(1000), nullable=False),
        sa.Column("commit", sa.String(64), nullable=False),
        sa.Column("blob_sha", sa.String(64), nullable=False),
        sa.Column("change", sa.String(20), nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("repo_id", "path", name="uq_github_adr_path"),
    )


def downgrade():
    op.drop_table("github_adr_documents")
    op.drop_table("github_repositories")

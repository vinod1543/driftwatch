"""Explicit configuration for the single-operator local foundation."""

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    api_key: str = field(repr=False)
    workspace_id: str = "local"
    web_dir: Path = Path("web/dist")
    lease_seconds: int = 60
    max_attempts: int = 3
    max_running_jobs: int = 8
    max_queued_jobs: int = 1000
    retry_base_seconds: float = 1
    retry_max_seconds: float = 60
    schedule_batch_size: int = 25
    local_repositories: str = field(default="{}", repr=False)

    def __post_init__(self) -> None:
        if not self.database_url.startswith(("postgresql+psycopg://", "sqlite:///")):
            raise ValueError("Use a PostgreSQL psycopg URL or an explicit SQLite development URL")
        if len(self.api_key) < 32 or not self.api_key.isascii():
            raise ValueError("DRIFTWATCH_API_KEY must contain at least 32 ASCII characters")
        if not self.workspace_id.strip() or len(self.workspace_id) > 100:
            raise ValueError("workspace_id must contain 1 to 100 characters")
        if self.lease_seconds < 1 or self.max_attempts < 1:
            raise ValueError("lease_seconds and max_attempts must be positive")
        if (
            self.max_running_jobs < 1
            or self.max_queued_jobs < 1
            or not 1 <= self.schedule_batch_size <= 100
        ):
            raise ValueError("Queue and scheduler limits must be positive and bounded")
        if self.retry_base_seconds <= 0 or self.retry_max_seconds < self.retry_base_seconds:
            raise ValueError("Retry bounds must be positive and ordered")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=os.environ.get("DRIFTWATCH_DATABASE_URL", ""),
            api_key=os.environ.get("DRIFTWATCH_API_KEY", ""),
            workspace_id=os.environ.get("DRIFTWATCH_WORKSPACE_ID", "local"),
            web_dir=Path(os.environ.get("DRIFTWATCH_WEB_DIR", "web/dist")),
            local_repositories=os.environ.get("DRIFTWATCH_LOCAL_REPOSITORIES", "{}"),
        )

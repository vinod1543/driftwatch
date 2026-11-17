"""Capture regressions and real repository acceptance without exporting credentials."""

import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]


def fingerprint() -> dict:
    selected = []
    for directory in ("src", "tests", "scripts", "web/src", "web/public"):
        selected.extend(
            p
            for p in (ROOT / directory).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and ".egg-info" not in str(p)
        )
    selected.extend(
        ROOT / name
        for name in (
            "pyproject.toml",
            "requirements-app.lock",
            "compose.yaml",
            "Dockerfile",
            ".dockerignore",
            ".env.example",
            "web/index.html",
            "web/package.json",
            "web/package-lock.json",
            "web/tsconfig.json",
            "web/vite.config.ts",
            "docs/research/FOUNDATION_PROTOCOL.md",
            "docs/research/EXECUTION_METADATA.md",
            "docs/development/REAL_REPOSITORY_IMPORT.md",
            ".github/workflows/ci.yml",
        )
    )
    hashes = {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(set(selected))
    }
    digest = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    return {"sha256": digest, "files": hashes}


def main() -> int:
    os.chdir(ROOT)
    load_dotenv(ROOT / ".env")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    destination = ROOT / "artifacts/phase-gates/foundation" / run_id
    destination.mkdir(parents=True)
    source = fingerprint()
    secrets = [
        os.environ.get(k, "")
        for k in ("DRIFTWATCH_API_KEY", "DRIFTWATCH_DB_PASSWORD", "DRIFTWATCH_DATABASE_URL")
    ]

    def redact(content: str) -> str:
        for value in secrets:
            if value:
                content = content.replace(value, "[REDACTED]")
        return content

    checks = []

    def command(name: str, args: list[str]) -> None:
        result = subprocess.run(
            args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
        (destination / (name + ".log")).write_text(
            redact(result.stdout + result.stderr), encoding="utf-8"
        )
        checks.append({"check": name, "command": args, "exit_code": result.returncode})
        if result.returncode:
            raise RuntimeError(name + " failed; see redacted evidence log")

    protected = {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (ROOT / "data/pilot").rglob("*")
        if p.is_file()
    }
    m0 = ROOT / "docs/planning/M0_DECISION_RECORD.md"
    protected[m0.relative_to(ROOT).as_posix()] = hashlib.sha256(m0.read_bytes()).hexdigest()
    for p in (ROOT / "data/pilot/templates").glob("*.csv"):
        with p.open(encoding="utf-8", newline="") as stream:
            if len(list(csv.reader(stream))) != 1:
                raise RuntimeError("A pilot template is no longer header-only")
    try:
        private_configuration = (ROOT / ".env").read_bytes()
        command(
            "startup-retains-configuration",
            ["powershell", "-NoProfile", "-File", "scripts/dev.ps1"],
        )
        if (ROOT / ".env").read_bytes() != private_configuration:
            raise RuntimeError("Startup changed existing private configuration")
        url = make_url(os.environ["DRIFTWATCH_DATABASE_URL"])
        connection_args = dict(
            host=url.host, port=url.port, user=url.username, password=url.password
        )
        # Dedicated local engineering database, never research or production.
        database = "driftwatch_gate_tests"
        with psycopg.connect(**connection_args, dbname="postgres", autocommit=True) as connection:
            if not connection.execute(
                "SELECT 1 FROM pg_database WHERE datname=%s", (database,)
            ).fetchone():
                connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
        os.environ["DRIFTWATCH_TEST_DATABASE_URL"] = url.set(database=database).render_as_string(
            hide_password=False
        )
        secrets.append(os.environ["DRIFTWATCH_TEST_DATABASE_URL"])
        for name, pattern, postgres in [
            ("postgres-regressions", "test*.py", True),
            ("sqlite-application", "test_application.py", False),
            ("sqlite-operations", "test_operations.py", False),
            ("sqlite-local-repository", "test_local_repository.py", False),
            ("sqlite-source-reviews", "test_source_reviews.py", False),
            ("sqlite-reviewed-bridge", "test_reviewed_bridge.py", False),
        ]:
            if not postgres:
                os.environ.pop("DRIFTWATCH_TEST_DATABASE_URL", None)
            buffer = io.StringIO()
            result = unittest.TextTestRunner(stream=buffer, verbosity=2).run(
                unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern=pattern)
            )
            (destination / (name + ".log")).write_text(redact(buffer.getvalue()), encoding="utf-8")
            check = {
                "check": name,
                "tests": result.testsRun,
                "failures": len(result.failures),
                "errors": len(result.errors),
                "skipped": len(result.skipped),
            }
            checks.append(check)
            if not result.wasSuccessful() or result.skipped:
                raise RuntimeError(name + " did not fully pass")
        command(
            "python-lint",
            [
                sys.executable,
                "-m",
                "ruff",
                "check",
                "src/driftwatch/application",
                "tests/test_application.py",
                "tests/test_operations.py",
                "tests/test_local_repository.py",
                "tests/test_source_reviews.py",
                "tests/test_reviewed_bridge.py",
                "scripts/browser_smoke.py",
                "scripts/browser_bridge_smoke.py",
                "scripts/verify_local.py",
                "scripts/check_foundation.py",
                "scripts/verify_recovery.py",
                "scripts/verify_review_recovery.py",
            ],
        )
        command("frontend-build", [shutil.which("npm") or "npm", "--prefix", "web", "run", "build"])
        command(
            "ignored-private-output",
            [
                "git",
                "check-ignore",
                ".env",
                ".venv",
                "web/node_modules",
                "web/dist",
                "artifacts/local-acceptance.json",
            ],
        )
        for rel, sha in protected.items():
            if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != sha:
                raise RuntimeError("Protected data changed: " + rel)
        phase0 = {
            "state": "CHECKS_PASSED_PENDING_REVIEW",
            "completed_at_utc": datetime.now(UTC).isoformat(),
            "checks": list(checks),
            "protected_files_unchanged": len(protected),
        }
        (destination / "P0-checks.json").write_text(json.dumps(phase0, indent=2), encoding="utf-8")
        command("live-restart-and-failure", [sys.executable, "scripts/verify_local.py"])
        command(
            "browser-desktop-mobile",
            [sys.executable, "scripts/browser_smoke.py", "--channel", "chrome"],
        )
        command(
            "browser-real-bridge-and-lineage", [sys.executable, "scripts/browser_bridge_smoke.py"]
        )
        for artifact in (
            "local-acceptance.json",
            "assessment-desktop.png",
            "assessment-mobile.png",
            "browser-real-snapshot.json",
            "browser-real-reviews.json",
            "bridge-frozen-assessment.json",
            "historical-source-reviews.json",
            "source-lineage.json",
            "bridge-lineage-desktop.png",
            "bridge-lineage-mobile.png",
        ):
            shutil.copyfile(ROOT / "artifacts" / artifact, destination / artifact)
        if fingerprint() != source:
            raise RuntimeError("Source changed during the foundation checks")
        with psycopg.connect(**connection_args, dbname=database) as connection:
            revision = connection.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            postgres_version = connection.info.server_version
        report = {
            "kind": "ENGINEERING_GATE_EVIDENCE",
            "state": "CHECKS_PASSED_PENDING_REVIEW",
            "completed_at_utc": datetime.now(UTC).isoformat(),
            "checks": checks,
            "source_manifest": source,
            "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "dirty_source": bool(
                subprocess.check_output(["git", "status", "--porcelain"], text=True).strip()
            ),
            "research_record": "docs/research/FOUNDATION_PROTOCOL.md",
            "execution_research_record": "docs/research/EXECUTION_METADATA.md",
            "migration_revision": revision,
            "postgres_version": postgres_version,
            "packages": {
                name: metadata.version(name)
                for name in ("fastapi", "SQLAlchemy", "alembic", "psycopg", "pydantic", "httpx")
            },
            "python": sys.version,
            "configuration": {
                "mode": "single_operator_local",
                "database": "PostgreSQL",
                "live_llm": False,
            },
        }
        (destination / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("Foundation checks passed; evidence:", destination.relative_to(ROOT))
        return 0
    except Exception as exc:
        (destination / "failure.json").write_text(
            json.dumps({"error": redact(str(exc)), "checks": checks}, indent=2), encoding="utf-8"
        )
        print("Foundation checks failed; see", destination.relative_to(ROOT))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

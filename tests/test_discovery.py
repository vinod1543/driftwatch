from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from driftwatch import (
    CutoffBasis,
    DiscoveryError,
    TemporalEligibility,
    discover_repository_evidence,
    extract_explicit_assumptions,
)


UTC = timezone.utc


def _git(repository: Path, *arguments: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        ["git", *arguments],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    return result.stdout


def _commit(repository: Path, message: str, when: str) -> str:
    env = os.environ.copy()
    env.update(
        {
            "GIT_AUTHOR_NAME": "Synthetic Test",
            "GIT_AUTHOR_EMAIL": "synthetic@example.invalid",
            "GIT_COMMITTER_NAME": "Synthetic Test",
            "GIT_COMMITTER_EMAIL": "synthetic@example.invalid",
            "GIT_AUTHOR_DATE": when,
            "GIT_COMMITTER_DATE": when,
        }
    )
    _git(repository, "add", ".")
    _git(repository, "commit", "-m", message, env=env)
    return _git(repository, "rev-parse", "HEAD").strip()


class DiscoveryTests(unittest.TestCase):
    def _repository(self) -> tuple[tempfile.TemporaryDirectory[str], Path, Path]:
        temporary = tempfile.TemporaryDirectory()
        repository = Path(temporary.name) / "synthetic repository"
        repository.mkdir()
        _git(repository, "init", "-q")
        _git(repository, "config", "user.name", "Synthetic Test")
        _git(repository, "config", "user.email", "synthetic@example.invalid")
        adr = repository / "docs" / "architecture decision.md"
        adr.parent.mkdir()
        adr.write_text(
            "# Decision\n\n## Assumptions\n\n"
            "- [availability] The service remains available during upgrades.\n"
            "- [latency] The service keeps latency below the agreed limit.\n\n"
            "## Decision\nUse a rolling deployment.\n",
            encoding="utf-8",
        )
        _commit(repository, "record synthetic ADR", "2026-01-01T00:00:00+00:00")
        return temporary, repository, adr

    def test_extracts_multiple_explicit_assumptions_with_stable_locations(self) -> None:
        assumptions = extract_explicit_assumptions(
            "## Assumptions\n\n- [a-1] service remains available\n- [a-2] latency stays bounded\n",
            adr_path="docs/adr.md",
        )
        self.assertEqual([item.assumption_id for item in assumptions], ["a-1", "a-2"])
        self.assertEqual(assumptions[0].start_line, 3)
        self.assertEqual(assumptions, extract_explicit_assumptions(
            "## Assumptions\n\n- [a-1] service remains available\n- [a-2] latency stays bounded\n",
            adr_path="docs/adr.md",
        ))

    def test_missing_or_malformed_assumption_section_is_rejected(self) -> None:
        with self.assertRaises(DiscoveryError):
            extract_explicit_assumptions("# Decision\n\nNo assumptions.\n", adr_path="adr.md")
        with self.assertRaisesRegex(DiscoveryError, "malformed assumption"):
            extract_explicit_assumptions(
                "## Assumptions\n\n- service remains available\n",
                adr_path="adr.md",
            )

    def test_discovers_and_ranks_only_post_cutoff_commits(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "src" / "availability.py").parent.mkdir()
        (repository / "src" / "availability.py").write_text("available = True\n")
        relevant_sha = _commit(
            repository,
            "preserve service availability during upgrade",
            "2026-01-02T00:00:00+00:00",
        )
        (repository / "README.md").write_text("unrelated note\n")
        irrelevant_sha = _commit(
            repository,
            "update unrelated note",
            "2026-01-03T00:00:00+00:00",
        )
        result = discover_repository_evidence(
            repository,
            adr,
            cutoff_time=datetime(2026, 1, 1, 12, tzinfo=UTC),
            cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
        )
        eligible = [
            item for item in result.candidates
            if item.temporal_eligibility is TemporalEligibility.ELIGIBLE
        ]
        self.assertEqual(eligible[0].commit_sha, relevant_sha)
        self.assertEqual(eligible[0].matched_terms, ("service",))
        self.assertEqual(eligible[1].commit_sha, irrelevant_sha)
        self.assertTrue(all(item.commit_time > result.cutoff_time for item in eligible))
        self.assertTrue(any(
            item.temporal_eligibility is TemporalEligibility.INELIGIBLE
            and item.exclusion_reason == "commit is not after the cutoff"
            for item in result.candidates
        ))
        self.assertEqual(result.assumptions[1].adr_path, "docs/architecture decision.md")
        self.assertIn("src/availability.py", eligible[0].changed_paths)

    def test_ties_are_deterministic_and_repeated_runs_match(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        (repository / "one.txt").write_text("one\n")
        first = _commit(repository, "service availability", "2026-01-02T00:00:00+00:00")
        (repository / "two.txt").write_text("two\n")
        second = _commit(repository, "service availability", "2026-01-02T00:00:00+00:00")
        kwargs = {
            "cutoff_time": datetime(2026, 1, 1, tzinfo=UTC),
            "cutoff_basis": CutoffBasis.ADR_RECORD_TIME_PROXY,
        }
        result_one = discover_repository_evidence(repository, adr, **kwargs)
        result_two = discover_repository_evidence(repository, adr, **kwargs)
        self.assertEqual(result_one.to_dict(), result_two.to_dict())
        tied = [
            item.commit_sha for item in result_one.candidates
            if item.temporal_eligibility is TemporalEligibility.ELIGIBLE
            and item.relevance_score == result_one.candidates[0].relevance_score
        ]
        self.assertEqual(tied, sorted([first, second], key=lambda sha: sha))

    def test_empty_history_and_git_failures_are_actionable(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        repository = Path(temporary.name) / "not a repository"
        repository.mkdir()
        with self.assertRaises(DiscoveryError):
            discover_repository_evidence(
                repository,
                "adr.md",
                cutoff_time=datetime(2026, 1, 1, tzinfo=UTC),
                cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
            )

    def test_paths_and_execution_are_independent_of_current_directory(self) -> None:
        temporary, repository, adr = self._repository()
        self.addCleanup(temporary.cleanup)
        original = Path.cwd()
        try:
            os.chdir(tempfile.gettempdir())
            result = discover_repository_evidence(
                repository,
                adr,
                cutoff_time=datetime(2026, 1, 1, tzinfo=UTC),
                cutoff_basis=CutoffBasis.ADR_RECORD_TIME_PROXY,
            )
        finally:
            os.chdir(original)
        self.assertEqual(result.assumptions[0].adr_path, "docs/architecture decision.md")
        self.assertEqual(len(result.candidates), 1)

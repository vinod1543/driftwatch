"""The monitoring policy shared by the grader and every method (``policy-v1``).

The same tolerances define the reference (``truth.derive``) and are given to every
method as plain text, so no method benefits from hidden grader defaults.
Sensitivity analyses re-derive the reference under ``SENSITIVITY`` variants.
"""

from __future__ import annotations

POLICY_VERSION = "policy-v1"

REFERENCE = {"persistence_seconds": 120, "max_staleness_seconds": 60, "min_coverage": 0.8}

SENSITIVITY = {
    "strict": {"persistence_seconds": 60, "max_staleness_seconds": 30, "min_coverage": 0.9},
    "reference": REFERENCE,
    "lenient": {"persistence_seconds": 240, "max_staleness_seconds": 120, "min_coverage": 0.7},
}


def policy_text(policy: dict = REFERENCE) -> str:
    return (
        "Monitoring policy (applies to every check):\n"
        "- Question: did the assumption hold throughout the assessment window?\n"
        f"- A violation counts only if it lasts continuously for at least "
        f"{policy['persistence_seconds']} seconds; shorter excursions are tolerated.\n"
        f"- Evidence is stale if the newest raw measurement is more than "
        f"{policy['max_staleness_seconds']} seconds older than the assessment time.\n"
        f"- At least {int(policy['min_coverage'] * 100)}% of the window must be covered by "
        "measurements to conclude that the assumption held.\n"
        "- If the evidence is stale, missing, insufficient or about a different "
        "service/environment, the answer is UNCERTAIN rather than SUPPORTED."
    )

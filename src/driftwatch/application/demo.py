import json
from importlib.resources import files

from .contracts import AssessmentInput


def demo_input() -> AssessmentInput:
    """Read a packaged copy of existing, explicitly synthetic engineering data."""
    content = (
        files("driftwatch.application")
        .joinpath("fixtures/offline-case.json")
        .read_text(encoding="utf-8")
    )
    return AssessmentInput.model_validate(json.loads(content))

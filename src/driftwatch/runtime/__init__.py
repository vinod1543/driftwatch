"""Runtime assumption checking: ACS schema, translation, evaluation and baselines."""

from .acs import ACS_SCHEMA_VERSION, Aggregation, AssumptionCheckSpec, Comparator, SpecError
from .evaluator import EVALUATOR_VERSION, MetricsSource, QueryError, ReasonCode, Verdict, evaluate
from .promql import build_query

__all__ = [
    "ACS_SCHEMA_VERSION",
    "EVALUATOR_VERSION",
    "Aggregation",
    "AssumptionCheckSpec",
    "Comparator",
    "MetricsSource",
    "QueryError",
    "ReasonCode",
    "SpecError",
    "Verdict",
    "build_query",
    "evaluate",
]

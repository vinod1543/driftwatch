"""Independent worker process; inputs and results remain durable in SQL."""

import logging
import time

from pydantic import ValidationError as RequestValidationError
from sqlalchemy.exc import OperationalError

from driftwatch.csv_contracts import CsvContractError
from driftwatch.domain import ValidationError

from .contracts import AssessmentInput
from .execution import LeaseKeeper, ProcessPulse, retry_delay
from .local_git import LocalRepositoryError, RepositoryImport, read_snapshot
from .reviewed_assessment import ReviewedAssessmentInput, ReviewedAssessments
from .reviews import ReviewInvalid
from .source_lineage import LineageInput, execute_lineage
from .storage import JobStore

logger = logging.getLogger(__name__)


class RetryableJobError(Exception):
    """A handler's transient failure; no raw provider exception is published."""


def assess(payload: dict) -> dict:
    return AssessmentInput.model_validate(payload).assess()


HANDLERS = {"offline_assessment": assess}


def run_once(store: JobStore, handlers=None) -> bool:
    claim = store.claim()
    if claim is None:
        return False
    registry = (
        {
            **HANDLERS,
            "local_repository_import": lambda payload: read_snapshot(
                store.settings, RepositoryImport.model_validate(payload)
            ),
            "reviewed_source_assessment": lambda payload: ReviewedAssessments(store).execute(
                ReviewedAssessmentInput.model_validate(payload)
            ),
            "local_source_lineage": lambda payload: execute_lineage(
                store, LineageInput.model_validate(payload)
            ),
        }
        if handlers is None
        else handlers
    )
    if claim.kind not in registry:
        store.finish(
            claim,
            error_code="UNKNOWN_JOB_KIND",
            error_message="No approved handler is registered for this job kind",
        )
        return True
    action, result, diagnostic = "success", None, None
    with LeaseKeeper(lambda: store.renew(claim), store.settings.lease_seconds) as lease:
        try:
            result = registry[claim.kind](claim.payload)
        except LocalRepositoryError as exc:
            action, diagnostic = "repository_invalid", str(exc)
        except ReviewInvalid as exc:
            action, diagnostic = "review_invalid", str(exc)
        except (CsvContractError, ValidationError, RequestValidationError):
            action = "invalid"
        except Exception:
            logger.warning("Handler failed; bounded retry applies for job %s", claim.id)
            action = "retry"
    if not lease.lost.is_set():
        if action == "success":
            store.finish(claim, result=result)
        elif action == "repository_invalid":
            store.finish(claim, error_code="LOCAL_REPOSITORY_READ_FAILED", error_message=diagnostic)
        elif action == "review_invalid":
            store.finish(claim, error_code="INVALID_REVIEWED_SOURCE", error_message=diagnostic)
        elif action == "invalid":
            store.finish(
                claim,
                error_code="INVALID_ASSESSMENT_INPUT",
                error_message="Assessment records or temporal scope failed validation. Inspect the submitted records.",
            )
        else:
            store.retry(claim, delay_seconds=retry_delay(store.settings, claim.number))
    return True


def run_forever(store: JobStore, poll_seconds: float = 1) -> None:
    with ProcessPulse(store, "worker"):
        while True:
            try:
                if not run_once(store):
                    time.sleep(poll_seconds)
            except OperationalError:
                logger.warning("Database unavailable; worker will retry")
                time.sleep(poll_seconds)

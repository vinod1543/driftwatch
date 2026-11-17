"""Leased delivery to a durable LOCAL receipt sink; not external notification."""

import logging
import time

from sqlalchemy.exc import OperationalError

from .execution import LeaseKeeper, ProcessPulse, retry_delay
from .operations import Operations

logger = logging.getLogger(__name__)


class RetryableDeliveryError(Exception):
    pass


class PermanentDeliveryError(Exception):
    pass


def dispatch_once(store, deliver=None) -> bool:
    ops = Operations(store)
    claim = ops.claim_event()
    if claim is None:
        return False
    action = "success"
    with LeaseKeeper(lambda: ops.renew_event(claim), store.settings.lease_seconds) as lease:
        try:
            if deliver is None:
                if not ops.record_receipt(claim):
                    raise PermanentDeliveryError
            else:
                deliver(claim)
        except PermanentDeliveryError:
            action = "permanent"
        except Exception:
            # Sending may have succeeded before acknowledgement was lost.
            # Stable event IDs permit a sink's idempotency contract on retry.
            action = "retry"
    if not lease.lost.is_set():
        if action == "success":
            ops.acknowledge(claim)
        else:
            ops.event_retry(
                claim,
                delay_seconds=retry_delay(store.settings, claim.number),
                permanent=action == "permanent",
            )
    return True


def run_forever(store, poll_seconds: float = 1) -> None:
    with ProcessPulse(store, "dispatcher"):
        while True:
            try:
                if not dispatch_once(store):
                    time.sleep(poll_seconds)
            except OperationalError:
                logger.warning("Outbox database unavailable; dispatcher will retry")
                time.sleep(poll_seconds)

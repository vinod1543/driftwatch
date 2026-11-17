"""Bounded, restartable scheduling for reviewed synthetic assessment requests."""

import logging
import time

from sqlalchemy.exc import OperationalError

from .execution import ProcessPulse
from .operations import Operations

logger = logging.getLogger(__name__)


def run_forever(store, poll_seconds: float = 1) -> None:
    with ProcessPulse(store, "scheduler"):
        while True:
            try:
                Operations(store).tick()
            except OperationalError:
                logger.warning("Schedule database unavailable; scheduler will retry")
            time.sleep(poll_seconds)

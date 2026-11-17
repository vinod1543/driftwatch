"""Lease renewal and process liveness, separate from assumption conclusions."""

import logging
import random
from threading import Event, Thread
from uuid import uuid4

from sqlalchemy.exc import SQLAlchemyError

from .operations import Operations

logger = logging.getLogger(__name__)


def retry_delay(settings, attempt: int) -> float:
    ceiling = min(
        settings.retry_max_seconds, settings.retry_base_seconds * 2 ** min(max(attempt - 1, 0), 20)
    )
    return random.uniform(ceiling * 0.75, ceiling)


class LeaseKeeper:
    def __init__(self, renew, lease_seconds: int):
        self.renew = renew
        self.interval = max(0.05, lease_seconds / 3)
        self.stop = Event()
        self.lost = Event()
        self.thread = Thread(target=self._run, daemon=True)

    def _run(self):
        while not self.stop.wait(self.interval):
            try:
                if not self.renew():
                    self.lost.set()
                    return
            except SQLAlchemyError:
                self.lost.set()
                logger.warning("Lease renewal failed; completion will remain fenced")
                return

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join(timeout=5)
        if self.thread.is_alive():
            self.lost.set()


class ProcessPulse:
    def __init__(self, store, role: str):
        self.ops, self.role = Operations(store), role
        self.id = str(uuid4())
        self.stop = Event()
        self.thread = Thread(target=self._run, daemon=True)

    def _run(self):
        while not self.stop.wait(3):
            try:
                self.ops.pulse(self.id, self.role)
            except SQLAlchemyError:
                logger.warning("Process heartbeat unavailable; health will become stale")

    def __enter__(self):
        self.ops.pulse(self.id, self.role)
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join(timeout=5)
        try:
            self.ops.pulse(self.id, self.role, stopped=True)
        except SQLAlchemyError:
            logger.warning("Process stop not recorded; last heartbeat will expire")

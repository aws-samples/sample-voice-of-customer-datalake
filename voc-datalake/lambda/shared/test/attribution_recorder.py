"""Test support: record the workspace attribution (shared/usage_meter.py ``current_attribution``) each model call
saw, from whichever worker thread made it. The pooled-call tests use it to prove a worker runs in a copy of its
caller's context, so its model call reads that workspace's picks and is counted to it."""
from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from shared import usage_meter


class AttributionRecorder:
    """The attribution of every call, in the order the calls happened (thread-safe)."""

    def __init__(self) -> None:
        self.attributions: list[str] = []
        self._lock = threading.Lock()

    def note(self) -> None:
        """Record the calling thread's attribution."""
        with self._lock:
            self.attributions.append(usage_meter.current_attribution())

    def answering(self, reply: Any) -> Callable[..., Any]:
        """A stand-in for a call that records its caller's attribution, then answers ``reply``."""
        def call(*_args: Any, **_kwargs: Any) -> Any:
            self.note()
            return reply
        return call

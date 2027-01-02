"""A moto world seeded once per test process and restored after (moto_state.py): the cross-workspace worlds'.

A world's first build seeds its tables and buckets as before and keeps them (``SeedOnce.keep``); every later build
inside ``max_age`` seconds and on the same UTC day (``epoch``) restores a copy instead of seeding again. Only moto's
DynamoDB tables and S3 buckets are kept: a world makes its doubles, patches, queues and every other store afresh for
each build, and empties the module caches its seeding may fill after the seeding or the restore alike, so a restored
world starts as a freshly seeded one would.

A world whose seeded rows hold a time a request compares with now (a lease, a TTL, a connect window) sets
``max_age`` inside that window (cross_workspace_switch_on_worlds.py ``_SEEDED_MAX_AGE``). Rows dated today are
covered by the default ``epoch``: a world is never restored on another UTC day than the one it was seeded on.
"""
from __future__ import annotations

import math
import time
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from datetime import UTC, datetime

from moto_state import MotoState, capture, restore


def utc_day() -> Hashable:
    """Today's UTC date: a kept world dated today is not restored on another day."""
    return datetime.now(UTC).date()


@dataclass(frozen=True)
class Seeded[T]:
    """One world as its first build left it once seeded: its tables and buckets, what the build answered beside
    them (``value``: minted ids a restored world answers the same), when (``SeedOnce``'s clock) and on which day."""

    state: MotoState
    value: T
    at: float
    epoch: Hashable


class SeedOnce[T]:
    """The world as last seeded in this process, until it is older than ``max_age`` or ``epoch`` moves."""

    def __init__(self, *, max_age: float = math.inf, epoch: Callable[[], Hashable] = utc_day,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.max_age = max_age
        self.kept: Seeded[T] | None = None
        self._epoch = epoch
        self._clock = clock

    def fresh(self) -> Seeded[T] | None:
        """The kept world, unless there is none, it is older than ``max_age`` or it was seeded in another epoch."""
        kept = self.kept
        if kept is not None and self._clock() - kept.at < self.max_age and kept.epoch == self._epoch():
            return kept
        return None

    def keep(self, value: T) -> Seeded[T]:
        """The current mock's tables and buckets, as they are now, kept with ``value`` for later builds."""
        self.kept = Seeded(state=capture(), value=value, at=self._clock(), epoch=self._epoch())
        return self.kept


class SeededStores(SeedOnce[None]):
    """A world whose stores are seeded by ``seed`` alone (straight writes, no request through a handler)."""

    def __init__(self, seed: Callable[[], object], *, max_age: float = math.inf,
                 epoch: Callable[[], Hashable] = utc_day, clock: Callable[[], float] = time.monotonic) -> None:
        super().__init__(max_age=max_age, epoch=epoch, clock=clock)
        self._seed = seed

    def __call__(self) -> None:
        """Inside an active ``mock_aws()``: the kept stores restored, a copy, or ``seed`` run and its stores kept."""
        kept = self.fresh()
        if kept is not None:
            restore(kept.state)
            return
        self._seed()
        self.keep(None)

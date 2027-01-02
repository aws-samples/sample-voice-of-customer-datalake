"""M3's freeze in a test (M3-2, 7.551.00; shared/deployment_freeze.py): the refusal's body and the fixtures that put a
``FreezeCache`` over a test's own answer in place of lambda/conftest.py's "not frozen" (plugins/conftest.py's too).

* ``freeze``: ``freeze(answer)`` installs a cache whose freeze read answers ``answer`` (a bool, or an exception it
  raises), counting its reads (``Reads.count``); ``mark=`` is what its mark read answers (the marked workspace's id,
  None for no mark, or an exception), counted in ``Reads.marks``; ``guard=`` what its read of the ``default`` slug's
  guard answers (``GUARDED`` unless given: a workspace no suite writes in; None for no guard, or an exception),
  counted in ``Reads.guards``;
* ``frozen``: the freeze set from the start; ``frozen(False)`` lifts it.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final

import pytest

from shared import deployment_freeze
from shared.deployment_freeze import FreezeCache

#: The workspace the ``default`` slug's guard names in a test that does not say (no suite writes in it).
GUARDED: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DG'
#: The body every refused write answers (shared/deployment_freeze.py ``DeploymentMoving``).
MOVING: Final = {'success': False, 'error': 'This deployment is moving into its workspace; please try again shortly.',
                 'code': 'deployment_moving', 'retry_after': 60}


class Reads:
    """A read answering ``answers`` in turn (a value, or an exception it raises), the last one again once they run
    out, counting the reads. A freeze read's ``marks`` are its cache's mark reads (``freeze`` sets them)."""

    def __init__(self, *answers: Any) -> None:
        self.answers, self.count = list(answers), 0
        self.marks: Reads | None = None
        self.guards: Reads | None = None

    def __call__(self) -> Any:
        self.count += 1
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer


class Clock:
    """A wall clock a test moves (seconds since the epoch), backwards too."""

    def __init__(self, now: float = 1_800_000_000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def cache_over(reads: Reads, marks: Reads, clock: Clock | None = None, guards: Reads | None = None) -> FreezeCache:
    """A ``FreezeCache`` over these freeze, mark and guard reads (``GUARDED`` when no guard read is given; and that
    clock)."""
    guard = guards if guards is not None else Reads(GUARDED)
    if clock is None:
        return FreezeCache(reads, read_mark=marks, read_guard=guard)
    return FreezeCache(reads, read_mark=marks, read_guard=guard, clock=clock)


@pytest.fixture
def freeze(monkeypatch: pytest.MonkeyPatch) -> Callable[..., Reads]:
    """``freeze(*answers, mark=None, guard=GUARDED, clock=None)``: the module's cache over those answers (and that
    mark, guard and clock)."""
    def install(*answers: bool | Exception, mark: str | Exception | None = None,
                guard: str | Exception | None = GUARDED, clock: Clock | None = None) -> Reads:
        reads, marks, guards = Reads(*answers), Reads(mark), Reads(guard)
        reads.marks, reads.guards = marks, guards
        monkeypatch.setattr(deployment_freeze, 'FREEZE', cache_over(reads, marks, clock, guards))
        return reads
    return install


@pytest.fixture
def frozen(freeze: Callable[[Any], Reads]) -> Callable[[bool], Reads]:
    freeze(True)
    return freeze

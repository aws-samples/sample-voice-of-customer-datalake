"""When a self-handing step of the runtime stops polling (the benchmark's and the Kiro models listing's runs)."""
from __future__ import annotations

from collections.abc import Callable


def step_deadline(clock: Callable[[], float], time_left: Callable[[], float] | None, *, step: float,
                  reserve: float) -> float:
    """``step`` seconds from now, or sooner, so the step's last call, the VM's end or the hand-on, and its row still fit
    in the function's time (``time_left`` less ``reserve``; no bound without ``time_left``)."""
    now = clock()
    bound = now + step
    return bound if time_left is None else min(bound, now + time_left() - reserve)

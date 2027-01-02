"""Test support: the supervisor's judgement of task-1's fixer on a fake clock, as the stall-rule suites drive it each
second (test_engineering_harness_main.py, test_engineering_harness_stream.py)."""
from __future__ import annotations

from dataclasses import replace
from typing import Protocol

from engineering.runtime.caps import Timings
from engineering.runtime.liveness import Verdict, judge
from engineering.runtime.ports import Lease
from engineering.runtime.sessions import AgentSession


class LeaseTimes(Protocol):
    """A board as the supervisor reads the task's lease: when it was renewed and its progress last reported."""

    renewed_at: float
    progress_at: float


def judge_second(board: LeaseTimes, now: float, timings: Timings, supervised: list[AgentSession],
                 verdicts: list[Verdict]) -> None:
    """The supervisor's verdict on task-1's fixer (``supervised[0]``) at ``now`` kept in ``verdicts``, and the
    session's ask moved as the verdict says (asked at ``now``, or cleared)."""
    lease = Lease(task_id='task-1', agent_id='fixer-1', renewed_at=board.renewed_at, last_progress_at=board.progress_at)
    verdict = judge(supervised[0], lease, int(now), timings)
    if verdict in ('ask_state', 'clear_ask'):
        supervised[0] = replace(supervised[0], asked_at=int(now) if verdict == 'ask_state' else None)
    verdicts.append(verdict)

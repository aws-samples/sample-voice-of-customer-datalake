"""A lease that never reported progress (the board keeps ``last_progress_at`` 0) is no time: no progress time and no
stuck note are counted from epoch 0 (a done agent once showed "no progress for 29964849 minutes"), and its "no
progress" clock runs from its harness's start, so it is not asked for its state at its first tick; and an agent no
longer at work, or suspended on an open wait, is never stuck."""
from __future__ import annotations

import time
from dataclasses import replace

import pytest

from engineering.runtime.caps import Timings
from engineering.runtime.liveness import judge, stall_clock
from engineering.runtime.ports import Lease
from engineering.runtime.sessions import WITH_SESSION, AgentSession
from engineering.runtime.supervisor import progress_at, stuck_why
from engineering.runtime.test.conftest import World

NOW = 1_766_350_000
T = Timings()
RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AB'


def _lease(last_progress_at: float) -> Lease:
    return Lease(task_id='task-1', agent_id='hunter-2', renewed_at=NOW - 30, last_progress_at=last_progress_at)


def _session(status: str = 'working', **fields: object) -> AgentSession:
    session = AgentSession(run_id=RUN, agent_id='hunter-2', role='hunter', task_id='task-1', language='python',
                           egress=(), connection='conn-1', commit='a' * 40, paths=(), harness=('python',), vm_id='vm',
                           endpoint='', started_at=NOW - 3600, last_tick_at=NOW - 60)
    return replace(session, status=status, **fields)  # type: ignore[arg-type]


def test_a_lease_that_never_reported_progress_is_no_time_and_one_that_did_is_its_time():
    assert [progress_at(None), progress_at(_lease(0)), progress_at(_lease(-5)), progress_at(_lease(NOW - 600))] == [
        None, None, None, NOW - 600]


def test_the_stall_clock_is_the_last_progress_else_the_harness_s_start_else_the_session_s_never_epoch_0():
    assert [stall_clock(_session(harness_at=NOW - 900), _lease(NOW - 600)),
            stall_clock(_session(harness_at=NOW - 900), _lease(0)),
            stall_clock(_session(), _lease(0))] == [NOW - 600, NOW - 900, NOW - 3600]


def test_a_claimed_task_with_no_progress_yet_is_asked_only_once_its_harness_has_been_quiet_past_the_stall_clock():
    fresh, quiet = _session(harness_at=NOW - 60), _session(harness_at=NOW - T.stall_after)
    assert (judge(fresh, _lease(0), NOW, T), judge(quiet, _lease(0), NOW, T)) == ('ok', 'ask_state')


@pytest.mark.parametrize('status', ['done', 'failed', 'stopped', 'paused', 'reposted', 'needs_human', 'waiting'])
def test_an_agent_no_longer_at_work_is_never_stuck(status):
    assert stuck_why(_session(status, asked_at=NOW - 60), since=NOW - 1800, now=NOW) == ''


@pytest.mark.parametrize('status', sorted(WITH_SESSION))
def test_an_agent_at_work_asked_for_its_state_is_stuck_since_its_clock_and_not_without_one(status):
    asked = _session(status, asked_at=NOW - 60)
    assert [stuck_why(asked, since=NOW - 1800, now=NOW), stuck_why(_session(status), since=NOW - 1800, now=NOW),
            stuck_why(asked, since=None, now=NOW), stuck_why(replace(asked, suspended=True), since=NOW - 1800, now=NOW)
            ] == ['no progress for 30 minutes', '', '', '']


def test_an_agent_whose_lease_never_reported_progress_is_asked_from_its_harness_s_start_never_epoch_0(world: World):
    start = 2_000_000   # (far past epoch 0, so a clock read from 0 asks at once; inside the run's 30 days)
    world.launch(code='import time; time.sleep(60)', now=start)
    key = f'{RUN}/task-1'
    # (its boot steps run as processes: ticked at the start until the harness runs, however slowly the machine goes)
    for _ in range(1500):
        world.supervisor.tick(start)
        if world.session().status == 'working':
            break
        time.sleep(0.02)
    assert world.session().harness_at == start
    asked = None
    for now in range(start, start + T.stall_after + 120, 30):
        world.board.leases[key] = replace(world.board.leases[key], renewed_at=now, last_progress_at=0)
        world.supervisor.tick(now)
        session = world.session()
        if session.asked_at is not None:
            asked = (now, session)
            break
        time.sleep(0.02)
    assert asked is not None
    now, session = asked
    harness_at = session.harness_at or 0
    assert (now - harness_at >= T.stall_after, session.inspect['last_progress_at'], session.inspect['stuck_why']) == (
        True, None, f'no progress for {(now - harness_at) // 60} minutes')

"""voc-retention: engineering runs that race an erasure are read again at the end of each scope's walk (8.00.00, G71;
TENETS.md D5; jobs/retention/engineering_late.py, in engineering_actors.py's walk).

Before 8.00.00 a run under way the walk read clean, on which the person then acted on a prefix the walk had passed,
and a run the person started after the walk had listed its month, both kept the person past a job that read complete.
Now the walk notes when it began in a scope and the runs under way it read clean, and ends the scope with a late pass
that reads them again, then every run started since it began, read-only, counting each that names the person under
way. In moto, the runs written by the runtime's own store, the cursor stepped by hand (each part carried as JSON):

- a run under way read clean, on which the person acts before the late pass, is counted once;
- a run the person starts after the walk listed its month is counted, and never written;
- a run under way naming the person, started after the walk began, is counted once (by the late pass alone);
- nothing raced: nothing more is counted;
- a carried part's late-pass keys are checked: a ``since`` that is not a stamp, ``late`` without ``since``, a
  ``recheck`` past its cap fail the job.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Final

import pytest

from engineering.runtime import runs as engineering_runs
from jobs.retention import engineering_actors, engineering_late
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.people_records_support import walked
from jobs.retention.test.test_engineering_actor_erasure import NOVEMBER, RUN_LIVE, RUN_THEIRS, _rows
from jobs.retention.test.test_engineering_runs_under_way import LIVE_PART, OTHER, SUB

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

NOW: Final = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
SINCE: Final = '2026-12-08T12:00:00Z'
LATER: Final = int(NOW.timestamp()) + 60
UNDER_WAY: Final = 'engineering_runs_under_way'


def _store(eng: dict[str, Any]) -> engineering_runs.RunStore:
    return engineering_runs.RunStore(eng['engineering'])


def _start(store: engineering_runs.RunStore, run_id: str, sub: str, at: int) -> None:
    store.start(run_id, caps=engineering_runs.RunCaps(max_tasks=5), now=at, goal='Tidy the export', actor=sub)


def _walk(table: Any, raced: Callable[[], object] | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The scope's walk from its start, ``raced`` run once as its late pass begins (the race lands between them)."""
    run: dict[str, Any] = {}
    fired: list[bool] = []

    def step(part: dict[str, Any]) -> dict[str, Any] | None:
        if raced is not None and part.get(engineering_late.LATE) and not fired:
            fired.append(True)
            raced()
        return engineering_actors.actors_step(run, {'engineering': table}, None, part, {SUB}, lambda: None,
                                              clock=lambda: NOW, objects=erasure.walk_objects())

    start = engineering_actors.actors_start(run, {'engineering': table}, None, lambda: NOW)
    parts = walked(start, step, cap=400)
    return run, parts


class TestARunReadClean:
    def test_the_person_acting_on_it_before_the_late_pass_counts_it_once(self, engineering):
        store = _store(engineering)
        _start(store, RUN_LIVE, OTHER, NOVEMBER)

        run, parts = _walk(engineering['engineering'],
                           lambda: store.record_signal(RUN_LIVE, 'pause', actor=SUB, now=NOVEMBER + 90))

        assert run.get(UNDER_WAY) == 1
        noted = [part for part in parts if engineering_late.RECHECK in part]
        assert noted
        assert noted[-1][engineering_late.RECHECK] == [f'RUN#2026-11-21T09:00:00Z#{RUN_LIVE}']

    def test_nothing_raced_counts_nothing(self, engineering):
        _start(_store(engineering), RUN_LIVE, OTHER, NOVEMBER)

        run, parts = _walk(engineering['engineering'])

        assert UNDER_WAY not in run
        assert any(part.get(engineering_late.LATE) for part in parts)


class TestARunStartedAfterTheWalkBegan:
    def test_one_the_person_starts_after_its_month_was_listed_is_counted_and_left(self, engineering):
        store = _store(engineering)
        _start(store, RUN_LIVE, OTHER, NOVEMBER)

        run, _ = _walk(engineering['engineering'], lambda: _start(store, RUN_THEIRS, SUB, LATER))

        assert run.get(UNDER_WAY) == 1
        assert _rows(engineering, RUN_THEIRS)['META']['started_by'] == SUB   # (read, never written)

    def test_one_the_main_pass_reads_too_is_counted_once(self, engineering):
        _start(_store(engineering), RUN_THEIRS, SUB, LATER)

        run, _ = _walk(engineering['engineering'])

        assert run.get(UNDER_WAY) == 1


def test_since_is_the_start_s_clock_as_a_runs_list_spells_it():
    assert engineering_late.stamp(lambda: NOW) == SINCE
    assert engineering_runs.runlist_key(RUN_LIVE, int(NOW.timestamp()))['sk'] == f'RUN#{SINCE}#{RUN_LIVE}'


@pytest.mark.parametrize('extra', [
    {engineering_late.SINCE: '2026-12-08'}, {engineering_late.SINCE: 7}, {engineering_late.LATE: True},
    {engineering_late.SINCE: SINCE, engineering_late.LATE: 'yes'},
    {engineering_late.SINCE: SINCE, engineering_late.RECHECK_OVER: False},
    {engineering_late.SINCE: SINCE, engineering_late.RECHECK: 'RUN#x'},
    {engineering_late.SINCE: SINCE,
     engineering_late.RECHECK: [LIVE_PART['runs'][0]] * (engineering_late.MAX_RECHECK + 1)},
], ids=lambda extra: repr(extra)[:60])
def test_a_carried_part_s_late_keys_of_the_wrong_shape_fail_the_job(engineering, extra):
    run: dict[str, Any] = {}
    with pytest.raises(ValueError, match='engineering actors walk'):
        engineering_actors.actors_step(run, {'engineering': engineering['engineering']}, None, {**LIVE_PART, **extra},
                                       {SUB}, lambda: None, clock=lambda: NOW, objects=erasure.walk_objects())

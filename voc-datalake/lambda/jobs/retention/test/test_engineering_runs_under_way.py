"""voc-retention: a run still under way counts against an erasure by email only when it names the person (7.500.00,
7.499.00's follow-up; jobs/retention/engineering_actors.py).

7.499.00 counted every engineering run under way in ``engineering_runs_under_way`` and read the job as not complete
(``board_ballots_complete`` false) while any was, so another person's live run made every erasure ask for a rerun.
Now a run under way is read, never written: its META, then each walked prefix of its rows, page by page; the first
place that names one of the person's subs (or the board's ``human:<sub>``) counts it and ends its walk. A run under way
that names them nowhere the walk reads is not counted, and the job reads complete.

End to end in moto, the runs written by the engineering runtime's own stores, and the cursor stepped by hand as
board_ballots.py steps it (each part carried as JSON):

- another person's run under way is not counted, and the job is complete;
- a run under way that another person started counts once when the person is named only on its board, on a later
  page or a later prefix, and is left as it is;
- a run under way is only read: no update names its partition;
- a carried part's ``live`` (a run under way being read past its META) resumes; a part of 7.499.00's shape, without
  it, still steps; a ``live`` of the wrong shape fails the job.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

import pytest

from engineering.board import directions
from engineering.connectors.identity import DEFAULT_WORKSPACE as ENGINEERING_WORKSPACE
from engineering.run_history import history_pk
from engineering.runtime import runs as engineering_runs
from jobs.retention import engineering_actors
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.people_records_support import recorded, walked
from jobs.retention.test.test_engineering_actor_erasure import (
    COMPLETE,
    NOVEMBER,
    RUN_LIVE,
    RUN_THEIRS,
    UNDER_WAY,
    _ended_by,
    _partition,
    _rows,
    _started,
    dana_and_oscar,
)
from jobs.retention.test.test_engineering_erasure import ENGINEERING_TABLE, _erase
from jobs.retention.test.test_radar_people_fields import _job

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

SUB: Final = 'b6a3e0c2-4f1d-4b8e-9c2a-7d5e1f0a3b9c'
OTHER: Final = 'c7b4f1d3-5a2e-4c9f-8d3b-8e6f2a1b4c0d'
NOW: Final = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
#: A part reading a run under way past its META: the runs list read, the run still to walk, at its second prefix.
LIVE_PART: Final = {'scope': 0, 'month': '2026-11', 'from': None, 'listed': True,
                    'runs': [f'RUN#2026-11-21T09:00:00Z#{RUN_LIVE}'], 'stage': 2, 'at': None, 'live': True}


def _theirs_under_way(eng: dict[str, Any], run_id: str, sub: str) -> engineering_runs.RunStore:
    """A run ``sub`` started and signalled, still under way."""
    store = _started(eng, run_id, sub)
    store.record_signal(run_id, 'pause', actor=sub, now=NOVEMBER + 60)
    return store


def _counts(aws: Any) -> tuple[object, object]:
    job = _job(aws)
    return job.get(UNDER_WAY), job.get(COMPLETE)


def _paused_twice_by_dana(eng: dict[str, Any]) -> str:
    """Oscar's run under way that Dana paused twice (the signals' rows in its audit partition, naming nobody; her
    actor rows in its own): Dana's sub."""
    dana, oscar = dana_and_oscar(eng)
    store = _theirs_under_way(eng, RUN_LIVE, oscar)
    for n in range(2):
        store.record_signal(RUN_LIVE, 'pause', actor=dana, now=NOVEMBER + 120 + n)
    return dana


def _paged_erasure_calls(aws: Any, eng: dict[str, Any], worker_context: Any) -> list[tuple[str, str, str]]:
    """The erasure run a row a page: each call it made on voc-engineering, as (operation, partition, the sort-key
    prefix it asked for, '' for none)."""
    with patch.object(engineering_actors, 'PAGE', 1), \
            recorded(eng['client'], ENGINEERING_TABLE) as raw, \
            recorded(aws['aggregates'].meta.client, ENGINEERING_TABLE) as resource:
        _erase(aws, worker_context)
    return [(op, _partition(request), str((request.get('ExpressionAttributeValues') or {}).get(':sk', {}).get('S', '')))
            for op, request in [*raw, *resource]]


class TestAnotherPersonsRunUnderWay:
    def test_is_not_counted_and_the_job_is_complete(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _ended_by(engineering, RUN_THEIRS, dana)
        _theirs_under_way(engineering, RUN_LIVE, oscar)
        before = _rows(engineering, RUN_LIVE)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _counts(aws) == (None, True)
        assert _rows(engineering, RUN_LIVE) == before


class TestARunUnderWayNamingThePerson:
    def test_named_only_on_its_board_it_counts_once_and_is_left(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _theirs_under_way(engineering, RUN_LIVE, oscar)
        person = f'human:{dana}'
        for task in ('01JE00000000000000000000H1', '01JE00000000000000000000H2'):
            engineering['engineering'].put_item(Item={
                'pk': engineering_runs.run_pk(RUN_LIVE), 'sk': f'TASK#{task}', 'task_id': task, 'state': 'open',
                'role': 'fixer', 'posted_by': person, 'updated_by': person, 'attempt': 1})
        before = _rows(engineering, RUN_LIVE)

        _erase(aws, worker_context)

        assert _counts(aws) == (1, False)
        assert _rows(engineering, RUN_LIVE) == before

    def test_named_only_in_a_later_prefix_on_a_later_page_it_counts(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _theirs_under_way(engineering, RUN_LIVE, oscar)
        for minute in range(3):   # (three directions: oscar's, oscar's, then dana's)
            directions.write(engineering['client'], ENGINEERING_TABLE, ENGINEERING_WORKSPACE, RUN_LIVE,
                             f'Direction {minute}', by=f'human:{dana if minute == 2 else oscar}',
                             at=f'2026-11-21T09:0{minute}:00Z')

        with patch.object(engineering_actors, 'PAGE', 1):
            _erase(aws, worker_context)

        assert _counts(aws) == (1, False)

    def test_it_is_only_read(self, aws, engineering, worker_context):
        """Past its META too: one run under way names the person only in a later prefix, another nowhere."""
        dana, oscar = dana_and_oscar(engineering)
        _theirs_under_way(engineering, RUN_LIVE, oscar)
        _theirs_under_way(engineering, RUN_THEIRS, oscar)
        directions.write(engineering['client'], ENGINEERING_TABLE, ENGINEERING_WORKSPACE, RUN_LIVE, 'Keep it small',
                         by=f'human:{dana}', at='2026-11-21T09:01:00Z')

        with recorded(engineering['client'], ENGINEERING_TABLE) as raw, \
                recorded(aws['aggregates'].meta.client, ENGINEERING_TABLE) as resource:
            _erase(aws, worker_context)

        live = {engineering_runs.run_pk(RUN_LIVE), engineering_runs.run_pk(RUN_THEIRS)}
        sent = [(op, _partition(request)) for op, request in [*raw, *resource]]
        assert {partition for op, partition in sent if op == 'Query'} >= live
        assert [op for op, partition in sent if partition in live and op != 'Query'] == []
        assert _counts(aws) == (1, False)

    def test_its_walk_ends_at_the_first_place_naming_them(self, aws, engineering, worker_context):
        """Named in a direction and on two pages of its status history (since 8.00.00 in the run's audit partition,
        read after its own prefixes): counted once, at the direction; neither the rest of its prefixes nor its
        history read."""
        dana = _paused_twice_by_dana(engineering)
        directions.write(engineering['client'], ENGINEERING_TABLE, ENGINEERING_WORKSPACE, RUN_LIVE, 'Keep it small',
                         by=f'human:{dana}', at='2026-11-21T09:01:00Z')

        calls = _paged_erasure_calls(aws, engineering, worker_context)

        assert _counts(aws) == (1, False)
        live, history = engineering_runs.run_pk(RUN_LIVE), history_pk(ENGINEERING_WORKSPACE, RUN_LIVE)
        queried = [(partition, prefix) for op, partition, prefix in calls if op == 'Query']
        prefixes = [prefix for partition, prefix in queried if partition == live]
        assert ('DIRECTION#v' in prefixes, 'CHILD#' in prefixes, [p for part, p in queried if part == history]) == (
            True, False, [])

    def test_a_run_under_way_named_only_in_its_history_since_8_00_00_is_counted_there(self, aws, engineering,
                                                                                    worker_context):
        """(8.00.00, streams A5 and R3A) Named only by two signals, whose rows are in the run's audit partition and
        name nobody: the walk reads every prefix of the run's own partition, finds the person on the signals' actor
        rows (``ACTOR#``), counts it there, once, and reads no further (its notes are not read); the audit partition
        is never read or written."""
        _paused_twice_by_dana(engineering)

        queried = _paged_erasure_calls(aws, engineering, worker_context)

        assert _counts(aws) == (1, False)
        live, history = engineering_runs.run_pk(RUN_LIVE), history_pk(ENGINEERING_WORKSPACE, RUN_LIVE)
        prefixes = [prefix for op, part, prefix in queried if part == live and op == 'Query']
        # (counted on its actor rows, a page at a time: its note rows, after them, never read)
        assert ('ACTOR#' in prefixes, 'NOTE#' in prefixes) == (True, False)
        assert [op for op, part, _prefix in queried if part == history] == []


def _step(table: Any, people: set[str]):
    run: dict[str, Any] = {}

    def step(part: dict[str, Any]) -> dict[str, Any] | None:
        return engineering_actors.actors_step(run, {'engineering': table}, None, part, people, lambda: None,
                                              clock=lambda: NOW, objects=erasure.walk_objects())
    return run, step


class TestTheCursor:
    def test_a_run_under_way_read_one_row_a_page_resumes_and_counts_once(self, engineering):
        table = engineering['engineering']
        store = engineering_runs.RunStore(table)
        store.start(RUN_LIVE, caps=engineering_runs.RunCaps(max_tasks=5), now=NOVEMBER, goal='Tidy', actor=OTHER)
        for n in range(3):
            store.record_signal(RUN_LIVE, 'pause', actor=SUB if n == 2 else OTHER, now=NOVEMBER + 30 + n)
        run, step = _step(table, {SUB})

        with patch.object(engineering_actors, 'PAGE', 1):
            parts = walked(engineering_actors.actors_start(run, {'engineering': table}, None), step, cap=400)

        assert run.get('engineering_runs_under_way') == 1
        assert any(part.get('live') is True for part in parts)

    def test_a_part_of_7_510_00_s_shape_still_steps(self, engineering):
        """With no ``live``, its next prefix (an empty one here) and still no ``live``."""
        _run, step = _step(engineering['engineering'], {SUB})
        old = {name: value for name, value in LIVE_PART.items() if name != 'live'}

        assert step(old) == {**old, 'stage': 3, 'mode': 'clear'}   # (no ``mode``: from before 7.582.00)

    def test_a_carried_live_part_steps(self, engineering):
        """Its next prefix, still reading the run under way."""
        _run, step = _step(engineering['engineering'], {SUB})

        assert step(dict(LIVE_PART)) == {**LIVE_PART, 'stage': 3, 'mode': 'clear'}

    @pytest.mark.parametrize('broken', [
        {'live': False},     # (only a run being read carries it, as True)
        {'live': 'yes'},
        {'live': True, 'stage': 0},   # (META is read before any run is known to be under way)
        {'live': True, 'runs': []},   # (a run being read is the first still to walk)
    ])
    def test_a_live_of_the_wrong_shape_fails_the_job(self, engineering, broken):
        _run, step = _step(engineering['engineering'], {SUB})

        with pytest.raises(ValueError, match='a carried engineering actors walk is not one'):
            step({**LIVE_PART, **broken})

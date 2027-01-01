"""voc-retention: the engineering runs' actors walk's cursor (7.499.00; jobs/retention/engineering_actors.py, the
``engineering`` part of person_walks.py).

In moto, the walk stepped by hand as board_ballots.py steps it, each part carried as a hand-over carries it (JSON):

- with one row a page, a runs list and a run's prefix longer than a page resume where they stopped (``from``, ``at``)
  and every run of every month is reached, the same as in one go;
- a carried part of the wrong shape fails the job (ValueError), each check on its own;
- in a workspace's scope the deployment's job walks that workspace's own runs; another workspace's job starts no part
  there, and one carried there is refused.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

import pytest

from engineering.runtime import runs as engineering_runs
from engineering.test.run_history_rows import as_before_8_00
from jobs.retention import engineering_actors
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.people_records_support import walked
from jobs.retention.test.test_workspace_erasure import WS
from shared.ws_repo import WORKSPACE_FIELD, scope_from_message

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

SUB: Final = 'b6a3e0c2-4f1d-4b8e-9c2a-7d5e1f0a3b9c'
RUNS: Final = ('01JF0000000000000000000001', '01JF0000000000000000000002', '01JF0000000000000000000003')
STARTS: Final = (int(datetime(2026, 11, 3, 9, 0, tzinfo=UTC).timestamp()),
                 int(datetime(2026, 11, 4, 9, 0, tzinfo=UTC).timestamp()),
                 int(datetime(2026, 12, 2, 9, 0, tzinfo=UTC).timestamp()))
NOW: Final = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
#: A valid part: the second month's runs list read, one run still to walk, at its first prefix.
VALID: Final = {'scope': 0, 'month': '2026-12', 'from': None, 'listed': True,
                'runs': [f'RUN#2026-12-02T09:00:00Z#{RUNS[2]}'], 'stage': 1, 'at': None}


def _seed(table: Any) -> None:
    """Three ended runs the person started, two in November and one in December, each with three status rows and a
    signal of theirs, in the run's own partition as a run of before 8.00.00 keeps them (the erasure rewrites those)."""
    store = engineering_runs.RunStore(table)
    for run_id, at in zip(RUNS, STARTS, strict=True):
        store.start(run_id, caps=engineering_runs.RunCaps(max_tasks=5), now=at, goal='Tidy', actor=SUB)
        store.record_signal(run_id, 'pause', actor=SUB, now=at + 30)
        store.end(run_id, 'done', now=at + 60, actor=SUB)
        as_before_8_00(table, run_id)


def _remaining(table: Any) -> int:
    """How many attributes of the three runs' partitions still hold the person's sub."""
    found = 0
    for run_id in RUNS:
        rows = table.query(KeyConditionExpression='pk = :pk',
                           ExpressionAttributeValues={':pk': engineering_runs.run_pk(run_id)})['Items']
        found += sum(value == SUB for row in rows for value in row.values())
    return found


def _stepper(table: Any, started: list[int]):
    run: dict[str, Any] = {}
    tables = {'engineering': table}

    def step(part: dict[str, Any]) -> dict[str, Any] | None:
        return engineering_actors.actors_step(run, tables, None, part, {SUB}, lambda: started.append(1),
                                              clock=lambda: NOW, objects=erasure.walk_objects())
    return run, step


def test_one_row_a_page_resumes_every_list_and_prefix_and_reaches_every_run(engineering):
    table = engineering['engineering']
    _seed(table)
    assert _remaining(table) > 0
    started: list[int] = []
    run, step = _stepper(table, started)

    with patch.object(engineering_actors, 'PAGE', 1):
        parts = walked(engineering_actors.actors_start(run, {'engineering': table}, None), step, cap=400)

    assert _remaining(table) == 0
    assert any(part['from'] is not None for part in parts)   # a runs list's next page carried
    assert any(part['at'] is not None for part in parts)     # a run's prefix's next page carried
    assert {part['month'] for part in parts} == {'2026-11', '2026-12'}
    assert run['engineering_actors_cleared'] == 3 * 4   # started_by, and the actor of 2 status rows and a signal
    assert started


def test_one_go_and_one_row_a_page_change_the_same(engineering):
    table = engineering['engineering']
    _seed(table)
    run, step = _stepper(table, [])

    walked(engineering_actors.actors_start(run, {'engineering': table}, None), step, cap=400)

    assert (_remaining(table), run['engineering_actors_cleared']) == (0, 3 * 4)


def _without(name: str) -> dict[str, Any]:
    return {key: value for key, value in VALID.items() if key != name}


@pytest.mark.parametrize('carried', [
    'not a part', [], _without('at'), {**VALID, 'extra': 1},
    {**VALID, 'scope': True}, {**VALID, 'scope': -1}, {**VALID, 'scope': 1}, {**VALID, 'scope': '0'},
    {**VALID, 'stage': False}, {**VALID, 'stage': -1},
    # (past the last stage: the run's own prefixes, its history's, its note rows')
    {**VALID, 'stage': len(engineering_actors.ROW_PREFIXES) + len(engineering_actors.HISTORY_PREFIXES) + 2},
    {**VALID, 'runs': 'RUN#x'}, {**VALID, 'runs': [RUNS[0]]}, {**VALID, 'runs': ['RUN#a#b']},
    {**VALID, 'runs': [VALID['runs'][0]] * (engineering_actors.PAGE + 1)},
    {**VALID, 'listed': 'yes'}, {**VALID, 'month': '2026-13'}, {**VALID, 'month': '2026-10'},
    {**VALID, 'from': 'key'}, {**VALID, 'at': ['key']},
], ids=lambda carried: repr(carried)[:60])
def test_a_carried_part_of_the_wrong_shape_fails_the_job(engineering, carried):
    _, step = _stepper(engineering['engineering'], [])
    with pytest.raises(ValueError, match=r'engineering actors walk|carried key'):
        step(carried)


def test_the_valid_part_is_one(engineering):
    """(the shape the cases above break one check of at a time)"""
    _, step = _stepper(engineering['engineering'], [])
    assert step(dict(VALID)) == {**VALID, 'stage': 2, 'mode': 'clear'}   # (a part from before 7.582.00 past META)


def test_a_workspace_s_scope_walks_its_own_runs_only(engineering):
    """(8.00.00 per workspace) In a workspace's scope the deployment's job walks that workspace's own runs (one scope:
    its id); another workspace's job starts no part there and refuses one carried there."""
    scope = scope_from_message({WORKSPACE_FIELD: WS})
    tables = {'engineering': engineering['engineering']}
    assert engineering_actors.actor_scopes({}, scope) == (WS,)
    assert engineering_actors.actors_start({}, tables, scope, lambda: NOW) == engineering_actors._scope_start(
        0, '2026-12-08T12:00:00Z')   # (8.00.00, G71: since when the walk began there)
    assert engineering_actors.actors_start({}, {}, None) is None
    other = {WORKSPACE_FIELD: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'}
    assert engineering_actors.actors_start(other, tables, scope) is None
    with pytest.raises(ValueError, match='engineering actors walk'):
        engineering_actors.actors_step(other, tables, scope, dict(VALID), {SUB}, lambda: None)
    with pytest.raises(ValueError, match='engineering actors walk'):
        engineering_actors.actors_step({}, tables, scope, {**VALID, 'scope': 1}, {SUB}, lambda: None)

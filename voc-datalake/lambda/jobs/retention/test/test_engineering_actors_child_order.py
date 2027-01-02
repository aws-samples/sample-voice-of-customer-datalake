"""voc-retention: a child run's restarter leaves its runs-list row even when the job stops between that row's update
and its META's (the follow-up of voc-lead's train 32 carry review; jobs/retention/engineering_actors.py, stage 0).

A restart writes its ``parent`` map to the child run's META and to its runs-list row; the walk reads only the META and
conditions the list row's update on the META's ``parent.by``. Were the META cleared first and the job stopped before
the list row, a rerun would read the META's marker, condition the list row on it, never match, and leave the person's
sub there for good. So the list row is cleared first, conditioned on the META's value as read, then the META: a stop
between them leaves the META naming the person, and the rerun clears it, the list row's update then a conditional
miss on the marker it already holds.

In moto, the runs written by the runtime's own stores and the walk stepped by hand as board_ballots.py steps it, the
second of the child's two updates failing once, then a fresh walk.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Final

import pytest

from engineering.runtime import runs as engineering_runs
from jobs.retention import engineering_actors, person_fields
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.people_records_support import walked
from jobs.retention.test.test_engineering_actor_erasure import NOVEMBER, RUN_ENDED, _child_of, _restarted, _started

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

SUB: Final = 'b6a3e0c2-4f1d-4b8e-9c2a-7d5e1f0a3b9c'
NOW: Final = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
ERASED: Final = 'erased:person'
CLEARED: Final = 'engineering_actors_cleared'


class _Stopped(Exception):
    """The job stopping between two updates (a timeout, a throttle that ran out of retries)."""


def _walk(table: Any, run: dict[str, Any]) -> None:
    def step(part: dict[str, Any]) -> dict[str, Any] | None:
        return engineering_actors.actors_step(run, {'engineering': table}, None, part, {SUB}, lambda: None,
                                              clock=lambda: NOW, objects=erasure.walk_objects())
    walked(engineering_actors.actors_start(run, {'engineering': table}, None), step, cap=400)


def _cleared_values(table: Any, child: str) -> int:
    """How many attributes of the parent's and the child's partitions, and the child's list row, hold the marker."""
    found = 0
    for run_id in (RUN_ENDED, child):
        rows = table.query(KeyConditionExpression='pk = :pk',
                           ExpressionAttributeValues={':pk': engineering_runs.run_pk(run_id)})['Items']
        found += sum(value == ERASED or (isinstance(value, dict) and value.get('by') == ERASED)
                     for row in rows for value in row.values())
    row = table.get_item(Key=engineering_runs.runlist_key(child, NOVEMBER + 240))['Item']
    return found + (row['parent']['by'] == ERASED)


def _restarters(table: Any, child: str) -> tuple[object, object]:
    meta = table.get_item(Key={'pk': engineering_runs.run_pk(child), 'sk': 'META'})['Item']
    row = table.get_item(Key=engineering_runs.runlist_key(child, NOVEMBER + 240))['Item']
    return meta['parent']['by'], row['parent']['by']


def test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun(engineering, monkeypatch):
    table = engineering['engineering']
    store = _started(engineering, RUN_ENDED, SUB)
    store.end(RUN_ENDED, 'done', now=NOVEMBER + 180, actor=SUB)
    _restarted(store, RUN_ENDED, SUB, NOVEMBER + 240)
    child = _child_of(RUN_ENDED)
    assert _restarters(table, child) == (SUB, SUB)
    real = person_fields.cleared
    calls: list[tuple[str, str]] = []

    def stopping(view: Any, key: dict[str, str], path: tuple[str, ...], value: str, label: str | None = None) -> bool:
        if path == ('parent', 'by'):
            calls.append((key['pk'], key['sk']))
            if len(calls) == 2:
                raise _Stopped
        return real(view, key, path, value, label)

    monkeypatch.setattr(person_fields, 'cleared', stopping)
    stopped: dict[str, Any] = {}
    with pytest.raises(_Stopped):
        _walk(table, stopped)
    monkeypatch.setattr(person_fields, 'cleared', real)
    before_rerun = stopped.get(CLEARED, 0)
    rerun: dict[str, Any] = {}

    _walk(table, rerun)

    assert _restarters(table, child) == (ERASED, ERASED)
    # Each value counted once across the two: the rerun counts the child's META (and the parent's own), never the
    # list row again.
    assert before_rerun + rerun[CLEARED] == _cleared_values(table, child)

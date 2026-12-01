"""The tenets at an Understand run's approval step (7.209.00, runtime/tenets_end.py ``at_approval``): the
understander's recorded tenets are drafted when the run waits at its flow's decision point, beside its packs (the
``draft_pack`` action), so the approver has tenets v2 to accept; once per run (the ``TENETSRUN#`` row), so the run's
later end drafts nothing more. A run with no approval step (the Tenets flow ends ``completed``) keeps its draft at
the end.

Before 7.209.00 the tenets were drafted only at an ended run's retrospective: an Understand run waiting at
``flow:approval`` had its packs drafted (7.149.00) and no tenets draft until a person stopped it.
"""
from __future__ import annotations

import json
from typing import Any

import pytest

from engineering.board.test.table import TABLE as BOARD_TABLE
from engineering.knowledge.tenets import TenetsStore
from engineering.runtime import handler, tenets_end
from engineering.runtime.tenets_end import DRAFTED, KEPT, NOT_ENDED, draft_tenets
from engineering.runtime.test.run_waiting import mark_waiting
from engineering.runtime.test.test_engineering_tenets_end import CONN, KEY, RECORD, RUN, _meta, _task, client
from engineering.runtime.test.test_engineering_triage_end import TABLE, Workspace
from engineering.runtime.test.test_engineering_understand_end import CONN as UNDERSTAND_CONN
from engineering.runtime.test.test_engineering_understand_end import RUN as UNDERSTAND_RUN
from engineering.runtime.test.test_engineering_understand_end import (
    SHA,
    World,
    _understand_run,
    ending,
    world,
)
from engineering.runtime.test.test_engineering_understand_end import _meta as _understand_meta
from engineering.runtime.test.test_engineering_understand_end import _task as _understand_task

__all__ = ['client', 'ending', 'world']   # (the fixtures, taken from the end's tests)


def _waiting(client: Any, table: str, run_id: str, reason: str = 'flow:approval') -> None:
    mark_waiting(client, table, run_id, reason)


def _workspace() -> Workspace:
    return Workspace({KEY: json.dumps(RECORD).encode()})


def _draft(client: Any, *, at_approval: bool) -> str:
    return draft_tenets(RUN, client=client, table=TABLE, workspace=_workspace(), store=TenetsStore(client, TABLE),
                        at_approval=at_approval)


def _versions(client: Any, table: str = TABLE, connection: str = CONN) -> list[tuple[int, str, str]]:
    return [(v.version, v.status, v.run_id) for v in TenetsStore(client, table).versions('default', connection)]


def test_a_run_waiting_at_its_approval_step_drafts_its_tenets(client: Any) -> None:
    _meta(client)
    _task(client, (KEY,))
    _waiting(client, TABLE, RUN)
    assert _draft(client, at_approval=True) == DRAFTED
    assert _versions(client) == [(1, 'draft', RUN)]


def test_the_end_after_the_approval_draft_drafts_no_second_version(client: Any) -> None:
    _meta(client)
    _task(client, (KEY,))
    _waiting(client, TABLE, RUN)
    _draft(client, at_approval=True)
    _meta(client, status='stopped')   # (a person's Stop, or the flow's end, later)
    assert _draft(client, at_approval=False) == KEPT
    assert _versions(client) == [(1, 'draft', RUN)]


def test_a_waiting_run_is_still_not_drafted_by_an_ended_runs_path(client: Any) -> None:
    _meta(client)
    _task(client, (KEY,))
    _waiting(client, TABLE, RUN)
    assert _draft(client, at_approval=False) == NOT_ENDED
    assert _versions(client) == []


@pytest.mark.parametrize('reason', ['coordinator', 'flow:', ''])
def test_a_run_waiting_at_a_point_that_is_not_its_flows_is_not_drafted(client: Any, reason: str) -> None:
    _meta(client)
    _task(client, (KEY,))
    _waiting(client, TABLE, RUN, reason)
    assert _draft(client, at_approval=True) == NOT_ENDED
    assert _versions(client) == []


def test_an_active_run_is_not_drafted_at_approval(client: Any) -> None:
    _meta(client, status='active')
    _task(client, (KEY,))
    assert _draft(client, at_approval=True) == NOT_ENDED


def test_an_ended_run_asked_at_approval_takes_the_ended_path(client: Any) -> None:
    _meta(client, status='stopped')
    _task(client, (KEY,))
    assert _draft(client, at_approval=True) == DRAFTED
    assert _versions(client) == [(1, 'draft', RUN)]


def test_a_run_with_no_approval_step_keeps_its_draft_at_the_end(client: Any) -> None:
    """The Tenets flow ends ``completed``: never at a decision point, so only its end drafts, as before."""
    _meta(client)
    _task(client, (KEY,))
    assert _draft(client, at_approval=False) == DRAFTED
    assert _versions(client) == [(1, 'draft', RUN)]


UNDERSTAND_KEY = f'ws/default/runs/{UNDERSTAND_RUN}/understander-3/commits/{SHA}/_tenets/attempt-1/tenets.json'


def _understand_run_with_tenets(world: World) -> None:
    """An Understand run (two packages mapped) whose understander recorded the repository's tenets."""
    _understand_run(world)
    _understand_task(world, 't-3', '.', (UNDERSTAND_KEY,), agent='understander-3', role='understander')
    world.s3.put_object(Bucket='voc-eng-workspace', Key=UNDERSTAND_KEY, Body=json.dumps(RECORD).encode())


@pytest.fixture
def stores(ending: World, monkeypatch: pytest.MonkeyPatch) -> World:
    """The tenets end on the world's table and bucket too (its own binding of ``run_end_stores``)."""
    monkeypatch.setattr(tenets_end, 'run_end_stores', lambda: (ending.client, BOARD_TABLE, ending.workspace))
    return ending


def _understand_versions(world: World) -> list[tuple[int, str, str]]:
    return _versions(world.client, BOARD_TABLE, UNDERSTAND_CONN)


def test_the_draft_pack_action_drafts_the_tenets_at_approval(stores: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_at_approval_step', lambda run_id: run_id == UNDERSTAND_RUN)
    _understand_run_with_tenets(stores)
    _waiting(stores.client, BOARD_TABLE, UNDERSTAND_RUN)
    answer = handler.draft_pack_action({'run_id': UNDERSTAND_RUN})
    assert _understand_versions(stores) == [(1, 'draft', UNDERSTAND_RUN)]
    assert answer == {'run_id': UNDERSTAND_RUN, 'outcome': 'drafted'}   # (the answer is the packs', as before)
    _understand_meta(stores, status='stopped')
    handler._retrospect(UNDERSTAND_RUN)
    assert _understand_versions(stores) == [(1, 'draft', UNDERSTAND_RUN)]


def test_the_packs_are_drafted_when_the_tenets_draft_fails(stores: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_at_approval_step', lambda run_id: run_id == UNDERSTAND_RUN)
    monkeypatch.setattr(tenets_end, 'run_end_stores', lambda: (_ for _ in ()).throw(KeyError('ENGINEERING_TABLE')))
    _understand_run_with_tenets(stores)
    _waiting(stores.client, BOARD_TABLE, UNDERSTAND_RUN)
    assert handler.draft_pack_action({'run_id': UNDERSTAND_RUN}) == {'run_id': UNDERSTAND_RUN, 'outcome': 'drafted'}
    assert _understand_versions(stores) == []


def test_the_draft_pack_action_drafts_no_tenets_off_the_approval_step(
        stores: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_at_approval_step', lambda _run_id: False)
    _understand_run_with_tenets(stores)
    _waiting(stores.client, BOARD_TABLE, UNDERSTAND_RUN, 'flow:mapper')
    assert handler.draft_pack_action({'run_id': UNDERSTAND_RUN})['outcome'] == 'not_at_approval'
    assert _understand_versions(stores) == []

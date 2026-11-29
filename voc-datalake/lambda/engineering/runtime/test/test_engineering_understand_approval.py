"""An Understand run at its approval step (7.149.00, runtime/understand_end.py ``at_approval``), on moto: the done
mappers' notes are drafted when the run waits at its flow's decision point, so the approver has a draft to approve,
and the run's later end drafts nothing more.

Before 7.149.00 only an ended run (done, failed, stopped) was drafted, and a run waiting at ``flow:approval``
(``needs_human``) counts as live: a fictional Understand run that finished every step and waited there drafted nothing,
and its approver had nothing to approve.
"""
from __future__ import annotations

from typing import Any

import pytest

from engineering.board.test.table import TABLE
from engineering.runtime import handler
from engineering.runtime.test.test_engineering_understand_end import (
    API,
    RUN,
    SHA,
    WEB,
    World,
    _drafts,
    _meta,
    _run_row,
    _understand_run,
    ending,
    world,
)

__all__ = ['ending', 'world']   # (the fixtures, taken from the end's tests)


def _waiting(world: World, reason: str = 'flow:approval') -> None:
    """The run's META waiting at a person: ``reason`` its decision point."""
    world.client.update_item(
        TableName=TABLE, Key={'pk': {'S': f'WS#default#RUN#{RUN}'}, 'sk': {'S': 'META'}},
        UpdateExpression='SET #status = :human, needs_human = :reason',
        ExpressionAttributeNames={'#status': 'status'},
        ExpressionAttributeValues={':human': {'S': 'needs_human'}, ':reason': {'S': reason}})


def _draft_at_approval(world: World) -> Any:
    from engineering.runtime.understand_end import draft_pack
    return draft_pack(RUN, client=world.client, table=TABLE, workspace=world.workspace, store=world.store(),
                      at_approval=True)


def test_a_run_waiting_at_its_approval_step_drafts_its_packs(world: World) -> None:
    """The regression (b-'s run): done mappers, the run at ``flow:approval``; drafted, and its KPACKRUN# row written."""
    from engineering.runtime.understand_end import DRAFTED
    _understand_run(world)
    _waiting(world)
    assert _draft_at_approval(world).outcome == DRAFTED
    assert _drafts(world, WEB) == [(1, 'draft', 'mapper-1', 'agent', 'refresh', SHA, 0)]
    assert _drafts(world, API) == [(1, 'draft', 'mapper-2', 'agent', 'refresh', SHA, 0)]
    assert _run_row(world) is not None


def test_the_end_after_the_approval_draft_drafts_nothing_more(ending: World) -> None:
    _understand_run(ending)
    _waiting(ending)
    _draft_at_approval(ending)
    _meta(ending, status='stopped')   # (a person's Stop, or the flow's end, later)
    handler._retrospect(RUN)
    assert [len(_drafts(ending, package)) for package in (WEB, API)] == [1, 1]


def test_a_waiting_run_is_still_not_drafted_by_an_ended_runs_path(world: World) -> None:
    from engineering.runtime.understand_end import NOT_ENDED, draft_pack
    _understand_run(world)
    _waiting(world)
    drafts = draft_pack(RUN, client=world.client, table=TABLE, workspace=world.workspace, store=world.store())
    assert drafts.outcome == NOT_ENDED
    assert _run_row(world) is None


def test_a_run_waiting_at_a_point_that_is_not_its_flows_is_not_drafted(world: World) -> None:
    from engineering.runtime.understand_end import NOT_ENDED
    _understand_run(world)
    _waiting(world, 'coordinator')
    assert _draft_at_approval(world).outcome == NOT_ENDED
    assert _run_row(world) is None


def test_a_run_resumed_before_the_draft_ran_is_not_drafted(world: World) -> None:
    from engineering.runtime.understand_end import NOT_ENDED
    _understand_run(world)
    _meta(world, status='active')
    assert _draft_at_approval(world).outcome == NOT_ENDED


def test_the_draft_pack_action_drafts_at_approval(ending: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handler, '_at_approval_step', lambda run_id: run_id == RUN)
    _understand_run(ending)
    _waiting(ending)
    answer = handler.draft_pack_action({'run_id': RUN})
    assert answer['outcome'] == 'drafted'
    assert [len(_drafts(ending, package)) for package in (WEB, API)] == [1, 1]


def test_the_draft_pack_action_drafts_nothing_off_the_approval_step(
        ending: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """A run waiting at a blocked step (its plan says so, read again in the action): its notes may be partial, and
    the draft is once per run, so nothing is drafted and no KPACKRUN# row is written."""
    monkeypatch.setattr(handler, '_at_approval_step', lambda _run_id: False)
    _understand_run(ending)
    _waiting(ending, 'flow:mapper')
    assert handler.draft_pack_action({'run_id': RUN})['outcome'] == 'not_at_approval'
    assert _run_row(ending) is None


@pytest.mark.usefixtures('ending')
def test_the_draft_pack_action_refuses_a_bad_run_id() -> None:
    assert handler.draft_pack_action({'run_id': '../x'})['outcome'] == 'failed'

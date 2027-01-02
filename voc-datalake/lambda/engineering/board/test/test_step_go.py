"""(8.00.00, G173) A person's go on a committing step of an AI-assisted run (board/step_go.py), through the board's
person request: taken only while the step waits for it, written once beside the run's own go, and the step then runs."""
from __future__ import annotations

from typing import Any

import pytest

from engineering.board import api as api_module
from engineering.board.flow_guard import FlowGuard
from engineering.board.store import BoardStore
from engineering.board.test.table import RUN, TABLE, engineering_table, set_status
from engineering.flow.conductor import AWAITING_GO, READY, WAITING, Plan
from engineering.flow.test.fixtures import put_flow
from engineering.flow.test.test_conductor import _definition
from shared.ai_mode import MODE_AI_ASSISTED
from shared.workflow_schema import encode_definition

PK = {'S': f'WS#default#RUN#{RUN}'}
#: A committer's step after the start, then the stop at PR.
COMMIT_FLOW = _definition([('start', 'start', {}), ('commit', 'agent', {'role': 'committer'}),
                           ('pr', 'stop_at_pr', {})], [('start', 'commit'), ('commit', 'pr')])


def _run(client: Any, *, status: str = 'active', dial: str = MODE_AI_ASSISTED, flow: bool = True) -> FlowGuard:
    """The run live (or as ``status`` says), started with ``dial``, following ``COMMIT_FLOW`` (unless ``flow`` is
    False); its board's flow guard."""
    set_status(client, status)
    client.update_item(TableName=TABLE, Key={'pk': PK, 'sk': {'S': 'META'}}, UpdateExpression='SET dial = :d',
                       ExpressionAttributeValues={':d': {'S': dial}})
    if flow:
        put_flow(client, TABLE, RUN, definition=encode_definition(COMMIT_FLOW))
    return FlowGuard(BoardStore(client, TABLE, new_id=lambda: 'task-1'))


def _go(flows: FlowGuard | None, store: BoardStore, step: str, subject: str = 'admin-sub',
        reason: str | None = None) -> dict[str, Any]:
    body = {'step': step, **({'reason': reason} if reason is not None else {})}
    return api_module.person_request(store, {'op': 'go', 'run_id': RUN, 'subject': subject, 'body': body}, flows)


def _plan(flows: FlowGuard) -> Plan:
    plan = flows.plan(RUN)
    assert plan is not None
    return plan


def _row(client: Any, sk: str) -> dict[str, Any] | None:
    return client.get_item(TableName=TABLE, Key={'pk': PK, 'sk': {'S': sk}}).get('Item')


def test_a_steps_go_is_written_once_beside_the_runs_own_and_the_step_then_runs() -> None:
    with engineering_table() as client:
        flows = _run(client)
        assert _plan(flows).steps['commit'].status == AWAITING_GO
        first = _go(flows, flows.store, 'commit', reason='Patch read')
        again = _go(flows, flows.store, 'commit', subject='other-admin')
        step_row, run_row = _row(client, 'STEP#commit#go'), _row(client, 'GO#person')
        after = _plan(flows)
    go = first['answer']['go']
    assert (first['status'], first['events'], go['step'], go['by'], go['created'], go['reason']) == (
        'ok', [], 'commit', 'human:admin-sub', True, 'Patch read')
    # Answered as it stands, whoever asks again (create-only, D1).
    assert (again['answer']['go']['by'], again['answer']['go']['created'], again['answer']['go']['at']) == (
        'human:admin-sub', False, go['at'])
    assert step_row is not None
    assert run_row is not None
    assert (step_row['record'], step_row['step'], step_row['by'], step_row['reason']) == (
        {'S': 'go'}, {'S': 'commit'}, {'S': 'human:admin-sub'}, {'S': 'Patch read'})
    # The broker's check (defence in depth) has the run's own go, by the same person.
    assert run_row['by'] == {'S': 'human:admin-sub'}
    assert (after.steps['commit'].status, after.steps['commit'].roles) == (READY, ('committer',))


def test_a_step_that_does_not_wait_for_a_go_takes_none_and_nothing_is_written() -> None:
    with engineering_table() as client:
        flows = _run(client)
        assert _plan(flows).steps['pr'].status == WAITING
        answer = _go(flows, flows.store, 'pr')
        rows = (_row(client, 'STEP#pr#go'), _row(client, 'GO#person'))
    assert (answer['status'], answer['kind']) == ('refused', 'conflict')
    assert 'does not wait for a go' in answer['message']
    assert rows == (None, None)


@pytest.mark.parametrize('step', ['nope', 'commit#go', 'x' * 129])
def test_a_step_the_flow_does_not_have_is_refused(step: str) -> None:
    with engineering_table() as client:
        flows = _run(client)
        answer = _go(flows, flows.store, step)
        run_row = _row(client, 'GO#person')
    assert (answer['status'], answer['kind'], run_row) == ('refused', 'invalid', None)


def test_an_ended_run_takes_no_steps_go() -> None:
    with engineering_table() as client:
        flows = _run(client, status='stopped')
        answer = _go(flows, flows.store, 'commit')
        rows = (_row(client, 'STEP#commit#go'), _row(client, 'GO#person'))
    assert (answer['status'], answer['kind'], rows) == ('refused', 'conflict', (None, None))


def test_a_run_without_a_flow_takes_only_the_whole_runs_go() -> None:
    with engineering_table() as client:
        flows = _run(client, flow=False)
        answer = _go(flows, flows.store, 'commit')
    assert (answer['status'], answer['kind']) == ('refused', 'invalid')
    assert 'send no step' in answer['message']


def test_a_board_that_reads_no_flow_cannot_take_a_steps_go() -> None:
    with engineering_table() as client:
        flows = _run(client)
        answer = _go(None, flows.store, 'commit')
    assert (answer['status'], answer['kind']) == ('refused', 'unavailable')


def test_the_whole_runs_go_still_names_no_step() -> None:
    with engineering_table() as client:
        flows = _run(client)
        answer = api_module.person_request(flows.store, {'op': 'go', 'run_id': RUN, 'subject': 'admin-sub',
                                                         'body': {}}, flows)
        step_row = _row(client, 'STEP#commit#go')
        plan = _plan(flows)
    assert (answer['answer']['go']['step'], answer['answer']['go']['created'], step_row) == (None, True, None)
    # (the whole run's go is the broker's alone: the committing step still waits for its own)
    assert plan.steps['commit'].status == AWAITING_GO

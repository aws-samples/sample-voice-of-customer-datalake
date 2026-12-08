"""The erasure by email reaches an ask sender's address in a workspace's asks listing too (7.481.00, working; A2a of
participant_asks, the precondition of M2's copy of the asks into default): a workspace's own job walks its
``WS#{ws}#ASKS``, and the deployment's job walks each listed workspace's after the deployment's people of its page,
each ask's address removed while it still names the erased one, recorded in the ask's own scope. Every call is one the
worker's grants allow (lib/stacks/retention-participants.ts)."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

from jobs.retention import handler, participants, runs, workspaces
from jobs.retention.test.test_named_workspace_erasure import _job as _named_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as _named_job_row
from jobs.retention.test.test_participant_erasure import (
    ADDRESS,
    ASK_SENDER_COUNTER,
    JOB_ID,
    OTHER,
    A,
    B,
    _all_granted,
    _ask_records,
    _erase,
    _run,
    _seed,
    _tables,
    _walk,
    people,  # noqa: F401 (the fixture, registered here and read through `request`)
    recorded_calls,
)
from shared.participants_asks import ask_key, create_ask
from shared.ws_repo import WorkspaceScope


def _ask(table: Any, sender: str, scope: WorkspaceScope | None) -> str:
    """An ask of ``scope`` sent by ``sender`` (its verified address, as the ask route stores it), to nobody; its id."""
    return str(create_ask(table, {'subject': 'Your opinion', 'created_by_email': sender}, [], 'sub-sender',
                          workspace=scope)['ask_id'])


def _sender(table: Any, ask_id: str, scope: WorkspaceScope | None) -> str | None:
    item = table.get_item(Key=ask_key(ask_id, workspace=scope), ConsistentRead=True)['Item']
    return item.get('created_by_email')


def test_a_workspaces_own_erasure_clears_its_asks_senders_only(aws, request: pytest.FixtureRequest, worker_context):
    table: Any = request.getfixturevalue('people')
    _seed(aws, table)
    mine, kept = _ask(table, ADDRESS, A), _ask(table, OTHER, A)
    deployments, theirs = _ask(table, ADDRESS, None), _ask(table, ADDRESS, B)

    with recorded_calls(aws) as calls:
        handler.handle_event(_named_job(aws, 'email', ADDRESS), worker_context)

    assert _sender(table, mine, A) is None
    assert (_sender(table, kept, A), _sender(table, deployments, None), _sender(table, theirs, B)) == (
        OTHER, ADDRESS, ADDRESS)
    assert _named_job_row(aws)[ASK_SENDER_COUNTER] == 1
    _all_granted(calls)


def test_the_deployments_erasure_clears_every_listed_workspaces_asks_senders(aws, request: pytest.FixtureRequest,
                                                                              worker_context):
    table: Any = request.getfixturevalue('people')
    _seed(aws, table)
    cleared = [(_ask(table, ADDRESS, scope), scope) for scope in (None, A, B)]
    kept = _ask(table, OTHER, A)

    with recorded_calls(aws) as calls:
        assert _erase(aws, worker_context)['status'] == 'completed'

    assert [_sender(table, ask_id, scope) for ask_id, scope in cleared] == [None, None, None]
    assert _sender(table, kept, A) == OTHER
    job = aws['aggregates'].get_item(Key={'pk': 'JOB#erasure', 'sk': JOB_ID})['Item']
    assert job[ASK_SENDER_COUNTER] == 3
    records = _ask_records(aws)
    for ask_id, scope in cleared[1:]:   # a workspace's ask's record names its workspace, in its own key
        assert scope is not None
        assert records[f'{scope.ws}#{ask_id}']['workspace_id'] == scope.ws
    assert cleared[0][0] in records   # the deployment's, keyed by its id alone
    actions = _all_granted(calls)
    assert {'Query:gsi1', 'UpdateAskSender'} <= actions
    queried = {keys[0] for action, _table, keys in calls if action == 'Query:gsi1'}
    assert {'ASKS', f'WS#{A.ws}#ASKS', f'WS#{B.ws}#ASKS'} <= queried


def test_a_workspaces_asks_are_walked_a_page_a_step_across_hand_overs(aws, request: pytest.FixtureRequest):
    table: Any = request.getfixturevalue('people')
    _seed(aws, table)
    asks = [(_ask(table, ADDRESS, scope), scope) for scope in (A, A, B)]

    with patch.object(participants, 'ASK_PAGE', 1):
        run, _steps = _walk(aws, table, _run(), hand_over_each_step=True)

    assert [_sender(table, ask_id, scope) for ask_id, scope in asks] == [None, None, None]
    assert run[ASK_SENDER_COUNTER] == 3
    assert run[runs.PARTICIPANTS_WALKED] is True


def test_the_queue_is_carried_across_pages_of_the_workspaces_listing(aws, request: pytest.FixtureRequest):
    """One workspace a page of the listing: each page's workspaces are queued and walked before the next page."""
    table: Any = request.getfixturevalue('people')
    _seed(aws, table)
    asks = [(_ask(table, ADDRESS, scope), scope) for scope in (A, B)]

    with patch.object(workspaces, 'ID_PAGE', 1), patch.object(participants, 'ASK_PAGE', 1):
        run, _steps = _walk(aws, table, _run(), hand_over_each_step=True)

    assert [_sender(table, ask_id, scope) for ask_id, scope in asks] == [None, None]
    assert run[ASK_SENDER_COUNTER] == 2


@pytest.mark.parametrize('queue', ['ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', ['not-a-workspace'], [7],
                                   ['ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'] * 2], ids=['a-string', 'not-an-id', 'a-number',
                                                                            'past-a-page'])
def test_a_malformed_queue_fails_the_step(aws, request: pytest.FixtureRequest, queue):
    table: Any = request.getfixturevalue('people')
    cursor = {'ws': [], 'listing_done': True, 'at': {}, workspaces.DEPLOYMENT_DONE: True, 'to_erase': [],
              'refused': [], 'asks_todo': queue}
    with patch.object(workspaces, 'ID_PAGE', 1), pytest.raises(ValueError, match="asks' listing"):
        participants.ParticipantEraser(_run(), _tables(aws, table), ADDRESS).step(cursor)


def test_a_one_workspace_job_carrying_a_queue_fails_the_step(aws, request: pytest.FixtureRequest):
    """A workspace's own job walks its own listing only: a queue naming another workspace is refused, never walked."""
    table: Any = request.getfixturevalue('people')
    theirs = _ask(table, ADDRESS, B)
    with pytest.raises(ValueError, match="asks' listing"):
        participants.ParticipantEraser(_run(workspace_id=A.ws), _tables(aws, table), ADDRESS).step(
            {**workspaces.one_start(A.ws), 'to_erase': [], 'refused': [], 'asks_todo': [B.ws]})
    assert _sender(table, theirs, B) == ADDRESS

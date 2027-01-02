"""An erasure by ``ballot_id`` deletes a room vote's anonymous ballots of that id (8.00.00, G85;
jobs/retention/room_ballots.py).

A room vote's ballot (``BALLOT#{row}#anon:{ballot_id}``) holds the axis numbers, notes and an optional
``display_name``, no person key; the voter's device keeps the id (the vote page shows it). The deployment's job deletes
it on every board (its own, every listed workspace's, default's copy among them), a workspace's own job on its own
board only, each delete recorded by the job's record pair first. Signed-in ballots and other room ballots stay.

In moto, through the handler.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Final

from boto3.dynamodb.conditions import Key

from jobs.retention import handler
from jobs.retention.test.conftest import erasure_job, erasure_rows
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO

BALLOT: Final = '0123456789abcdef0123456789abcdef'
OTHER: Final = 'fedcba9876543210fedcba9876543210'
SIGNED_IN: Final = 'user:00000000-0000-4000-8000-000000000001'


def _board(ws: str | None) -> str:
    return 'PRIORITIZATION' if ws is None else f'WS#{ws}#PRIORITIZATION'


def _ballot(aws: dict[str, Any], ws: str | None, row_id: str, reviewer: str) -> dict[str, str]:
    key = {'pk': _board(ws), 'sk': f'BALLOT#{row_id}#{reviewer}'}
    aws['aggregates'].put_item(Item={**key, 'row_id': row_id, 'reviewer': reviewer, 'impact': 4,
                                     'notes': 'Ship it', 'display_name': 'Sam from sales'})
    return key


def _exists(aws: dict[str, Any], key: dict[str, str]) -> bool:
    return 'Item' in aws['aggregates'].get_item(Key=key)


def _records(aws: dict[str, Any]) -> list[str]:
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#prioritization'))['Items']
    return sorted(str(row['sk']) for row in rows)


def test_the_deployments_erasure_deletes_the_ballots_of_the_id_on_every_board(aws, worker_context):
    _list_workspace(aws, WS, 'Acme')
    mine = [_ballot(aws, None, 'row_a', f'anon:{BALLOT}'), _ballot(aws, WS, 'row_b', f'anon:{BALLOT}')]
    kept = [_ballot(aws, None, 'row_a', f'anon:{OTHER}'), _ballot(aws, None, 'row_a', SIGNED_IN)]

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'ballot_id', BALLOT, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    assert [_exists(aws, key) for key in mine] == [False, False]
    assert [_exists(aws, key) for key in kept] == [True, True]
    job, audit = erasure_rows(aws, JOB_ID)
    assert (job['board_ballots_erased'], audit['board_ballots_erased']) == (2, 2)
    assert _records(aws) == [f'room#{JOB_ID}', f'room#{JOB_ID}#done']
    assert all(BALLOT not in str(row) for row in (job, audit))


def test_a_workspaces_own_erasure_reaches_its_own_board_only(aws, worker_context):
    _list_workspace(aws, WS, 'Acme')
    _list_workspace(aws, WS_TWO, 'Larkspur')
    own = _ballot(aws, WS, 'row_a', f'anon:{BALLOT}')
    others = [_ballot(aws, WS_TWO, 'row_a', f'anon:{BALLOT}'), _ballot(aws, None, 'row_a', f'anon:{BALLOT}')]

    result = handler.handle_event(workspace_job(aws, 'ballot_id', BALLOT), worker_context)

    assert result['status'] == 'completed'
    assert not _exists(aws, own)
    assert [_exists(aws, key) for key in others] == [True, True]


def test_an_id_no_ballot_holds_changes_and_records_nothing(aws, worker_context):
    kept = _ballot(aws, None, 'row_a', f'anon:{OTHER}')

    result = handler.handle_event(erasure_job(aws, JOB_ID, 'ballot_id', BALLOT, legal_basis=BASIS), worker_context)

    assert result['status'] == 'completed'
    assert _exists(aws, kept)
    assert _records(aws) == []
    assert 'board_ballots_erased' not in result


def test_it_walks_the_room_ballots_and_the_exports_only():
    for ws in (None, WS):
        run = {'mode': 'erase', 'field': 'ballot_id', **({'workspace_id': ws} if ws else {})}
        walk: Any = SimpleNamespace(run=run, owed_only=False,
                                    tables={'projects': object(), 'feature_requests': object()})
        assert handler._phases(walk) == [handler.PHASE_ROOM_BALLOTS, handler.PHASE_EXPORTS]

"""shared/room_vote_audit.py: a room vote's audit row (8.00.00, TENETS.md D4), against moto."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws

from shared import room_vote_audit as audit
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
AT = '2026-12-27T10:00:00+00:00'
EVENT = {'requestContext': {'authorizer': {'claims': {'sub': 'sub-facilitator', 'cognito:groups': 'users'}}}}


@pytest.fixture
def tables():
    with mock_aws():
        yield {'aggregates': create_pk_sk_table('aggregates'), 'workspaces': create_pk_sk_table('workspaces')}


def _rows(table: Any) -> list[dict[str, Any]]:
    return table.scan()['Items']


def test_a_workspaces_row_goes_to_its_own_audit_with_the_actors_kind_only(tables):
    def table_of(workspace: WorkspaceScope | None) -> Any:
        return tables['aggregates'] if workspace is None else tables['workspaces']

    audit.record_room_vote(operation=audit.OPEN_OPERATION, event=EVENT, target={'row_id': 'r1', 'project_id': 'p1'},
                           workspace=WorkspaceScope(WS), table_of=table_of)
    (row,) = _rows(tables['workspaces'])
    assert (row['pk'], row['scope'], row['actor'], row['target']) == (
        f'AUDIT#WS#{WS}', WS, {'kind': 'user'}, {'row_id': 'r1', 'project_id': 'p1'})
    assert 'sub-facilitator' not in str(row)
    assert _rows(tables['aggregates']) == []


def test_the_deployments_row_goes_to_the_write_audit_of_its_day():
    row = audit.room_vote_row(operation=audit.CLOSE_OPERATION, target={'row_id': 'r1', 'project_id': None},
                              kind='admin', status=200, workspace=None, at=AT, version='8.0.0')
    assert row['pk'] == 'AUDIT#write#2026-12-27'
    assert row['sk'].startswith(f'{AT}#')
    assert {k: v for k, v in row.items() if k not in ('pk', 'sk')} == {
        'kind': 'write', 'operation': 'POST /voting-sessions/<session_id>/close', 'target': {'row_id': 'r1'},
        'actor': {'kind': 'admin'}, 'version': '8.0.0', 'status': 200, 'scope': 'deployment', 'at': AT}


def test_a_row_that_cannot_be_written_never_fails_the_route_and_is_counted():
    def no_table(_ws):
        raise LookupError('WORKSPACES_TABLE')

    with patch.object(audit, 'metrics', MagicMock()) as metrics:
        audit.record_room_vote(operation=audit.OPEN_OPERATION, event=EVENT, target={'row_id': 'r1'},
                               workspace=WorkspaceScope(WS), table_of=no_table)
    metrics.add_metric.assert_called_once_with(name='WriteAuditFailures', unit='Count', value=1)

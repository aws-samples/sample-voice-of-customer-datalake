"""shared/write_audit.py ``record_scoped_write``: a room vote's audit row (8.00.00, TENETS.md D4), against moto.

The ballots API resolves a vote's scope itself and records the actor's kind alone (``kind_only``), never the
facilitator's sub.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws

from shared import write_audit as audit
from shared.delete_audit import actor_from_event
from shared.test.moto_tables import create_pk_sk_table

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
AT = '2026-12-27T10:00:00+00:00'
EVENT = {'requestContext': {'authorizer': {'claims': {'sub': 'sub-facilitator', 'cognito:groups': 'users'}}}}
OPEN_OPERATION = 'POST /voting-sessions'
CLOSE_OPERATION = 'POST /voting-sessions/<session_id>/close'


@pytest.fixture
def tables():
    with mock_aws():
        yield {'aggregates': create_pk_sk_table('aggregates'), 'workspaces': create_pk_sk_table('workspaces')}


def _rows(table: Any) -> list[dict[str, Any]]:
    return table.scan()['Items']


def test_a_workspaces_row_goes_to_its_own_audit_with_the_actors_kind_only(tables):
    def table_of(workspace: str | None) -> Any:
        return tables['aggregates'] if workspace is None else tables['workspaces']

    audit.record_scoped_write(operation=OPEN_OPERATION, target={'row_id': 'r1', 'project_id': 'p1'},
                              actor=actor_from_event(EVENT), status=200, workspace=WS, table_of=table_of,
                              kind_only=True)
    (row,) = _rows(tables['workspaces'])
    assert (row['pk'], row['scope'], row['actor'], row['target']) == (
        f'AUDIT#WS#{WS}', WS, {'kind': 'user'}, {'row_id': 'r1', 'project_id': 'p1'})
    assert 'sub-facilitator' not in str(row)
    assert _rows(tables['aggregates']) == []


def test_the_deployments_row_goes_to_the_write_audit_of_its_day():
    row = audit.write_row(operation=CLOSE_OPERATION, target={'row_id': 'r1'}, actor={'sub': 's', 'kind': 'admin'},
                          status=200, scope=audit.DEPLOYMENT_SCOPE, at=AT, version='8.0.0', kind_only=True)
    assert row['pk'] == 'AUDIT#write#2026-12-27'
    assert row['sk'].startswith(f'{AT}#')
    assert {k: v for k, v in row.items() if k not in ('pk', 'sk')} == {
        'kind': 'write', 'operation': 'POST /voting-sessions/<session_id>/close', 'target': {'row_id': 'r1'},
        'actor': {'kind': 'admin'}, 'version': '8.0.0', 'status': 200, 'scope': 'deployment', 'at': AT}


def test_an_empty_id_is_left_out_of_the_target(tables):
    audit.record_scoped_write(operation=CLOSE_OPERATION, target={'row_id': 'r1', 'project_id': None},
                              actor=actor_from_event(EVENT), status=200, workspace=None,
                              table_of=lambda _ws: tables['aggregates'], kind_only=True)
    (row,) = _rows(tables['aggregates'])
    assert (row['target'], row['scope']) == ({'row_id': 'r1'}, 'deployment')


def test_without_kind_only_the_row_keeps_the_sub_as_every_write_row_does():
    row = audit.write_row(operation=OPEN_OPERATION, target={}, actor={'sub': 's1', 'kind': 'user'}, status=200,
                          scope=audit.DEPLOYMENT_SCOPE, at=AT, version='8.0.0')
    assert row['actor'] == {'sub': 's1', 'kind': 'user'}


def test_a_row_that_cannot_be_written_never_fails_the_route_and_is_counted():
    def no_table(_ws):
        raise LookupError('WORKSPACES_TABLE')

    with patch.object(audit, 'metrics', MagicMock()) as metrics:
        audit.record_scoped_write(operation=OPEN_OPERATION, target={'row_id': 'r1'}, actor=actor_from_event(EVENT),
                                  status=200, workspace=WS, table_of=no_table, kind_only=True)
    metrics.add_metric.assert_called_once_with(name='WriteAuditFailures', unit='Count', value=1)

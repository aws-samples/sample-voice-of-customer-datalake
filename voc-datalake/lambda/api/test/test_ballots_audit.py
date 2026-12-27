"""A room vote opened or closed leaves one audit row (8.00.00; lambda/shared/write_audit.py ``record_scoped_write``,
TENETS.md D4): the deployment's in ``AUDIT#write#{day}`` of voc-aggregates, with the route, the row's and project's
ids and the actor's kind, never the facilitator's sub nor the session id (the QR's credential). A refused open or
close records nothing; an open that finds the row's vote already running records nothing either (it opened none)."""
from __future__ import annotations

import json
from typing import Any

from test_ballots_handler import OPEN_SESSION_ID, FakeAggregatesTable, _close, _create, open_session

ROW = 'row_p1_default'
#: The two routes as declared (ballots_handler.py OPEN_OPERATION / CLOSE_OPERATION; the handler is imported lazily).
OPEN_OPERATION = 'POST /voting-sessions'
CLOSE_OPERATION = 'POST /voting-sessions/<session_id>/close'


def _audit_rows(table: Any) -> list[dict[str, Any]]:
    return [item for (pk, _sk), item in table.items.items() if pk.startswith('AUDIT#write#')]


def test_an_opened_vote_leaves_one_row_naming_its_row_and_the_actors_kind_only(api_gateway_event, lambda_context):
    table = FakeAggregatesTable([])

    status, body = _create(table, api_gateway_event, lambda_context, body={'row_id': ROW})

    assert status == 200, body
    (row,) = _audit_rows(table)
    assert (row['kind'], row['operation'], row['target'], row['scope'], row['status']) == (
        'write', OPEN_OPERATION, {'row_id': ROW}, 'deployment', 200)
    assert row['actor'] == {'kind': 'admin'}
    assert row['pk'] == f"AUDIT#write#{row['at'][:10]}"
    written = json.dumps(row)
    assert 'facilitator-sub' not in written
    assert body['session']['session_id'] not in written


def test_a_closed_vote_leaves_one_row_without_the_session_id(api_gateway_event, lambda_context):
    table = FakeAggregatesTable([open_session(project_id='proj_1')])

    status, _ = _close(table, api_gateway_event, lambda_context)

    assert status == 200
    (row,) = _audit_rows(table)
    assert (row['operation'], row['target'], row['actor']) == (
        CLOSE_OPERATION, {'row_id': 'row_proj_20260817_default', 'project_id': 'proj_1'}, {'kind': 'admin'})
    assert OPEN_SESSION_ID not in json.dumps(row)
    assert 'test-user-id' not in json.dumps(row)  # the closing caller's sub


def test_a_refused_close_and_an_already_running_vote_record_nothing(api_gateway_event, lambda_context):
    table = FakeAggregatesTable([])
    assert _close(table, api_gateway_event, lambda_context)[0] == 404
    assert _audit_rows(table) == []

    assert _create(table, api_gateway_event, lambda_context, body={'row_id': ROW})[0] == 200
    again, body = _create(table, api_gateway_event, lambda_context, body={'row_id': ROW})
    assert (again, body.get('existing')) == (200, True)
    assert len(_audit_rows(table)) == 1

"""The board per workspace (8.00.00, W4): an agent's call acts on its run's rows in the workspace the run was started in
(its routing row), and a person's request the Agents API makes in one workspace never acts on another's run."""
from __future__ import annotations

import json
from typing import Any

import pytest

from engineering.board import api as api_module
from engineering.board.api import handler
from engineering.board.test.table import RUN, TABLE
from engineering.board.test.test_api import ACCOUNT, SPEC, Bus, _handler_env, _wired_handler, lambda_event
from engineering.test.run_routes import fresh_run_routes, put_route
from shared import engineering_run_scopes as run_scopes
from shared.engineering_scope import SCOPE_FIELD, current_scope

__all__ = ['fresh_run_routes']   # (the fixture, used by name)
pytestmark = pytest.mark.usefixtures('fresh_run_routes')

WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
WS_B = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'
COORDINATOR = f'arn:aws:sts::{ACCOUNT}:assumed-role/voc-eng-coordinator-123456789012-us-east-1/{RUN}.0'


@pytest.fixture
def bus() -> Bus:
    return Bus()


def _move_run_to(client: Any, ws: str) -> None:
    """RUN as a start in ``ws`` leaves it: META under the workspace's keys (none under the deployment's), its routing
    row."""
    client.delete_item(TableName=TABLE, Key={'pk': {'S': f'WS#default#RUN#{RUN}'}, 'sk': {'S': 'META'}})
    client.put_item(TableName=TABLE, Item={'pk': {'S': f'WS#{ws}#RUN#{RUN}'}, 'sk': {'S': 'META'},
                                           'max_tasks': {'N': '10'}})
    put_route(client, RUN, ws)


def _tasks(client: Any, ws: str) -> list[str]:
    items = client.query(TableName=TABLE, KeyConditionExpression='pk = :pk AND begins_with(sk, :task)',
                         ExpressionAttributeValues={':pk': {'S': f'WS#{ws}#RUN#{RUN}'}, ':task': {'S': 'TASK#'}})
    return [item['sk']['S'] for item in items['Items']]


def test_an_agents_post_lands_in_its_runs_own_workspace(bus: Bus, monkeypatch: pytest.MonkeyPatch) -> None:
    context = _handler_env(monkeypatch)
    with _wired_handler(bus) as client:
        _move_run_to(client, WS_A)
        answer = handler(lambda_event(COORDINATOR, {'op': 'post', 'role': 'fixer', 'title': 'Fix', 'spec': SPEC}),
                         context)
        assert answer['statusCode'] == 200
        assert (len(_tasks(client, WS_A)), _tasks(client, WS_B), _tasks(client, 'default')) == (1, [], [])
    # Its event names the run's workspace (the bus router checks it against the routing row).
    [event] = [entry for entry in bus.entries if entry['DetailType'] == 'task.posted']
    assert json.loads(event['Detail'])['ws'] == WS_A


def test_the_deployments_run_is_served_as_before(bus: Bus, monkeypatch: pytest.MonkeyPatch) -> None:
    context = _handler_env(monkeypatch)
    with _wired_handler(bus) as client:
        answer = handler(lambda_event(COORDINATOR, {'op': 'post', 'role': 'fixer', 'title': 'Fix', 'spec': SPEC}),
                         context)
        assert (answer['statusCode'], len(_tasks(client, 'default'))) == (200, 1)


def test_a_routing_row_that_cannot_be_read_answers_503_and_writes_nothing(bus: Bus,
                                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    context = _handler_env(monkeypatch)
    with _wired_handler(bus) as client:
        client.put_item(TableName=TABLE, Item={**{k: {'S': v} for k, v in run_scopes.route_key(RUN).items()},
                                               'scope': {'S': 'not-a-scope'}})
        answer = handler(lambda_event(COORDINATOR, {'op': 'post', 'role': 'fixer', 'title': 'Fix', 'spec': SPEC}),
                         context)
        assert (answer['statusCode'], _tasks(client, 'default')) == (503, [])


def test_a_persons_request_from_another_workspace_is_refused_as_no_such_run(bus: Bus,
                                                                           monkeypatch: pytest.MonkeyPatch) -> None:
    _handler_env(monkeypatch)
    seen: list[str] = []

    def recorded(*_args: object) -> dict[str, str]:
        seen.append(current_scope())
        return {'status': 'ok'}

    monkeypatch.setattr(api_module, 'person_request', recorded)
    person = {'op': 'go', 'run_id': RUN, 'subject': 'sub-1', 'body': {}}
    with _wired_handler(bus) as client:
        _move_run_to(client, WS_A)
        refused = handler({'person': person, SCOPE_FIELD: WS_B}, None)
        assert (refused['status'], refused['kind'], seen) == ('refused', 'not_found', [])
        assert handler({'person': person, SCOPE_FIELD: WS_A}, None) == {'status': 'ok'}
        # A request naming no scope is the deployment's own: never a workspace's run (the PR #606 review, D8).
        unnamed = handler({'person': person}, None)
        assert (unnamed['status'], unnamed['kind']) == ('refused', 'not_found')
        malformed = handler({'person': person, SCOPE_FIELD: 'ws_*'}, None)
        assert (malformed['status'], malformed['kind']) == ('refused', 'not_found')
    assert seen == [WS_A]

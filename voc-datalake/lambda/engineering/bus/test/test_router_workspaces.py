"""The inbox router per workspace (8.00.00, W4): a message lands in its run's own workspace's conversation, and one
naming another workspace than its run's is dropped before anything is written there."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from engineering.board.test.table import TABLE, engineering_table
from engineering.bus.router import OTHER_WORKSPACE, Router
from engineering.bus.schema import Message
from engineering.bus.test.messages import RUN, message
from engineering.conversation.store import ConversationStore
from shared import engineering_run_scopes as run_scopes

WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
WS_B = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'


@pytest.fixture
def client() -> Iterator[Any]:
    run_scopes._cache.clear()  # the warm container's routing rows: a fresh start
    with engineering_table(run_id=RUN) as dynamo:   # (the deployment's run RUN, its META under WS#default)
        yield dynamo
    run_scopes._cache.clear()  # the warm container's routing rows: a fresh start


def _meta_in(client: Any, run_id: str, ws: str) -> None:
    client.put_item(TableName=TABLE, Item={'pk': {'S': f'WS#{ws}#RUN#{run_id}'}, 'sk': {'S': 'META'},
                                           'max_tasks': {'N': '10'}})


def _start_in(client: Any, run_id: str, ws: str) -> None:
    """A workspace's run as its start leaves it: META under the workspace's keys, and its routing row."""
    _meta_in(client, run_id, ws)
    client.put_item(TableName=TABLE, Item={name: {'S': value}
                                           for name, value in run_scopes.route_item(run_id, ws, 'at').items()})


def _router(client: Any, delivered: list[Message]) -> Router:
    return Router(ConversationStore(client, TABLE), deliver=lambda m, _seq: delivered.append(m),
                  scope_of=lambda run_id: run_scopes.scope_of_run(client, TABLE, run_id))


def _from(ws: str, run_id: str) -> tuple[str, dict[str, Any]]:
    """An agent's message of run ``run_id`` saying it is in ``ws``, from its own source (the bus pins it)."""
    detail = message(ws=ws, run_id=run_id, refs={'s3': [f'ws/{ws}/runs/{run_id}/fixer-1/commits/abc1234/q.jsonl']})
    return f'voc.engineering/agent/fixer/{ws}/{run_id}/fixer-1', detail


def _rows(client: Any, ws: str, run_id: str) -> list[str]:
    items = client.query(TableName=TABLE, KeyConditionExpression='pk = :pk',
                         ExpressionAttributeValues={':pk': {'S': f'WS#{ws}#RUN#{run_id}'}})['Items']
    return sorted(item['sk']['S'] for item in items if item['sk']['S'] != 'META')


def test_a_workspace_runs_message_is_written_in_that_workspaces_conversation(client: Any):
    _start_in(client, 'run-a', WS_A)
    delivered: list[Message] = []
    source, detail = _from(WS_A, 'run-a')
    routed = _router(client, delivered).route_event(source, detail, detail_type=detail['type'])
    assert (routed.status, [m.ws for m in delivered]) == ('routed', [WS_A])
    assert _rows(client, WS_A, 'run-a') != []
    assert (_rows(client, WS_B, 'run-a'), _rows(client, 'default', 'run-a')) == ([], [])


def test_a_message_naming_another_workspace_than_its_runs_is_dropped_and_written_nowhere(client: Any):
    _start_in(client, 'run-a', WS_A)
    _meta_in(client, 'run-a', WS_B)   # (even with a META there: the routing row says the run is A's)
    delivered: list[Message] = []
    source, detail = _from(WS_B, 'run-a')
    routed = _router(client, delivered).route_event(source, detail, detail_type=detail['type'])
    assert (routed.status, routed.reason, delivered) == ('dropped', OTHER_WORKSPACE, [])
    assert (_rows(client, WS_A, 'run-a'), _rows(client, WS_B, 'run-a')) == ([], [])


def test_the_deployments_run_is_routed_as_before_and_never_into_a_workspace(client: Any):
    delivered: list[Message] = []
    router = _router(client, delivered)
    source, detail = _from('default', RUN)
    assert router.route_event(source, detail, detail_type=detail['type']).status == 'routed'
    assert _rows(client, 'default', RUN) != []
    source, detail = _from(WS_A, RUN)
    assert router.route_event(source, detail, detail_type=detail['type']).reason == OTHER_WORKSPACE
    assert _rows(client, WS_A, RUN) == []

"""The engineering writers' fence at the board API and the broker (8.00.00, W7d; engineering/workspace_fence.py,
engineering/freeze.py ``write_refusal``): a workspace scope's writes answer 409 ``workspace_not_active`` once its
``META`` is no longer ``active``, a status that cannot be read the retryable 503, and the deployment's literal scope is
never read for it."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from engineering import workspace_fence
from engineering.connectors import handler as broker_handler
from engineering.connectors.identity import Caller
from engineering.freeze import write_refusal

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
#: A run id (a ULID): the broker reads an agent's run's workspace by it.
RUN = '01JD0000000000000000000001'


@pytest.fixture
def ws_closed(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    read: list[str] = []

    def status(ws: str) -> bool:
        read.append(ws)
        return ws != WS
    monkeypatch.setattr(workspace_fence, 'STATUS', status)
    return read


def _body(answer: dict[str, Any] | None) -> tuple[int, str] | None:
    return None if answer is None else (answer['statusCode'], json.loads(answer['body'])['code'])


def test_a_closed_workspaces_write_is_refused_and_another_goes_on(ws_closed):
    assert (_body(write_refusal(WS)), write_refusal(OTHER), ws_closed) == (
        (409, workspace_fence.NOT_ACTIVE_CODE), None, [WS, OTHER])


def test_the_deployments_literal_scope_reads_no_status(ws_closed):
    assert (write_refusal('default'), ws_closed) == (None, [])


def test_a_status_that_cannot_be_read_refuses_retryably(monkeypatch):
    def unreadable(_ws: str) -> bool:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    monkeypatch.setattr(workspace_fence, 'STATUS', unreadable)
    answer = write_refusal(WS)
    assert (_body(answer), (answer or {}).get('headers', {}).get('Retry-After')) == (
        (503, 'workspace_status_unreadable'), '60')


@pytest.mark.parametrize('operation', sorted(broker_handler.WRITING_OPERATIONS))
def test_an_agents_write_is_fenced_by_its_runs_own_workspace_not_the_brokers_process_scope(operation, ws_closed):
    """(8.00.00 review, engineering-07) The broker runs in the deployment's scope; the run's workspace comes from its
    routing row (``scope_of``). Its write is refused once that workspace is deleting, and another run's is not."""
    def answer_in(run_scope: str) -> tuple[str | None, int, object, list[Any]]:
        broker = MagicMock()
        named, answer = broker_handler._answer({'body': json.dumps({'operation': operation, 'args': {}})},
                                               Caller('fixer', RUN, 1), broker, scope_of=lambda _run: run_scope)
        return named, answer['statusCode'], json.loads(answer['body']).get('code'), broker.method_calls

    assert answer_in(WS) == (operation, 409, workspace_fence.NOT_ACTIVE_CODE, [])
    assert answer_in(OTHER)[2] != workspace_fence.NOT_ACTIVE_CODE
    assert ws_closed == [WS, OTHER]

@pytest.mark.parametrize(('stored', 'open_'), [({'status': 'active'}, True), ({'status': 'deleting'}, False),
                                              (None, False)], ids=['active', 'deleting', 'no-meta'])
def test_the_status_is_the_workspaces_meta_and_a_missing_one_closes_it(stored: Any, open_: bool) -> None:
    """The real read (``_active``): the META's status through ws_repo.py ``workspace_is_active``, cached per container."""
    table = MagicMock()
    table.get_item.return_value = {'Item': {'pk': f'WS#{WS}', 'sk': 'META', **stored}} if stored else {}
    with patch.object(workspace_fence, 'get_workspaces_table', return_value=table), \
            patch.object(workspace_fence, '_CACHE', workspace_fence.WorkspaceStatusCache()):
        assert workspace_fence._active(WS) is open_


def test_a_container_told_no_workspaces_table_cannot_tell_and_raises() -> None:
    with patch.object(workspace_fence, 'get_workspaces_table', return_value=None), pytest.raises(RuntimeError):
        workspace_fence._active(WS)

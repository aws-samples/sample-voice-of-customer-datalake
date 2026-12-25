"""The broker per workspace (8.00.00, W4): an agent's call acts in its run's own workspace (its routing row), never one
the request names; voc-engineering-start's in the scope its body names; the runtime's reactions read in its run's."""
from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import pytest

from engineering.connectors import handler
from engineering.connectors.broker import Broker
from engineering.connectors.identity import HEAD, REACTIONS, READ
from engineering.connectors.test.fakes import ACCOUNT, OTHER_RUN, PATTERN, RUN, connector, role_arn, url_event
from shared.engineering_scope import SCOPE_FIELD, current_scope

WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
WS_B = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'
#: RUN is A's, OTHER_RUN the deployment's (no routing row).
SCOPES = {RUN: WS_A, OTHER_RUN: 'default'}
START, RUNTIME = ('StartRole', 'voc-engineering-start'), ('RuntimeRole', 'voc-engineering-runtime')


@pytest.fixture(autouse=True)
def _recording(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each operation answers the scope it ran in (the stores it would read key their rows by it)."""
    for operation in (READ, HEAD, REACTIONS):
        monkeypatch.setitem(handler._OPERATIONS, operation, lambda *_args: {'scope': current_scope()})


def _ask(user_arn: str, operation: str, args: Mapping[str, object], **extra: object) -> tuple[int, dict[str, Any]]:
    event = url_event(user_arn, {'operation': operation, 'args': dict(args), **extra})
    response = handler.handle(event, PATTERN, ACCOUNT, Broker(connector()), runtime=RUNTIME, start=START,
                              scope_of=SCOPES.__getitem__)
    return response['statusCode'], json.loads(response['body'])


def _lambda_arn(role_and_function: tuple[str, str]) -> str:
    return f'arn:aws:sts::{ACCOUNT}:assumed-role/{role_and_function[0]}/{role_and_function[1]}'


def test_an_agents_call_acts_in_its_runs_own_workspace():
    assert _ask(role_arn('fixer'), READ, {}) == (200, {'result': {'scope': WS_A}})
    assert _ask(role_arn('fixer', session=f'{OTHER_RUN}.1'), READ, {}) == (200, {'result': {'scope': 'default'}})


def test_an_agent_naming_a_workspace_is_refused_before_anything_is_read():
    for named in (WS_A, WS_B):
        status, body = _ask(role_arn('fixer'), READ, {}, **{SCOPE_FIELD: named})
        assert (status, body['error']) == (400, 'An agent names no workspace: its run says which.')


def test_the_starts_call_acts_in_the_scope_its_body_names_else_the_deployments():
    assert _ask(_lambda_arn(START), HEAD, {}, **{SCOPE_FIELD: WS_B}) == (200, {'result': {'scope': WS_B}})
    assert _ask(_lambda_arn(START), HEAD, {}) == (200, {'result': {'scope': 'default'}})
    assert _ask(_lambda_arn(START), HEAD, {}, **{SCOPE_FIELD: 'WS#x'})[0] == 400


def test_the_runtimes_reactions_read_acts_in_its_runs_workspace_and_no_other():
    assert _ask(_lambda_arn(RUNTIME), REACTIONS, {'run_id': RUN}) == (200, {'result': {'scope': WS_A}})
    assert _ask(_lambda_arn(RUNTIME), REACTIONS, {'run_id': RUN}, **{SCOPE_FIELD: WS_A})[0] == 200
    status, body = _ask(_lambda_arn(RUNTIME), REACTIONS, {'run_id': RUN}, **{SCOPE_FIELD: WS_B})
    assert (status, body['error']) == (400, 'The run is not in the workspace the request names.')


def test_a_body_with_any_other_key_is_still_refused():
    assert _ask(role_arn('fixer'), READ, {}, other='x')[0] == 400


def test_a_routing_row_that_cannot_be_read_answers_503():
    from shared.engineering_run_scopes import RunScopeError

    def unreadable(_run_id: str) -> str:
        raise RunScopeError('off its shape')

    response = handler.handle(url_event(role_arn('fixer'), {'operation': READ, 'args': {}}), PATTERN, ACCOUNT,
                              Broker(connector()), scope_of=unreadable)
    assert response['statusCode'] == 503

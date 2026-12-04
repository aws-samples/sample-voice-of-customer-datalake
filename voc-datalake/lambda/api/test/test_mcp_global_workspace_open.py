"""api/mcp_global_handler.py: a workspace MCP credential acts only while its workspace is active (3h-S9; the
migration's precondition 2, docs/multi-workspace.md).

A token or grant made inside a workspace records it (shared/mcp_global_tokens.py ``WORKSPACE_ATTRIBUTE``), and its
calls act there. While that workspace is not active (it is being moved into ``default``, or it was deleted), its call
is refused before any domain route is called: ``WORKSPACE_NOT_OPEN``, audited as denied, and the reason logged with
the token, never the workspace's id in the answer. A pinned credential's pin is read nowhere then. A deployment
credential reads nothing for it. A failed status read is the call's failure (audited as failed), never a pass.
"""
from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

import mcp_global_handler as h
from shared import mcp_global_prompts as mpp
from shared import mcp_global_tokens as gt
from shared.mcp_delegate import DelegationUnavailable
from shared.mcp_global_tools import TOOLS
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace_ids import ACTIVE, ws_key

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PIN = 'proj_20261127090000_0000000a'
TOOL = next(tool for tool in TOOLS if tool.name == 'feedback_get_catalogue')


def _row(**extra: Any) -> dict:
    return {'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.token_sk('tok_0123456789abcdef'), 'token_id': 'tok_0123456789abcdef',
            'scope': gt.SCOPE_READ, 'created_by': 'sub-maker', **extra}


def _call() -> h.ToolCall:
    return h.ToolCall(TOOL, {}, PIN)


@dataclass
class Workspaces:
    table: Any
    #: The keys of every GetItem the status check made.
    reads: list[dict]


@pytest.fixture
def workspaces(monkeypatch) -> Iterator[Workspaces]:
    """voc-workspaces, its GetItems counted, and a fresh status check for each test (no warm container's cache)."""
    with mock_aws():
        table = create_pk_sk_table('voc-workspaces-open-test')
        reads: list[dict] = []
        real = table.get_item

        def counted(**kwargs: Any) -> Any:
            reads.append(kwargs['Key'])
            return real(**kwargs)

        monkeypatch.setattr(table, 'get_item', counted)
        monkeypatch.setattr(h, 'get_workspaces_table', lambda: table)
        monkeypatch.setattr(h, '_workspace_status', None)
        yield Workspaces(table, reads)


def _fault(**_kwargs: Any) -> Any:
    raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'try again'}}, 'GetItem')


def _status(table: Any, status: str | None) -> None:
    if status is not None:
        table.put_item(Item={'pk': ws_key(WS), 'sk': 'META', 'status': status})


@pytest.mark.parametrize('status', ['deleting', 'migrating', None], ids=['deleting', 'migrating', 'no-meta'])
@pytest.mark.parametrize('pin', [PIN, None], ids=['pinned', 'unpinned'])
def test_a_workspace_credentials_call_is_refused_while_its_workspace_is_not_active(workspaces, status, pin, caplog):
    _status(workspaces.table, status)
    with caplog.at_level(logging.WARNING), pytest.raises(h.ToolDenied) as refused:
        h._check_allowed(h.ToolCall(TOOL, {}, pin), _row(project_id=pin, **{gt.WORKSPACE_ATTRIBUTE: WS}))
    assert str(refused.value) == h.WORKSPACE_NOT_OPEN
    # The answer names neither the workspace nor the project; the log says why, with the token.
    assert WS not in str(refused.value)
    assert PIN not in str(refused.value)
    logged = [record for record in caplog.records if getattr(record, 'reason', None) == 'workspace_not_active']
    assert [(record.levelno, record.token_id) for record in logged] == [(logging.WARNING, 'tok_0123456789abcdef')]


def test_a_workspace_credentials_call_goes_on_while_its_workspace_is_active(workspaces):
    _status(workspaces.table, ACTIVE)
    h._check_allowed(_call(), _row(project_id=PIN, **{gt.WORKSPACE_ATTRIBUTE: WS}))
    assert workspaces.reads == [{'pk': ws_key(WS), 'sk': 'META'}]


@pytest.mark.parametrize('row', [_row(project_id=PIN), _row()], ids=['deployment-token-with-a-pin', 'deployment-token'])
def test_a_deployment_credential_reads_nothing_for_it(workspaces, row):
    h._check_allowed(h.ToolCall(TOOL, {}, None), row)
    assert workspaces.reads == []


def test_a_blank_stored_workspace_is_never_open_and_reads_nothing(workspaces):
    # token_workspace answers a blank one as UNUSABLE_WORKSPACE, not a workspace id: refused, no read.
    with pytest.raises(h.ToolDenied):
        h._check_allowed(_call(), _row(project_id=PIN, **{gt.WORKSPACE_ATTRIBUTE: ' '}))
    assert workspaces.reads == []


def test_a_failed_status_read_fails_the_call_and_is_never_a_pass(workspaces, monkeypatch):
    monkeypatch.setattr(workspaces.table, 'get_item', _fault)
    with pytest.raises(DelegationUnavailable):
        h._check_allowed(_call(), _row(project_id=PIN, **{gt.WORKSPACE_ATTRIBUTE: WS}))


def _body(response: dict) -> dict:
    return json.loads(response['body'])


def test_a_failed_status_read_is_audited_as_failed_and_answered_as_an_internal_error(workspaces, monkeypatch):
    """Through ``tools/call``: the fault is the call's failure, never a pass and never a raw Lambda error."""
    audits: list[dict] = []
    monkeypatch.setattr(workspaces.table, 'get_item', _fault)
    monkeypatch.setattr(h, '_audit', lambda _row, **kwargs: audits.append(kwargs))
    monkeypatch.setattr(h, '_call_route', lambda *_args: pytest.fail('no route is called'))
    response = h._tools_call(7, {'name': TOOL.name, 'arguments': {}},
                             _row(project_id=PIN, **{gt.WORKSPACE_ATTRIBUTE: WS}))
    assert _body(response)['error']['code'] == h.JSONRPC_INTERNAL_ERROR
    assert [audit['outcome'] for audit in audits] == [gt.OUTCOME_FAILED]


@pytest.mark.parametrize('method', mpp.METHODS)
def test_prompts_and_resources_are_refused_before_any_route_while_the_workspace_is_not_active(workspaces, monkeypatch,
                                                                                            method, caplog):
    _status(workspaces.table, 'deleting')
    monkeypatch.setattr(h, '_call_route', lambda *_args: pytest.fail('no route is called'))
    with caplog.at_level(logging.WARNING):
        response = h._catalogue(3, {}, _row(**{gt.WORKSPACE_ATTRIBUTE: WS}), method=method)
    assert _body(response)['error'] == {'code': h.JSONRPC_INVALID_REQUEST, 'message': h.WORKSPACE_NOT_OPEN}
    assert [getattr(record, 'tool', None) for record in caplog.records
            if getattr(record, 'reason', None) == 'workspace_not_active'] == [method]


def test_a_failed_status_read_fails_a_prompts_or_resources_call(workspaces, monkeypatch):
    monkeypatch.setattr(workspaces.table, 'get_item', _fault)
    response = h._catalogue(3, {}, _row(**{gt.WORKSPACE_ATTRIBUTE: WS}), method=mpp.METHODS[0])
    assert _body(response)['error']['code'] == h.JSONRPC_INTERNAL_ERROR


def test_the_status_is_read_once_per_workspace_in_a_warm_container(workspaces):
    _status(workspaces.table, ACTIVE)
    for _ in range(3):
        h._check_allowed(_call(), _row(project_id=PIN, **{gt.WORKSPACE_ATTRIBUTE: WS}))
    assert workspaces.reads == [{'pk': ws_key(WS), 'sk': 'META'}]

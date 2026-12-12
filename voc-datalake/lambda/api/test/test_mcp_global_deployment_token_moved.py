"""A global MCP token made outside any workspace after the move into default (the route split, slice D; the owner's
question 13, 2026-12-10 23:23): what it would read are the deployment's old keys, no longer current, so every call
and catalogue read is refused, saying how to make a new token in default. The move is read from the cut-over's mark
alone (the role's grant is the mark read only), kept 30 s while not moved and for the container's life once moved; a
failed read is an internal error, never let through. A workspace token never reads the mark."""
from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from typing import Any

import pytest
from botocore.exceptions import ClientError
from mcp_counted_workspaces import counted_workspaces, token_row

import mcp_global_handler as h
from shared import mcp_global_tokens as gt
from shared.mcp_delegate import DelegationUnavailable
from shared.mcp_global_tools import TOOLS
from shared.workspace_ids import ACTIVE, ws_key

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
TOOL = next(tool for tool in TOOLS if tool.name == 'feedback_get_catalogue')
MARK = {'pk': 'MIGRATION#mark', 'sk': 'mark'}


class Workspaces:
    """voc-workspaces in moto, its GetItems' keys counted."""

    def __init__(self, table: Any, reads: list[dict]) -> None:
        self.table, self.reads = table, reads

    def mark(self, **attributes: Any) -> None:
        self.table.put_item(Item={**MARK, **attributes})


@pytest.fixture
def workspaces(monkeypatch) -> Iterator[Workspaces]:
    with counted_workspaces(monkeypatch, 'voc-workspaces-moved-test') as (table, reads):
        yield Workspaces(table, reads)


def test_before_the_move_a_deployment_tokens_call_goes_on_reading_the_mark_once_in_30_seconds(workspaces, monkeypatch):
    clock = {'now': 1_000.0}
    monkeypatch.setattr(h.time, 'time', lambda: clock['now'])
    h._check_allowed(h.ToolCall(TOOL, {}, None), token_row())
    clock['now'] += h.MOVE_CACHE_SECONDS - 1
    h._check_allowed(h.ToolCall(TOOL, {}, None), token_row())
    clock['now'] += 1
    h._check_allowed(h.ToolCall(TOOL, {}, None), token_row())
    assert workspaces.reads == [MARK, MARK]


@pytest.mark.parametrize('mark', [{'migrated_to': WS}, {}], ids=['a mark naming default', 'a malformed mark'])
def test_after_the_move_a_deployment_tokens_call_is_refused_saying_how_to_make_one_in_default(workspaces, caplog, mark):
    workspaces.mark(**mark)
    with caplog.at_level(logging.WARNING), pytest.raises(h.ToolDenied) as refused:
        h._check_allowed(h.ToolCall(TOOL, {}, None), token_row())
    assert str(refused.value) == h.REFUSED_AFTER_THE_MOVE
    logged = [record for record in caplog.records if getattr(record, 'reason', None) == 'deployment_token_moved']
    assert [(record.token_id, record.tool) for record in logged] == [('tok_0123456789abcdef', TOOL.name)]


def test_the_refusal_says_what_works_instead():
    assert h.REFUSED_AFTER_THE_MOVE == (
        'This token was made outside any workspace, and this deployment has moved into its default workspace, so what '
        'the token would read is no longer current. Open the default workspace, then Connect, MCP & skills (/connect), '
        'and make a new token there.')


def test_the_move_is_kept_for_the_containers_life(workspaces, monkeypatch):
    clock = {'now': 1_000.0}
    monkeypatch.setattr(h.time, 'time', lambda: clock['now'])
    workspaces.mark(migrated_to=WS)
    for _ in range(2):
        with pytest.raises(h.ToolDenied):
            h._check_allowed(h.ToolCall(TOOL, {}, None), token_row())
        clock['now'] += 10 * h.MOVE_CACHE_SECONDS
    assert workspaces.reads == [MARK]


def test_a_catalogue_read_of_a_deployment_token_is_refused_after_the_move(workspaces):
    workspaces.mark(migrated_to=WS)
    body = json.loads(h._catalogue(7, {}, token_row(), method='prompts/list')['body'])
    assert ('result' in body, body['error']['message']) == (False, h.REFUSED_AFTER_THE_MOVE)


def test_a_workspace_token_never_reads_the_mark(workspaces):
    workspaces.mark(migrated_to=WS)
    workspaces.table.put_item(Item={'pk': ws_key(WS), 'sk': 'META', 'status': ACTIVE})
    h._check_allowed(h.ToolCall(TOOL, {}, None), token_row(**{gt.WORKSPACE_ATTRIBUTE: WS}))
    assert workspaces.reads == [{'pk': ws_key(WS), 'sk': 'META'}]


def test_a_failed_mark_read_is_never_let_through_and_never_kept(workspaces, monkeypatch):
    def fault(**_kwargs: Any) -> Any:
        raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'GetItem')

    monkeypatch.setattr(workspaces.table, 'get_item', fault)
    for _ in range(2):
        with pytest.raises(DelegationUnavailable):
            h._check_allowed(h.ToolCall(TOOL, {}, None), token_row())
    assert h._moved == {'value': False, 'at': None}


def test_a_token_made_inside_a_workspace_is_told_what_holds_for_agent_runs():
    assert h.REFUSED_INSIDE_A_WORKSPACE.format(tool='agents_run') == (
        'agents_run is not available to a token made inside a workspace: agent runs are not open in a workspace yet, '
        'so no token can start one there')


def test_the_mark_is_read_again_when_the_clock_goes_back(workspaces, monkeypatch):
    """As the freeze readers (shared/deployment_freeze.py, the stream's copy): a clock that went back since the read
    leaves the answer untrusted."""
    clock = {'now': 1_000.0}
    monkeypatch.setattr(h.time, 'time', lambda: clock['now'])
    h._check_allowed(h.ToolCall(TOOL, {}, None), token_row())
    clock['now'] -= 1
    h._check_allowed(h.ToolCall(TOOL, {}, None), token_row())
    assert workspaces.reads == [MARK, MARK]

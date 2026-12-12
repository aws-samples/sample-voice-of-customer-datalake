"""A global MCP token made outside any workspace against the move into default (the route split, slice D; the
owner's question 13, 2026-12-10 23:23). The move is read as the Python APIs read it (shared/deployment_freeze.py
``FREEZE``, its rules pinned by lambda/shared/test/test_deployment_freeze.py): under M3's hold (the freeze with the
cut-over's mark) every call and catalogue read answers the retryable ``deployment_moving``, since default cannot
mint the token's replacement yet; once moved (a mark and no freeze) each is refused, saying how to make a new token in
default, since what it would read are the deployment's old keys. A failed read is an internal error, never let
through; a workspace token reads none of it."""
from __future__ import annotations

import json
import logging
from typing import Any

import pytest
from mcp_counted_workspaces import token_row

import mcp_global_handler as h
from shared import deployment_freeze
from shared import mcp_global_tokens as gt
from shared.mcp_delegate import DelegationUnavailable
from shared.mcp_global_tools import TOOLS
from shared.migration_mark import MalformedMark
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import Clock, Reads, cache_over

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
TOOL = next(tool for tool in TOOLS if tool.name == 'feedback_get_catalogue')
#: ``freeze(*answers, mark=..., guard=..., clock=...)``: shared/test/freeze_fixtures.py's cache over those answers.
freeze = freeze_fixtures.freeze


def _check(row: dict | None = None) -> None:
    h._check_allowed(h.ToolCall(TOOL, {}, None), token_row() if row is None else row)


def _catalogue_body(method: str = 'prompts/list') -> tuple[int, dict]:
    answer = h._catalogue(7, {}, token_row(), method=method)
    return answer['statusCode'], json.loads(answer['body'])


def test_before_the_move_a_deployment_tokens_call_goes_on(freeze):
    reads = freeze(False, mark=None)
    _check()
    assert reads.marks is not None
    assert (reads.count, reads.marks.count) == (1, 1)


@pytest.mark.parametrize('mark', [WS, MalformedMark('names no workspace')], ids=['a mark naming default',
                                                                                  'a malformed mark'])
def test_after_the_move_a_deployment_tokens_call_is_refused_saying_how_to_make_one_in_default(freeze, caplog, mark):
    freeze(False, mark=mark)
    with caplog.at_level(logging.WARNING), pytest.raises(h.ToolDenied) as refused:
        _check()
    assert str(refused.value) == h.REFUSED_AFTER_THE_MOVE
    logged = [record for record in caplog.records if getattr(record, 'reason', None) == 'deployment_token_moved']
    assert [(record.token_id, record.tool) for record in logged] == [('tok_0123456789abcdef', TOOL.name)]


def test_the_refusal_says_what_works_instead():
    assert h.REFUSED_AFTER_THE_MOVE == (
        'This token was made outside any workspace, and this deployment has moved into its default workspace, so what '
        'the token would read is no longer current. Open the default workspace, then Connect, MCP & skills (/connect), '
        'and make a new token there.')


def test_under_m3s_hold_a_deployment_tokens_call_answers_the_retryable_freeze(freeze):
    freeze(True, mark=WS)
    with pytest.raises(h.DeploymentMovingRoute) as moving:
        _check()
    assert (moving.value.message, moving.value.retry_after) == (deployment_freeze.DEPLOYMENT_MOVING_MESSAGE,
                                                                deployment_freeze.DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS)


def test_under_m3s_hold_a_catalogue_read_answers_503_with_retry_after(freeze):
    freeze(True, mark=WS)
    answer = h._catalogue(7, {}, token_row(), method='prompts/list')
    body = json.loads(answer['body'])
    assert (answer['statusCode'], body['error']['code'], body['error']['data']) == (
        503, h.MCP_DEPLOYMENT_MOVING, {'code': 'deployment_moving', 'retry_after': 60})
    assert answer['headers']['Retry-After'] == '60'


def test_under_the_freeze_before_the_mark_a_deployment_tokens_call_goes_on(freeze):
    """The freeze with no mark yet: the token still reads the deployment's current keys (a write meets its domain
    route's own freeze refusal), its call let through, the freeze row, the mark and the guard each read once."""
    reads = freeze(True, mark=None)
    try:
        _check()
    except (h.DeploymentMovingRoute, h.ToolDenied) as refused:
        pytest.fail(f'refused under the freeze with no mark: {refused}')
    assert reads.marks is not None
    assert reads.guards is not None
    assert (reads.count, reads.marks.count, reads.guards.count) == (1, 1, 1)


def test_a_catalogue_read_of_a_deployment_token_is_refused_after_the_move(freeze):
    freeze(False, mark=WS)
    status, body = _catalogue_body()
    assert (status, 'result' in body, body['error']['message']) == (200, False, h.REFUSED_AFTER_THE_MOVE)


def test_a_rollback_under_the_freeze_leaves_no_container_holding_the_move(monkeypatch):
    """M4's rollback clears the mark and lifts the freeze: a container that saw only the hold is not refusing after
    it, with no recycle (the move is seen only with no freeze)."""
    clock = Clock()
    reads, marks = Reads(True, False), Reads(WS, None)
    monkeypatch.setattr(deployment_freeze, 'FREEZE', cache_over(reads, marks, clock))
    with pytest.raises(h.DeploymentMovingRoute):
        _check()
    clock.now += deployment_freeze.CACHE_SECONDS
    _check()
    assert (reads.count, marks.count) == (2, 2)


def test_a_workspace_token_never_reads_the_freeze_or_the_mark(freeze, monkeypatch):
    reads = freeze(True, mark=WS)
    monkeypatch.setattr(h, '_workspace_open', lambda _row: True)
    _check(token_row(**{gt.WORKSPACE_ATTRIBUTE: WS}))
    assert reads.marks is not None
    assert (reads.count, reads.marks.count) == (0, 0)


@pytest.mark.parametrize(('frozen', 'mark'), [(RuntimeError('throttled'), None), (False, RuntimeError('throttled')),
                                              (True, RuntimeError('throttled'))],
                         ids=['the freeze row', 'the mark with no freeze', 'the mark under the freeze'])
def test_a_failed_read_is_never_let_through_and_never_kept(freeze, frozen: Any, mark: Any):
    reads = freeze(frozen, mark=mark)
    for _ in range(2):
        with pytest.raises(DelegationUnavailable):
            _check()
    assert reads.count == 2


def test_a_token_made_inside_a_workspace_is_told_what_holds_for_agent_runs():
    assert h.REFUSED_INSIDE_A_WORKSPACE.format(tool='agents_run') == (
        'agents_run is not available to a token made inside a workspace: agent runs are not open in a workspace yet, '
        'so no token can start one there')

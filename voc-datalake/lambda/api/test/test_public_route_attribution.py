"""The entry points that find their workspace from a stored row are attributed to it (8.00.00, G8; TENETS.md D8).

A global MCP credential acts in the workspace its own stored row names (never the request's); a public form in the
workspace its lookup row routes it to; a room vote's public page and ballot in its routing row's; a review link's
reviewer in the link's routing row's. From that point on, every line of the shared logger (and every Bedrock call) of
the request is that workspace's (shared/usage_meter.py ``attribute``), or the deployment's when the row names none, so
the deployment's System logs hold a workspace's lines back. A row that routes nowhere attributes nothing (the line
stays UNATTRIBUTED, never a guessed workspace). The webhook delivery's case is beside the plugin tests
(plugins/_shared/test/test_tick_and_webhook_attribution.py); the call sites are pinned in shared/test/test_usage_meter.py
``ATTRIBUTING_FUNCTIONS``.
"""
from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from mcp_counted_workspaces import token_row

import ballots_handler as bh
import feedback_form_handler as fh
import mcp_global_handler as h
from shared import document_review_routes as drr
from shared import mcp_global_tokens as gt
from shared import usage_meter
from shared.usage_meter import DEPLOYMENT, UNATTRIBUTED, current_attribution
from shared.workspace_routing import RoutedWorkspace, Unroutable
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
METHOD_ARN = 'arn:aws:execute-api:us-east-1:123456789012:abcdef1234/v1/POST/mcp/global'


def _routed(ws: str) -> RoutedWorkspace:
    return RoutedWorkspace(scope_from_message({WORKSPACE_FIELD: ws}))


@pytest.fixture(autouse=True)
def fresh_invocation() -> Iterator[None]:
    """Each test starts as a new invocation (nothing attributed)."""
    usage_meter.reset()
    yield
    usage_meter.reset()


# ── The global MCP endpoint ─────────────────────────────────────────────────

@pytest.mark.parametrize(('stored', 'attributed'), [
    ({gt.WORKSPACE_ATTRIBUTE: WS}, WS),
    ({}, DEPLOYMENT),
    ({gt.WORKSPACE_ATTRIBUTE: ' '}, UNATTRIBUTED),
], ids=['workspace-token', 'deployment-token', 'damaged-stored-workspace'])
def test_an_mcp_request_is_its_token_s_workspace(monkeypatch, stored, attributed):
    monkeypatch.setattr(h, '_authenticate', lambda _event: token_row(**stored))
    h._authenticated({'headers': {'x-workspace-id': 'ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ'}}, 1)
    # The stored row decides, never a header the request carries.
    assert current_attribution() == attributed


def test_the_mcp_authorizer_is_its_token_s_workspace(monkeypatch):
    monkeypatch.setattr(h, '_authenticate', lambda _event: token_row(**{gt.WORKSPACE_ATTRIBUTE: WS}))
    answer = h._authorize({'type': 'TOKEN', 'methodArn': METHOD_ARN, 'authorizationToken': 'Bearer x'})
    assert answer['policyDocument']['Statement'][0]['Effect'] == 'Allow'
    assert current_attribution() == WS


def test_a_refused_mcp_credential_attributes_nothing(monkeypatch):
    monkeypatch.setattr(h, '_authenticate', lambda _event: None)
    with pytest.raises(h._Refused):
        h._authenticated({}, 1)
    assert current_attribution() == UNATTRIBUTED


# ── A public form ───────────────────────────────────────────────────────────

@pytest.mark.parametrize(('routed', 'attributed'), [(_routed(WS), WS), (None, DEPLOYMENT)],
                         ids=['workspace-form', 'deployment-form'])
def test_a_public_form_is_its_lookup_row_s_workspace_before_the_form_is_read(monkeypatch, routed, attributed):
    seen: list[str] = []

    def read_form(_form_id: str, _failure: str, scope: WorkspaceScope | None) -> dict[str, Any]:
        assert scope == (None if routed is None else routed.scope)
        seen.append(current_attribution())
        return {}

    monkeypatch.setattr(fh, '_public_form_id', lambda raw: raw)
    monkeypatch.setattr(fh, '_route_form', lambda _form_id, _failure: routed)
    monkeypatch.setattr(fh, '_read_form', read_form)
    assert fh._public_form('form_1', 'Failed to load form') == ('form_1', {}, routed)
    assert seen == [attributed]


# ── A room vote's public page and ballot ────────────────────────────────────

@pytest.mark.parametrize(('routed', 'attributed'), [(_routed(WS), WS), (None, DEPLOYMENT)],
                         ids=['workspace-board', 'deployment-board'])
def test_a_room_vote_is_its_routing_row_s_workspace(monkeypatch, routed, attributed):
    monkeypatch.setattr(bh, '_table', object)
    monkeypatch.setattr(bh, 'route_vote_id', lambda _table, _session_id, _workspaces: routed)
    monkeypatch.setattr(bh.deployment_freeze, 'deployment_moved', lambda: False)
    assert bh._routed_workspace('vs_1') == (True, None if routed is None else routed.scope)
    assert current_attribution() == attributed


def test_a_room_vote_that_routes_nowhere_attributes_nothing(monkeypatch):
    def unroutable(_table: object, _session_id: str, _workspaces: object) -> RoutedWorkspace | None:
        raise Unroutable

    monkeypatch.setattr(bh, '_table', object)
    monkeypatch.setattr(bh, 'route_vote_id', unroutable)
    assert bh._routed_workspace('vs_1') == (False, None)
    assert current_attribution() == UNATTRIBUTED


# ── A review link's reviewer ────────────────────────────────────────────────

@pytest.mark.parametrize(('workspace', 'attributed'), [(_routed(WS).scope, WS), (None, DEPLOYMENT)],
                         ids=['workspace-link', 'deployment-link'])
def test_a_reviewer_is_the_link_s_workspace(monkeypatch, workspace, attributed):
    share = {'share_id': 'sh_1'}

    def require_share_for(_table: object, share_id: str, email: str, *,
                          workspace_active: object) -> tuple[dict, WorkspaceScope | None]:
        assert (share_id, email, callable(workspace_active)) == ('sh_1', 'reviewer@example.com', True)
        return share, workspace

    viewer = SimpleNamespace(email='reviewer@example.com')
    monkeypatch.setattr(drr, 'app', MagicMock())
    monkeypatch.setattr(drr, 'board_viewer', lambda _event: viewer)
    monkeypatch.setattr(drr, '_table', object)
    monkeypatch.setattr(drr.document_share, 'require_share_for', require_share_for)
    assert drr._reviewer('sh_1') == (viewer, share, workspace)
    assert current_attribution() == attributed

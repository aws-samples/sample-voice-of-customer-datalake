"""The mint (``POST /connect/tokens``) and the OAuth consent (``POST /connect/oauth/consent``) check a credential's pin
in the workspace it is made in (3h-S9; shared/mcp_workspace_pin.py ``require_pin``), through the real routes.

Made in workspace A: a project of A pins; a deployment project its maker can view is refused by name
(``PIN_ELSEWHERE``, 400) and one it cannot view gets the one 404, with nothing written either way. Made outside any
workspace: unchanged (test_mcp_tokens_handler_mutation.py, test_mcp_oauth_facade.py).
"""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import patch

import pytest
from global_mcp_oauth_world import oauth_world
from global_mcp_world import BETA, GAMMA, global_mcp_world
from moto_helpers import rest_event

import mcp_tokens_handler as h
from shared import mcp_global_tokens as gt
from shared import mcp_workspace_pin, project_request_scope
from shared.test.mcp_oauth_fixtures import CLIENTS
from shared.workspace import WorkspaceContext

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
IN_WS = 'proj_20261127090000_0000000a'


def _inside(sub: str, role: str = 'editor'):
    """Requests resolve to WS, as ``sub``'s membership of ``role`` (the resolver always names whose it is)."""
    def resolved(_event, _public_error, **_options):
        return WorkspaceContext(ws=WS, role=role, name='Acme Outfitters', slug='acme', platform_admin=False, sub=sub,
                                member_role=role)
    return patch.object(mcp_workspace_pin, 'request_workspace', resolved)


def _workspace_project(table: Any) -> None:
    table.put_item(Item={'pk': f'WS#{WS}#PROJECT#{IN_WS}', 'sk': 'META', 'project_id': IN_WS, 'status': 'active',
                         'visibility': 'public', 'owner_sub': 'sub-owner', 'members': {}})


def _token_rows(world: Any) -> list[dict]:
    return [row for row in world.projects.scan()['Items'] if row['pk'] == gt.GLOBAL_TOKEN_PK]


@pytest.fixture(autouse=True)
def flipped(monkeypatch) -> None:
    """The rule takes effect with the flip (``project_request_scope.RESOLVE``): these cases prove it ready."""
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)


@pytest.fixture
def world(lambda_context) -> Any:
    with global_mcp_world(lambda_context) as built:
        _workspace_project(built.projects)
        yield built


def _mint(world: Any, project_id: str) -> tuple[int, dict]:
    event = rest_event('POST', '/connect/tokens', claims=world.claims('alice'),
                       body={'name': 'pinned', 'scope': 'read', 'project_id': project_id})
    response = h.lambda_handler(event, world.context)
    return response['statusCode'], json.loads(response['body'])


def test_a_token_minted_in_a_workspace_pins_a_project_of_that_workspace(world):
    with _inside(world.subs['alice']):
        status, minted = _mint(world, IN_WS)
    assert status == 200, minted
    assert (minted['project_id'], minted['workspace_id']) == (IN_WS, WS)


def test_before_the_flip_a_token_minted_in_a_workspace_pins_a_deployment_project_as_before(world, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    with _inside(world.subs['alice']):
        status, minted = _mint(world, GAMMA)
    assert status == 200, minted
    assert (minted['project_id'], minted['workspace_id']) == (GAMMA, WS)


def test_a_deployment_project_its_maker_can_view_is_refused_by_name(world):
    with _inside(world.subs['alice']):
        status, body = _mint(world, GAMMA)
    assert (status, body['error'], body['code']) == (400, mcp_workspace_pin.PIN_ELSEWHERE, 'pin_elsewhere')
    assert WS not in body['error']
    assert _token_rows(world) == []


def test_a_deployment_project_its_maker_cannot_view_is_the_one_404(world):
    with _inside(world.subs['alice']):
        hidden = _mint(world, BETA)
        missing = _mint(world, 'proj_20261127090000_ffffffff')
    # The same answer, body and all, as a project that does not exist.
    assert hidden == missing
    assert (hidden[0], hidden[1]['error'], hidden[1]['code']) == (404, 'Project not found', 'pin_not_found')
    assert _token_rows(world) == []


@pytest.fixture
def oauth(lambda_context) -> Any:
    with oauth_world(lambda_context) as built:
        _workspace_project(built.world.projects)
        yield built


def _consent(oauth: Any, project_id: str) -> tuple[int, dict]:
    query = oauth.authorize_query(CLIENTS['kiro'], 'http://127.0.0.1:5000/oauth/callback')
    return oauth.consent('alice', query, scope='read', project_id=project_id)


def _grant_rows(oauth: Any) -> list[dict]:
    return [item for item in oauth.world.projects.scan()['Items'] if item.get('kind') == 'oauth_grant']


def test_a_sign_in_approved_in_a_workspace_checks_its_pin_there(oauth):
    with _inside(oauth.world.subs['alice']):
        refused = _consent(oauth, GAMMA)
        hidden = _consent(oauth, BETA)
        missing = _consent(oauth, 'proj_20261127090000_ffffffff')
        assert _grant_rows(oauth) == []  # nothing written for any refusal
        assert _consent(oauth, IN_WS)[0] == 200
    assert (refused[0], refused[1]['error'], refused[1]['code']) == (400, mcp_workspace_pin.PIN_ELSEWHERE, 'pin_elsewhere')
    assert hidden == missing
    assert (hidden[0], hidden[1]['error'], hidden[1]['code']) == (404, 'Project not found', 'pin_not_found')
    assert [row.get('project_id') for row in _grant_rows(oauth)] == [IN_WS]


@pytest.mark.parametrize(('username', 'role', 'expected'), [
    ('alice', 'admin', True),    # the workspace's admin, outside the deployment's admins group
    ('root', 'editor', False),   # the deployment's admins group grants nothing inside a workspace
    ('root', 'viewer', False),
])
def test_a_grant_approved_in_a_workspace_is_an_admin_s_only_for_that_workspace_s_admin(oauth, username, role,
                                                                                     expected):
    query = oauth.authorize_query(CLIENTS['kiro'], 'http://127.0.0.1:5000/oauth/callback')
    with _inside(oauth.world.subs[username], role):
        status, body = oauth.consent(username, query, scope='write')
    assert status == 200, body
    [grant] = _grant_rows(oauth)
    assert (grant[gt.WORKSPACE_ATTRIBUTE], grant['minted_by_admin']) == (WS, expected)


@pytest.mark.parametrize(('username', 'expected'), [('root', True), ('alice', False)])
def test_a_grant_approved_outside_any_workspace_keeps_the_deployment_s_admins_group(oauth, username, expected):
    query = oauth.authorize_query(CLIENTS['kiro'], 'http://127.0.0.1:5000/oauth/callback')
    status, body = oauth.consent(username, query, scope='write')
    assert status == 200, body
    [grant] = _grant_rows(oauth)
    assert gt.WORKSPACE_ATTRIBUTE not in grant
    assert grant['minted_by_admin'] is expected

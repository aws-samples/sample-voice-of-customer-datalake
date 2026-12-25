"""``PUT /participants/settings`` per scope (8.00.00): from a workspace the route saves that workspace's own row
(``WS#{ws}#SETTINGS`` / ``engagement``, shared/participants_settings.py ``settings_key``), for its admins only, and never
the deployment's; a request naming no workspace saves the deployment's row, as before. The workspace's other routes:
test_participants_routes_workspace.py."""
from __future__ import annotations

import json
from unittest.mock import patch

from engagement_fixtures import ADMIN, engagement_world, event

from shared import participants_access
from shared.participants_settings import SETTINGS_KEY, settings_key
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BODY = {'company_domains': ['example.com'], 'daily_send_cap': 50}


def _put(lambda_context, role: str | None) -> tuple[int, object]:
    import engagement_handler
    request = event('PUT', '/participants/settings', claims=ADMIN, body=BODY)
    if role is not None:
        request['headers']['X-Workspace-Id'] = WS
    resolved = None if role is None else WorkspaceContext(ws=WS, role=role, name='Team', slug='team',
                                                          platform_admin=False, sub=ADMIN['sub'])
    with patch.object(participants_access, 'request_workspace', return_value=resolved):
        response = engagement_handler.lambda_handler(request, lambda_context)
    return response['statusCode'], json.loads(response['body']) if response.get('body') else None


def _saved(row: dict) -> tuple[object, int]:
    return row.get('company_domains'), int(row.get('daily_send_cap', 0))


def test_a_workspace_admins_save_writes_the_workspaces_row_only(lambda_context):
    with engagement_world() as world:
        status, answer = _put(lambda_context, 'admin')
        workspace_row = world.participants.get_item(Key=settings_key(workspace=WorkspaceScope(WS))).get('Item') or {}
        deployment_row = world.participants.get_item(Key=SETTINGS_KEY).get('Item')

    assert status == 200, answer
    assert _saved(workspace_row) == (['example.com'], 50)
    assert deployment_row is None


def test_a_workspace_editors_save_is_refused_and_writes_nothing(lambda_context):
    with engagement_world() as world:
        before = world.participants.scan()['Items']
        status, _ = _put(lambda_context, 'editor')
        assert world.participants.scan()['Items'] == before
    assert status == 403


def test_the_settings_save_naming_no_workspace_saves_the_deployments_row(lambda_context):
    with engagement_world() as world:
        status, answer = _put(lambda_context, None)
        row = world.participants.get_item(Key=SETTINGS_KEY).get('Item') or {}

    assert status == 200, answer
    assert _saved(row) == (['example.com'], 50)

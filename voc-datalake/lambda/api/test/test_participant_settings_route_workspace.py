"""``PUT /participants/settings`` from a workspace (7.448.00, working): the route saves the deployment's row, so from a
workspace other than default it refuses before anything is read or written, as the lists' and the people's writes do
(shared/project_request_scope.py ``refuse_deployment_write_in_workspace``); from default or outside a workspace it
goes on. A workspace's own settings row (``WS#{ws}#SETTINGS`` / ``engagement``) is the switch's to route to."""
from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import patch

from engagement_fixtures import ADMIN, engagement_world, event

from shared import project_request_scope
from shared.participants_settings import SETTINGS_KEY
from shared.project_request_scope import SHARED_UNTIL_SWITCHED, SHARED_UNTIL_SWITCHED_CODE

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BODY = {'company_domains': ['example.com'], 'daily_send_cap': 50}


def _put(lambda_context, slug: str | None) -> tuple[int, object]:
    import engagement_handler
    request = event('PUT', '/participants/settings', claims=ADMIN, body=BODY)
    if slug is not None:
        request['headers']['X-Workspace-Id'] = WS
    resolved = None if slug is None else SimpleNamespace(slug=slug, ws=WS)
    with patch.object(project_request_scope, 'request_workspace', return_value=resolved):
        response = engagement_handler.lambda_handler(request, lambda_context)
    return response['statusCode'], json.loads(response['body']) if response.get('body') else None


def test_the_settings_save_is_refused_from_a_workspace_other_than_default(lambda_context):
    with engagement_world() as world:
        before = world.participants.scan()['Items']
        assert _put(lambda_context, 'acme') == (400, {'success': False, 'error': SHARED_UNTIL_SWITCHED,
                                                      'code': SHARED_UNTIL_SWITCHED_CODE})
        assert world.participants.scan()['Items'] == before   # nothing written


def test_the_settings_save_from_default_saves_the_deployments_row(lambda_context):
    with engagement_world() as world:
        status, answer = _put(lambda_context, 'default')
        row = world.participants.get_item(Key=SETTINGS_KEY).get('Item') or {}

    assert status == 200, answer
    assert (row.get('company_domains'), int(row.get('daily_send_cap', 0))) == (['example.com'], 50)

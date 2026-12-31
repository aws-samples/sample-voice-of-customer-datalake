"""``PUT /participants/settings`` per scope (8.00.00): from a workspace the route saves that workspace's own row
(``WS#{ws}#SETTINGS`` / ``engagement``, shared/participants_settings.py ``settings_key``), for its admins only, and never
the deployment's; a request naming no workspace saves the deployment's row, as before. The workspace's other routes:
test_participants_routes_workspace.py."""
from __future__ import annotations

from engagement_fixtures import engagement_world, put_settings_as

from shared.participants_settings import SETTINGS_KEY, settings_key
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BODY = {'company_domains': ['example.com'], 'daily_send_cap': 50}


def _put(lambda_context, role: str | None) -> tuple[int, object]:
    return put_settings_as(lambda_context, BODY, None if role is None else WS, role or 'admin')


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

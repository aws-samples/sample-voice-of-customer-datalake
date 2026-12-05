"""workspaces_handler.py: GET /me/workspaces and GET /me/workspaces/current (moto-backed, docs/multi-workspace.md)."""
import json
from collections.abc import Iterator
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws
from moto_helpers import invoke, pk_sk_table, rest_event

import workspaces_handler
from shared import platform_admin_gate
from shared.test.cognito_doubles import live_cognito
from shared.workspace import MembershipCache

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
ANA = {'sub': 'sub-ana', 'cognito:groups': 'users'}
SAM = {'sub': 'sub-sam', 'cognito:groups': 'users'}
PAT = {'sub': 'sub-pat', 'cognito:username': 'pat', 'cognito:groups': 'platform-admins'}
DENIED = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': f'not on AUDIT#WS#{WS}'}}, 'PutItem')


@pytest.fixture
def table() -> Iterator:
    # Cognito as the live check reads it: pat is in platform-admins now, with an enabled account.
    with mock_aws(), patch.object(workspaces_handler, 'memberships', MembershipCache()), \
            patch.dict('os.environ', {'USER_POOL_ID': 'us-east-1_pool'}), \
            patch.object(platform_admin_gate, 'get_cognito_idp_client', return_value=live_cognito()):
        created = pk_sk_table('workspaces')
        for ws, name, slug in ((WS, 'Acme Outfitters', 'acme'), (OTHER_WS, 'Birch Lane', 'birch')):
            created.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'name': name, 'slug': slug, 'status': 'active'})
            created.put_item(Item={'pk': f'WS#{ws}', 'sk': 'MEMBER#sub-ana', 'role': 'viewer'})
            created.put_item(Item={'pk': 'USER#sub-ana', 'sk': f'WS#{ws}', 'name': name, 'slug': slug,
                                   'role': 'viewer'})
        yield created


def _get(table, lambda_context, path, claims, headers=None):
    event = rest_event('GET', path, claims=claims)
    event['headers'].update(headers or {})
    return invoke(workspaces_handler, event, lambda_context, workspaces=table)


def test_my_workspaces_lists_the_callers_own_by_name(table, lambda_context):
    status, body = _get(table, lambda_context, '/me/workspaces', ANA)
    assert status == 200
    assert body == {'workspaces': [
        {'id': WS, 'name': 'Acme Outfitters', 'slug': 'acme', 'role': 'viewer'},
        {'id': OTHER_WS, 'name': 'Birch Lane', 'slug': 'birch', 'role': 'viewer'},
    ]}


def test_my_workspaces_is_empty_for_someone_with_none(table, lambda_context):
    assert _get(table, lambda_context, '/me/workspaces', SAM) == (200, {'workspaces': []})


def test_my_workspaces_lists_nothing_for_a_platform_admin_who_is_no_member(table, lambda_context):
    assert _get(table, lambda_context, '/me/workspaces', PAT) == (200, {'workspaces': []})


def test_the_current_workspace_is_the_one_the_header_names(table, lambda_context):
    status, body = _get(table, lambda_context, '/me/workspaces/current', ANA, {'x-workspace-id': OTHER_WS})
    assert status == 200
    assert body == {'workspace': {'id': OTHER_WS, 'name': 'Birch Lane', 'slug': 'birch', 'role': 'viewer',
                                  'platform_admin': False, 'trial': None, 'playbook': None,
                                  'deployment_shared': True, 'projects_shared': True}}


DEFAULT_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'


@pytest.fixture
def with_default(table):
    table.put_item(Item={'pk': f'WS#{DEFAULT_WS}', 'sk': 'META', 'name': 'Default', 'slug': 'default',
                         'status': 'active'})
    table.put_item(Item={'pk': f'WS#{DEFAULT_WS}', 'sk': 'MEMBER#sub-ana', 'role': 'viewer'})
    table.put_item(Item={'pk': 'USER#sub-ana', 'sk': f'WS#{DEFAULT_WS}', 'name': 'Default', 'slug': 'default',
                         'role': 'viewer'})
    return table


@pytest.mark.parametrize(('ws', 'resolve', 'split', 'shared', 'projects'), [
    (OTHER_WS, False, False, True, True), (DEFAULT_WS, False, False, False, False),
    (OTHER_WS, True, False, True, False), (DEFAULT_WS, True, False, True, False),
    (OTHER_WS, True, True, False, False),
], ids=['other-switch-off', 'default-switch-off', 'other-switch-on', 'default-switch-on', 'other-all-split'])
def test_the_current_workspace_says_whether_it_still_shows_the_deployments_data(
        with_default, lambda_context, ws, resolve, split, shared, projects):
    # A workspace other than default shows and writes the deployment's people, agents and brief until those stores
    # are split (shared/project_request_scope.py SHARED_STORES_SPLIT; the web app's banner and a new automation read
    # `deployment_shared`), and its projects while the projects' switch is off (RESOLVE, 3h-S12a-1: `projects_shared`,
    # which a new project and its visibility read).
    with patch('shared.project_request_scope.RESOLVE', resolve), \
            patch('shared.project_request_scope.SHARED_STORES_SPLIT', split, create=True):
        status, body = _get(with_default, lambda_context, '/me/workspaces/current', ANA, {'x-workspace-id': ws})
    answer = body['workspace']
    assert (status, answer.get('deployment_shared'), answer.get('projects_shared')) == (200, shared, projects)


def test_the_current_workspace_needs_the_header(table, lambda_context):
    status, body = _get(table, lambda_context, '/me/workspaces/current', ANA)
    assert (status, body['success']) == (400, False)


@pytest.mark.parametrize('ws', ['ws_bogus', 'ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ', WS], ids=['malformed', 'unknown', 'not-a-member'])
def test_every_workspace_the_caller_may_not_enter_answers_the_same_404(table, lambda_context, ws):
    assert _get(table, lambda_context, '/me/workspaces/current', SAM, {'X-Workspace-Id': ws}) == (
        404, {'success': False, 'error': 'Workspace not found'})


def test_a_platform_admin_enters_as_admin_and_the_entry_is_audited(table, lambda_context):
    for _ in range(2):
        status, body = _get(table, lambda_context, '/me/workspaces/current', PAT, {'X-Workspace-Id': WS})
        assert (status, body['workspace']['role'], body['workspace']['platform_admin']) == (200, 'admin', True)
    assert [(row['kind'], row['actor']) for row in _entry_rows(table)] == [('platform_admin_entry', 'sub-pat')]


def _entry_rows(table) -> list[dict]:
    return table.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': f'AUDIT#WS#{WS}'})['Items']


def test_a_viewer_member_platform_admins_own_reads_write_no_entry_row(table, lambda_context):
    """Opening the workspace is the member's: no row, however often (7.241.00; before, one per cache fill)."""
    table.put_item(Item={'pk': f'WS#{WS}', 'sk': 'MEMBER#sub-pat', 'role': 'viewer'})
    for _ in range(3):
        status, body = _get(table, lambda_context, '/me/workspaces/current', PAT, {'X-Workspace-Id': WS})
        assert (status, body['workspace']['role'], body['workspace']['platform_admin']) == (200, 'admin', True)
    assert _entry_rows(table) == []


def test_a_viewer_member_platform_admins_admin_read_writes_one_entry_row(table, lambda_context):
    """The workspace's export status is an admin's read: the elevation it needs is audited, once per cache fill."""
    table.put_item(Item={'pk': f'WS#{WS}', 'sk': 'MEMBER#sub-pat', 'role': 'viewer'})
    # The gate in front of the read is under test, not the export store (its own tests: test_workspace_export*).
    with patch.object(workspaces_handler, '_export_jobs'), patch.object(workspaces_handler, 'export_status'):
        statuses = [_get(table, lambda_context, '/me/workspaces/current/export', who, {'X-Workspace-Id': WS})[0]
                    for who in (PAT, PAT, ANA)]
    # ana, a plain viewer, is refused the same read: the route needs the elevation, so it is the one audited.
    assert statuses == [200, 200, 403]
    assert [(row['kind'], row['actor']) for row in _entry_rows(table)] == [('platform_admin_entry', 'sub-pat')]


def test_an_entry_whose_audit_put_fails_is_a_generic_500(table, lambda_context):
    with patch.object(table, 'put_item', side_effect=DENIED), patch.object(workspaces_handler, 'logger') as log:
        status, body = _get(table, lambda_context, '/me/workspaces/current', PAT, {'X-Workspace-Id': WS})
    # Refused, and the answer names neither the table, the key nor the AWS error (they are logged).
    assert (status, body) == (500, {'success': False, 'error': 'Failed to open the workspace'})
    log.exception.assert_called_once_with('Error resolving the workspace')


def test_an_unreadable_workspace_list_is_a_generic_500(table, lambda_context):
    with patch.object(table, 'query', side_effect=DENIED):
        assert _get(table, lambda_context, '/me/workspaces', ANA) == (
            500, {'success': False, 'error': 'Failed to list your workspaces'})


def test_an_unconfigured_table_is_a_500(lambda_context):
    event = rest_event('GET', '/me/workspaces', claims=ANA)
    with patch.object(workspaces_handler, 'WORKSPACES_TABLE', ''):
        response = workspaces_handler.lambda_handler(event, lambda_context)
    assert response['statusCode'] == 500


def test_the_configured_table_is_read_by_name(lambda_context):
    with mock_aws():
        pk_sk_table('voc-workspaces').put_item(Item={'pk': 'USER#sub-ana', 'sk': f'WS#{WS}', 'name': 'Acme',
                                                     'slug': 'acme', 'role': 'admin'})
        with patch.object(workspaces_handler, 'WORKSPACES_TABLE', 'voc-workspaces'):
            response = workspaces_handler.lambda_handler(rest_event('GET', '/me/workspaces', claims=ANA), lambda_context)
    assert (response['statusCode'], json.loads(response['body'])) == (200, {'workspaces': [
        {'id': WS, 'name': 'Acme', 'slug': 'acme', 'role': 'admin'}]})


@pytest.mark.parametrize(('resolve', 'answer'), [
    (True, {'workspaces': [], 'workspaces_required': True}), (False, {'workspaces': []}),
], ids=['switch-on', 'switch-off'])
def test_my_workspaces_says_a_workspace_is_required_only_with_the_projects_switch_on(
        table, lambda_context, resolve, answer):
    # 3h-S12a-2b: with RESOLVE on the web app opens nothing outside a workspace (frontend/src/workspace/
    # workspacesRequired.ts); with it off the answer is as before, read as no, like an older server's.
    with patch('shared.project_request_scope.RESOLVE', resolve):
        assert _get(table, lambda_context, '/me/workspaces', SAM) == (200, answer)

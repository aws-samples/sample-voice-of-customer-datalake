"""workspaces_handler.py: POST and GET /platform/workspaces, and the live check on entering a workspace (moto-backed,
docs/multi-workspace.md, Control plane and Credentials)."""
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws
from moto_helpers import invoke, pk_sk_table, rest_event

import workspaces_handler
from shared import platform_admin_gate, platform_workspaces
from shared.test.cognito_doubles import live_cognito
from shared.workspace import MembershipCache

PAT = {'sub': 'sub-pat', 'cognito:username': 'pat', 'cognito:groups': '[admins, platform-admins]'}
ADA = {'sub': 'sub-ada', 'cognito:username': 'ada', 'cognito:groups': 'admins'}
UMA = {'sub': 'sub-uma', 'cognito:username': 'uma', 'cognito:groups': 'users'}
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BODY = {'name': 'Acme Outfitters', 'slug': 'acme'}
# A token that still carries platform-admins, for a caller Cognito no longer has in the group, or has disabled.
STALE_TOKENS = [live_cognito(('admins',)), live_cognito(enabled=False)]


@dataclass
class World:
    table: Any
    secrets: Any
    ssm: Any
    cognito: MagicMock


@pytest.fixture
def world() -> Iterator[World]:
    with mock_aws(), patch.object(workspaces_handler, 'memberships', MembershipCache()):
        secrets = boto3.client('secretsmanager', region_name='us-east-1')
        ssm = boto3.client('ssm', region_name='us-east-1')
        state = World(pk_sk_table('workspaces'), secrets, ssm, live_cognito())
        with patch.object(workspaces_handler, 'USER_POOL_ID', 'us-east-1_pool'), \
                patch.object(workspaces_handler, 'get_cognito_idp_client', side_effect=lambda: state.cognito), \
                patch.dict('os.environ', {'USER_POOL_ID': 'us-east-1_pool'}), \
                patch.object(platform_admin_gate, 'get_cognito_idp_client', side_effect=lambda: state.cognito):
            yield state


def _call(world, lambda_context, method, path, claims=PAT, body=None, query=None, headers=None):
    event = rest_event(method, path, claims=claims, body=body)
    event['queryStringParameters'] = query
    event['headers'].update(headers or {})
    return invoke(workspaces_handler, event, lambda_context, workspaces=world.table)


def _rows(world, pk):
    return world.table.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': pk})['Items']


# ── POST /platform/workspaces ────────────────────────────────────────────────

def test_a_platform_admin_creates_a_workspace_and_is_its_admin(world, lambda_context):
    status, body = _call(world, lambda_context, 'POST', '/platform/workspaces', body=BODY)
    assert status == 201
    ws = body['workspace']['id']
    # (8.00.00, G170) No `secret_status` in the answer or on the rows: it was always `ready` and read by nothing.
    assert body == {'workspace': {'id': ws, 'name': 'Acme Outfitters', 'slug': 'acme', 'role': 'admin', 'trial': None}}
    assert [row['role'] for row in _rows(world, 'USER#sub-pat')] == ['admin']
    assert 'secret_status' not in world.table.get_item(Key={'pk': f'WS#{ws}', 'sk': 'META'})['Item']
    assert [row for row in _rows(world, 'WORKSPACES') if 'secret_status' in row] == []
    # The creator's own picker lists it at once.
    assert _call(world, lambda_context, 'GET', '/me/workspaces')[1]['workspaces'][0]['id'] == ws


def test_a_new_workspace_starts_with_every_plugin_of_the_deployment_on(world, lambda_context, monkeypatch):
    """7.40.00: no admin has to enable a plugin first; Workspace settings turns one off."""
    from shared.workspace_plugins import workspaces_with_plugin

    monkeypatch.setenv('ENABLED_SOURCES', '["webscraper", "web_reviews", "app_reviews_ios"]')
    status, body = _call(world, lambda_context, 'POST', '/platform/workspaces', body=BODY)
    ws = body['workspace']['id']
    assert status == 201
    assert [workspaces_with_plugin(world.table, plugin) for plugin in ('webscraper', 'web_reviews', 'app_reviews_ios')] \
        == [[ws], [ws], [ws]]
    plugins = _call(world, lambda_context, 'GET', '/me/workspaces/current/plugins', headers={'X-Workspace-Id': ws})[1]
    assert {plugin['id']: plugin['enabled'] for plugin in plugins['plugins']} == {
        'webscraper': True, 'web_reviews': True, 'app_reviews_ios': True}
    row = world.table.get_item(Key={'pk': 'PLUGIN#web_reviews', 'sk': f'WS#{ws}'})['Item']
    assert row['enabled_by'] == 'sub-pat'


def test_a_create_makes_no_secret_and_no_parameter(world, lambda_context):
    """Decision 19: a workspace's credentials are SSM parameters made by their first save, so the create makes
    nothing beyond its rows (no monthly cost per workspace), whatever the request names."""
    hostile = {'name': '../voc-datalake/api-credentials', 'slug': 'other-secret'}
    status, body = _call(world, lambda_context, 'POST', '/platform/workspaces', body=hostile,
                         headers={'X-Workspace-Id': WS})

    assert status == 201
    assert 'secret_status' not in body['workspace']
    assert world.secrets.list_secrets()['SecretList'] == []
    assert world.ssm.describe_parameters()['Parameters'] == []


def test_neither_module_reaches_secrets_manager_or_ssm():
    """The workspaces API holds no secretsmanager or ssm grant any more (lib/stacks/api-workspaces-lambda.ts)."""
    for module in (workspaces_handler, platform_workspaces):
        assert module.__file__ is not None
        source = Path(module.__file__).read_text(encoding='utf-8')
        for name in ('get_secrets_client', 'get_ssm_client', 'create_secret', 'put_parameter', 'KMS_KEY_ARN'):
            assert name not in source, (module.__name__, name)


def test_a_slug_that_is_taken_is_a_409(world, lambda_context):
    _call(world, lambda_context, 'POST', '/platform/workspaces', body=BODY)
    status, body = _call(world, lambda_context, 'POST', '/platform/workspaces',
                         body={'name': 'Another', 'slug': 'acme'})
    assert (status, body['error']) == (409, 'That slug is taken: choose another')


def test_a_bad_body_is_a_400_and_writes_nothing(world, lambda_context):
    status, _ = _call(world, lambda_context, 'POST', '/platform/workspaces', body={'name': 'Acme', 'slug': 'API'})
    assert status == 400
    assert world.table.scan()['Items'] == []


@pytest.mark.parametrize('claims', [ADA, UMA], ids=['administrator', 'user'])
def test_everyone_but_a_platform_admin_gets_403(world, lambda_context, claims):
    for method, body in (('POST', BODY), ('GET', None)):
        assert _call(world, lambda_context, method, '/platform/workspaces', claims=claims, body=body)[0] == 403
    world.cognito.admin_list_groups_for_user.assert_not_called()


@pytest.mark.parametrize('cognito', STALE_TOKENS, ids=['revoked', 'disabled'])
def test_a_stale_platform_admin_token_gets_403_by_the_live_check(world, lambda_context, cognito):
    world.cognito = cognito
    for method, body in (('POST', BODY), ('GET', None)):
        status, answer = _call(world, lambda_context, method, '/platform/workspaces', body=body)
        assert (status, answer['error']) == (403, 'Platform admin access required')
    assert world.table.scan()['Items'] == []


def test_a_failed_live_check_is_a_fixed_500(world, lambda_context):
    world.cognito.admin_get_user.side_effect = ClientError(
        {'Error': {'Code': 'InternalErrorException', 'Message': 'us-east-1_pool'}}, 'AdminGetUser')
    assert _call(world, lambda_context, 'POST', '/platform/workspaces', body=BODY) == (
        500, {'success': False, 'error': 'Failed to create the workspace'})


def test_a_failed_transaction_is_a_fixed_500(world, lambda_context):
    fault = ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'table arn'}}, 'TransactWriteItems')
    with patch.object(world.table.meta.client, 'transact_write_items', side_effect=fault):
        assert _call(world, lambda_context, 'POST', '/platform/workspaces', body=BODY) == (
            500, {'success': False, 'error': 'Failed to create the workspace'})


def test_an_unconfigured_user_pool_refuses_the_live_check(world, lambda_context):
    with patch.dict('os.environ', {'USER_POOL_ID': ''}):
        assert _call(world, lambda_context, 'GET', '/platform/workspaces')[0] == 500


# ── GET /platform/workspaces ─────────────────────────────────────────────────

def test_the_list_pages_every_workspace_by_name(world, lambda_context):
    for name, slug in (('zephyr', 'zephyr'), ('Acme', 'acme'), ('birch', 'birch')):
        _call(world, lambda_context, 'POST', '/platform/workspaces', body={'name': name, 'slug': slug})
    status, first = _call(world, lambda_context, 'GET', '/platform/workspaces', query={'limit': '2'})
    assert (status, [w['name'] for w in first['workspaces']]) == (200, ['Acme', 'birch'])
    assert set(first['workspaces'][0]) == {'id', 'name', 'slug', 'status', 'created_at', 'trial'}
    _, second = _call(world, lambda_context, 'GET', '/platform/workspaces',
                      query={'limit': '2', 'cursor': first['next_cursor']})
    assert ([w['name'] for w in second['workspaces']], second['next_cursor']) == (['zephyr'], None)


@pytest.mark.parametrize('query', [{'limit': 'ten'}, {'cursor': 'bogus'}], ids=['limit', 'cursor'])
def test_a_bad_limit_or_cursor_is_a_400(world, lambda_context, query):
    assert _call(world, lambda_context, 'GET', '/platform/workspaces', query=query) == (
        400, {'success': False, 'error': 'limit or cursor is not valid'})


def test_an_unreadable_list_is_a_fixed_500(world, lambda_context):
    fault = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'table arn'}}, 'Query')
    with patch.object(world.table, 'query', side_effect=fault):
        assert _call(world, lambda_context, 'GET', '/platform/workspaces') == (
            500, {'success': False, 'error': 'Failed to list the workspaces'})


# ── Entering a workspace: the live check ─────────────────────────────────────

def _seed_workspace(world):
    world.table.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'name': 'Acme', 'slug': 'acme', 'status': 'active'})


def test_a_platform_admin_enters_when_the_live_check_confirms(world, lambda_context):
    _seed_workspace(world)
    status, body = _call(world, lambda_context, 'GET', '/me/workspaces/current', headers={'X-Workspace-Id': WS})
    assert (status, body['workspace']['role'], body['workspace']['platform_admin']) == (200, 'admin', True)
    world.cognito.admin_get_user.assert_called_once_with(UserPoolId='us-east-1_pool', Username='pat')


@pytest.mark.parametrize('cognito', STALE_TOKENS, ids=['revoked', 'disabled'])
def test_a_stale_platform_admin_token_cannot_enter_a_workspace(world, lambda_context, cognito):
    _seed_workspace(world)
    world.cognito = cognito
    assert _call(world, lambda_context, 'GET', '/me/workspaces/current', headers={'X-Workspace-Id': WS}) == (
        404, {'success': False, 'error': 'Workspace not found'})
    assert _rows(world, f'AUDIT#WS#{WS}') == []


def test_a_failed_live_check_on_entry_is_a_fixed_500(world, lambda_context):
    _seed_workspace(world)
    world.cognito.admin_list_groups_for_user.side_effect = ClientError(
        {'Error': {'Code': 'TooManyRequestsException', 'Message': 'pool'}}, 'AdminListGroupsForUser')
    assert _call(world, lambda_context, 'GET', '/me/workspaces/current', headers={'X-Workspace-Id': WS}) == (
        500, {'success': False, 'error': 'Failed to open the workspace'})


# ── the docs name the answers the routes give (8.00.00 live run: a client read `secret_status` in the docs) ──────────

#: The steering's route table, which describes each answer (the agents building on this API read it).
STEERING = Path(__file__).resolve().parents[4] / '.kiro' / 'steering' / 'structure.md'


def _documented_keys(method: str, path: str, envelope: str) -> set[str]:
    """The keys the steering's row for ``method path`` lists inside ``{envelope: {…}}`` or ``{envelope: [{…}]}``."""
    row = next(line for line in STEERING.read_text(encoding='utf-8').splitlines()
               if line.startswith(f'| {method} | `{path}` |'))
    match = re.search(r'\{' + envelope + r': \[?\{([^}]*)\}', row)
    assert match, row
    return {part.split(':')[0].strip() for part in match.group(1).split(',')}


def test_the_steering_names_the_workspace_create_and_list_answers_keys(world, lambda_context):
    _, created = _call(world, lambda_context, 'POST', '/platform/workspaces', body=BODY)
    _, listed = _call(world, lambda_context, 'GET', '/platform/workspaces')
    assert _documented_keys('POST', '/platform/workspaces', 'workspace') == set(created['workspace'])
    assert _documented_keys('GET', '/platform/workspaces', 'workspaces') == set(listed['workspaces'][0])
    assert 'secret_status' not in set(created['workspace']) | set(listed['workspaces'][0])

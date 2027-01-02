"""workspaces_handler.py and the slug ``default`` (7.110.00, docs/multi-workspace.md "The migration into `default`",
slice M0b): every create route refuses it with the reserved slugs' 400 and writes nothing (a workspace, a trial); a
workspace stored with it before this release is still listed and entered (moto-backed). One case per test."""
from collections.abc import Iterator
from unittest.mock import patch

import pytest
from moto import mock_aws
from moto_helpers import invoke, pk_sk_table, rest_event
from test_workspaces_platform_routes import PAT

import workspaces_handler
from shared import platform_admin_gate
from shared.test.cognito_doubles import live_cognito
from shared.workspace import MembershipCache

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
ANA = {'sub': 'sub-ana', 'cognito:groups': 'users'}
REFUSED = 'slug "default" is reserved: choose another'


@pytest.fixture
def table() -> Iterator:
    with mock_aws(), patch.object(workspaces_handler, 'memberships', MembershipCache()), \
            patch.object(workspaces_handler, 'USER_POOL_ID', 'us-east-1_pool'), \
            patch.object(workspaces_handler, 'get_cognito_idp_client', return_value=live_cognito()), \
            patch.dict('os.environ', {'USER_POOL_ID': 'us-east-1_pool'}), \
            patch.object(platform_admin_gate, 'get_cognito_idp_client', return_value=live_cognito()):
        yield pk_sk_table('workspaces')


@pytest.fixture
def existing(table):
    """A workspace that took the slug ``default`` before 7.110.00, with Ana as its editor."""
    table.put_item(Item={'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': WS})
    table.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'name': 'Default', 'slug': 'default', 'status': 'active'})
    table.put_item(Item={'pk': f'WS#{WS}', 'sk': 'MEMBER#sub-ana', 'role': 'editor'})
    table.put_item(Item={'pk': 'USER#sub-ana', 'sk': f'WS#{WS}', 'name': 'Default', 'slug': 'default',
                         'role': 'editor'})
    return table


def _call(table, lambda_context, method, path, claims, body=None, headers=None):
    event = rest_event(method, path, claims=claims, body=body)
    event['headers'].update(headers or {})
    return invoke(workspaces_handler, event, lambda_context, workspaces=table)


def test_the_platform_create_refuses_the_slug_default_and_writes_nothing(table, lambda_context):
    status, body = _call(table, lambda_context, 'POST', '/platform/workspaces', PAT,
                         body={'name': 'Default', 'slug': 'default'})
    assert (status, body['error'], table.scan()['Items']) == (400, REFUSED, [])


def test_a_trial_create_refuses_the_slug_default_and_writes_nothing(table, lambda_context):
    status, body = _call(table, lambda_context, 'POST', '/platform/workspaces', PAT,
                         body={'name': 'Default', 'slug': 'default', 'trial': {'days': 14}})
    assert (status, body['error'], table.scan()['Items']) == (400, REFUSED, [])


def test_an_existing_workspace_with_the_slug_default_is_still_listed(existing, lambda_context):
    assert _call(existing, lambda_context, 'GET', '/me/workspaces', ANA) == (200, {'workspaces': [
        {'id': WS, 'name': 'Default', 'slug': 'default', 'role': 'editor'}]})


def test_an_existing_workspace_with_the_slug_default_is_still_entered(existing, lambda_context):
    status, body = _call(existing, lambda_context, 'GET', '/me/workspaces/current', ANA, headers={'x-workspace-id': WS})
    assert (status, body['workspace']['slug'], body['workspace']['role']) == (200, 'default', 'editor')

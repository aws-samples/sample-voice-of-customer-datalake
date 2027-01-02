"""``GET`` / ``PUT /users/{username}/category-access`` inside a workspace (7.456.00; the owner's 2026-12-07 choice (a),
docs/multi-workspace.md "Category access per workspace"): with ``X-Workspace-Id`` they read and write that workspace's own row
(``WS#{ws}#CATEGORY_ACCESS``), only for that workspace's admins acting as themselves, only for one of its members, and
against its own categories; without the header they act on the deployment's row as before. Against moto."""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table

from shared.api import clear_categories_cache
from shared.category_access import access_key
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
REN = 'sub-ren'  # the person whose access is set: a member of A
ADA = {'sub': 'sub-ada', 'cognito:username': 'ada', 'cognito:groups': 'users'}  # A's admin, no deployment group
DEPLOYMENT_ADMIN = {'sub': 'sub-dov', 'cognito:username': 'dov', 'cognito:groups': '[admins, users]'}  # not in A
EVE = {'sub': 'sub-eve', 'cognito:username': 'eve', 'cognito:groups': 'users'}  # A's editor


@pytest.fixture
def world(monkeypatch):
    """voc-aggregates with A's categories and the deployment's; voc-workspaces with A (Ada admin, Eve editor, Ren
    viewer) and B (Ren not a member)."""
    clear_categories_cache()
    with mock_aws():
        aggregates = pk_sk_table('aggregates')
        aggregates.put_item(Item={'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': [{'name': 'billing'}]})
        aggregates.put_item(Item={'pk': f'WS#{A.ws}#SETTINGS#categories', 'sk': 'config',
                                  'categories': [{'name': 'returns'}]})
        workspaces = pk_sk_table('workspaces')
        for ws in (A, B):
            workspaces.put_item(Item={'pk': f'WS#{ws.ws}', 'sk': 'META', 'status': 'active', 'name': ws.ws[-4:]})
        for sub, role in (('sub-ada', 'admin'), ('sub-eve', 'editor'), (REN, 'viewer')):
            workspaces.put_item(Item={'pk': f'WS#{A.ws}', 'sk': f'MEMBER#{sub}', 'role': role})
        monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
        yield aggregates
    clear_categories_cache()


def _call(api_gateway_event, lambda_context, aggregates, method, *, claims, ws=None, body=None, sub=REN):
    from users_handler import lambda_handler
    cognito = MagicMock()
    cognito.admin_get_user.return_value = {'UserAttributes': [{'Name': 'sub', 'Value': sub}]}
    headers = {'X-Workspace-Id': ws.ws} if ws else {}
    with patch('users_handler.cognito', cognito), patch('users_handler.aggregates_table', aggregates):
        response = lambda_handler(api_gateway_event(
            method=method, path='/users/ren/category-access', body=body, claims=claims, headers=headers,
        ), lambda_context)
    return response['statusCode'], json.loads(response['body'])


def test_a_workspace_admin_sets_a_members_access_in_that_workspace_only(api_gateway_event, lambda_context, world):
    status, body = _call(api_gateway_event, lambda_context, world, 'PUT', claims=ADA, ws=A,
                         body={'categories': ['returns']})
    assert (status, body['categories']) == (200, ['returns'])
    stored = world.get_item(Key=access_key(REN, workspace=A))['Item']
    assert (stored['categories'], stored['updated_by']) == (['returns'], 'sub-ada')
    assert 'Item' not in world.get_item(Key=access_key(REN, workspace=None))  # the deployment's row untouched
    status, body = _call(api_gateway_event, lambda_context, world, 'GET', claims=ADA, ws=A)
    assert (status, body['all'], body['categories']) == (200, False, ['returns'])


def test_a_save_in_a_workspace_bumps_that_workspaces_config_version_only(api_gateway_event, lambda_context, world):
    """Its cached reads hold the grant (docs/caching.md): a save in A invalidates A's, never the deployment's."""
    from shared.data_version import config_version_key

    status, _body = _call(api_gateway_event, lambda_context, world, 'PUT', claims=ADA, ws=A,
                          body={'categories': ['returns']})
    assert status == 200
    assert 'Item' in world.get_item(Key=config_version_key(A))
    assert 'Item' not in world.get_item(Key=config_version_key())


def test_the_workspaces_own_categories_are_the_grantable_ones(api_gateway_event, lambda_context, world):
    """``billing`` is the deployment's category, not A's: refused inside A."""
    status, _body = _call(api_gateway_event, lambda_context, world, 'PUT', claims=ADA, ws=A,
                          body={'categories': ['billing']})
    assert status == 400
    assert 'Item' not in world.get_item(Key=access_key(REN, workspace=A))


def test_the_deployments_row_is_not_what_a_workspace_reads(api_gateway_event, lambda_context, world):
    world.put_item(Item={**access_key(REN, workspace=None), 'categories': ['billing']})
    status, body = _call(api_gateway_event, lambda_context, world, 'GET', claims=ADA, ws=A)
    assert (status, body['all']) == (200, True)


@pytest.mark.parametrize(('claims', 'method'), [
    (EVE, 'PUT'), (EVE, 'GET'),                          # A's editor: not an admin of A
    (DEPLOYMENT_ADMIN, 'PUT'), (DEPLOYMENT_ADMIN, 'GET'),  # the deployment's admins grant nothing inside A
])
def test_only_the_workspaces_admins_read_or_write_its_rows(api_gateway_event, lambda_context, world, claims, method):
    status, _body = _call(api_gateway_event, lambda_context, world, method, claims=claims, ws=A,
                          body={'categories': ['returns']} if method == 'PUT' else None)
    assert status in (403, 404)  # a non-member's request names a workspace it is not in: the one 404
    assert 'Item' not in world.get_item(Key=access_key(REN, workspace=A))


def test_a_delegated_caller_cannot_set_access(api_gateway_event, lambda_context, world):
    delegated = {**ADA, 'voc:acting_subject': 'sub-ada', 'client_id': 'mcp-client'}
    status, _body = _call(api_gateway_event, lambda_context, world, 'PUT', claims=delegated, ws=A,
                          body={'categories': ['returns']})
    assert status in (401, 403)
    assert 'Item' not in world.get_item(Key=access_key(REN, workspace=A))


def test_a_person_who_is_not_a_member_of_the_workspace_is_the_one_404(api_gateway_event, lambda_context, world):
    status, _body = _call(api_gateway_event, lambda_context, world, 'PUT', claims=ADA, ws=A,
                          body={'categories': ['returns']}, sub='sub-outsider')
    assert status == 404
    assert 'Item' not in world.get_item(Key=access_key('sub-outsider', workspace=A))


def test_without_a_workspace_the_deployments_admins_set_the_deployments_row(api_gateway_event, lambda_context,
                                                                             world):
    status, _body = _call(api_gateway_event, lambda_context, world, 'PUT', claims=DEPLOYMENT_ADMIN,
                          body={'categories': ['billing']})
    assert status == 200
    assert world.get_item(Key=access_key(REN, workspace=None))['Item']['categories'] == ['billing']
    assert 'Item' not in world.get_item(Key=access_key(REN, workspace=A))

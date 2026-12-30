"""``/users/{username}/category-access`` inside a workspace names a member by their sub (7.458.00, the Members page's
editor): a path that is one of that workspace's members' subs is that member, with no lookup in the user pool, so the
row saved is the person the page shows (a member row's email is a copy kept since they joined; an address that
changed or was reused could name another account). Any other name resolves through the user pool as before, and
without ``X-Workspace-Id`` a name is always the user pool's (the deployment's rows are not a workspace's members').
Against moto."""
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
REN = 'sub-ren'  # a viewer of A
ADA = {'sub': 'sub-ada', 'cognito:username': 'ada', 'cognito:groups': 'users'}  # A's admin
DEPLOYMENT_ADMIN = {'sub': 'sub-dov', 'cognito:username': 'dov', 'cognito:groups': '[admins, users]'}

#: Each table's rows: the deployment's categories and A's own; A with Ada (admin) and Ren (viewer).
SEED = {
    'aggregates': [
        {'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': [{'name': 'billing'}]},
        {'pk': f'WS#{A.ws}#SETTINGS#categories', 'sk': 'config', 'categories': [{'name': 'returns'}]},
    ],
    'workspaces': [
        {'pk': f'WS#{A.ws}', 'sk': 'META', 'status': 'active', 'name': 'acme'},
        {'pk': f'WS#{A.ws}', 'sk': 'MEMBER#sub-ada', 'role': 'admin'},
        {'pk': f'WS#{A.ws}', 'sk': f'MEMBER#{REN}', 'role': 'viewer'},
    ],
}


@pytest.fixture
def world(monkeypatch):
    """voc-aggregates (yielded) and voc-workspaces, seeded from ``SEED``."""
    monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
    clear_categories_cache()
    with mock_aws():
        tables = {name: pk_sk_table(name) for name in SEED}
        for name, rows in SEED.items():
            for row in rows:
                tables[name].put_item(Item=row)
        yield tables['aggregates']
    clear_categories_cache()


def _put(api_gateway_event, lambda_context, aggregates, name, body, *, claims=ADA, ws: WorkspaceScope | None = A,
         pool_sub='sub-other'):
    """PUT ``/users/{name}/category-access``; the user pool, if asked, answers ``pool_sub`` (another account)."""
    from users_handler import lambda_handler
    event = api_gateway_event(method='PUT', path=f'/users/{name}/category-access', body=body, claims=claims,
                              headers={} if ws is None else {'X-Workspace-Id': ws.ws})
    answer = {'UserAttributes': [{'Name': 'sub', 'Value': pool_sub}]}
    pool = MagicMock()
    pool.admin_get_user.return_value = answer
    with patch('users_handler.aggregates_table', aggregates), patch('users_handler.cognito', pool):
        response = lambda_handler(event, lambda_context)
    return response['statusCode'], json.loads(response['body']), pool


def test_a_members_sub_names_that_member_with_no_user_pool_lookup(api_gateway_event, lambda_context, world):
    status, body, cognito = _put(api_gateway_event, lambda_context, world, REN, {'categories': ['returns']})
    assert (status, body['categories']) == (200, ['returns'])
    assert world.get_item(Key=access_key(REN, workspace=A))['Item']['categories'] == ['returns']
    cognito.admin_get_user.assert_not_called()


def test_any_other_name_in_a_workspace_resolves_through_the_user_pool(api_gateway_event, lambda_context, world):
    """An email (or a username) is still the user pool's: here it names Ren's account, saved as Ren's row."""
    status, _body, cognito = _put(api_gateway_event, lambda_context, world, 'ren%40example.com',
                                  {'categories': ['returns']}, pool_sub=REN)
    assert status == 200
    assert world.get_item(Key=access_key(REN, workspace=A))['Item']['categories'] == ['returns']
    cognito.admin_get_user.assert_called_once()


def test_without_a_workspace_a_sub_is_not_taken_as_a_member(api_gateway_event, lambda_context, world):
    """The deployment's route resolves every name through the user pool (a sub there is not a member's)."""
    status, _body, cognito = _put(api_gateway_event, lambda_context, world, REN, {'categories': ['billing']},
                                  claims=DEPLOYMENT_ADMIN, ws=None, pool_sub='sub-other')
    assert status == 200
    cognito.admin_get_user.assert_called_once()
    assert 'Item' not in world.get_item(Key=access_key(REN, workspace=None))
    assert world.get_item(Key=access_key('sub-other', workspace=None))['Item']['categories'] == ['billing']

"""DELETE /users/{username} keeps the person's category access rows, the deployment's and each workspace's (7.456.00,
TENETS.md D2: access rules are kept, never thrown away). A row names a sub and category and source names, no email or
name, so an erasure has nothing to erase in it; a workspace's rows go with that workspace's hard delete (the
``category_access`` sweep). Keeping them also means a token issued before the delete stays restricted. Against moto
and the Cognito double of test_users_delete_memberships.py."""
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from handler_events_fixtures import call_route
from moto import mock_aws
from test_users_delete_memberships import ADMIN_CALLER, WS, _cognito, _member

import users_handler
from shared.category_access import access_key
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

GUS = 'sub-gus'


@pytest.fixture
def tables() -> Iterator[Any]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        aggregates = create_pk_sk_table('test-aggregates', resource)
        workspaces = create_pk_sk_table('test-workspaces', resource)
        workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'name': 'Acme Outfitters', 'slug': 'acme',
                                  'status': 'active'})
        _member(workspaces, GUS, 'viewer')
        aggregates.put_item(Item={**access_key(GUS, workspace=None), 'categories': ['billing']})
        aggregates.put_item(Item={**access_key(GUS, workspace=WorkspaceScope(WS)), 'categories': ['returns']})
        with patch.object(users_handler, 'aggregates_table', aggregates), \
                patch.object(users_handler, 'workspaces_table', workspaces):
            yield aggregates


def test_a_users_delete_keeps_their_category_access_rows(api_gateway_event, lambda_context, tables):
    with patch.object(users_handler, 'cognito', _cognito()):
        response, _decoded = call_route(users_handler.lambda_handler, api_gateway_event, lambda_context,
                                        method='DELETE', path='/users/gus', claims=ADMIN_CALLER)
    assert response['statusCode'] == 200
    rows = {row['pk']: row['categories'] for row in tables.scan()['Items']}
    assert rows == {'CATEGORY_ACCESS': ['billing'], f'WS#{WS}#CATEGORY_ACCESS': ['returns']}

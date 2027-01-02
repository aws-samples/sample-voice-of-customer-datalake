"""A member's removal from a workspace (``DELETE /me/workspaces/current/members/{sub}``) keeps their category access
row there (7.456.00, TENETS.md D2: access rules are kept): the workspaces API reaches no access row, and a person added
back finds the restriction their admins set. The row goes with the workspace's hard delete. Moto, on the member
routes' world."""
from unittest.mock import patch

import pytest
from moto_helpers import pk_sk_table
from test_workspaces_members_routes import ADA, MEMBERS, VIC, WS, _call, world  # noqa: F401 (world: the fixture)

import workspaces_handler
from shared.category_access import access_key
from shared.ws_repo import WorkspaceScope


@pytest.fixture
def aggregates(world):  # noqa: F811 (the imported fixture, used by name)
    assert world.table is not None  # inside the world's moto
    table = pk_sk_table('aggregates')
    table.put_item(Item={**access_key(VIC['sub'], workspace=WorkspaceScope(WS)), 'categories': ['delivery']})
    with patch.object(workspaces_handler, 'AGGREGATES_TABLE', 'aggregates'):
        yield table


def test_removing_a_member_keeps_their_access_row(world, aggregates, lambda_context):  # noqa: F811
    status, _body = _call(world, lambda_context, 'DELETE', f'{MEMBERS}/{VIC["sub"]}', claims=ADA)
    assert status == 200
    assert aggregates.get_item(Key=access_key(VIC['sub'], workspace=WorkspaceScope(WS)))['Item']['categories'] == [
        'delivery']

"""The control plane in the workspace the cut-over's mark names (M3-2, 7.551.00; docs/multi-workspace.md,
"The cut-over mark", step 4: default is read-only from the mark until step 7).

While the freeze stands, every control-plane write in the marked workspace is refused with the 503 and writes nothing:
a member add (an existing account's too), a role change (a promotion and a demotion alike), the workspace's rename, a
plugin, an export and its link, the workspace's delete, and a platform admin's delete cancel or resume and trial
extend or convert of it (those name it by their path, so the handler asks itself). What removes access goes on: a
member's removal. The same writes in another workspace go on (past the freeze; their own answer). Built on
test_workspaces_members_routes.py's world.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
import test_workspaces_members_routes as members
from test_workspaces_members_routes import MEMBERS, PAT, WS

from shared import deployment_freeze_routes
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING

world = members.world
freeze = freeze_fixtures.freeze

#: Another workspace than the one the mark names.
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
#: A valid delete request (test_workspaces_delete_routes.py's).
DELETE_BODY = {'confirm_slug': 'acme', 'legal_basis': 'Customer contract ended (ticket 4512)'}


@pytest.fixture(autouse=True)
def hard_delete_on() -> Iterator[None]:
    """The delete's and the resume's flag on, so they reach the freeze's check (off, they answer 403 first)."""
    with patch.dict('os.environ', {'WORKSPACE_HARD_DELETE': 'true'}):
        yield


#: The control plane's writes in the marked workspace by its header (method, path, body).
BY_THE_HEADER: tuple[tuple[str, str, Any], ...] = (
    ('POST', MEMBERS, {'email': 'nia@example.com', 'role': 'editor'}),
    ('PUT', f'{MEMBERS}/sub-vic', {'role': 'admin'}),
    ('PUT', f'{MEMBERS}/sub-edi', {'role': 'viewer'}),
    ('PUT', '/me/workspaces/current', {'name': 'Renamed'}),
    ('PUT', '/me/workspaces/current/plugins/webscraper', {'enabled': False}),
    ('POST', '/me/workspaces/current/export', {}),
    ('POST', '/me/workspaces/current/export/link', {}),
    ('POST', '/me/workspaces/current/delete', DELETE_BODY),
)
#: A platform admin's writes of the marked workspace by its path (no header).
BY_THE_PATH: tuple[tuple[str, Any], ...] = (
    ('delete/cancel', {}), ('delete/resume', {}), ('trial/extend', {'days': 30}), ('trial/convert', {}),
)


def _rows(world: Any) -> list[dict]:
    return sorted(world.table.scan()['Items'], key=lambda row: (row['pk'], row['sk']))


def _ids(cases: tuple[tuple[Any, ...], ...]) -> list[str]:
    return [f'{case[0]} {case[1]}' if len(case) == 3 else str(case[0]) for case in cases]


@pytest.mark.parametrize(('method', 'path', 'body'), BY_THE_HEADER, ids=_ids(BY_THE_HEADER))
def test_a_control_plane_write_in_the_marked_workspace_is_refused_and_writes_nothing(world, lambda_context, freeze,
                                                                                    method, path, body):
    freeze(True, mark=WS)
    before = _rows(world)
    assert members._call(world, lambda_context, method, path, body=body) == (503, MOVING)
    assert _rows(world) == before
    world.cognito.admin_create_user.assert_not_called()


@pytest.mark.parametrize(('action', 'body'), BY_THE_PATH, ids=_ids(BY_THE_PATH))
def test_a_platform_admins_write_of_the_marked_workspace_by_its_path_is_refused_and_writes_nothing(
        world, lambda_context, freeze, action, body):
    freeze(True, mark=WS)
    before = _rows(world)
    assert members._call(world, lambda_context, 'POST', f'/platform/workspaces/{WS}/{action}', claims=PAT,
                         body=body, ws=None) == (503, MOVING)
    assert _rows(world) == before


@pytest.mark.parametrize(('method', 'path', 'body'), [case for case in BY_THE_HEADER if case[1].startswith(MEMBERS)]
                         + [('POST', '/me/workspaces/current/delete', DELETE_BODY)],
                         ids=['add', 'promote', 'demote', 'delete'])
def test_the_member_add_the_role_change_and_the_delete_refuse_in_the_handler_too(world, lambda_context, freeze,
                                                                                method, path, body):
    """The handler asks itself (a caller outside the middleware, or a registry entry that let the route through)."""
    freeze(True, mark=WS)
    before = _rows(world)
    with patch.object(deployment_freeze_routes, 'refused_in_the_marked_workspace', return_value=False):
        assert members._call(world, lambda_context, method, path, body=body) == (503, MOVING)
    assert _rows(world) == before


def test_a_members_removal_in_the_marked_workspace_goes_on(world, lambda_context, freeze):
    """What removes access stays open (deployment_freeze_routes.REMOVES_ACCESS)."""
    freeze(True, mark=WS)
    assert members._call(world, lambda_context, 'DELETE', f'{MEMBERS}/sub-vic') == (200, {'removed': 'sub-vic'})
    assert members._role(world, 'sub-vic') is None


def _outcome(answer: Any) -> str:
    """What an answer says, short: its error's words, or the name of what a success returns."""
    if isinstance(answer, dict) and 'error' in answer:
        return str(answer['error'])
    return ','.join(sorted(answer)) if isinstance(answer, dict) else repr(answer)


#: Each write's own answer in another workspace than the marked one, in this world (no export or delete function, no
#: trial, no delete under way, no plugin offered, the hard delete on): past the freeze, exactly as without it, so a
#: route broken some other way fails here too.
ELSEWHERE: dict[str, tuple[int, str]] = {
    f'POST {MEMBERS}': (201, 'member'),
    f'PUT {MEMBERS}/sub-vic': (200, 'member'),
    f'PUT {MEMBERS}/sub-edi': (200, 'member'),
    'PUT /me/workspaces/current': (404, 'Workspace not found'),
    'PUT /me/workspaces/current/plugins/webscraper': (404, 'Plugin not found'),
    'POST /me/workspaces/current/export': (500, 'Export function not configured'),
    'POST /me/workspaces/current/export/link': (500, 'Failed to sign the download link'),
    'POST /me/workspaces/current/delete': (500, 'Delete function not configured'),
    'delete/cancel': (404, 'No delete of this workspace'),
    'delete/resume': (500, 'Delete function not configured'),
    'trial/extend': (404, 'Trial not found'),
    'trial/convert': (404, 'Trial not found'),
}


@pytest.mark.parametrize(('method', 'path', 'body'), BY_THE_HEADER, ids=_ids(BY_THE_HEADER))
def test_the_same_writes_in_another_workspace_than_the_marked_one_go_on(world, lambda_context, freeze, method, path,
                                                                       body):
    """Past the freeze: each route gives its own answer, as without the freeze."""
    freeze(True, mark=OTHER)
    status, answer = members._call(world, lambda_context, method, path, body=body)
    assert (status, _outcome(answer)) == ELSEWHERE[f'{method} {path}']


@pytest.mark.parametrize(('action', 'body'), BY_THE_PATH, ids=_ids(BY_THE_PATH))
def test_a_platform_admins_write_of_another_workspace_goes_on(world, lambda_context, freeze, action, body):
    freeze(True, mark=OTHER)
    status, answer = members._call(world, lambda_context, 'POST', f'/platform/workspaces/{WS}/{action}', claims=PAT,
                                   body=body, ws=None)
    assert (status, _outcome(answer)) == ELSEWHERE[action]


def test_the_removals_are_the_control_planes_only_routes_open_in_the_marked_workspace():
    control_plane = {route for table in deployment_freeze_routes.EXEMPT.values() for route, exemption in table.items()
                     if exemption.kind == deployment_freeze_routes.CONTROL_PLANE}
    removes = deployment_freeze_routes.REMOVES_ACCESS
    assert removes <= control_plane
    assert removes == frozenset({
        'DELETE /me/workspaces/current/members/<sub>', 'PUT /users/<username>/disable', 'DELETE /users/<username>',
        'PUT /users/<username>/platform-admin', 'DELETE /connect/tokens/<token_id>',
        'DELETE /connect/oauth/grants/<grant_id>', 'POST /oauth/revoke', 'POST /unsubscribe'})
    assert sorted(route for route in control_plane if not deployment_freeze_routes.refused_in_the_marked_workspace(
        route) and route not in removes) == []
    # The posted reads and the row-routed paths are not refused by it (they write nothing, or check their own route).
    assert not deployment_freeze_routes.refused_in_the_marked_workspace('POST /workflows/validate')
    assert not deployment_freeze_routes.refused_in_the_marked_workspace('POST /feedback-forms/<form_id>/submit')
    assert not deployment_freeze_routes.refused_in_the_marked_workspace('POST /plain')

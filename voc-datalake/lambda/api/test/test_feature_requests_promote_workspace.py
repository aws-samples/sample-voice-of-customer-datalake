"""A board request's Promote in a workspace (8.00.00, shared/feature_requests_routes.py ``promote_request``,
shared/feature_requests_promote.py): the "Requests: …" list, its people and the project link are written in the
board's workspace, linked to that workspace's project; its admins and an entered platform admin promote, its editors
and viewers are refused; a public board page's header is refused (test_feature_boards_public_workspace.py); a project of another workspace reads as missing; a request that names no workspace keeps
the deployment's rows (api/test/test_engagement_feature_requests.py, as before)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from cross_workspace_worlds import (
    _BOARD_IDS,
    _PROMOTE_PROJECTS,
    A_MARK,
    ADA,
    ADA_MEMBER_ONLY,
    WS_A,
    WS_B,
    World,
    engagement_world,
)

from shared.feature_requests_store import request_key
from shared.ws_repo import WorkspaceScope

A_IDS, B_IDS = _BOARD_IDS['A'], _BOARD_IDS['B']
#: A's project, and a project only B holds (another workspace's row).
P_A, P_B = _PROMOTE_PROJECTS['A'], _PROMOTE_PROJECTS['B']
#: A deployment admin (the ``admins`` group) who is only a viewer of A (cross_workspace_worlds.py seeds sub-vic).
VIC_DEPLOYMENT_ADMIN = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': '[admins, users]'}
VIC_VIEWER = {**VIC_DEPLOYMENT_ADMIN, 'cognito:groups': 'users'}
#: Ada (A's admin, no member of B) with the platform admins' group in her token; the live check confirms it.
PLATFORM_ADA = {**ADA, 'cognito:groups': '[platform-admins, users]'}


@pytest.fixture
def world(lambda_context: Any) -> Iterator[World]:
    """The boards' world: A's project in A, B's in B, the deployment's under A's id (``_PROMOTE_PROJECTS``)."""
    with engagement_world(lambda_context) as found:
        yield found


def _participants_rows() -> list[dict[str, Any]]:
    from shared import engagement_config

    return engagement_config.participants_table().scan()['Items']


def _request_row(scope: WorkspaceScope | None, request_id: str) -> dict[str, Any]:
    from shared import engagement_config

    return engagement_config.feature_requests_table().get_item(Key=request_key(request_id, workspace=scope))['Item']


def _promote(world: World, ws: str | None, project_id: str, *, request_id: str = A_IDS['request_id'],
             caller: dict | None = None) -> tuple[int, dict]:
    return world.call('POST', f'/feature-requests/{request_id}/promote', ws=ws, body={'project_id': project_id},
                      **({} if caller is None else {'caller': caller}))


def test_a_workspace_admin_promotes_into_that_workspaces_people_list_and_project(world):
    status, body = _promote(world, WS_A, P_A, caller=ADA_MEMBER_ONLY)
    assert status == 200
    assert (body['list']['name'], body['added'], body['request']['project_id']) == (
        f'Requests: {A_MARK} offline mode', 1, P_A)
    rows = _participants_rows()
    # Every row the Promote wrote is A's: the person, the list, its member rows and the link to A's project.
    assert rows
    assert all(str(row['pk']).startswith(f'WS#{WS_A}#') for row in rows)
    assert {(row['pk'], row['sk']) for row in rows} >= {(f'WS#{WS_A}#PROJECT#{P_A}', f"LIST#{body['list']['list_id']}")}
    assert _request_row(WorkspaceScope(WS_A), A_IDS['request_id'])['list_id'] == body['list']['list_id']
    # The deployment's request under the same id is untouched.
    assert 'project_id' not in _request_row(None, A_IDS['request_id'])


def test_promote_in_a_workspace_reads_another_workspaces_project_as_missing(world):
    status, _ = _promote(world, WS_A, P_B, caller=ADA_MEMBER_ONLY)
    assert status == 404
    assert _participants_rows() == []
    assert 'project_id' not in _request_row(WorkspaceScope(WS_A), A_IDS['request_id'])


@pytest.mark.parametrize('caller', [VIC_VIEWER, VIC_DEPLOYMENT_ADMIN], ids=['viewer', 'deployment-admin-viewer'])
def test_a_workspace_viewer_is_refused_whatever_the_deployments_group(world, caller):
    status, _ = _promote(world, WS_A, P_A, caller=caller)
    assert status == 403
    assert _participants_rows() == []


def test_an_entered_platform_admin_promotes_in_a_workspace_they_are_no_member_of(world):
    world.doubles['cognito'].admin_list_groups_for_user.return_value = {
        'Groups': [{'GroupName': 'platform-admins'}, {'GroupName': 'users'}]}
    status, body = _promote(world, WS_B, P_B, request_id=B_IDS['request_id'], caller=PLATFORM_ADA)
    assert status == 200
    assert body['request']['project_id'] == P_B
    assert all(str(row['pk']).startswith(f'WS#{WS_B}#') for row in _participants_rows())


def test_without_a_workspace_the_deployments_admin_promotes_the_deployments_request(world):
    status, body = _promote(world, None, P_A, caller=ADA)
    assert status == 200
    assert not any(str(row['pk']).startswith('WS#') for row in _participants_rows())
    assert body['request']['project_id'] == P_A
    assert 'project_id' not in _request_row(WorkspaceScope(WS_A), A_IDS['request_id'])

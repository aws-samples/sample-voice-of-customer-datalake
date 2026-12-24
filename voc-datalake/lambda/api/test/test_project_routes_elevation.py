"""A platform admin who is also a member of the workspace: their own project reads write no elevation row (7.241.00).

Beside test_project_routes_workspace.py, whose world it uses (that module is imported by other test modules, so this
guard lives in its own file and their digests stay as accepted)."""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import patch

import pytest
from test_project_routes_workspace import P_A, VI, WS_A, _ids
from test_project_routes_workspace import world as world  # (the module's world, a fixture)

#: Vi, A's viewer (an editor of A's project), also a platform admin: live-checked, she enters A as admin.
VI_PLATFORM_ADMIN = {**VI, 'cognito:groups': '[admins, platform-admins, users]'}


def _entry_rows() -> list[dict]:
    from shared import request_workspace

    workspaces = request_workspace.cached_table('WORKSPACES_TABLE')
    return workspaces.query(KeyConditionExpression='pk = :pk',
                            ExpressionAttributeValues={':pk': f'AUDIT#WS#{WS_A}'})['Items']


@pytest.fixture
def live_platform_admin() -> Iterator[None]:
    from shared import request_workspace

    with patch.object(request_workspace, 'confirm_live_platform_admin', return_value=True):
        yield


@pytest.mark.usefixtures('live_platform_admin')
def test_a_member_platform_admins_project_list_and_page_write_no_elevation_row(world):
    """A guard, not a regression test (it passed before 7.241.00 too): the list and the page of a project shared
    with her write no row, because the projects API resolves without the
    elevation (``elevate=False``), and the email redaction decides by her own access (``member_allows``). She sees
    the emails only where her own role manages: none here."""
    for _ in range(3):
        status, answer = world('GET', '/projects', VI_PLATFORM_ADMIN, ws=WS_A)
        assert (status, _ids(answer)) == (200, [P_A])
        assert 'owner_email' not in answer['projects'][0]
    assert world('GET', f'/projects/{P_A}', VI_PLATFORM_ADMIN, ws=WS_A)[0] == 200
    assert _entry_rows() == []

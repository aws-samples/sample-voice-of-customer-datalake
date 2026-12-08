"""The feedback boards' routes in a workspace, B2a (shared/feature_boards_routes.py, feature_requests_routes.py,
shared/feature_boards_access.py ``scope_in``): the request's workspace is resolved first and its boards are its own
(the cross-workspace suite, api/test/cross_workspace_worlds.py ``engagement_world``, proves each route keeps to it);
here, what that suite does not: who is a board admin there, what a workspace's request and board do not do yet, and
the routes still the deployment's only, refused in any workspace (default too)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock

import pytest
from cross_workspace_worlds import (
    _BOARD_IDS,
    ADA,
    ADA_MEMBER_ONLY,
    BEA,
    WS_A,
    WS_B,
    World,
    _seed_workspace,
    engagement_world,
)

from shared.feature_boards_access import NOT_FILED_IN_WORKSPACE_YET, NOT_IN_WORKSPACE_YET

#: A deployment admin (the ``admins`` group) who is only a viewer of A (cross_workspace_worlds.py seeds sub-vic).
VIC_DEPLOYMENT_ADMIN = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': '[admins, users]'}
BOARD = {'name': 'Roadmap', 'template': 'blank'}
A_IDS, B_IDS = _BOARD_IDS['A'], _BOARD_IDS['B']
#: A workspace with the reserved slug default (well formed; seeded only where a test needs it).
WS_DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DB'
#: Every board-admin write, each on A's rows: (method, path, body).
ADMIN_WRITES = (
    pytest.param('PUT', f"/feature-requests/boards/{A_IDS['board_ref']}", {'name': 'Renamed'}, id='board-edit'),
    pytest.param('DELETE', f"/feature-requests/boards/{A_IDS['empty_board']}", None, id='board-delete'),
    pytest.param('PUT', f"/feature-requests/{A_IDS['request_id']}/status", {'status': 'done'}, id='request-status'),
    pytest.param('DELETE', f"/feature-requests/{A_IDS['request_id']}", None, id='request-delete'),
)


@pytest.fixture
def world(lambda_context: Any) -> Iterator[World]:
    with engagement_world(lambda_context) as found:
        yield found


def test_in_a_workspace_its_admins_are_the_board_admins_never_the_deployments_group(world):
    status, _ = world.call('POST', '/feature-requests/boards', ws=WS_A, body=BOARD, caller=VIC_DEPLOYMENT_ADMIN)
    assert status == 403
    status, body = world.call('POST', '/feature-requests/boards', ws=WS_A, body=BOARD, caller=ADA_MEMBER_ONLY)
    assert status == 201
    assert body['board']['name'] == 'Roadmap'


def test_without_a_workspace_the_deployments_admins_are_the_board_admins_as_before(world):
    status, _ = world.call('POST', '/feature-requests/boards', ws=None, body=BOARD, caller=ADA_MEMBER_ONLY)
    assert status == 403
    status, _ = world.call('POST', '/feature-requests/boards', ws=None, body=BOARD, caller=VIC_DEPLOYMENT_ADMIN)
    assert status == 201


def test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before(world):
    """They hold the person's address and name, which an erasure by email does not reach in a workspace before B4
    (tenet D5): refused there once the board or request is found; the deployment's stored and enriched as before."""
    request = {'board': A_IDS['board_ref'], 'title': 'Dark mode', 'description': 'Please'}
    _, before = world.call('GET', '/feature-requests', ws=WS_A, query={'board': A_IDS['board_ref']})
    status, body = world.call('POST', '/feature-requests', ws=WS_A, body=request, caller=ADA)
    assert (status, body['error']) == (400, NOT_FILED_IN_WORKSPACE_YET)
    status, body = world.call('POST', f"/feature-requests/{A_IDS['request_id']}/supports", ws=WS_A, body={}, caller=ADA)
    assert (status, body['error']) == (400, NOT_FILED_IN_WORKSPACE_YET)
    _, after = world.call('GET', '/feature-requests', ws=WS_A, query={'board': A_IDS['board_ref']})
    assert after['requests'] == before['requests']
    assert not world.doubles['enrich'].called
    status, _ = world.call('POST', '/feature-requests', ws=None, body=request, caller=ADA)
    assert status == 201
    assert world.doubles['enrich'].called


def test_a_workspaces_edits_write_no_raw_copy_and_queue_no_enrichment_the_deployments_do(world, monkeypatch):
    """The raw copies (the deployment's source profile) and the enrichment's self-invoke (no workspace in its message)
    are the deployment's only until B2b: a request's edit or a +1's edit in A reaches neither; the same edits without
    the header (the deployment's rows under A's ids) reach both, as before."""
    from shared import feature_requests_routes as routes

    archive_request, archive_support = MagicMock(name='archive_request'), MagicMock(name='archive_support')
    monkeypatch.setattr(routes, 'archive_request', archive_request)
    monkeypatch.setattr(routes, 'archive_support', archive_support)
    request = f"/feature-requests/{A_IDS['request_id']}"
    support = f"{request}/supports/{A_IDS['support_id']}"
    assert world.call('PUT', request, ws=WS_A, body={'title': 'Renamed'})[0] == 200
    assert world.call('PUT', support, ws=WS_A, body={})[0] == 200
    assert (archive_request.called, archive_support.called, world.doubles['enrich'].called) == (False, False, False)
    assert world.call('PUT', request, ws=None, body={'title': 'Renamed'})[0] == 200
    assert world.call('PUT', support, ws=None, body={})[0] == 200
    assert (archive_request.called, archive_support.called, world.doubles['enrich'].called) == (True, True, True)


@pytest.mark.parametrize(('method', 'path', 'body'), ADMIN_WRITES)
def test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group(world, method, path, body):
    status, _ = world.call(method, path, ws=WS_A, body=body, caller=VIC_DEPLOYMENT_ADMIN)
    assert status == 403
    status, _ = world.call(method, path, ws=WS_A, body=body, caller=ADA_MEMBER_ONLY)
    assert status in {200, 201}


def test_a_workspaces_board_has_no_share_link_the_deployments_has(world):
    """The public /board/{slug} page opens the deployment's board of that slug: a workspace's board shares none (B3)."""
    for ws in (WS_A, None):
        status, listed = world.call('GET', '/feature-requests/boards', ws=ws)
        assert status == 200
        status, read = world.call('GET', '/feature-requests', ws=ws, query={'board': A_IDS['board_ref']})
        assert status == 200
        links = {board['share_url'] for board in listed['boards']} | {read['board']['share_url']}
        if ws is None:
            assert all(link.startswith('https://voc.example.com/board/') for link in links)
        else:
            assert links == {''}


@pytest.mark.parametrize(('method', 'path'), [
    pytest.param('GET', '/feature-requests/insights', id='insights'),
    pytest.param('POST', '/feature-requests/insights/enrich', id='enrich'),
    pytest.param('GET', '/feature-requests/search', id='search'),
])
def test_insights_and_search_are_refused_in_a_workspace_and_answer_outside(world, method, path):
    status, body = world.call(method, path, ws=WS_A)
    assert (status, body['error']) == (400, NOT_IN_WORKSPACE_YET)
    status, _ = world.call(method, path, ws=None)
    assert status == 200


def test_promote_is_refused_in_default_whose_requests_are_its_own(world):
    """Before, default passed Promote's refusal (its projects are the deployment's) and promoted the deployment's
    request of that id; default's requests are its own now."""
    from shared import request_workspace

    _seed_workspace(request_workspace.cached_table(), WS_DEFAULT, 'Default', 'default', {'sub-ada': 'admin'})
    status, body = world.call('POST', f"/feature-requests/{A_IDS['request_id']}/promote", ws=WS_DEFAULT,
                              body={'project_id': 'proj_x'})
    assert (status, body['error']) == (400, NOT_IN_WORKSPACE_YET)


def test_a_board_deleted_with_its_requests_in_a_workspace_leaves_every_other_place_whole(world):
    from shared import engagement_config

    path = f"/feature-requests/boards/{A_IDS['board_ref']}"
    done = False
    for _ in range(5):  # the delete's pages (one here)
        status, body = world.call('DELETE', path, ws=WS_A, query={'with_requests': 'true'})
        assert status == 200
        done = body['done']
        if done:
            break
    assert done
    request = f"/feature-requests/{A_IDS['request_id']}"
    assert world.call('GET', path, ws=WS_A)[0] == 404
    assert world.call('GET', request, ws=WS_A)[0] == 404
    status, kept = world.call('GET', request, ws=None)
    assert (status, len(kept['supports'])) == (200, 1)
    assert world.call('GET', path, ws=None)[0] == 200
    assert world.call('GET', f"/feature-requests/boards/{B_IDS['board_ref']}", ws=WS_B, caller=BEA)[0] == 200
    audit = engagement_config.feature_requests_table().query(
        KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': 'AUDIT#delete'})['Items']
    assert audit
    assert {row['target'].get('workspace') for row in audit} == {WS_A}

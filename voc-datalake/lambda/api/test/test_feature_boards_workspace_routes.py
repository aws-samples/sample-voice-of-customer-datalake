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
    _REPORTER,
    A_MARK,
    ADA,
    ADA_MEMBER_ONLY,
    BEA,
    WS_A,
    WS_B,
    World,
    _seed_boards,
    _seed_workspace,
    engagement_world,
)

from shared.feature_boards_access import NOT_IN_WORKSPACE_YET
from shared.feature_requests_store import support_id_for as _support_id_for

#: A deployment admin (the ``admins`` group) who is only a viewer of A (cross_workspace_worlds.py seeds sub-vic).
VIC_DEPLOYMENT_ADMIN = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': '[admins, users]'}
#: The same viewer of A as a plain app user, in no deployment group but ``users``.
VIC_VIEWER = {**VIC_DEPLOYMENT_ADMIN, 'cognito:groups': 'users'}
BOARD = {'name': 'Roadmap', 'template': 'blank'}
A_IDS, B_IDS = _BOARD_IDS['A'], _BOARD_IDS['B']
#: A workspace with the reserved slug default (well formed; seeded only where a test needs it).
WS_DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DB'
#: The board-admin writes on A's rows of a board, a request and its status: (method, path, body).
A_ROW_ADMIN_WRITES = (
    pytest.param('DELETE', f"/feature-requests/boards/{A_IDS['empty_board']}", None, id='board-delete'),
    pytest.param('PUT', f"/feature-requests/{A_IDS['request_id']}/status", {'status': 'done'}, id='request-status'),
    pytest.param('DELETE', f"/feature-requests/{A_IDS['request_id']}", None, id='request-delete'),
)
#: Every board-admin write, each on A's rows: (method, path, body).
ADMIN_WRITES = (
    pytest.param('PUT', f"/feature-requests/boards/{A_IDS['board_ref']}", {'name': 'Renamed'}, id='board-edit'),
    *A_ROW_ADMIN_WRITES,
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


def _titles(world: World, ws: str | None) -> list[str]:
    status, listed = world.call('GET', '/feature-requests', ws=ws, query={'board': A_IDS['board_ref']})
    assert status == 200
    return sorted(str(item['title']) for item in listed['requests'])


def test_a_member_and_a_viewer_file_and_plus_one_in_a_workspace_stored_and_enriched_there(world, monkeypatch):
    """7.557.00, the owner's F3 (a) and viewers (a): in A, its admin and its viewer (Vic, a plain app user there)
    file a request and +1 one, as every app user does on the deployment's boards. Each is A's own: listed in A only,
    archived in A (``archive_*`` given A's scope) and enriched naming A; the deployment's boards are untouched."""
    from shared import feature_requests_routes as routes
    from shared.ws_repo import WorkspaceScope

    archive_request, archive_support = MagicMock(name='archive_request'), MagicMock(name='archive_support')
    monkeypatch.setattr(routes, 'archive_request', archive_request)
    monkeypatch.setattr(routes, 'archive_support', archive_support)
    deployments = _titles(world, None)
    for caller, title in ((ADA, 'Dark mode'), (VIC_VIEWER, 'Offline sync')):
        body = {'board': A_IDS['board_ref'], 'title': title, 'description': 'Please'}
        status, created = world.call('POST', '/feature-requests', ws=WS_A, body=body, caller=caller)
        assert status == 201, created
        assert archive_request.call_args.args[1] == WorkspaceScope(WS_A)
        assert world.doubles['enrich'].call_args.args[1].get('workspace_id') == WS_A
    status, supported = world.call('POST', f"/feature-requests/{A_IDS['request_id']}/supports", ws=WS_A, body={},
                                   caller=VIC_VIEWER)
    assert status == 201, supported
    assert archive_support.call_args.args[1] == WorkspaceScope(WS_A)
    assert {'Dark mode', 'Offline sync'} <= set(_titles(world, WS_A))
    assert _titles(world, None) == deployments


def test_a_viewer_edits_their_own_request_and_nothing_an_admin_does(world):
    """A viewer posts as a member and edits their own request; a board's settings, a status or a delete stay its
    admins' (the 403 of ``test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group``)."""
    body = {'board': A_IDS['board_ref'], 'title': 'Offline sync', 'description': 'Please'}
    status, created = world.call('POST', '/feature-requests', ws=WS_A, body=body, caller=VIC_VIEWER)
    assert status == 201, created
    mine = created['request']['request_id']
    status, edited = world.call('PUT', f'/feature-requests/{mine}', ws=WS_A, body={'title': 'Offline sync, please'},
                                caller=VIC_VIEWER)
    assert (status, edited['request']['title']) == (200, 'Offline sync, please')
    status, _ = world.call('PUT', f'/feature-requests/{mine}/status', ws=WS_A, body={'status': 'done'},
                           caller=VIC_VIEWER)
    assert status == 403


def test_a_workspaces_edits_archive_and_enrich_in_the_workspace(world, monkeypatch):
    """A request's edit or a +1's edit in A archives its raw copy in A (7.494.00: ``archive_*`` given A's scope, its
    own ws/{ws}/raw/ and profile) and queues the request's enrichment naming A (7.493.00); the same edits without the
    header (the deployment's rows under A's ids) archive and enrich as the deployment's, as before."""
    from shared import feature_requests_routes as routes
    from shared.ws_repo import WorkspaceScope

    archive_request, archive_support = MagicMock(name='archive_request'), MagicMock(name='archive_support')
    monkeypatch.setattr(routes, 'archive_request', archive_request)
    monkeypatch.setattr(routes, 'archive_support', archive_support)
    request = f"/feature-requests/{A_IDS['request_id']}"
    support = f"{request}/supports/{A_IDS['support_id']}"
    enrich = world.doubles['enrich']
    assert world.call('PUT', request, ws=WS_A, body={'title': 'Renamed'})[0] == 200
    assert world.call('PUT', support, ws=WS_A, body={})[0] == 200
    assert (archive_request.call_args.args[1], archive_support.call_args.args[1]) == (WorkspaceScope(WS_A),) * 2
    assert enrich.call_args.args[1].get('workspace_id') == WS_A
    enrich.reset_mock()
    assert world.call('PUT', request, ws=None, body={'title': 'Renamed'})[0] == 200
    assert world.call('PUT', support, ws=None, body={})[0] == 200
    assert (archive_request.call_args.args[1], archive_support.call_args.args[1]) == (None, None)
    assert 'workspace_id' not in enrich.call_args.args[1]


@pytest.mark.parametrize(('method', 'path', 'body'), ADMIN_WRITES)
def test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group(world, method, path, body):
    status, _ = world.call(method, path, ws=WS_A, body=body, caller=VIC_DEPLOYMENT_ADMIN)
    assert status == 403
    status, _ = world.call(method, path, ws=WS_A, body=body, caller=ADA_MEMBER_ONLY)
    assert status in {200, 201}


def test_a_workspaces_board_shares_its_own_public_page_the_deployments_its_own(world):
    """7.515.00: a workspace's board links to its public page ``/board/{workspace slug}/{board slug}`` (A's slug is
    ``acme``), which names the workspace; the deployment's to ``/board/{board slug}``, as before."""
    for ws, prefix in ((WS_A, 'https://voc.example.com/board/acme/'), (None, 'https://voc.example.com/board/')):
        status, listed = world.call('GET', '/feature-requests/boards', ws=ws)
        assert status == 200
        status, read = world.call('GET', '/feature-requests', ws=ws, query={'board': A_IDS['board_ref']})
        assert status == 200
        boards = [*listed['boards'], read['board']]
        assert [board['share_url'] for board in boards] == [f"{prefix}{board['slug']}" for board in boards]


def test_the_enrich_queues_a_workspaces_requests_naming_it_and_takes_its_admin(world):
    """B2b-2 (7.493.00): the enrich in A queues A's requests, the job's message naming A; a deployment admin who is
    only A's viewer is refused, A's admin outside the deployment's group is not; without the header the deployment's
    as before (a job naming no workspace)."""
    enrich = world.doubles['enrich']
    status, _ = world.call('POST', '/feature-requests/insights/enrich', ws=WS_A, caller=VIC_DEPLOYMENT_ADMIN)
    assert (status, enrich.called) == (403, False)
    status, body = world.call('POST', '/feature-requests/insights/enrich', ws=WS_A, caller=ADA_MEMBER_ONLY)
    assert (status, body['queued']) == (200, 1)
    assert enrich.call_args.args[1] == {
        'engagement_job': 'enrich_feature_request', 'request_ids': [A_IDS['request_id']], 'workspace_id': WS_A}
    enrich.reset_mock()
    status, body = world.call('POST', '/feature-requests/insights/enrich', ws=None)
    assert (status, body['queued']) == (200, 1)
    assert 'workspace_id' not in enrich.call_args.args[1]


def test_insights_and_search_in_a_workspace_read_its_own_requests(world):
    """B2b-1 (7.492.00): a board's insights and the search read the workspace's boards and requests, never the
    deployment's of the same ids; without the header the deployment's, as before."""
    query = {'board': A_IDS['board_ref']}
    for ws, mark in ((WS_A, A_MARK), (None, 'before workspaces')):
        status, insights = world.call('GET', '/feature-requests/insights', ws=ws, query=query)
        assert (status, insights['board']['label'], insights['totals']['requests']) == (200, f'{mark} roadmap', 1)
        # The board's requests themselves, and every visible board's (no ?board=): the place's own.
        assert [row['title'] for row in insights['top']] == [f'{mark} offline mode']
        status, every = world.call('GET', '/feature-requests/insights', ws=ws)
        assert (status, [row['title'] for row in every['top']]) == (200, [f'{mark} offline mode'])
        status, found = world.call('GET', '/feature-requests/search', ws=ws, query=query)
        assert (status, [item['title'] for item in found['items']]) == (200, [f'{mark} offline mode'])


def test_a_board_only_a_workspace_has_is_searched_there_and_unknown_outside(world):
    """The workspace's own board list decides what the search reads (shared/feature_request_evidence.py
    ``_open_board_ids``): a board with no deployment twin is found in A, and is the unknown board's 404 without the
    header."""
    from shared import engagement_config
    from shared.ws_repo import WorkspaceScope

    ids = {'board_ref': 'brd_000000c1', 'empty_board': 'brd_000000c2', 'request_id': 'fr_00000000000000c1'}
    ids['support_id'] = _support_id_for(ids['request_id'], _REPORTER)
    _seed_boards(engagement_config.feature_requests_table(), WorkspaceScope(WS_A), ids, 'cedar')
    query = {'board': ids['board_ref']}
    status, found = world.call('GET', '/feature-requests/search', ws=WS_A, query=query)
    assert (status, [item['title'] for item in found['items']]) == (200, ['cedar offline mode'])
    assert world.call('GET', '/feature-requests/search', ws=None, query=query)[0] == 404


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

"""A document's review link and its reviewers in a workspace, behind the seam (docs/multi-workspace.md, "3h, the
switch"; 3h-S5, part 2).

The link's routes (``GET``, ``POST`` and ``DELETE /projects/{id}/documents/{document_id}/share``) take the request's
scope as the projects API's middleware resolved it: a link made in a workspace is that workspace's own row
``WS#{ws}#DOCSHARE#{id}``, listed in ``WS#{ws}#DOCSHARE_IDS``, with the deployment-wide routing row
``DOCSHARE#{id}`` naming the workspace, written in one transaction (3e). The reviewer routes (``/review/{id}…``) never
resolve a workspace from the request: the routing row names the link's, and its status is read before the link row,
so a workspace that is not ``active`` answers the one 404 of a link that is gone, and nothing of it is read or
written. Until the flip (3h-S12) ``RESOLVE`` is off: no request makes a link in a workspace, so no routing row
exists, and the reviewer routes read the deployment's links exactly as before (pinned below).

The cases build on test_comment_routes_workspace.py's world (A and B, each with a project and a PR/FAQ `pr1`, the
deployment's beside them).
"""
from __future__ import annotations

from functools import partial
from typing import Any, Final
from unittest.mock import patch

import pytest
import test_comment_routes_workspace as comment_suite
from test_comment_routes_workspace import OUTSIDERS, SCOPES
from test_project_routes_workspace import BEA, ED, P_A, P_B, P_DEP, VI, WS_A, WS_B, World, _rows, seam_off
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN

import projects_handler
from shared import document_comments as comments
from shared import document_review_routes, document_series, document_share, request_workspace
from shared.project_keys import DEPLOYMENT_LINK_REGISTRY_PK, review_link_key
from shared.review_share_audience import share_key, share_key_id
from shared.ws_repo import WorkspaceStatusCache

#: test_comment_routes_workspace.py's world (the seam on, each scope's `pr1`) under the name this file's own ``world``
#: builds on, and the two fixtures that one builds on, under their own names.
comments_world = comment_suite.world
decisions = comment_suite.decisions
seam_world = comment_suite.seam_world

BOARD_POOL: Final = 'us-east-1_boardpool'
REVIEWER: Final = {'sub': 'board-rev', 'email': 'rev@partner.example', 'email_verified': 'true', 'name': 'Rev',
                   'iss': f'https://cognito-idp.us-east-1.amazonaws.com/{BOARD_POOL}'}
LINK_GONE: Final = (404, {'success': False, 'error': document_share.LINK_GONE})


@pytest.fixture
def world(comments_world: World, monkeypatch: pytest.MonkeyPatch) -> World:
    """The comment threads' world, and here: the board pool the reviewer signs in with, and the reviewer routes'
    workspace status read on the world's voc-workspaces with a fresh cache."""
    monkeypatch.setenv('BOARD_USER_POOL_ID', BOARD_POOL)
    # raising=False: the same world runs on a build before the status read (its red run).
    monkeypatch.setattr(document_review_routes, 'get_workspaces_table', _workspaces, raising=False)
    monkeypatch.setattr(document_review_routes, '_STATUSES', WorkspaceStatusCache(), raising=False)
    return comments_world


def _workspaces() -> Any:
    """The world's voc-workspaces (the resolver's table there)."""
    return request_workspace.cached_table(None, 'workspaces')


#: Each threaded link route (projects_handler.LINK_ROUTES) by its method: its template and body.
TEMPLATE: Final = '/projects/<project_id>/documents/<document_id>/share'
ROUTES: Final[dict[str, dict | None]] = {'GET': None, 'POST': {'expires_in_days': 30}, 'DELETE': None}


def _share(world: World, method: str, claims: dict, project_id: str, ws: str | None) -> tuple[int, Any]:
    return world(method, f'/projects/{project_id}/documents/pr1/share', claims, ws=ws, body=ROUTES[method])


def _made(world: World, claims: dict, project_id: str, ws: str | None) -> str:
    """A link made on ``project_id``'s `pr1` as ``claims``, naming ``ws``: its id."""
    status, answer = _share(world, 'POST', claims, project_id, ws)
    assert (status, answer.get('created')) == (200, True)
    return str(answer['share']['share_id'])


def _row(world: World, key: dict[str, str]) -> dict | None:
    return world.table.get_item(Key=key, ConsistentRead=True).get('Item')


def _review(world: World, share_id: str, method: str = 'GET', rest: str = '', body: Any = None) -> tuple[int, Any]:
    return world(method, f'/review/{share_id}{rest}', REVIEWER, body=body)


def test_every_threaded_link_route_has_its_isolation_case():
    assert {(method, TEMPLATE) for method in ROUTES} == projects_handler.LINK_ROUTES
    assert projects_handler.LINK_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.LINK_ROUTES.isdisjoint(projects_handler.NOT_YET)


def test_the_reviewer_routes_act_in_their_links_workspace_and_none_waits_for_a_slice():
    """The reviewer routes never resolve a workspace from the request (the routing row names it): they are threaded,
    none is left in ``NOT_YET``, and 3h-S5 has no route left there."""
    app = projects_handler.app
    registered = {(route.method.upper(), route.path) for route in [*app._static_routes, *app._dynamic_routes]
                  if route.path.startswith('/review/')}
    assert registered == projects_handler.REVIEWER_ROUTES
    assert projects_handler.REVIEWER_ROUTES <= projects_handler.THREADED_ROUTES
    assert '3h-S5' not in projects_handler.NOT_YET.values()


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('method', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_for_its_link(world, method, outsider):
    comment_suite.assert_the_404_of_no_workspace_before_any_read(world, partial(_share, world, method), outsider)


@pytest.mark.parametrize('method', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_its_link(world, method):
    comment_suite.assert_the_404_of_a_missing_project(world, partial(_share, world, method))


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_link_made_in_a_workspace_is_its_own_row_routed_from_the_deployment(world):
    deployment_registry = [row for row in _rows(world.table) if row['pk'] == DEPLOYMENT_LINK_REGISTRY_PK]
    share_id = _made(world, ED, P_A, WS_A)
    stored = share_key_id(share_id)  # every row is keyed by the id's hash (8.00.00, G78)
    link = _row(world, review_link_key(stored, workspace=SCOPES['A'][0]))
    assert link is not None
    assert (link['project_id'], link['document_id'], link['created_by_sub']) == (P_A, 'pr1', 'sub-ed')
    route = _row(world, share_key(stored))
    assert route is not None
    assert route['workspace_id'] == WS_A
    assert 'audience' not in route
    assert _row(world, {'pk': f'WS#{WS_A}#DOCSHARE_IDS', 'sk': stored}) is not None
    assert [row['pk'] for row in _rows(world.table) if share_id in str(row)] == [
        comments.comments_pk(P_A, link['series_id'], workspace=SCOPES['A'][0])]
    assert [row for row in _rows(world.table) if row['pk'] == DEPLOYMENT_LINK_REGISTRY_PK] == deployment_registry


def test_a_workspaces_list_and_link_read_show_none_of_another_scopes_link(world):
    """B and the deployment each hold a link on their `pr1`: A's threads list and A's link read show none."""
    _made(world, BEA, P_B, WS_B)
    with seam_off():  # (the deployment's link, made as a deployment not on workspaces makes it: 3h-S12a-2a)
        _made(world, DAN, P_DEP, None)
    assert _share(world, 'GET', ED, P_A, WS_A) == (200, {'share': None})
    status, answer = world('GET', f'/projects/{P_A}/documents/pr1/comments', ED, ws=WS_A)
    assert (status, answer['share']) == (200, None)


def test_a_revoke_turns_off_its_own_workspaces_link_only(world):
    b_link = _made(world, BEA, P_B, WS_B)
    a_link = _made(world, ED, P_A, WS_A)
    assert _share(world, 'DELETE', ED, P_A, WS_A) == (200, {'success': True, 'revoked': True})
    links = [_row(world, review_link_key(share_key_id(share_id), workspace=SCOPES[name][0]))
             for share_id, name in ((a_link, 'A'), (b_link, 'B'))]
    assert [link and link['revoked'] for link in links] == [True, False]


def test_a_workspace_viewer_reads_the_link_and_makes_or_revokes_none(world):
    _made(world, ED, P_A, WS_A)
    before = _rows(world.table)
    assert _share(world, 'GET', VI, P_A, WS_A)[0] == 200
    assert _share(world, 'POST', VI, P_A, WS_A)[0] == 403
    assert _share(world, 'DELETE', VI, P_A, WS_A)[0] == 403
    assert _rows(world.table) == before


# ── The reviewers ────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_reviewer_of_a_workspaces_link_reads_its_document_and_comments_there_only(world):
    share_id = _made(world, ED, P_A, WS_A)
    b_and_deployment = [_rows_of(world, name) for name in ('B', 'deployment')]
    status, answer = _review(world, share_id)
    assert (status, (answer.get('document') or {}).get('content'), answer.get('threads')) == \
        (200, 'alderbrook launch draft', [])
    status, answer = _review(world, share_id, 'POST', '/comments', {'text': 'Looks right'})
    assert status == 200
    thread_id = answer['thread']['comment_id']
    assert _review(world, share_id, 'POST', f'/comments/{thread_id}/replies', {'text': 'One more'})[0] == 200
    mine = [row for row in _rows_of(world, 'A') if row.get('comment_id') == thread_id]
    assert [(row['share_id'], row['author']['kind'], [reply['text'] for reply in row['replies']]) for row in mine] == [
        (share_key_id(share_id), comments.AUTHOR_REVIEWER, ['One more'])]
    counters = [row['pk'] for row in _rows(world.table) if 'DCRATE#' in row['pk']]
    assert counters
    assert all(pk.startswith(f'WS#{WS_A}#DCRATE#{share_key_id(share_id)}#') for pk in counters)
    assert [_rows_of(world, name) for name in ('B', 'deployment')] == b_and_deployment
    assert [thread['comment_id'] for thread in _review(world, share_id)[1]['threads']] == [thread_id]


def _rows_of(world: World, name: str) -> list[dict]:
    scope, _word, project_id = SCOPES[name]
    pk = comments.comments_pk(project_id, document_series.series_id(project_id, 'prfaq', 'Launch'), workspace=scope)
    return [row for row in _rows(world.table) if row['pk'] == pk]


@pytest.mark.parametrize('status', ['deleting', 'deleted', None])
def test_a_link_of_a_workspace_not_active_is_gone_before_its_row_is_read(world, status):
    """The routing row names A, whose ``META`` says ``deleting`` (or anything but ``active``, or is gone): the one
    404 of a link that is gone, the link row never read, nothing written."""
    share_id = _made(world, ED, P_A, WS_A)
    meta = {'pk': f'WS#{WS_A}', 'sk': 'META'}
    if status is None:
        _workspaces().delete_item(Key=meta)
    else:
        _workspaces().update_item(Key=meta, UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                  ExpressionAttributeValues={':s': status})
    before = _rows(world.table)
    with patch.object(document_share, '_get', side_effect=_no_workspace_read(document_share._get)):
        assert _review(world, share_id) == LINK_GONE
        assert _review(world, share_id, 'POST', '/comments', {'text': 'Late'}) == LINK_GONE
    assert _rows(world.table) == before


def _no_workspace_read(read: Any) -> Any:
    """``document_share._get`` (the link row's read in a workspace), failing on any read in a workspace."""
    def guarded(table: Any, key: dict, workspace: Any) -> Any:
        assert workspace is None, f'a workspace row was read: {key}'
        return read(table, key, workspace)
    return guarded


def test_a_routing_row_naming_a_workspace_without_that_link_admits_nobody(world):
    """A route naming B for A's link id (B holds no such link): gone, and A's link is never read through it."""
    share_id = _made(world, ED, P_A, WS_A)
    world.table.update_item(Key=share_key(share_key_id(share_id)), UpdateExpression='SET workspace_id = :b',
                            ExpressionAttributeValues={':b': WS_B})
    assert _review(world, share_id) == LINK_GONE


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_a_link_is_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    share_id = _made(world, DAN, P_DEP, WS_A)
    route = _row(world, share_key(share_key_id(share_id)))
    assert route is not None
    assert (route['project_id'], 'workspace_id' in route) == (P_DEP, False)
    assert _row(world, review_link_key(share_key_id(share_id), workspace=SCOPES['A'][0])) is None
    status, answer = _review(world, share_id)
    assert (status, answer['document']['content']) == (200, 'deployment launch draft')


def test_a_deployments_link_never_reads_a_workspace_status(world, monkeypatch):
    """A deployment link's reviewer sends the reads it always sent: no voc-workspaces read. The link is made with the
    switch off (with it on, a request naming no workspace is refused, 3h-S12a-2a); its reviewer reads it with the
    switch on, no workspace named: the reviewer routes resolve their own scope."""
    with seam_off():
        share_id = _made(world, DAN, P_DEP, None)
    monkeypatch.setattr(document_review_routes, 'get_workspaces_table',
                        lambda: (_ for _ in ()).throw(AssertionError('a status read')), raising=False)
    assert _review(world, share_id)[0] == 200

"""A document's comment threads in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S5,
part 1).

The list, a new thread, a reply, resolve and reopen, the addressed marks and a thread's delete
(``/projects/{id}/documents/{document_id}/comments…``, shared/document_review_routes.py) take the request's scope as
the projects API's middleware resolved it (shared/project_request_scope.py ``held_scope``) and pass its workspace to
shared/document_series.py and shared/document_comments.py: the document is the workspace project's, the threads are
the series' partition ``WS#{ws}#DCOMMENTS#{project}#{series}``, listed in the project's own partition. Until the flip
(3h-S12) ``RESOLVE`` is off, so ``X-Workspace-Id`` is ignored and every thread is the deployment's, exactly as
before (pinned below). The review link's routes and the reviewer routes are part 2's (test_review_links_workspace.py).

The cases build on test_decision_routes_workspace.py's world (A and B, each with a project, a deployment project
beside them, Otto on A's project's members map and in no workspace) and add, in each of the three scopes, a PR/FAQ
`pr1` with one open thread of the same id, `C1`, whose text names its scope (so a read or a write in the wrong scope
differs from A's).
"""
from __future__ import annotations

from collections.abc import Callable
from contextlib import ExitStack
from functools import partial
from typing import Any, Final
from unittest.mock import patch

import pytest
from test_decision_routes_workspace import OTTO, WS_NONE
from test_decision_routes_workspace import world as decision_world
from test_persona_grounding_workspace import SCOPES as GROUNDING_SCOPES
from test_project_routes_workspace import ADA, BEA, ED, NOW, P_A, P_DEP, UNKNOWN, VI, WS_A, WS_B, World, _rows
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import projects_handler
from shared import document_comments as comments
from shared import document_review_routes, document_series
from shared.project_keys import DEPLOYMENT_SERIES_REGISTRY_PK, project_pk
from shared.ws_repo import WorkspaceScope

#: test_project_routes_workspace.py's world (the seam on), under the name test_decision_routes_workspace.py's builds on,
#: and that one under the name this file's own ``world`` builds on.
seam_world = core_world
decisions = decision_world

#: Each scope by name (test_persona_grounding_workspace.py's ``SCOPES``): its scope, the word its rows hold, its
#: project.
SCOPES = GROUNDING_SCOPES
#: The one thread id every scope's series holds.
C1: Final = comments.new_comment_id()


def _document(scope: WorkspaceScope | None, word: str, project_id: str) -> dict:
    return {'pk': project_pk(project_id, workspace=scope), 'sk': 'PRFAQ#pr1', 'document_id': 'pr1', 'document_type': 'prfaq',
            'version': 1, 'title': 'Launch (v1)', 'base_title': 'Launch', 'content': f'{word} launch draft',
            'created_at': NOW}


def _series_id(project_id: str) -> str:
    return document_series.series_id(project_id, 'prfaq', 'Launch')


def _comments_pk(name: str) -> str:
    scope, _word, project_id = SCOPES[name]
    return comments.comments_pk(project_id, _series_id(project_id), workspace=scope)


@pytest.fixture
def world(decisions: World, monkeypatch: pytest.MonkeyPatch) -> World:
    """The decisions' world, and here: each scope's PR/FAQ `pr1` with its open thread `C1` (written as a thread is,
    so its series is listed), and the comment routes reading this table."""
    table = decisions.table
    monkeypatch.setattr(document_review_routes, 'get_projects_table', lambda: table)
    for scope, word, project_id in SCOPES.values():
        document = _document(scope, word, project_id)
        table.put_item(Item=document)
        item = comments.thread_item(project_id=project_id, series_id=_series_id(project_id), document=document,
                                    author=comments.user_author('sub-ada', 'ada'), text=f'{word} thread',
                                    anchor=None, workspace=scope)
        comments.put_thread(table, {**item, **comments.comment_key(project_id, _series_id(project_id), C1,
                                                                  workspace=scope), 'comment_id': C1},
                            workspace=scope)
    return decisions


#: Each threaded comment route (projects_handler.COMMENT_ROUTES) by a short id: its method, its template, the path
#: after the project and its body.
ROUTES: Final[dict[str, tuple[str, str, str, dict | None]]] = {
    'list': ('GET', '/projects/<project_id>/documents/<document_id>/comments', '/documents/pr1/comments', None),
    'create': ('POST', '/projects/<project_id>/documents/<document_id>/comments', '/documents/pr1/comments',
               {'text': 'A new point'}),
    'reply': ('POST', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>/replies',
              f'/documents/pr1/comments/{C1}/replies', {'text': 'Agreed'}),
    'resolve': ('POST', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve',
                f'/documents/pr1/comments/{C1}/resolve', {}),
    'reopen': ('POST', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>/reopen',
               f'/documents/pr1/comments/{C1}/reopen', {}),
    'addressed': ('POST', '/projects/<project_id>/documents/<document_id>/comments/addressed',
                  '/documents/pr1/comments/addressed', {'thread_ids': [C1]}),
    'delete': ('DELETE', '/projects/<project_id>/documents/<document_id>/comments/<comment_id>',
               f'/documents/pr1/comments/{C1}', None),
}


#: What a comment route reaches first: the gate's META read, the document's read, and the thread store's list, read
#: and put.
FIRST_READS: Final = ((projects_handler.project_gate, 'read_gate_meta'), (document_series, 'find_document'),
                      (comments, 'list_threads'), (comments, 'get_thread'), (comments, 'put_thread'))


def _no_reads() -> ExitStack:
    """Each of ``FIRST_READS`` answers a 500 instead, so a case expecting a 404 fails on any of them; ``with`` undoes
    them all."""
    with ExitStack() as stack:
        for owner, attribute in FIRST_READS:
            stack.enter_context(patch.object(owner, attribute, side_effect=AssertionError('reached before the refusal')))
        return stack.pop_all()


def _call(world: World, name: str, claims: dict, project_id: str, ws: str | None) -> tuple[int, Any]:
    """Route ``name`` (``ROUTES``) on ``project_id``'s ``pr1`` as ``claims``, naming ``ws``."""
    method, _, rest, body = ROUTES[name]
    return world(method, '/projects/' + project_id + rest, claims, body=body, ws=ws)


def _thread_or_none(world: World, name: str) -> dict | None:
    return world.table.get_item(Key={'pk': _comments_pk(name), 'sk': f'C#{C1}'}).get('Item')


def _thread(world: World, name: str) -> dict:
    """``C1`` of the scope ``name``, which must still be there."""
    thread = _thread_or_none(world, name)
    assert thread is not None
    return thread


def _threads(world: World, name: str) -> list[dict]:
    return [row for row in _rows(world.table) if row['pk'] == _comments_pk(name)]


def _others(world: World) -> list[list[dict]]:
    """B's and the deployment's thread partitions, to compare before and after a write in A."""
    return [_threads(world, name) for name in ('B', 'deployment')]


def test_every_threaded_comment_route_has_its_isolation_case():
    assert {(method, template) for method, template, _rest, _body in ROUTES.values()} == \
        projects_handler.COMMENT_ROUTES
    assert projects_handler.COMMENT_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.COMMENT_ROUTES.isdisjoint(projects_handler.NOT_YET)


def test_the_seeded_thread_is_where_each_scope_keeps_its_threads():
    """The fixture's partitions are the store's own (a workspace's under ``WS#{ws}#``)."""
    assert _comments_pk('A') == f'WS#{WS_A}#DCOMMENTS#{P_A}#{_series_id(P_A)}'
    assert _comments_pk('deployment') == f'DCOMMENTS#{P_DEP}#{_series_id(P_DEP)}'


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

#: The callers outside A who name a workspace for A's project, by id: their claims and the workspace they name. Each
#: gets the answer of a workspace id that names no workspace.
OUTSIDERS: Final[dict[str, tuple[dict, str]]] = {
    'another-workspaces-header': (ED, WS_B),  # A's editor naming B, where they are no member
    'non-member': (OTTO, WS_A),  # on A's project's members map, in no workspace
    'deployment-admin': (DAN, WS_A),  # in the deployment's admins, no workspace's member
}
NO_WORKSPACE: Final = (404, {'success': False, 'error': 'Workspace not found'})


#: A route's call as ``claims`` on a project, naming a workspace: ``(claims, project_id, ws) -> (status, body)``.
RouteCall = Callable[[dict, str, str | None], tuple[int, Any]]


def assert_the_404_of_no_workspace_before_any_read(world: World, call: RouteCall, outsider: str) -> None:
    """``outsider`` (``OUTSIDERS``) on A's project reaches nothing of A (``_no_reads``) and writes nothing: the same
    answer as naming ``WS_NONE``. Shared with test_review_links_workspace.py."""
    claims, ws = OUTSIDERS[outsider]
    before = _rows(world.table)
    with _no_reads():
        named, nowhere = (call(claims, P_A, each) for each in (ws, WS_NONE))
    assert named == nowhere == NO_WORKSPACE
    assert _rows(world.table) == before


def assert_the_404_of_a_missing_project(world: World, call: RouteCall) -> None:
    """B's admin, in B, addressing A's project: the answer to a project id that exists nowhere, nothing written.
    Shared with test_review_links_workspace.py."""
    before = _rows(world.table)
    answers = [call(BEA, project_id, WS_B) for project_id in (P_A, UNKNOWN)]
    assert answers[0][0] == 404
    assert answers[0] == answers[1]
    assert _rows(world.table) == before


@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read(world, name, outsider):
    assert_the_404_of_no_workspace_before_any_read(world, partial(_call, world, name), outsider)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_its_threads(world, name):
    assert_the_404_of_a_missing_project(world, partial(_call, world, name))


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_list_holds_their_workspaces_threads_only(world):
    status, answer = _call(world, 'list', ED, P_A, WS_A)
    assert status == 200
    assert [(thread['comment_id'], thread['text']) for thread in answer['threads']] == [(C1, 'alderbrook thread')]
    assert (answer['series']['series_id'], answer['share']) == (_series_id(P_A), None)


def test_a_new_thread_lands_in_its_workspaces_series_listed_in_its_project(world):
    others = _others(world)
    registry_before = [row for row in _rows(world.table) if row['pk'] == DEPLOYMENT_SERIES_REGISTRY_PK]
    status, answer = _call(world, 'create', ED, P_A, WS_A)
    assert status == 200
    stored = {row['comment_id']: row for row in _threads(world, 'A')}
    assert set(stored) == {C1, answer['thread']['comment_id']}
    new = stored[answer['thread']['comment_id']]
    assert (new['text'], new['document_id'], new['version'], new['author']['sub']) == (
        'A new point', 'pr1', 1, 'sub-ed')
    listed = world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}',
                                       'sk': f'COMMENT_SERIES#{_series_id(P_A)}'}).get('Item')
    assert listed is not None
    assert _others(world) == others
    assert [row for row in _rows(world.table) if row['pk'] == DEPLOYMENT_SERIES_REGISTRY_PK] == registry_before


@pytest.mark.parametrize(('name', 'check'), [
    pytest.param('reply', lambda row: [reply['text'] for reply in row['replies']] == ['Agreed'], id='reply'),
    pytest.param('resolve', lambda row: row['status'] == comments.STATUS_RESOLVED, id='resolve'),
    pytest.param('addressed', lambda row: [entry['document_id'] for entry in row['addressed_history']] == ['pr1'],
                 id='addressed'),
])
def test_a_members_change_reaches_their_workspaces_thread_only(world, name, check):
    others = _others(world)
    status, _answer = _call(world, name, ED, P_A, WS_A)
    assert status == 200
    assert check(_thread(world, 'A'))
    assert _others(world) == others


def test_a_reopen_reaches_their_workspaces_thread_only(world):
    assert _call(world, 'resolve', ED, P_A, WS_A)[0] == 200
    others = _others(world)
    assert _call(world, 'reopen', ED, P_A, WS_A)[0] == 200
    assert _thread(world, 'A')['status'] == comments.STATUS_OPEN
    assert _others(world) == others


def _delete_records(world: World) -> list[dict]:
    return [row for row in _rows(world.table)
            if row['pk'] == 'AUDIT#delete' and row.get('kind') == 'document_comment']


def _assert_deleted_and_recorded(world: World, name: str, workspace: str | None) -> None:
    """``C1`` of the scope ``name`` is gone, and the one delete record's target names ``workspace`` (None: none)."""
    _scope, _word, project_id = SCOPES[name]
    target = {'project_id': project_id, 'document_id': 'pr1', 'comment_id': C1}
    assert _thread_or_none(world, name) is None
    assert [record['target'] for record in _delete_records(world)] == [
        target if workspace is None else {**target, 'workspace': workspace}]


def test_a_threads_delete_removes_their_workspaces_thread_and_records_the_workspace(world):
    others = _others(world)
    status, answer = _call(world, 'delete', ADA, P_A, WS_A)
    assert (status, answer) == (200, {'success': True, 'comment_id': C1})
    assert _others(world) == others
    _assert_deleted_and_recorded(world, 'A', WS_A)


def test_a_workspace_viewer_reads_the_threads_and_marks_none_nor_deletes_anothers(world):
    """Vi is an editor on A's project's members map and A's viewer: the workspace role decides."""
    before = _rows(world.table)
    status, answer = _call(world, 'list', VI, P_A, WS_A)
    assert (status, [thread['text'] for thread in answer['threads']]) == (200, ['alderbrook thread'])
    assert _call(world, 'addressed', VI, P_A, WS_A)[0] == 403
    assert _call(world, 'delete', VI, P_A, WS_A)[0] == 403
    assert _rows(world.table) == before


def test_a_workspace_viewer_comments_and_deletes_their_own_thread_only(world):
    """A viewer may comment, reply and resolve (the gate's VIEW for these routes), in A only, and a thread's own author
    deletes it."""
    others = _others(world)
    status, answer = _call(world, 'create', VI, P_A, WS_A)
    assert status == 200
    own = answer['thread']['comment_id']
    assert (_call(world, 'reply', VI, P_A, WS_A)[0], _call(world, 'resolve', VI, P_A, WS_A)[0]) == (200, 200)
    thread = _thread(world, 'A')
    assert ([reply['author']['sub'] for reply in thread['replies']], thread['status']) == (
        ['sub-vi'], comments.STATUS_RESOLVED)
    assert _others(world) == others
    assert world('DELETE', f'/projects/{P_A}/documents/pr1/comments/{own}', VI, ws=WS_A)[0] == 200
    assert {row['comment_id'] for row in _threads(world, 'A')} == {C1}


def test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread(world):
    """3h-S12a-2a: with the switch on, a request that names no workspace is the 409 ``workspace_required``, the
    deployment's admin's too: its thread is neither listed nor deleted."""
    before = _rows(world.table)
    for name in ('list', 'delete'):
        status, answer = _call(world, name, DAN, P_DEP, None)
        assert (status, answer.get('code')) == (409, 'workspace_required'), name
    assert _thread_or_none(world, 'deployment') is not None
    assert _rows(world.table) == before


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_the_list_is_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    with_header = _call(world, 'list', DAN, P_DEP, WS_A)
    assert with_header == _call(world, 'list', DAN, P_DEP, None)
    assert with_header[0] == 200
    assert [thread['text'] for thread in with_header[1]['threads']] == ['deployment thread']


def test_with_the_seam_off_a_thread_lands_in_the_deployments_series_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    a_before = _threads(world, 'A')
    status, answer = _call(world, 'create', DAN, P_DEP, WS_A)
    assert status == 200
    assert {row['comment_id'] for row in _threads(world, 'deployment')} == {C1, answer['thread']['comment_id']}
    assert _threads(world, 'A') == a_before


def test_with_the_seam_off_a_delete_records_no_workspace(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _call(world, 'delete', DAN, P_DEP, WS_A)[0] == 200
    _assert_deleted_and_recorded(world, 'deployment', None)

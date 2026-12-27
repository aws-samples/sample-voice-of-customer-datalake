"""The room votes in a workspace (docs/multi-workspace.md, "Public and non-user entry points"; area 5, V1).

A room vote scores one board: the deployment's (``PRIORITIZATION``) or a workspace's own (``WS#{ws}#PRIORITIZATION``).
The facilitator routes (open, find, status, close) take their workspace from the projects API's seam
(shared/project_request_scope.py), so they follow the board: the deployment's until the flip (3h-S12), whatever the
header says (pinned below), and with the seam on a request naming a workspace acts on that workspace's sessions only,
gated on its project there. The public routes (a phone's config and submit) never read a header: a vote opened in a
workspace writes a routing row ``VOTE#{id}`` / ``META`` (shared/workspace_routing.py), and the session id finds its
workspace only through it.

The cases build on test_project_routes_workspace.py's world (two workspaces A and B, a project in each and one of the
deployment's, the seam ON) and add a moto voc-aggregates with one board row in each place. The isolation checks are
the cross-workspace suite's (test_cross_workspace_routes.py): B's member, or B's ids under A's header, get exactly the
answer of an id that exists nowhere, and nothing changes. The routes stay in cross_workspace_pending.py until the flip
(the seam is off in production, so the suite's scan does not follow it: cross_workspace_closure.py ``SEAMS_OFF``).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final, cast

import pytest
from moto_helpers import pk_sk_table, workspace_route_call
from test_project_routes_workspace import ADA, BEA, ED, P_A, P_B, P_DEP, VI, WS_A, WS_B, World
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import ballots_handler
from shared import voting_session_close
from shared.ws_repo import WorkspaceScope

#: test_project_routes_workspace.py's world (the seam on), under the name this file's own ``world`` builds on.
seam_world = core_world

A, B = WorkspaceScope(WS_A), WorkspaceScope(WS_B)
ROW_A, ROW_B, ROW_DEP = 'row-alderbrook', 'row-bramblewood', 'row-deployment'
#: One row id on two boards: A's and the deployment's.
ROW_SHARED = 'row-shared'
BOARDS: Final = {WS_A: f'WS#{WS_A}#PRIORITIZATION', WS_B: f'WS#{WS_B}#PRIORITIZATION', None: 'PRIORITIZATION'}
#: (8.01.00, G164) Each board's ballots' own partition, where a ballot is written.
BALLOTS: Final = {ws: f'{pk}_BALLOTS' for ws, pk in BOARDS.items()}
#: A well-formed session id no table holds.
SESSION_UNKNOWN = 'vs_' + 'ee' * 16
#: A's scoring setup: one axis of its own, so a phone's form shows whose setup it scored.
A_AXES = [{'id': 'reach', 'label': 'Reach', 'weight': 100, 'direction': 'higher_better', 'archived': False}]


@dataclass(frozen=True)
class VoteWorld:
    """``vote(method, path, claims, ws=None, body=None, query=None) -> (status, body)`` on the ballots API, the
    projects world under it, and the moto voc-aggregates."""

    call: Callable[..., tuple[int, Any]]
    core: World
    aggregates: Any
    workspaces: Any

    def __call__(self, method: str, path: str, claims: dict | None, **options: Any) -> tuple[int, Any]:
        return self.call(method, path, claims, **options)


def _row(board: str, row_id: str, project_id: str, title: str) -> dict:
    return {'pk': board, 'sk': f'ROW#{row_id}', 'row_id': row_id, 'project_id': project_id, 'title': title}


@pytest.fixture
def world(seam_world: World, monkeypatch: pytest.MonkeyPatch, lambda_context: Any) -> VoteWorld:
    from shared import request_workspace

    aggregates = pk_sk_table('aggregates')
    workspaces = request_workspace.cached_table('WORKSPACES_TABLE')
    for item in (_row(BOARDS[WS_A], ROW_A, P_A, 'alderbrook row'), _row(BOARDS[WS_B], ROW_B, P_B, 'bramblewood row'),
                 _row(BOARDS[None], ROW_DEP, P_DEP, 'deployment row'),
                 _row(BOARDS[WS_A], ROW_SHARED, P_A, 'alderbrook shared row'),
                 _row(BOARDS[None], ROW_SHARED, P_DEP, 'deployment shared row')):
        aggregates.put_item(Item=item)
    aggregates.put_item(Item={'pk': BOARDS[WS_A], 'sk': 'CONFIG', 'axes': A_AXES})
    monkeypatch.setattr(ballots_handler, 'get_aggregates_table', lambda: aggregates)
    monkeypatch.setattr(ballots_handler, 'get_projects_table', lambda: seam_world.table)
    monkeypatch.setattr(ballots_handler, 'get_workspaces_table', lambda: workspaces, raising=False)

    def call(method: str, path: str, claims: dict | None, *, ws: str | None = None, body: Any = None,
             query: dict | None = None) -> tuple[int, Any]:
        return workspace_route_call(ballots_handler, lambda_context, method, path, claims=cast(dict, claims), ws=ws,
                                    body=body, query=query)

    return VoteWorld(call, seam_world, aggregates, workspaces)


def _items(world: VoteWorld) -> list[dict]:
    return sorted(world.aggregates.scan(ConsistentRead=True)['Items'], key=lambda item: (item['pk'], item['sk']))


def _open(world: VoteWorld, claims: dict, row_id: str, ws: str | None) -> str:
    status, answer = world('POST', '/voting-sessions', claims, ws=ws, body={'row_id': row_id, 'row_title': 'vote'})
    assert status == 200, answer
    return answer['session']['session_id']


def stored_session(aggregates: Any, session_id: str, scope: WorkspaceScope | None) -> dict | None:
    """The session record of ``scope``'s board (None: the deployment's), or None (test_board_routes_workspace.py
    reads it too)."""
    return aggregates.get_item(Key=voting_session_close.session_key(session_id, workspace=scope)).get('Item')


def present(item: dict | None) -> dict:
    assert item is not None
    return item


def _session(world: VoteWorld, session_id: str, scope: WorkspaceScope | None) -> dict | None:
    return stored_session(world.aggregates, session_id, scope)


def _stored(world: VoteWorld, session_id: str, scope: WorkspaceScope | None) -> dict:
    return present(_session(world, session_id, scope))


# ── Opening a vote ────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_vote_opened_in_a_workspace_is_that_workspaces_own_and_routed(world):
    """A's editor opens a vote on A's row: the session and the row's pointer are rows of A's scope, the routing row
    names A and expires with the session, and no deployment or B row is written."""
    session_id = _open(world, ED, ROW_A, WS_A)
    session = _session(world, session_id, A)
    assert session is not None
    assert (session['row_id'], session['project_id']) == (ROW_A, P_A)
    assert _session(world, session_id, None) is None
    pointer = world.aggregates.get_item(Key=voting_session_close.open_row_session_key(ROW_A, workspace=A))['Item']
    assert pointer['session_id'] == session_id
    route = world.aggregates.get_item(Key={'pk': f'VOTE#{session_id}', 'sk': 'META'})['Item']
    assert (route['workspace_id'], route['ttl']) == (WS_A, session['ttl'])
    written = {item['pk'] for item in _items(world)} - set(BOARDS.values())
    assert written == {f'WS#{WS_A}#VOTING_SESSION', f'WS#{WS_A}#VOTING_SESSION_ROW', f'VOTE#{session_id}'}


def test_a_vote_opened_on_the_deployments_board_has_no_route(world):
    session_id = _open(world, DAN, ROW_DEP, None)
    assert _session(world, session_id, None) is not None
    assert world.aggregates.get_item(Key={'pk': f'VOTE#{session_id}', 'sk': 'META'}).get('Item') is None


def test_one_row_id_on_two_boards_gets_two_votes(world):
    """The same row id on A's board and the deployment's: each board's open vote is its own (one open vote per row
    is per board, never across)."""
    in_a = _open(world, ED, ROW_SHARED, WS_A)
    in_deployment = _open(world, DAN, ROW_SHARED, None)
    assert in_a != in_deployment
    assert _stored(world, in_a, A)['project_id'] == P_A
    assert _stored(world, in_deployment, None)['project_id'] == P_DEP


def test_a_workspaces_viewer_cannot_open_a_vote(world):
    """Opening a vote is an edit of the row's project in the workspace: A's viewer (an editor on the project's own
    map, and in the deployment's ``admins``) is capped by A's role."""
    status, _answer = world('POST', '/voting-sessions', VI, ws=WS_A, body={'row_id': ROW_A})
    assert status == 403


# ── Cross-workspace: refused exactly as ids that exist nowhere ─────────────────────────────────────────────────────

def _unknown_row(world: VoteWorld, claims: dict, method: str, ws: str) -> tuple[int, Any]:
    if method == 'POST':
        return world('POST', '/voting-sessions', claims, ws=ws, body={'row_id': 'row-nowhere'})
    return world('GET', '/voting-sessions', claims, ws=ws, query={'row_id': 'row-nowhere'})


@pytest.mark.parametrize('method', ['POST', 'GET'])
def test_bs_row_under_as_header_is_refused_as_a_row_that_exists_nowhere(world, method):
    before = _items(world)
    if method == 'POST':
        answer = world('POST', '/voting-sessions', ADA, ws=WS_A, body={'row_id': ROW_B})
    else:
        answer = world('GET', '/voting-sessions', ADA, ws=WS_A, query={'row_id': ROW_B})
    assert answer == _unknown_row(world, ADA, method, WS_A)
    assert answer[0] == 404
    assert _items(world) == before


@pytest.mark.parametrize('route', ['status', 'close'])
def test_bs_session_under_as_header_is_refused_as_a_session_that_exists_nowhere(world, route):
    b_session = _open(world, BEA, ROW_B, WS_B)
    before = _items(world)

    def ask(session_id: str) -> tuple[int, Any]:
        if route == 'status':
            return world('GET', f'/voting-sessions/{session_id}', ADA, ws=WS_A)
        return world('POST', f'/voting-sessions/{session_id}/close', ADA, ws=WS_A)

    assert ask(b_session) == ask(SESSION_UNKNOWN)
    assert ask(b_session)[0] == 404
    assert _items(world) == before
    assert _stored(world, b_session, B)['status'] == 'open'


@pytest.mark.parametrize('route', ['status', 'close'])
def test_bs_header_from_as_member_is_the_one_404(world, route):
    b_session = _open(world, BEA, ROW_B, WS_B)
    before = _items(world)
    if route == 'status':
        status, _answer = world('GET', f'/voting-sessions/{b_session}', ADA, ws=WS_B)
    else:
        status, _answer = world('POST', f'/voting-sessions/{b_session}/close', ADA, ws=WS_B)
    assert status == 404
    assert _items(world) == before


def test_as_session_without_a_header_is_not_the_deployments(world):
    """Naming no workspace is the deployment's board: A's session id there is a session that exists nowhere."""
    a_session = _open(world, ED, ROW_A, WS_A)
    assert world('GET', f'/voting-sessions/{a_session}', DAN)[0] == 404
    assert world('POST', f'/voting-sessions/{a_session}/close', DAN)[0] == 404
    assert _stored(world, a_session, A)['status'] == 'open'


# ── Inside the workspace ─────────────────────────────────────────────────────────────────────────────────────────

def test_inside_a_its_member_finds_reads_and_closes_its_vote(world):
    session_id = _open(world, ED, ROW_A, WS_A)
    status, found = world('GET', '/voting-sessions', ED, ws=WS_A, query={'row_id': ROW_A})
    assert (status, found['session']['session_id']) == (200, session_id)
    status, read = world('GET', f'/voting-sessions/{session_id}', ED, ws=WS_A)
    assert (status, read['session']['state']) == (200, 'open')
    status, closed = world('POST', f'/voting-sessions/{session_id}/close', ED, ws=WS_A)
    assert (status, closed['session']['status']) == (200, 'closed')
    assert _stored(world, session_id, A)['status'] == 'closed'


def test_closing_as_vote_of_a_shared_row_id_leaves_the_deployments_open(world):
    in_a = _open(world, ED, ROW_SHARED, WS_A)
    in_deployment = _open(world, DAN, ROW_SHARED, None)
    assert world('POST', f'/voting-sessions/{in_a}/close', ED, ws=WS_A)[0] == 200
    assert _stored(world, in_deployment, None)['status'] == 'open'


# ── The public routes: the routing row, never a header ──────────────────────────────────────────────────────────────

def test_a_phone_reads_a_workspace_votes_config_from_its_route(world):
    session_id = _open(world, ED, ROW_A, WS_A)
    status, answer = world('GET', f'/voting-sessions/{session_id}/config', None)
    assert status == 200
    assert answer['session']['open'] is True
    assert [axis['id'] for axis in answer['session']['axes']] == ['reach']


def test_a_phones_ballot_lands_on_the_workspaces_board_only(world):
    session_id = _open(world, ED, ROW_A, WS_A)
    status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'reach': 4})
    assert status == 200, answer
    ballots = [item for item in _items(world) if item['sk'].startswith('BALLOT#')]
    assert [(item['pk'], item['reach']) for item in ballots] == [(BALLOTS[WS_A], 4)]
    row = world.aggregates.get_item(Key={'pk': BOARDS[WS_A], 'sk': f'ROW#{ROW_A}'})['Item']
    assert row['ballot_writes'] == 1
    assert _stored(world, session_id, A)['ballot_count'] == 1


def test_a_phones_ballot_is_checked_against_the_workspaces_setup(world):
    """A's setup has only ``reach``: a deployment axis on A's vote is an axis that does not exist there."""
    session_id = _open(world, ED, ROW_A, WS_A)
    status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'impact': 4})
    assert (status, answer['reason']) == (400, 'invalid')


def test_a_header_on_a_public_route_is_ignored(world):
    """A phone that sends B's header (or A's) still votes on the board the session's route names."""
    session_id = _open(world, ED, ROW_A, WS_A)
    status, _answer = world('POST', f'/voting-sessions/{session_id}/submit', None, ws=WS_B, body={'reach': 2})
    assert status == 200
    assert [item['pk'] for item in _items(world) if item['sk'].startswith('BALLOT#')] == [BALLOTS[WS_A]]
    assert world('GET', f'/voting-sessions/{session_id}/config', None, ws=WS_B)[1]['session']['open'] is True


def test_a_route_to_a_workspace_being_deleted_is_an_unknown_session(world):
    session_id = _open(world, ED, ROW_A, WS_A)
    world.workspaces.update_item(Key={'pk': f'WS#{WS_A}', 'sk': 'META'}, UpdateExpression='SET #s = :d',
                                 ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':d': 'deleting'})
    _assert_answered_as_an_unknown_session(world, session_id)


def test_a_route_naming_no_workspace_id_is_an_unknown_session(world):
    session_id = _open(world, ED, ROW_A, WS_A)
    world.aggregates.put_item(Item={'pk': f'VOTE#{session_id}', 'sk': 'META', 'workspace_id': 'not-a-workspace'})
    _assert_answered_as_an_unknown_session(world, session_id)


def _assert_answered_as_an_unknown_session(world: VoteWorld, session_id: str) -> None:
    """Every public answer for ``session_id`` is the unknown session's (the body checked against the default setup,
    as for any id that routes nowhere), and nothing is written."""
    before = _items(world)
    for method, suffix, body in (('GET', 'config', None), ('POST', 'submit', {'impact': 3}),
                                 ('POST', 'submit', {'reach': 3})):
        assert world(method, f'/voting-sessions/{session_id}/{suffix}', None, body=body) == world(
            method, f'/voting-sessions/{SESSION_UNKNOWN}/{suffix}', None, body=body)
    status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'impact': 3})
    assert (status, answer['reason']) == (404, 'not_found')
    assert _items(world) == before


@pytest.mark.parametrize(('method', 'suffix', 'body'), [('GET', 'config', None), ('POST', 'submit', {'reach': 3})])
def test_a_failed_route_read_is_a_500_never_the_deployments_board(world, monkeypatch, method, suffix, body):
    """The routing row cannot be read: the public route answers the API's 500, never a guess at the deployment's
    board, and nothing is written."""
    session_id = _open(world, ED, ROW_A, WS_A)
    before = _items(world)
    real_get = world.aggregates.get_item

    def failing_get(**kwargs: Any) -> dict:
        if kwargs['Key']['pk'].startswith('VOTE#'):
            raise RuntimeError('throttled')
        return real_get(**kwargs)

    monkeypatch.setattr(world.aggregates, 'get_item', failing_get)
    status, _answer = world(method, f'/voting-sessions/{session_id}/{suffix}', None, body=body)
    assert status == 500
    assert _items(world) == before


def test_a_deployment_votes_public_routes_are_as_before(world):
    session_id = _open(world, DAN, ROW_DEP, None)
    status, answer = world('POST', f'/voting-sessions/{session_id}/submit', None, body={'impact': 5})
    assert status == 200, answer
    assert [item['pk'] for item in _items(world) if item['sk'].startswith('BALLOT#')] == [BALLOTS[None]]


# ── Deleting a row closes its own board's vote ─────────────────────────────────────────────────────────────────────

def test_closing_a_workspace_rows_votes_leaves_the_deployments_vote_of_the_same_id(world):
    in_a = _open(world, ED, ROW_SHARED, WS_A)
    in_deployment = _open(world, DAN, ROW_SHARED, None)
    assert voting_session_close.close_row_sessions(world.aggregates, [ROW_SHARED], workspace=A) == 1
    assert _stored(world, in_a, A)['status'] == 'closed'
    assert _stored(world, in_deployment, None)['status'] == 'open'


def test_a_workspace_projects_delete_closes_its_rows_votes_only(world):
    in_a = _open(world, ED, ROW_SHARED, WS_A)
    in_deployment = _open(world, DAN, ROW_SHARED, None)
    assert voting_session_close.close_project_sessions(world.aggregates, P_A, workspace=A) == 1
    assert _stored(world, in_a, A)['status'] == 'closed'
    assert _stored(world, in_deployment, None)['status'] == 'open'


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_a_header_changes_nothing(world, monkeypatch):
    """Until the flip a facilitator request naming A is the deployment's: it opens the deployment's vote of the
    deployment's row, with no route, exactly as before."""
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    session_id = _open(world, DAN, ROW_SHARED, WS_A)
    assert _stored(world, session_id, None)['project_id'] == P_DEP
    assert _session(world, session_id, A) is None
    assert world.aggregates.get_item(Key={'pk': f'VOTE#{session_id}', 'sk': 'META'}).get('Item') is None

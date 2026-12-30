"""The prioritization board in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S3c).

The board's routes on the projects API (``/projects/prioritization*``: its rows, the ballots a reviewer casts on the
page, its scoring setup) read the request's scope as the projects API's middleware resolved it
(shared/project_request_scope.py ``held_scope``). In a workspace every board row, ballot and the setup are rows of the
workspace's own board partition in voc-aggregates (``WS#{ws}#PRIORITIZATION``, never the deployment's
``PRIORITIZATION``), a row's project is read and gated in the workspace, and the "sees every row" bypass is the
workspace admin's, never the deployment's ``admins`` group. A row's room votes (api/ballots_handler.py, since
7.301.00) are its own board's: deleting A's row closes A's vote of it, never the deployment's vote of the same id.
Until the flip (3h-S12) ``RESOLVE`` is off, so every board read and write is the deployment's, exactly as before
(pinned below).

The cases build on test_decision_routes_workspace.py's world (two workspaces, A and B, each with a project, and a
deployment project; Otto on A's project's members map) and add: a PRD in each project, a second private project in A
(Ada's, none of the others on it), and a moto voc-aggregates.
"""
from __future__ import annotations

from contextlib import ExitStack, nullcontext
from dataclasses import dataclass
from typing import Any, Final
from unittest.mock import patch

import pytest
from moto_helpers import pk_sk_table
from test_ballots_routes_workspace import present, stored_session
from test_decision_routes_workspace import OTTO, WS_NONE
from test_decision_routes_workspace import world as decision_world
from test_project_routes_workspace import (
    ADA,
    BEA,
    ED,
    NOW,
    P_A,
    P_B,
    P_DEP,
    UNKNOWN,
    VI,
    WS_A,
    WS_B,
    World,
    _meta,
    seam_off,
)
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world
from world_parts import WrappedWorld, each_route_and_outsider

import projects_handler
from shared import voting_session_close
from shared.data_version import config_version_key
from shared.ws_repo import WorkspaceScope

#: test_project_routes_workspace.py's world (the seam on), under the name test_decision_routes_workspace.py's builds on,
#: and that one under the name this file's own ``world`` builds on.
seam_world = core_world
decisions = decision_world

#: A second project of A, private to its owner Ada (no member): its row is hidden from A's other members.
P_A2 = 'proj_20261127090000_aaaa2222'
BOARD_A, BOARD_B, BOARD_DEP = f'WS#{WS_A}#PRIORITIZATION', f'WS#{WS_B}#PRIORITIZATION', 'PRIORITIZATION'


def _project_pk(ws: str | None, project_id: str) -> str:
    return f'WS#{ws}#PROJECT#{project_id}' if ws else f'PROJECT#{project_id}'


@dataclass(frozen=True)
class BoardWorld(WrappedWorld):
    """The decisions' world (``board(method, path, claims, ws=None, body=None) -> (status, body)``) and the board's
    voc-aggregates."""

    world: World
    aggregates: Any


@pytest.fixture
def world(decisions: World, monkeypatch: pytest.MonkeyPatch) -> BoardWorld:
    """The decisions' world, and here: a PRD in each project, A's private second project, and the board's table."""
    aggregates = pk_sk_table('aggregates')
    decisions.table.put_item(Item=_meta(_project_pk(WS_A, P_A2), P_A2, f'WS#{WS_A}#TYPE#PROJECT', 'private plan',
                                        'sub-ada', {}))
    for ws, project_id in ((WS_A, P_A), (WS_A, P_A2), (WS_B, P_B), (None, P_DEP)):
        decisions.table.put_item(Item={'pk': _project_pk(ws, project_id), 'sk': 'PRD#prd1', 'document_id': 'prd1',
                                       'document_type': 'prd', 'title': 'PRD', 'content': 'x', 'created_at': NOW})
    monkeypatch.setattr(projects_handler, 'get_aggregates_table', lambda: aggregates)
    return BoardWorld(decisions, aggregates)


def _board(world: BoardWorld, pk: str) -> list[dict]:
    """Every row of one board partition, in key order."""
    items = world.aggregates.query(KeyConditionExpression='pk = :pk',
                                   ExpressionAttributeValues={':pk': pk}, ConsistentRead=True)['Items']
    return sorted(items, key=lambda item: item['sk'])


def _rows(world: BoardWorld, pk: str) -> list[dict]:
    """The board's ``ROW#`` rows of one partition, in key order (8.00.00, G232: a project's row count sits beside them,
    ``ROWCOUNT#{project_id}``, moved with each row: never one of the board's rows)."""
    return [item for item in _board(world, pk) if str(item['sk']).startswith('ROW#')]


def _ensure(world: BoardWorld, claims: dict, project_id: str, ws: str | None) -> tuple[int, Any]:
    return world('POST', '/projects/prioritization/rows', claims, ws=ws, body={'project_id': project_id})


def _row_id(world: BoardWorld, claims: dict, project_id: str, ws: str | None) -> str:
    status, answer = _ensure(world, claims, project_id, ws)
    assert status == 200, answer
    return answer['row']['row_id']


#: Each board route by a short id: method, template, path and body (ids of a row that need not exist).
ROUTES: dict[str, tuple[str, str, str, Any]] = {
    'read': ('GET', '/projects/prioritization', '/projects/prioritization', None),
    'ensure': ('POST', '/projects/prioritization/rows', '/projects/prioritization/rows', {'project_id': P_A}),
    'compose': ('POST', '/projects/prioritization/rows/compose', '/projects/prioritization/rows/compose',
                {'project_id': P_A, 'document_ids': ['prd1']}),
    'recompose': ('PATCH', '/projects/prioritization/rows/<row_id>', '/projects/prioritization/rows/row_x1',
                  {'project_id': P_A, 'document_ids': ['prd1']}),
    'lineage-ack': ('PUT', '/projects/prioritization/rows/<row_id>/lineage-ack',
                    '/projects/prioritization/rows/row_x1/lineage-ack', {}),
    'delete': ('DELETE', '/projects/prioritization/rows/<row_id>', '/projects/prioritization/rows/row_x1', None),
    'save': ('PUT', '/projects/prioritization', '/projects/prioritization', {'scores': {'row_x1': {'impact': 4}}}),
    'ballot': ('PATCH', '/projects/prioritization', '/projects/prioritization',
               {'scores': {'row_x1': {'impact': 4}}}),
    'config': ('GET', '/projects/prioritization/config', '/projects/prioritization/config', None),
    'config-save': ('PUT', '/projects/prioritization/config', '/projects/prioritization/config',
                    {'axes': [], 'base_version': 0}),
}


def test_every_threaded_board_route_has_its_isolation_case():
    assert {(method, template) for method, template, _path, _body in ROUTES.values()} == \
        projects_handler.BOARD_ROUTES
    assert projects_handler.BOARD_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.BOARD_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

def _no_reads() -> ExitStack:
    """Reaching the board's table, the projects table or the gate's META read raises (so a case expecting a 404 gets
    the handler's 500 instead and fails). Patched at once; ``with`` undoes them."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    stack.enter_context(patch.object(projects_handler, 'get_aggregates_table', side_effect=refuse))
    stack.enter_context(patch.object(projects_handler, 'get_projects_table', side_effect=refuse))
    stack.enter_context(patch.object(projects_handler.project_gate, 'read_gate_meta', side_effect=refuse))
    return stack


def _assert_the_404_of_no_workspace_before_any_read(world: BoardWorld, name: str, claims: dict, ws: str) -> None:
    method, _template, path, body = ROUTES[name]
    before = (_board(world, BOARD_A), _board(world, BOARD_DEP))
    with _no_reads():
        refused = [world(method, path, claims, ws=each, body=body) for each in (ws, WS_NONE)]
    assert refused == [NO_WORKSPACE, NO_WORKSPACE]
    assert (_board(world, BOARD_A), _board(world, BOARD_DEP)) == before


#: The one 404 of a workspace id that names no workspace.
NO_WORKSPACE: Final = (404, {'success': False, 'error': 'Workspace not found'})
#: Who is outside the workspace their request names: A's editor naming B; Otto, on A's project's members map but in
#: no workspace, naming A; Dan, in the deployment's ``admins`` and no workspace's member, naming A.
OUTSIDERS: Final = {'other-header': (ED, WS_B), 'non-member': (OTTO, WS_A), 'deployment-admin': (DAN, WS_A)}


@each_route_and_outsider(ROUTES, OUTSIDERS)
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_before_any_read(world, name, claims, ws):
    _assert_the_404_of_no_workspace_before_any_read(world, name, claims, ws)


def test_another_workspaces_member_gets_a_missing_projects_404_for_a_row(world):
    """B's admin, in B, asking a row for A's project: the 404 of a project id that exists nowhere, nothing written."""
    refused = _ensure(world, BEA, P_A, WS_B)
    assert refused == _ensure(world, BEA, UNKNOWN, WS_B)
    assert refused[0] == 404
    assert _board(world, BOARD_A) == _board(world, BOARD_B) == _board(world, BOARD_DEP) == []


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_row_lands_on_their_workspaces_board_only(world):
    row_id = _row_id(world, ED, P_A, WS_A)
    assert [(item['sk'], item['project_id']) for item in _rows(world, BOARD_A)] == [(f'ROW#{row_id}', P_A)]
    assert _board(world, BOARD_DEP) == _board(world, BOARD_B) == []


def test_a_workspaces_board_reads_its_own_rows_only(world):
    """The same project ids' rows on the deployment's board and B's are not A's."""
    with seam_off():  # (the deployment's row, made as a deployment not on workspaces makes it: 3h-S12a-2a)
        _row_id(world, DAN, P_DEP, None)
    _row_id(world, BEA, P_B, WS_B)
    mine = _row_id(world, ED, P_A, WS_A)
    status, answer = world('GET', '/projects/prioritization', ED, ws=WS_A)
    assert status == 200
    assert set(answer['rows']) == {mine}


def test_a_ballot_is_cast_on_the_workspaces_board_only(world):
    row_id = _row_id(world, ED, P_A, WS_A)
    with seam_off():  # (the deployment's row, made as a deployment not on workspaces makes it: 3h-S12a-2a)
        deployment_row = _row_id(world, DAN, P_DEP, None)
    status, _answer = world('PATCH', '/projects/prioritization', ED, ws=WS_A,
                            body={'scores': {row_id: {'impact': 4}}})
    assert status == 200
    # (8.00.00, G164) in the board's ballots' own partition, and nowhere else
    ballots = [item for item in _board(world, f'{BOARD_A}_BALLOTS') if item['sk'].startswith('BALLOT#')]
    assert [(item['sk'].startswith(f'BALLOT#{row_id}#'), item['impact']) for item in ballots] == [(True, 4)]
    assert not [item for item in _board(world, BOARD_A) if item['sk'].startswith('BALLOT#')]
    assert not [item for board in (BOARD_DEP, f'{BOARD_DEP}_BALLOTS') for item in _board(world, board)
                if item['sk'].startswith('BALLOT#')]
    # A row of another scope is no row of A's board: refused, nothing written on either board.
    before = (_board(world, BOARD_A), _board(world, BOARD_DEP))
    refused = world('PATCH', '/projects/prioritization', ED, ws=WS_A, body={'scores': {deployment_row: {'impact': 4}}})
    assert refused == (404, {'success': False, 'error': 'scores name a row that does not exist; reload the page to get '
                                                     'the current rows'})
    assert (_board(world, BOARD_A), _board(world, BOARD_DEP)) == before


def test_a_workspaces_scoring_setup_is_its_own(world):
    status, config = world('GET', '/projects/prioritization/config', ADA, ws=WS_A)
    assert status == 200
    axes = [{**axis, 'weight': 100 if axis['id'] == 'impact' else 0} for axis in config['axes']]
    status, saved = world('PUT', '/projects/prioritization/config', ADA, ws=WS_A,
                          body={'axes': axes, 'base_version': config['config_version']})
    assert status == 200, saved
    assert [item['sk'] for item in _board(world, BOARD_A)] == ['CONFIG']
    assert _board(world, BOARD_DEP) == []
    with seam_off():  # (the deployment's own setup, read as a deployment not on workspaces reads it: 3h-S12a-2a)
        assert world('GET', '/projects/prioritization/config', DAN, ws=None)[1]['config_version'] == 0
    # The cache counter bumped is A's own (shared/data_version.py), never the deployment's.
    assert world.aggregates.get_item(Key=config_version_key(WorkspaceScope(WS_A))).get('Item')
    assert not world.aggregates.get_item(Key=config_version_key(None)).get('Item')


def test_only_the_workspaces_admin_saves_its_scoring_setup(world):
    """Vi is in the deployment's ``admins`` group but A's viewer, and Ed A's editor: neither saves A's setup."""
    config = world('GET', '/projects/prioritization/config', ADA, ws=WS_A)[1]
    body = {'axes': config['axes'], 'base_version': config['config_version']}
    for claims in (VI, ED):
        status, answer = world('PUT', '/projects/prioritization/config', claims, ws=WS_A, body=body)
        assert (status, answer.get('error')) == (403, 'Admin access required')
    assert _board(world, BOARD_A) == []


@pytest.mark.parametrize(('name', 'claims', 'ws', 'can'), [
    ('the workspace admin, outside the admins group', ADA, WS_A, True),
    ("the workspace's editor", ED, WS_A, False),
    ("an admins-group member who is only the workspace's viewer", VI, WS_A, False),
    ("the deployment's admin on the deployment's board", DAN, None, True),
    ("a user on the deployment's board", ADA, None, False),
], ids=['ws-admin-outside-admins', 'ws-editor', 'admins-viewer-in-ws', 'deployment-admin', 'deployment-user'])
def test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts(world, name, claims, ws, can):
    """One rule: the board's answer says ``board_admin`` by the very check the setup's save refuses on, so the page
    never offers an editor whose save would be refused, nor hides it from an admin whose save would land. (The
    deployment's board with the switch off: with it on, a request naming no workspace is refused, 3h-S12a-2a.)"""
    with seam_off() if ws is None else nullcontext():
        status, board = world('GET', '/projects/prioritization', claims, ws=ws)
        assert status == 200, (name, board)
        assert board['board_admin'] is can, name
        config = world('GET', '/projects/prioritization/config', claims, ws=ws)[1]
        status, _answer = world('PUT', '/projects/prioritization/config', claims, ws=ws,
                                body={'axes': config['axes'], 'base_version': config['config_version']})
        assert (status == 200) is can, (name, status)


@pytest.mark.parametrize(('name', 'claims', 'ws', 'can'), [
    ('the workspace admin, outside the admins group', ADA, WS_A, True),
    ("an admins-group member who is only the workspace's viewer", VI, WS_A, False),
    ("the deployment's admin on the deployment's board", DAN, None, True),
    ("a user on the deployment's board", ADA, None, False),
], ids=['ws-admin-outside-admins', 'admins-viewer-in-ws', 'deployment-admin', 'deployment-user'])
def test_the_board_offers_a_rows_delete_exactly_to_whom_its_route_accepts(world, name, claims, ws, can):
    """The row's delete is the board admin's too (``_require_board_admin``): the same ``board_admin`` offers it.
    (The deployment's board with the switch off: with it on, a request naming no workspace is refused, 3h-S12a-2a.)"""
    project, owner = (P_A, ADA) if ws == WS_A else (P_DEP, DAN)
    with seam_off() if ws is None else nullcontext():
        _row_id(world, owner, project, ws)   # the default row stays, so a composed one may be deleted
        status, composed = world('POST', '/projects/prioritization/rows/compose', owner, ws=ws,
                                 body={'project_id': project, 'document_ids': ['prd1']})
        assert status == 200, composed
        row_id = composed['row']['row_id']
        board = world('GET', '/projects/prioritization', claims, ws=ws)[1]
        assert board['board_admin'] is can, name
        status, _answer = world('DELETE', f'/projects/prioritization/rows/{row_id}', claims, ws=ws)
        assert (status == 200) is can, (name, status)


def test_a_members_board_hides_the_rows_of_projects_they_cannot_view(world):
    """Ada (A's admin) sees the row of her private project; Ed (an editor) does not; nor does Vi, A's viewer, though
    the deployment's ``admins`` group holds her: only the workspace admin role sees every row."""
    hidden = _row_id(world, ADA, P_A2, WS_A)
    visible = _row_id(world, ED, P_A, WS_A)
    assert set(world('GET', '/projects/prioritization', ADA, ws=WS_A)[1]['rows']) == {hidden, visible}
    assert set(world('GET', '/projects/prioritization', ED, ws=WS_A)[1]['rows']) == {visible}
    assert set(world('GET', '/projects/prioritization', VI, ws=WS_A)[1]['rows']) == {visible}


def test_a_workspace_viewer_cannot_compose_a_row(world):
    """A row exposes and scores its project's documents: EDIT on the project, in A (Vi is an editor on its members
    map but A's viewer)."""
    assert _ensure(world, VI, P_A, WS_A)[0] == 403
    assert _board(world, BOARD_A) == []


def _session(world: BoardWorld, session_id: str, scope: WorkspaceScope | None) -> dict:
    return present(stored_session(world.aggregates, session_id, scope))


def _pointer(world: BoardWorld, row_id: str, scope: WorkspaceScope | None) -> dict | None:
    key = voting_session_close.open_row_session_key(row_id, workspace=scope)
    return world.aggregates.get_item(Key=key).get('Item')


def _open_vote(world: BoardWorld, row_id: str, session_id: str, scope: WorkspaceScope | None) -> None:
    """An open room vote of ``row_id`` on ``scope``'s board (None: the deployment's)."""
    world.aggregates.put_item(Item={**voting_session_close.open_row_session_key(row_id, workspace=scope),
                                    'session_id': session_id})
    world.aggregates.put_item(Item={**voting_session_close.session_key(session_id, workspace=scope), 'status': 'open'})


def _composed_row_with_an_open_vote(world: BoardWorld, claims: dict, project_id: str, ws: str) -> str:
    """A composed (non-default) row of ``project_id``'s board, and an open room vote of the deployment's under its id
    (the default row stays, so the composed one may be deleted)."""
    status, composed = world('POST', '/projects/prioritization/rows/compose', claims, ws=ws,
                             body={'project_id': project_id, 'document_ids': ['prd1']})
    assert status == 200, composed
    row_id = composed['row']['row_id']
    _open_vote(world, row_id, 'vs_1', None)
    return row_id


def test_a_workspace_rows_delete_never_closes_the_deployments_room_vote(world):
    """A row id of A's board and an open room vote of the deployment's under the same id: deleting A's row leaves the
    deployment's vote open (a row's votes are its own board's)."""
    default = _row_id(world, ED, P_A, WS_A)
    row_id = _composed_row_with_an_open_vote(world, ED, P_A, WS_A)
    # A row's delete is the board admin's: A's admin role, never an editor (nor the deployment's `admins`).
    assert world('DELETE', f'/projects/prioritization/rows/{row_id}', ED, ws=WS_A)[0] == 403
    assert world('DELETE', f'/projects/prioritization/rows/{row_id}', VI, ws=WS_A)[0] == 403
    status, answer = world('DELETE', f'/projects/prioritization/rows/{row_id}', ADA, ws=WS_A)
    assert status == 200, answer
    assert [item['sk'] for item in _rows(world, BOARD_A)] == [f'ROW#{default}']
    assert _session(world, 'vs_1', None)['status'] == 'open'
    assert _pointer(world, row_id, None)


def test_a_workspace_rows_delete_closes_its_own_room_vote(world):
    """Deleting A's row closes A's open vote of it and removes its pointer (7.301.00); the deployment's vote of the
    same id stays open."""
    _row_id(world, ED, P_A, WS_A)
    row_id = _composed_row_with_an_open_vote(world, ED, P_A, WS_A)
    _open_vote(world, row_id, 'vs_a', WorkspaceScope(WS_A))
    status, answer = world('DELETE', f'/projects/prioritization/rows/{row_id}', ADA, ws=WS_A)
    assert status == 200, answer
    assert _session(world, 'vs_a', WorkspaceScope(WS_A))['status'] == 'closed'
    assert _pointer(world, row_id, WorkspaceScope(WS_A)) is None
    assert _session(world, 'vs_1', None)['status'] == 'open'


def test_a_workspaces_admin_deletes_a_row_whose_project_was_deleted(world):
    """8.00.00 review (auth-05): a deleted project's rows stay on A's board, so A's admin may still delete one (the
    clean-up pass the deployment's admins have, without the tombstone's 404); an editor still may not."""
    _row_id(world, ED, P_A, WS_A)
    row_id = _composed_row_with_an_open_vote(world, ED, P_A, WS_A)
    world.world.table.update_item(Key={'pk': _project_pk(WS_A, P_A), 'sk': 'META'},
                                  UpdateExpression='SET #status = :deleted', ExpressionAttributeNames={'#status': 'status'},
                                  ExpressionAttributeValues={':deleted': 'deleted'})
    assert world('DELETE', f'/projects/prioritization/rows/{row_id}', ED, ws=WS_A)[0] == 403
    status, answer = world('DELETE', f'/projects/prioritization/rows/{row_id}', ADA, ws=WS_A)
    assert status == 200, answer
    assert row_id not in {item['sk'].removeprefix('ROW#') for item in _rows(world, BOARD_A)}


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_a_row_is_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    with_header = _row_id(world, DAN, P_DEP, WS_A)
    assert [item['sk'] for item in _rows(world, BOARD_DEP)] == [f'ROW#{with_header}']
    assert _board(world, BOARD_A) == []
    status, answer = world('GET', '/projects/prioritization', DAN, ws=WS_A)
    assert (status, set(answer['rows'])) == (200, {with_header})
    assert world('GET', '/projects/prioritization', DAN)[1] == answer


def test_with_the_seam_off_a_rows_delete_closes_its_room_vote_whatever_the_header(world, monkeypatch):
    """Production today: the deployment's row delete still ends its open room vote, a header naming A or not."""
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    _row_id(world, DAN, P_DEP, WS_A)
    row_id = _composed_row_with_an_open_vote(world, DAN, P_DEP, WS_A)
    status, answer = world('DELETE', f'/projects/prioritization/rows/{row_id}', DAN, ws=WS_A)
    assert status == 200, answer
    assert _session(world, 'vs_1', None)['status'] == 'closed'
    assert not _pointer(world, row_id, None)

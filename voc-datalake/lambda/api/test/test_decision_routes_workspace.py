"""A project's decisions in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S3c).

The decision create and edit (``POST /projects/{id}/decisions``, ``PUT /projects/{id}/decisions/{document_id}``) take
the request's scope from shared/project_request_scope.py ``project_scope`` and pass its workspace to
shared/decision_records.py. Until the flip (3h-S12) ``RESOLVE`` is off, so ``X-Workspace-Id`` is ignored and every
decision is the deployment's, exactly as before (pinned below). These cases turn ``RESOLVE`` on, in moto, with two
workspaces, A and B, each with a project, and a deployment project beside them. Pursue starts the PR/FAQ generation,
a job: it stays refused in a workspace by name until the jobs move (3h-S8).
"""
from __future__ import annotations

from contextlib import ExitStack
from typing import Any, Final
from unittest.mock import patch

import pytest
from test_project_routes_workspace import BEA, ED, NOW, P_A, P_B, P_DEP, UNKNOWN, VI, WS_A, WS_B, World, _rows
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import projects_handler

#: test_project_routes_workspace.py's fixture, under the name this file's own ``world`` builds on.
seam_world = core_world

#: A well-formed workspace id that names no workspace.
WS_NONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
#: A real account in no workspace, put on A's project's members map as an editor all the same (``world``).
OTTO = {'sub': 'sub-otto', 'cognito:username': 'otto', 'cognito:groups': 'users'}

#: A decision body valid in every project here.
DECISION = {'title': 'Ship the importer', 'verdict': 'pursue', 'rationale': 'Most asked for this quarter'}


@pytest.fixture
def world(seam_world: World) -> World:
    """test_project_routes_workspace.py's two workspaces and deployment project, the projects API over them with the
    seam ON (the seam-off cases turn it off again), and here: Otto on A's project's members map, each project's
    documents counted once, and an evidence document of its own in B (`b1`) and in the deployment's (`dep1`), beside
    A's `d1`."""
    table = seam_world.table
    for pk in (f'WS#{WS_A}#PROJECT#{P_A}', f'WS#{WS_B}#PROJECT#{P_B}', f'PROJECT#{P_DEP}'):
        table.update_item(Key={'pk': pk, 'sk': 'META'}, UpdateExpression='SET document_count = :one',
                          ExpressionAttributeValues={':one': 1})
    table.update_item(
        Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'META'}, UpdateExpression='SET members.#otto = :member',
        ExpressionAttributeNames={'#otto': 'sub-otto'},
        ExpressionAttributeValues={':member': {'role': 'editor', 'username': 'otto', 'email': 'sub-otto@example.com',
                                               'added_by': 'sub-ada', 'added_at': NOW}})
    for pk, doc in ((f'WS#{WS_B}#PROJECT#{P_B}', 'b1'), (f'PROJECT#{P_DEP}', 'dep1')):
        table.put_item(Item={'pk': pk, 'sk': f'DOC#{doc}', 'document_id': doc, 'document_type': 'custom',
                             'title': doc, 'content': doc, 'created_at': NOW})
    return seam_world


def _decision_rows(table: Any) -> list[dict]:
    return [row for row in _rows(table) if row.get('document_type') == 'decision']


def _seed_decision(table: Any, pk: str) -> None:
    table.put_item(Item={'pk': pk, 'sk': 'DOC#dec1', 'document_id': 'dec1', 'document_type': 'decision',
                         'title': 'Earlier', 'content': 'x', 'revision': 1, 'created_at': NOW,
                         'decision': {'verdict': 'park', 'rationale': 'Later', 'history': []}})


def _no_reads() -> ExitStack:
    """The gate's META read and each of the decision store's entry points answer a 500 instead (so a case expecting
    a 404 fails on any of them): what a decision route reaches first. Patched at once; ``with`` undoes them."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    for owner, name in ((projects_handler.project_gate, 'read_gate_meta'),
                        (projects_handler.decision_records, 'create_decision'),
                        (projects_handler.decision_records, 'update_decision'),
                        (projects_handler.decision_records, 'stored_decision')):
        stack.enter_context(patch.object(owner, name, side_effect=refuse))
    return stack


#: Each threaded decision route (projects_handler.DECISION_ROUTES): the path after the project and a body valid in A.
DECISION_REQUESTS: dict[tuple[str, str], tuple[str, dict]] = {
    ('POST', '/projects/<project_id>/decisions'): ('/decisions', DECISION),
    ('PUT', '/projects/<project_id>/decisions/<document_id>'): ('/decisions/dec1', {'verdict': 'reject'}),
}
#: The routes by a short id, for the parametrized cases (`[create]`, `[edit]`).
ROUTE_IDS: dict[str, tuple[str, str]] = {'create': ('POST', '/projects/<project_id>/decisions'),
                                         'edit': ('PUT', '/projects/<project_id>/decisions/<document_id>')}


def _request(name: str) -> tuple[str, str, dict]:
    """``(method, path after the project, body)`` of the route ``name``."""
    method, template = ROUTE_IDS[name]
    rest, body = DECISION_REQUESTS[(method, template)]
    return method, rest, body


def test_every_threaded_decision_route_has_its_isolation_case():
    assert set(DECISION_REQUESTS) == set(ROUTE_IDS.values()) == projects_handler.DECISION_ROUTES
    assert projects_handler.DECISION_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

def _assert_the_404_of_no_workspace_before_any_read(world: World, name: str, claims: dict, ws: str) -> None:
    """``claims`` naming ``ws`` on A's project get exactly the answer of a workspace id that names no workspace, with
    nothing read (``_no_reads``) and nothing written."""
    method, rest, body = _request(name)
    _seed_decision(world.table, f'WS#{WS_A}#PROJECT#{P_A}')
    before = _rows(world.table)
    with _no_reads():
        refused = world(method, f'/projects/{P_A}{rest}', claims, ws=ws, body=body)
        nowhere = world(method, f'/projects/{P_A}{rest}', claims, ws=WS_NONE, body=body)
    assert refused == nowhere
    assert (refused[0], refused[1].get('error')) == (404, 'Workspace not found')
    assert _rows(world.table) == before


@pytest.mark.parametrize('name', sorted(ROUTE_IDS))
def test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read(world, name):
    """A's editor naming B (where they are no member)."""
    _assert_the_404_of_no_workspace_before_any_read(world, name, ED, WS_B)


@pytest.mark.parametrize('name', sorted(ROUTE_IDS))
def test_a_non_member_gets_the_404_of_no_workspace_before_any_read(world, name):
    """Otto, on A's project's members map but in no workspace, naming A."""
    _assert_the_404_of_no_workspace_before_any_read(world, name, OTTO, WS_A)


@pytest.mark.parametrize('name', sorted(ROUTE_IDS))
def test_another_workspaces_member_gets_a_missing_projects_404_for_a_decision(world, name):
    """B's admin, in B, addressing A's project: the 404 of a project id that exists nowhere, and nothing written."""
    method, rest, body = _request(name)
    _seed_decision(world.table, f'WS#{WS_A}#PROJECT#{P_A}')
    before = _rows(world.table)
    refused = world(method, f'/projects/{P_A}{rest}', BEA, ws=WS_B, body=body)
    unknown = world(method, f'/projects/{UNKNOWN}{rest}', BEA, ws=WS_B, body=body)
    assert refused == unknown
    assert refused[0] == 404
    assert _rows(world.table) == before


@pytest.mark.parametrize('name', sorted(ROUTE_IDS))
def test_the_deployments_admins_get_no_decision_in_a_workspace(world, name):
    """In the deployment's ``admins``, in no workspace: A's 404, as for a workspace that does not exist."""
    method, rest, body = _request(name)
    _seed_decision(world.table, f'WS#{WS_A}#PROJECT#{P_A}')
    before = _rows(world.table)
    status, answer = world(method, f'/projects/{P_A}{rest}', DAN, ws=WS_A, body=body)
    assert (status, answer.get('error')) == (404, 'Workspace not found')
    assert _rows(world.table) == before


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_decision_lands_in_their_workspaces_project_and_is_edited_there(world):
    status, created = world('POST', f'/projects/{P_A}/decisions', ED, ws=WS_A,
                            body={**DECISION, 'evidence': {'document_ids': ['d1']}})
    assert status == 200
    document_id = created['document']['document_id']
    pk = f'WS#{WS_A}#PROJECT#{P_A}'
    assert [(row['pk'], row['sk']) for row in _decision_rows(world.table)] == [(pk, f'DOC#{document_id}')]
    status, edited = world('PUT', f'/projects/{P_A}/decisions/{document_id}', ED, ws=WS_A,
                           body={'verdict': 'park', 'expected_revision': 1})
    assert (status, edited['document']['revision']) == (200, 2)
    stored = world.table.get_item(Key={'pk': pk, 'sk': f'DOC#{document_id}'})['Item']
    assert (stored['decision']['verdict'], stored['revision']) == ('park', 2)
    assert world.table.get_item(Key={'pk': pk, 'sk': 'META'})['Item']['document_count'] == 2
    # Nothing outside A: no row of the deployment's scope but its own project's, whose count is untouched.
    assert {r['pk'] for r in _rows(world.table) if r['pk'].startswith('PROJECT#')} == {f'PROJECT#{P_DEP}'}
    assert world.table.get_item(Key={'pk': f'PROJECT#{P_DEP}', 'sk': 'META'})['Item']['document_count'] == 1


@pytest.mark.parametrize('foreign', ['dep1', 'b1'])
def test_a_decision_cites_its_own_workspaces_documents_only(world, foreign):
    """The evidence check reads the workspace's project: the deployment's (`dep1`) and B's (`b1`) ids are not in it."""
    before = _rows(world.table)
    status, answer = world('POST', f'/projects/{P_A}/decisions', ED, ws=WS_A,
                           body={**DECISION, 'evidence': {'document_ids': [foreign]}})
    assert (status, answer.get('error')) == (400, 'evidence.document_ids names 1 document(s) not in this project')
    assert _rows(world.table) == before


def test_a_decision_of_another_scope_is_not_found_in_the_workspace(world):
    """The deployment's decision of the same id is not A's: the edit is a 404 and changes nothing."""
    _seed_decision(world.table, f'PROJECT#{P_DEP}')
    before = _rows(world.table)
    status, answer = world('PUT', f'/projects/{P_A}/decisions/dec1', ED, ws=WS_A, body={'verdict': 'reject'})
    assert (status, answer.get('error')) == (404, 'Decision not found')
    assert _rows(world.table) == before


@pytest.mark.parametrize('name', sorted(ROUTE_IDS))
def test_a_workspace_viewer_writes_no_decision(world, name):
    """Vi is an editor on A's project's members map but A's viewer: the workspace's role caps it (403)."""
    method, rest, body = _request(name)
    _seed_decision(world.table, f'WS#{WS_A}#PROJECT#{P_A}')
    before = _rows(world.table)
    assert world(method, f'/projects/{P_A}{rest}', VI, ws=WS_A, body=body)[0] == 403
    assert _rows(world.table) == before


def test_pursue_is_refused_in_a_workspace_by_its_jobs_slice_and_reads_nothing(world):
    """Pursue starts the PR/FAQ generation, a job of the deployment's until 3h-S8."""
    _seed_decision(world.table, f'WS#{WS_A}#PROJECT#{P_A}')
    before = _rows(world.table)
    with _no_reads(), patch('projects_handler.logger') as log:
        assert world('POST', f'/projects/{P_A}/decisions/dec1/pursue', ED, ws=WS_A, body={})[0] == 500
    assert ('The projects route POST /projects/<project_id>/decisions/<document_id>/pursue (3h-S8) '
            'is not per workspace yet') in str(log.exception.call_args)
    assert _rows(world.table) == before


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

#: What a decision row holds that differs between two creates by design (its id, its time stamps).
_MINTED: Final = ('pk', 'sk', 'document_id', 'created_at', 'updated_at', 'gsi1sk', 'decided_at')


def _comparable(row: dict) -> dict:
    decision = {k: v for k, v in row.get('decision', {}).items() if k not in _MINTED}
    return {**{k: v for k, v in row.items() if k not in _MINTED and k not in ('decision', 'content', 'derivation')},
            'decision': decision}


def test_with_the_seam_off_a_decision_is_created_in_the_deployments_project_whatever_the_header(world, monkeypatch):
    """Production today: a header naming A changes nothing, the create is exactly the one with no header."""
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, with_header = world('POST', f'/projects/{P_DEP}/decisions', DAN, ws=WS_A, body=DECISION)
    assert status == 200
    status, without = world('POST', f'/projects/{P_DEP}/decisions', DAN, body=DECISION)
    assert status == 200
    rows = {row['document_id']: row for row in _decision_rows(world.table)}
    assert {row['pk'] for row in rows.values()} == {f'PROJECT#{P_DEP}'}
    assert set(rows) == {with_header['document']['document_id'], without['document']['document_id']}
    assert _comparable(rows[with_header['document']['document_id']]) == \
        _comparable(rows[without['document']['document_id']])
    assert world.table.get_item(Key={'pk': f'PROJECT#{P_DEP}', 'sk': 'META'})['Item']['document_count'] == 3
    # A's project is not reachable from the deployment's scope, header or not.
    assert world('POST', f'/projects/{P_A}/decisions', ED, ws=WS_A, body=DECISION)[0] == 404


def test_with_the_seam_off_a_decision_is_edited_in_the_deployments_project_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    _seed_decision(world.table, f'PROJECT#{P_DEP}')
    _seed_decision(world.table, f'WS#{WS_A}#PROJECT#{P_A}')
    status, edited = world('PUT', f'/projects/{P_DEP}/decisions/dec1', DAN, ws=WS_A,
                           body={'verdict': 'reject', 'expected_revision': 1})
    assert (status, edited['document']['revision']) == (200, 2)
    stored = world.table.get_item(Key={'pk': f'PROJECT#{P_DEP}', 'sk': 'DOC#dec1'})['Item']
    assert (stored['decision']['verdict'], stored['revision']) == ('reject', 2)
    # A's decision of the same id is untouched.
    assert world.table.get_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'DOC#dec1'})['Item']['revision'] == 1
    status, again = world('PUT', f'/projects/{P_DEP}/decisions/dec1', DAN, body={'verdict': 'park',
                                                                                'expected_revision': 2})
    assert (status, again['document']['revision']) == (200, 3)

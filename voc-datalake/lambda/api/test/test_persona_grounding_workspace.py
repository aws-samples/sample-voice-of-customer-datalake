"""The personas' evidence in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S3c).

The evidence pack (``POST /projects/{id}/personas/evidence-pack``), its freshness
(``GET /projects/{id}/personas/{persona_id}/evidence-freshness``) and the refresh
(``POST /projects/{id}/personas/{persona_id}/evidence/refresh``) read the request's scope as the projects API's
middleware resolved it (shared/project_request_scope.py ``held_scope``) and pass its workspace to
shared/persona_grounding.py, which reads
the persona and the project's filters in the workspace's project partition, the reviews in the workspace's feedback
(its ``gsi4-by-feedback-id`` and by-date partitions) and the caller's category scope against the workspace's own
configuration. Until the flip (3h-S12) ``RESOLVE`` is off, so ``X-Workspace-Id`` is ignored and every read is the
deployment's, exactly as before (pinned below).

The cases build on test_project_routes_workspace.py's two workspaces (A and B, each with a project and its persona
`pe1`) and deployment project, with the seam on, and add the feedback: one review id, `f1`, stored in the deployment,
in A and in B with different text, cited by each scope's persona, and the reviews since the persona was generated: one
in A, two in B and in the deployment (so a count or a refresh from the wrong scope differs from A's).
"""
from __future__ import annotations

from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from moto_helpers import pk_sk_table
from test_decision_routes_workspace import OTTO, WS_NONE
from test_decision_routes_workspace import world as decision_world
from test_project_routes_workspace import BEA, ED, P_A, P_B, P_DEP, UNKNOWN, VI, WS_A, WS_B, World, _rows
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world

import projects_handler
from shared import persona_grounding, persona_grounding_routes
from shared.feedback_partitions import date_partition, feedback_id_partition
from shared.test.moto_tables import create_feedback_table_by_date_and_id
from shared.test.walk_fixtures import unhurried_walks
from shared.ws_repo import WorkspaceScope

#: test_project_routes_workspace.py's world (the seam on), under the name test_decision_routes_workspace.py's builds on,
#: and that one (Otto on A's project's members map) under the name this file's own ``world`` builds on.
seam_world = core_world
decisions = decision_world

#: Each scope by its partition key prefix, the text its copy of each review holds, and its project.
SCOPES: dict[str, tuple[WorkspaceScope | None, str, str]] = {
    'A': (WorkspaceScope(WS_A), 'alderbrook', P_A),
    'B': (WorkspaceScope(WS_B), 'bramblewood', P_B),
    'deployment': (None, 'deployment', P_DEP),
}


def _day(back: int) -> str:
    return (datetime.now(UTC) - timedelta(days=back)).strftime('%Y-%m-%d')


def _review(scope: WorkspaceScope | None, feedback_id: str, back: int, text: str) -> dict:
    day = _day(back)
    prefix = f'WS#{scope.ws}#' if scope is not None else ''
    return {'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
            'gsi4pk': feedback_id_partition(scope, feedback_id), 'gsi1pk': date_partition(scope, day),
            'gsi1sk': f'{day}T09:00:00+00:00#{feedback_id}', 'date': day, 'source_created_at': f'{day}T08:00:00Z',
            'source_platform': 'web', 'category': 'delivery', 'sentiment_label': 'negative', 'original_text': text}


@pytest.fixture
def feedback(request: pytest.FixtureRequest) -> Any:
    """The feedback table (in the decisions' moto, so it starts that world first): `f1` (cited) and the reviews since
    the generation, per scope."""
    request.getfixturevalue('decisions')
    table = create_feedback_table_by_date_and_id('feedback')
    for scope, text, _project_id in SCOPES.values():
        table.put_item(Item=_review(scope, 'f1', 10, f'{text} cited review'))
        table.put_item(Item=_review(scope, f'fresh_{text}', 1, f'{text} fresh review'))
        if scope is None or scope.ws != WS_A:
            table.put_item(Item=_review(scope, f'second_{text}', 2, f'{text} second fresh review'))
    return table


def _project_pk(scope: WorkspaceScope | None, project_id: str) -> str:
    return f'WS#{scope.ws}#PROJECT#{project_id}' if scope is not None else f'PROJECT#{project_id}'


@pytest.fixture
def world(decisions: World, feedback: Any, monkeypatch: pytest.MonkeyPatch) -> World:
    """The decisions' world, and here: each scope's persona `pe1` citing `f1` and generated three days ago, and the
    grounding routes reading these tables."""
    unhurried_walks(monkeypatch, persona_grounding, floor_explicit=True)
    aggregates = pk_sk_table('aggregates')
    generated = (datetime.now(UTC) - timedelta(days=3)).isoformat()
    for scope, text, project_id in SCOPES.values():
        decisions.table.put_item(Item={'pk': _project_pk(scope, project_id), 'sk': 'PERSONA#pe1', 'persona_id': 'pe1',
                                       'name': f'{text} persona', 'created_at': generated,
                                       'evidence_feedback_ids': ['f1'], 'input_feedback_ids': ['f1']})
    monkeypatch.setattr(persona_grounding_routes, 'get_projects_table', lambda: decisions.table)
    monkeypatch.setattr(persona_grounding_routes, 'get_feedback_table', lambda: feedback)
    monkeypatch.setattr(persona_grounding_routes, 'get_aggregates_table', lambda: aggregates)
    return decisions


#: Each threaded grounding route (projects_handler.GROUNDING_ROUTES) by a short id: its method, its template, the
#: path after the project and its body.
ROUTES: dict[str, tuple[str, str, str, dict | None]] = {
    'pack': ('POST', '/projects/<project_id>/personas/evidence-pack', '/personas/evidence-pack',
             {'persona_ids': ['pe1']}),
    'freshness': ('GET', '/projects/<project_id>/personas/<persona_id>/evidence-freshness',
                  '/personas/pe1/evidence-freshness', None),
    'refresh': ('POST', '/projects/<project_id>/personas/<persona_id>/evidence/refresh',
                '/personas/pe1/evidence/refresh', {}),
}


def _no_reads() -> ExitStack:
    """The gate's META read and each of the grounding's entry points answer a 500 instead (so a case expecting a 404
    fails on any of them). Patched at once; ``with`` undoes them."""
    refuse = AssertionError('read before the refusal')
    stack = ExitStack()
    for owner, name in ((projects_handler.project_gate, 'read_gate_meta'), (persona_grounding, 'evidence_pack'),
                        (persona_grounding, 'evidence_freshness'), (persona_grounding, 'refresh_evidence'),
                        (persona_grounding_routes.category_gate, 'scope_for_event')):
        stack.enter_context(patch.object(owner, name, side_effect=refuse))
    return stack


def _call(world: World, name: str, claims: dict, project_id: str, ws: str | None) -> tuple[int, Any]:
    method, _template, rest, body = ROUTES[name]
    return world(method, f'/projects/{project_id}{rest}', claims, ws=ws, body=body)


def _texts(answer: dict) -> list[str]:
    return [item['text'] for item in answer['personas'][0]['evidence']]


def _persona(world: World, pk: str) -> dict:
    return world.table.get_item(Key={'pk': pk, 'sk': 'PERSONA#pe1'})['Item']


def test_every_threaded_grounding_route_has_its_isolation_case():
    assert {(method, template) for method, template, _rest, _body in ROUTES.values()} == \
        projects_handler.GROUNDING_ROUTES
    assert projects_handler.GROUNDING_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.GROUNDING_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

def _assert_the_404_of_no_workspace_before_any_read(world: World, name: str, claims: dict, ws: str) -> None:
    """``claims`` naming ``ws`` get, for A's project, the answer of a workspace id naming no workspace: nothing read
    (``_no_reads``), nothing written."""
    before = _rows(world.table)
    with _no_reads():
        answers = {_call(world, name, claims, P_A, each) == (404, {'success': False, 'error': 'Workspace not found'})
                   for each in (ws, WS_NONE)}
    assert answers == {True}
    assert _rows(world.table) == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read(world, name):
    """A's editor naming B, where they are no member."""
    _assert_the_404_of_no_workspace_before_any_read(world, name, ED, WS_B)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_non_member_gets_the_404_of_no_workspace_before_any_read(world, name):
    """Otto, on A's project's members map but in no workspace, naming A."""
    _assert_the_404_of_no_workspace_before_any_read(world, name, OTTO, WS_A)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_its_evidence(world, name):
    """B's admin, in B, addressing A's project: the 404 of a project id that exists nowhere, nothing written."""
    before = _rows(world.table)
    refused = _call(world, name, BEA, P_A, WS_B)
    assert refused == _call(world, name, BEA, UNKNOWN, WS_B)
    assert refused[0] == 404
    assert _rows(world.table) == before


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_the_deployments_admins_get_no_evidence_in_a_workspace(world, name):
    """Dan, in the deployment's ``admins`` and no workspace's member, naming A."""
    _assert_the_404_of_no_workspace_before_any_read(world, name, DAN, WS_A)


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_pack_quotes_their_workspaces_reviews_only(world):
    """`f1` exists in the three scopes: A's pack quotes A's copy, and its fresh review is A's, never another's."""
    status, answer = _call(world, 'pack', ED, P_A, WS_A)
    assert status == 200
    assert answer['personas'][0]['name'] == 'alderbrook persona'
    assert _texts(answer) == ['alderbrook cited review', 'alderbrook fresh review']


def test_the_freshness_matches_on_its_own_scopes_copy_of_the_cited_review(world, feedback):
    """The persona's categories come from the reviews it cites, read in A: the deployment's and B's copies of `f1`
    are about billing, A's about delivery, so A's delivery review since the generation is counted. (The count reads
    the categories first; a pack reads the cited reviews first, in the same request.)"""
    for scope, text, _project_id in SCOPES.values():
        if scope is None or scope.ws != WS_A:
            feedback.put_item(Item={**_review(scope, 'f1', 10, f'{text} cited review'), 'category': 'billing'})
    status, answer = _call(world, 'freshness', ED, P_A, WS_A)
    assert (status, answer['count']) == (200, 1)


def test_a_pack_follows_its_own_projects_filters(world):
    """A's project keeps positive reviews only (its META's filters): A's negative review since the generation is not
    a match, whatever the deployment's project (no filters) would say."""
    world.table.update_item(Key={'pk': f'WS#{WS_A}#PROJECT#{P_A}', 'sk': 'META'},
                            UpdateExpression='SET filters = :filters',
                            ExpressionAttributeValues={':filters': {'sentiments': ['positive']}})
    assert _texts(_call(world, 'pack', ED, P_A, WS_A)[1]) == ['alderbrook cited review']


def test_the_pack_reads_the_callers_category_scope_in_their_workspace(world):
    """The caller's categories and restricted sources are the workspace's configuration, not the deployment's."""
    with patch.object(persona_grounding_routes.category_gate, 'scope_for_event',
                      wraps=persona_grounding_routes.category_gate.scope_for_event) as scope:
        assert _call(world, 'pack', ED, P_A, WS_A)[0] == 200
    assert scope.call_args.kwargs['workspace'] == WorkspaceScope(WS_A)


def test_a_members_freshness_counts_their_workspaces_reviews_only(world):
    status, answer = _call(world, 'freshness', ED, P_A, WS_A)
    assert (status, answer['count']) == (200, 1)


def test_a_members_refresh_writes_their_workspaces_persona_only(world):
    deployment_before = _persona(world, f'PROJECT#{P_DEP}')
    b_before = _persona(world, f'WS#{WS_B}#PROJECT#{P_B}')
    status, answer = _call(world, 'refresh', ED, P_A, WS_A)
    assert (status, answer.get('added')) == (200, 1)
    stored = _persona(world, f'WS#{WS_A}#PROJECT#{P_A}')
    assert [entry['feedback_ids'] for entry in stored['evidence_updates']] == [['fresh_alderbrook']]
    assert stored['evidence_updates'][0]['by'] == {'sub': 'sub-ed', 'kind': 'user'}
    assert _persona(world, f'PROJECT#{P_DEP}') == deployment_before
    assert _persona(world, f'WS#{WS_B}#PROJECT#{P_B}') == b_before


def test_a_workspace_viewer_reads_the_evidence_and_does_not_refresh(world):
    before = _rows(world.table)
    assert _call(world, 'pack', VI, P_A, WS_A)[0] == 200
    assert _call(world, 'freshness', VI, P_A, WS_A)[0] == 200
    assert _call(world, 'refresh', VI, P_A, WS_A)[0] == 403
    assert _rows(world.table) == before


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_the_pack_is_the_deployments_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    with_header = _call(world, 'pack', DAN, P_DEP, WS_A)
    assert with_header == _call(world, 'pack', DAN, P_DEP, None)
    assert with_header[0] == 200
    assert _texts(with_header[1]) == ['deployment cited review', 'deployment fresh review',
                                      'deployment second fresh review']


def test_with_the_seam_off_a_refresh_writes_the_deployments_persona_whatever_the_header(world, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    a_before = _persona(world, f'WS#{WS_A}#PROJECT#{P_A}')
    status, answer = _call(world, 'refresh', DAN, P_DEP, WS_A)
    assert (status, answer['added']) == (200, 2)
    stored = _persona(world, f'PROJECT#{P_DEP}')
    assert [entry['feedback_ids'] for entry in stored['evidence_updates']] == [['fresh_deployment', 'second_deployment']]
    assert _persona(world, f'WS#{WS_A}#PROJECT#{P_A}') == a_before

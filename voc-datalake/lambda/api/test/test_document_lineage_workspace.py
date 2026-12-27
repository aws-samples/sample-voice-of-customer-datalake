"""A document's lineage in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 8.00.00, G138).

``GET /projects/{id}/documents/{document_id}/lineage`` reads the request's scope as the projects API's middleware
resolved it (shared/project_request_scope.py ``held_scope``): the document in the workspace's project partition, the
reviews it cites in the workspace's feedback (its ``gsi4-by-feedback-id`` partition), their keys under the
workspace's own ``ws/{ws}/raw/`` and ``ws/{ws}/silver/``, and the caller's category scope against the workspace's own
configuration. Until the flip (3h-S12) ``RESOLVE`` is off, so ``X-Workspace-Id`` is ignored and the read is the
deployment's (pinned below).

The cases build on test_decision_routes_workspace.py's world (A and B, each with a project, and the deployment's
project) and add, per scope, a document `lin1` citing review `f1`, and `f1` itself, a different category in each, so
an answer from the wrong scope differs from A's.
"""
from __future__ import annotations

from contextlib import ExitStack
from typing import Any
from unittest.mock import patch

import pytest
from moto_helpers import pk_sk_table
from row_builders import web_review_row
from test_decision_routes_workspace import OTTO, WS_NONE
from test_decision_routes_workspace import world as decision_world
from test_project_routes_workspace import BEA, ED, NOW, P_A, P_B, P_DEP, UNKNOWN, VI, WS_A, WS_B, World, _rows
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_project_routes_workspace import world as core_world
from world_parts import refusing_reads

import projects_handler
from shared import category_gate, document_lineage, document_lineage_routes, persona_grounding_routes
from shared.test.moto_tables import create_feedback_table_by_date_and_id
from shared.ws_repo import WorkspaceScope

#: test_project_routes_workspace.py's world (the seam on), under the name test_decision_routes_workspace.py's builds on,
#: and that one under the name this file's own ``world`` builds on.
seam_world = core_world
decisions = decision_world

BUCKET = 'raw-bucket'
#: Each scope: its workspace, the project, its review's category, and the bronze and Silver roots its keys are under.
SCOPES: dict[str, tuple[WorkspaceScope | None, str, str, str]] = {
    'A': (WorkspaceScope(WS_A), P_A, 'delivery', f'ws/{WS_A}/'),
    'B': (WorkspaceScope(WS_B), P_B, 'billing', f'ws/{WS_B}/'),
    'deployment': (None, P_DEP, 'pricing', ''),
}
TEMPLATE = '/projects/<project_id>/documents/<document_id>/lineage'


class FakeBucket:
    """ListObjectsV2 by prefix (nothing stored), recording every prefix asked."""

    def __init__(self) -> None:
        self.prefixes: list[str] = []

    def list_objects_v2(self, *, Bucket: str, Prefix: str, MaxKeys: int) -> dict[str, Any]:
        assert (Bucket, MaxKeys) == (BUCKET, document_lineage.MAX_KEYS)
        self.prefixes.append(Prefix)
        return {'Contents': [], 'IsTruncated': False}


def _project_pk(scope: WorkspaceScope | None, project_id: str) -> str:
    return f'WS#{scope.ws}#PROJECT#{project_id}' if scope is not None else f'PROJECT#{project_id}'


@pytest.fixture
def bucket() -> FakeBucket:
    return FakeBucket()


@pytest.fixture
def world(decisions: World, bucket: FakeBucket, monkeypatch: pytest.MonkeyPatch) -> World:
    """The decisions' world, and here: each scope's document `lin1` citing `f1`, each scope's `f1` (its raw copy under
    its own root), and the lineage route reading these tables and this bucket."""
    feedback = create_feedback_table_by_date_and_id('feedback')
    for scope, project_id, category, root in SCOPES.values():
        raw = f'{root}raw/web/2026/11/27/f1/0123456789abcdef.json'
        feedback.put_item(Item={**web_review_row(scope, 'f1', '2026-11-27', f'{category} review'),
                                'category': category, 's3_raw_uri': f's3://{BUCKET}/{raw}'})
        decisions.table.put_item(Item={'pk': _project_pk(scope, project_id), 'sk': 'DOC#lin1', 'document_id': 'lin1',
                                       'document_type': 'focus_group', 'title': 'Round', 'created_at': NOW,
                                       'content': 'Delivery is slow. [fb:f1]', 'input_feedback_ids': ['f1']})
    aggregates = pk_sk_table('aggregates')
    # (the lineage's reader is persona_grounding_routes' grounding_reader: its getters)
    monkeypatch.setattr(persona_grounding_routes, 'get_projects_table', lambda: decisions.table)
    monkeypatch.setattr(persona_grounding_routes, 'get_feedback_table', lambda: feedback)
    monkeypatch.setattr(persona_grounding_routes, 'get_aggregates_table', lambda: aggregates)
    monkeypatch.setattr(document_lineage_routes, '_lake', lambda: document_lineage.Lake(bucket, BUCKET))
    return decisions


def _call(world: World, claims: dict, project_id: str, ws: str | None, document_id: str = 'lin1') -> tuple[int, Any]:
    return world('GET', f'/projects/{project_id}/documents/{document_id}/lineage', claims, ws=ws)


def _no_reads() -> ExitStack:
    """The gate's META read, the document read and the lineage answer a 500 instead (so a case expecting a 404 fails
    on any of them). Patched at once; ``with`` undoes them."""
    return refusing_reads((projects_handler.project_gate, 'read_gate_meta'),
                          (document_lineage_routes.document_series, 'find_document'),
                          (document_lineage, 'lineage'),
                          (category_gate, 'scope_for_event'))


def test_the_lineage_route_is_a_threaded_family_with_its_isolation_cases():
    assert frozenset({('GET', TEMPLATE)}) == projects_handler.LINEAGE_ROUTES
    assert projects_handler.THREADED_FAMILIES['test_document_lineage_workspace.py'] == projects_handler.LINEAGE_ROUTES
    assert projects_handler.LINEAGE_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.LINEAGE_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(('claims', 'ws'), [(ED, WS_B), (OTTO, WS_A), (DAN, WS_A)],
                         ids=['another-workspaces-header', 'a-non-member', 'the-deployments-admins'])
def test_an_outsider_gets_the_404_of_no_workspace_before_any_read(world, bucket, claims, ws):
    before = _rows(world.table)
    with _no_reads():
        answers = {_call(world, claims, P_A, each) == (404, {'success': False, 'error': 'Workspace not found'})
                   for each in (ws, WS_NONE)}
    assert answers == {True}
    assert _rows(world.table) == before
    assert bucket.prefixes == []


def test_another_workspaces_member_gets_a_missing_projects_404(world, bucket):
    refused = _call(world, BEA, P_A, WS_B)
    assert refused == _call(world, BEA, UNKNOWN, WS_B)
    assert refused[0] == 404
    assert bucket.prefixes == []


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_lineage_resolves_their_workspaces_review_under_its_own_roots(world, bucket):
    status, answer = _call(world, ED, P_A, WS_A)
    assert status == 200
    assert answer['sentences'] == [{'index': 0, 'text': 'Delivery is slow.', 'feedback_ids': ['f1']}]
    review = answer['reviews'][0]
    assert (review['status'], review['category']) == ('resolved', 'delivery')
    assert review['raw']['current'] == f'ws/{WS_A}/raw/web/2026/11/27/f1/0123456789abcdef.json'
    assert bucket.prefixes == [f'ws/{WS_A}/raw/web/2026/11/27/f1/', f'ws/{WS_A}/silver/web/f1/']


def test_a_workspace_viewer_traces_a_document_and_writes_nothing(world):
    before = _rows(world.table)
    status, answer = _call(world, VI, P_A, WS_A)
    assert (status, answer['reviews'][0]['category']) == (200, 'delivery')
    assert _rows(world.table) == before


def test_another_workspaces_document_id_is_not_found_in_this_workspace(world):
    """B's document id `b1` (test_decision_routes_workspace.py's) does not exist in A's project."""
    assert _call(world, ED, P_A, WS_A, document_id='b1')[0] == 404


def test_the_lineage_reads_the_callers_category_scope_in_their_workspace(world):
    with patch.object(category_gate, 'scope_for_event',
                      wraps=category_gate.scope_for_event) as scope:
        assert _call(world, ED, P_A, WS_A)[0] == 200
    assert scope.call_args.kwargs['context'].ws == WS_A


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_the_lineage_is_the_deployments_whatever_the_header(world, bucket, monkeypatch):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    with_header = _call(world, DAN, P_DEP, WS_A)
    assert with_header == _call(world, DAN, P_DEP, None)
    assert with_header[0] == 200
    review = with_header[1]['reviews'][0]
    assert (review['category'], review['raw']['current']) == ('pricing', 'raw/web/2026/11/27/f1/0123456789abcdef.json')
    assert set(bucket.prefixes) == {'raw/web/2026/11/27/f1/', 'silver/web/f1/'}

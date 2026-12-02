"""A job's delete, the wizards' live count, the persona import and a documents merge in a workspace, behind the seam
(docs/multi-workspace.md, "3h, the switch"; 3h-S8, part 5).

``DELETE /projects/{id}/jobs/{job_id}`` deletes the request's scope's job row (``WS#{ws}#PROJECT#{id}`` / ``JOB#…`` in
voc-jobs), never the deployment's or another workspace's of the same ids. ``POST /projects/{id}/feedback-preview``
counts the feedback the request's workspace holds (shared/persona_feedback_preview.py, its read and its cache keyed by
the scope; its estimate in a workspace scans nothing and answers too thin). A merge's AI-writing gate reads the
workspace project's owner for an autonomous caller. ``POST /projects/{id}/personas/import`` and ``POST /projects/{id}/documents/merge`` start their job in the
request's scope: the job row is the workspace's and the worker's event names the workspace
(api/projects_handler.py ``_job_event``), which the workers read (jobs/persona_importer/test/
test_persona_import_workspace.py, jobs/document_merger/test/test_merge_job_workspace.py). Until the flip (3h-S12)
``RESOLVE`` is off, so every job is the deployment's, exactly as before (pinned below).

The cases build on test_jobs_workspace.py's world (test_product_routes_workspace.py's A, B and the deployment's
project, voc-jobs with a ``job_1`` in each scope) and add voc-feedback: one review in B and the deployment, two in A,
so a count read in the wrong scope differs from A's.
"""
from __future__ import annotations

from collections import OrderedDict
from datetime import UTC, datetime
from typing import Any, Final, NamedTuple
from unittest.mock import patch

import pytest
from test_jobs_workspace import OUTSIDERS, SCOPES, JobWorld
from test_jobs_workspace import world as job_world
from test_product_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_product_routes_workspace import ED, P_A, P_DEP, VI, WS_A, WS_B
from test_product_routes_workspace import world as product_world
from workspace_route_cases import (
    Answer,
    a_job_started_in,
    assert_an_outsider_gets_no_workspace,
    assert_another_workspaces_member_gets_a_missing_projects_404,
    assert_the_deployments_job_started,
    call,
    nothing_changes,
    the_one_invoke,
)

import projects
import projects_handler
from shared import ai_mode, ai_writing, persona_feedback_preview, project_request_scope
from shared.feedback_partitions import date_partition, feedback_id_partition
from shared.test.moto_tables import create_feedback_table_by_date_and_id
from shared.ws_repo import WorkspaceScope

#: test_product_routes_workspace.py's world (the seam on), which test_jobs_workspace.py's ``world`` builds on, and
#: that world (voc-jobs), under the name this file's own ``world`` builds on.
products = product_world
jobs_world = job_world

#: How many reviews each scope holds (A's two tell its count from the deployment's and B's one).
REVIEWS: Final[dict[str | None, int]] = {WS_A: 2, WS_B: 1, None: 1}


def _review(ws: str | None, n: int) -> dict:
    scope = None if ws is None else WorkspaceScope(ws)
    day = datetime.now(UTC).strftime('%Y-%m-%d')
    prefix = f'WS#{ws}#' if ws is not None else ''
    feedback_id = f'f-{ws or "dep"}-{n}'
    return {'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
            'gsi4pk': feedback_id_partition(scope, feedback_id), 'gsi1pk': date_partition(scope, day),
            'gsi1sk': f'{day}T09:00:00+00:00#{feedback_id}', 'date': day, 'source_created_at': f'{day}T08:00:00Z',
            'source_platform': 'web', 'category': 'delivery', 'sentiment_label': 'negative',
            'original_text': f'customers wait too long ({feedback_id})'}


@pytest.fixture
def world(jobs_world: JobWorld, monkeypatch: pytest.MonkeyPatch) -> JobWorld:
    feedback = create_feedback_table_by_date_and_id('feedback')
    for ws, count in REVIEWS.items():
        for n in range(count):
            feedback.put_item(Item=_review(ws, n))
    monkeypatch.setattr(projects, 'feedback_table', feedback)
    # A fresh container: no cached count leaks between cases.
    monkeypatch.setattr(persona_feedback_preview, '_cache', OrderedDict())
    monkeypatch.setattr(persona_feedback_preview, '_index_counts', {})
    return jobs_world


class Route(NamedTuple):
    """A threaded job-work route: its method, template, path after the project, body and the worker it invokes."""

    method: str
    template: str
    rest: str
    body: dict | None
    function: str | None


#: Each threaded route of the family (projects_handler.JOB_WORK_ROUTES) by a short id.
ROUTES: Final[dict[str, Route]] = {
    'delete': Route('DELETE', '/projects/<project_id>/jobs/<job_id>', '/jobs/job_1', None, None),
    'preview': Route('POST', '/projects/<project_id>/feedback-preview', '/feedback-preview',
                     {'mode': 'exact', 'purpose': 'personas'}, None),
    'import': Route('POST', '/projects/<project_id>/personas/import', '/personas/import',
                    {'input_type': 'text', 'content': 'Pat, a night-shift nurse who hates slow refunds'},
                    projects_handler.PERSONA_IMPORTER_FUNCTION),
    'merge': Route('POST', '/projects/<project_id>/documents/merge', '/documents/merge',
                   {'output_type': 'custom', 'title': 'Merged', 'selected_document_ids': ['d1', 'd2']},
                   projects_handler.DOCUMENT_MERGER_FUNCTION),
}
#: The routes that start a job.
STARTS: Final = sorted(name for name, route in ROUTES.items() if route.function is not None)
#: What an outsider's call never reaches: the project gate's read.
JOB_WORK_GATE_READS: Final = ((projects_handler.project_gate, 'read_gate_meta'),)


def _call(world: JobWorld, name: str, claims: dict, project_id: str, ws: str | None,
          body: dict | None = None) -> Answer:
    return call(world, ROUTES[name], claims, project_id, ws, body)


def test_every_threaded_job_work_route_has_its_isolation_case():
    assert {(route.method, route.template) for route in ROUTES.values()} == projects_handler.JOB_WORK_ROUTES
    assert projects_handler.JOB_WORK_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.JOB_WORK_ROUTES.isdisjoint(projects_handler.NOT_YET)
    assert projects_handler.THREADED_FAMILIES['test_job_work_routes_workspace.py'] == \
        projects_handler.JOB_WORK_ROUTES


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_nothing_is_touched(world, name, outsider):
    assert_an_outsider_gets_no_workspace(JOB_WORK_GATE_READS, world, ROUTES[name], outsider)


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404(world, name):
    """B's admin, in B, addressing A's project: what a project id that exists nowhere gets, nothing changed."""
    assert_another_workspaces_member_gets_a_missing_projects_404(world, ROUTES[name])


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def _job_rows_outside(world: JobWorld, ws: str) -> list[dict]:
    return [row for row in world.job_rows() if not row['pk'].startswith(f'WS#{ws}#')]


def test_a_members_job_delete_removes_their_workspaces_row_only(world):
    """A's ``job_1`` goes; B's and the deployment's ``job_1`` (the same ids) stay."""
    others = _job_rows_outside(world, WS_A)
    assert _call(world, 'delete', ED, P_A, WS_A) == (200, {'success': True})
    assert world.jobs.get_item(Key={'pk': SCOPES['A'][0], 'sk': 'JOB#job_1'}).get('Item') is None
    assert _job_rows_outside(world, WS_A) == others
    assert {row['pk'] for row in others if row['sk'] == 'JOB#job_1'} == {SCOPES['B'][0], SCOPES['deployment'][0]}


@pytest.mark.parametrize('mode', ['exact', 'estimate'])
def test_a_members_live_count_is_their_workspaces_feedback(world, mode):
    """The exact count is A's own two reviews. The estimate in a workspace scans nothing (the feedback-id index holds
    every scope's rows, and its ItemCount is the deployment's size): it answers too thin, so the wizard waits for the
    exact count."""
    feedback = projects.feedback_table
    with patch.object(feedback, 'scan', side_effect=AssertionError('a scan of the deployment-wide index')), \
            patch.object(feedback.meta.client, 'describe_table', side_effect=AssertionError('the index size')):
        status, answer = _call(world, 'preview', ED, P_A, WS_A, body={'mode': mode, 'purpose': 'research'})
    expected = {'exact': {'matched': REVIEWS[WS_A], 'matched_is_lower_bound': False, 'estimated': False},
                'estimate': {'matched': None, 'matched_is_lower_bound': False, 'estimated': True}}[mode]
    assert (status, {key: answer[key] for key in expected}) == (200, expected)


def test_a_count_cached_for_one_scope_is_never_another_scopes(world, monkeypatch):
    """The container's cache is keyed by the scope too: A's answer never answers the deployment's project of the same
    id, nor the other way round."""
    first = _call(world, 'preview', ED, P_A, WS_A)
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    world.world.projects.put_item(Item={**world.world.row(WS_A, P_A, 'META'), 'pk': f'PROJECT#{P_A}',
                                        'gsi1pk': 'TYPE#PROJECT', 'visibility': 'public', 'owner_sub': 'sub-dan'})
    second = _call(world, 'preview', DAN, P_A, None)
    assert (first[1]['matched'], second[1]['matched']) == (REVIEWS[WS_A], REVIEWS[None])


@pytest.mark.parametrize('name', STARTS)
def test_a_members_job_starts_in_their_workspace(world, name):
    """The job row is A's; the worker's event names A; nothing of B or the deployment changes."""
    others = (_job_rows_outside(world, WS_A), [row for row in world.world.rows() if not row['pk'].startswith('WS#')])
    job_id, row = a_job_started_in(world, 'A', _call(world, name, ED, P_A, WS_A), 'sub-ed')
    assert row['gsi1pk'] == f'WS#{WS_A}#STATUS#{row["status"]}'
    function, event = the_one_invoke(world)
    assert (function, event.get('workspace_id'), event['project_id'], event['job_id']) == (
        ROUTES[name].function, WS_A, P_A, job_id)
    assert (_job_rows_outside(world, WS_A),
            [row for row in world.world.rows() if not row['pk'].startswith('WS#')]) == others


@pytest.mark.parametrize('name', ['delete', *STARTS])
def test_a_workspace_viewer_changes_nothing(world, name):
    with nothing_changes(world):
        assert _call(world, name, VI, P_A, WS_A)[0] == 403


def test_a_job_of_another_workspace_is_not_deleted_by_naming_it_from_a(world):
    """``job_b`` exists only in B's partition and in the deployment's of A's project id (``PROJECT#{P_A}``, the key an
    unscoped delete would name); A's delete of it names A's partition only: both stay, and A gets what a missing job
    gets (a missing row is no error)."""
    for pk in (SCOPES['B'][0], f'PROJECT#{P_A}'):
        world.jobs.put_item(Item={'pk': pk, 'sk': 'JOB#job_b', 'job_id': 'job_b', 'job_type': 'generate_prd',
                                  'status': 'completed', 'created_at': '2026-11-28T09:00'})
    before = world.job_rows()
    missing, named = (world('DELETE', f'/projects/{P_A}/jobs/{job_id}', ED, ws=WS_A) for job_id in ('job_x', 'job_b'))
    assert named == missing == (200, {'success': True})
    assert world.job_rows() == before


# ── The merge's AI-writing gate reads the workspace project's owner ──────────────────────────────────────────────

#: Ed's MCP token, acting for A's editor: an autonomous caller, for whom the merge also checks the project's owner.
MCP_FOR_ED: Final = {'sub': 'mcp:tok_1', 'voc:acting_subject': 'sub-ed'}
#: A's project's owner (Ed only an editor of it) and the owner of the deployment's project of the same id.
A_OWNER: Final = 'sub-olwen'
TWIN_OWNER: Final = 'sub-dora'
#: The real mode read, taken at import (before any case runs): conftest's autouse ``_ai_driven_by_default`` replaces
#: ``ai_mode.get_ai_mode`` with a mock answering the default for every case.
REAL_GET_AI_MODE: Final = ai_mode.get_ai_mode


@pytest.fixture
def real_ai_modes(monkeypatch: pytest.MonkeyPatch) -> None:
    """The gate reads each person's stored way of working for real: the conftest mock (never the module's attribute,
    which only conftest's own patch sets and restores) answers through the real read. monkeypatch puts the mock's
    ``side_effect`` back after the case, whichever of the two is undone first, so nothing outlives it; ai_mode keeps
    no cache, and the USERFLAGS rows live in the case's own moto table."""
    monkeypatch.setattr(ai_mode.get_ai_mode, 'side_effect', REAL_GET_AI_MODE)


def _meta(world: JobWorld) -> dict[str, Any]:
    """A's project's META row (the world seeds it)."""
    meta = world.world.row(WS_A, P_A, 'META')
    assert meta is not None
    return meta


def _seed_owners(world: JobWorld, *, a_owner_mode: str, twin_owner_mode: str) -> None:
    """A's project owned by ``A_OWNER`` (Ed its editor), the deployment's of the same id by ``TWIN_OWNER``, each
    person's way of working a real ``USERFLAGS#{sub}`` row (read for real under ``real_ai_modes``)."""
    projects_table, aggregates = world.world.projects, world.world.aggregates
    meta = _meta(world)
    projects_table.put_item(Item={**meta, 'owner_sub': A_OWNER,
                                  'members': {**meta['members'], 'sub-ed': {'role': 'editor', 'username': 'ed'}}})
    projects_table.put_item(Item={**meta, 'pk': f'PROJECT#{P_A}', 'gsi1pk': 'TYPE#PROJECT', 'visibility': 'public',
                                  'owner_sub': TWIN_OWNER, 'members': {}})
    for sub, mode in (('sub-ed', 'ai_driven'), (A_OWNER, a_owner_mode), (TWIN_OWNER, twin_owner_mode)):
        aggregates.put_item(Item={**ai_mode.ai_mode_key(sub), 'mode': mode})


def _merge_prd(world: JobWorld) -> tuple[int, Any]:
    return _call(world, 'merge', MCP_FOR_ED, P_A, WS_A,
                 body={'output_type': 'prd', 'title': 'Merged', 'selected_document_ids': ['d1', 'd2']})


@pytest.mark.usefixtures('real_ai_modes')
def test_an_autonomous_prd_merge_is_refused_when_the_workspace_projects_owner_has_ai_writing_off(world):
    """A's owner works Human-driven, the deployment twin's owner AI-driven: the refusal, read from A's owner."""
    _seed_owners(world, a_owner_mode='human_driven', twin_owner_mode='ai_driven')
    with nothing_changes(world):
        status, answer = _merge_prd(world)
    assert (status, answer['error'].startswith(ai_writing.AUTONOMOUS_REFUSAL_PREFIX)) == (403, True), answer


@pytest.mark.usefixtures('real_ai_modes')
def test_an_autonomous_prd_merge_starts_when_the_workspace_projects_owner_has_ai_writing_on(world):
    """A's owner AI-driven, the deployment twin's owner Human-driven: the twin's owner holds nothing back."""
    _seed_owners(world, a_owner_mode='ai_driven', twin_owner_mode='human_driven')
    status, answer = _merge_prd(world)
    assert status in (200, 202), answer
    assert world.jobs.get_item(Key={'pk': SCOPES['A'][0], 'sk': f'JOB#{answer["job_id"]}'}).get('Item')
    function, event = the_one_invoke(world)
    assert (function, event.get('workspace_id')) == (projects_handler.DOCUMENT_MERGER_FUNCTION, WS_A)


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

def test_with_the_seam_off_a_job_delete_is_the_deployments_whatever_the_header(world, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _call(world, 'delete', DAN, P_DEP, WS_A) == (200, {'success': True})
    assert world.jobs.get_item(Key={'pk': SCOPES['deployment'][0], 'sk': 'JOB#job_1'}).get('Item') is None
    assert {row['pk'] for row in world.job_rows()} == {SCOPES['A'][0], SCOPES['B'][0]}


def test_with_the_seam_off_the_live_count_is_the_deployments_whatever_the_header(world, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, answer = _call(world, 'preview', DAN, P_DEP, WS_A)
    assert (status, answer['matched']) == (200, REVIEWS[None])


@pytest.mark.parametrize('name', STARTS)
def test_with_the_seam_off_a_job_starts_as_the_deployments_whatever_the_header(world, monkeypatch, name):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert_the_deployments_job_started(world, _call(world, name, DAN, P_DEP, WS_A))
    assert {row['pk'] for row in world.job_rows() if row['pk'].startswith('WS#')} == {SCOPES['A'][0],
                                                                                         SCOPES['B'][0]}

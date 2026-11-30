"""A project's jobs and the Product tab's extract in a workspace, behind the seam (docs/multi-workspace.md, "3h, the
switch"; 3h-S8, part 1).

The job list (``GET /projects/{id}/jobs``) and a job's status (``GET /projects/{id}/jobs/{job_id}``) read the request's
scope's rows (``WS#{ws}#PROJECT#{id}`` / ``JOB#…`` in voc-jobs), and the extract
(``POST /projects/{id}/product-extract``) starts its document-generator job there: its row, its lock and its counters
are the workspace's, and its event names the workspace (api/projects_handler.py ``_job_event``), which the worker reads
(jobs/document_generator/test/test_product_extract_dispatch.py). Until the flip (3h-S12) ``RESOLVE`` is off, so every
job is the deployment's, exactly as before (pinned below).

The cases build on test_product_routes_workspace.py's world (A and B, each with a project and a ready product source,
the deployment's beside them) and add voc-jobs, with a job ``job_1`` in each scope whose step names its scope.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from moto_helpers import pk_sk_table
from test_product_routes_workspace import BEA, ED, P_A, P_B, P_DEP, UNKNOWN, VI, WS_A, WS_B, World
from test_product_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_product_routes_workspace import world as product_world

import projects_handler
from shared import jobs as job_store
from shared import product_proposal_routes, project_request_scope

#: test_product_routes_workspace.py's world (the seam on), under the name this file's own ``world`` builds on.
products = product_world

#: Each scope's job partition in voc-jobs and the word its job's step names.
SCOPES: Final[dict[str, tuple[str, str]]] = {
    'A': (f'WS#{WS_A}#PROJECT#{P_A}', 'alderbrook'),
    'B': (f'WS#{WS_B}#PROJECT#{P_B}', 'bramblewood'),
    'deployment': (f'PROJECT#{P_DEP}', 'deployment'),
}
NO_WORKSPACE: Final = (404, {'success': False, 'error': 'Workspace not found'})
WS_NONE: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'


class JobWorld:
    """The product world, voc-jobs and the document generator's recorded invokes."""

    def __init__(self, world: World, jobs: Any, invoke: MagicMock) -> None:
        self.world, self.jobs, self.invoke = world, jobs, invoke

    def __call__(self, method: str, path: str, claims: dict, **options: Any) -> tuple[int, Any]:
        return self.world(method, path, claims, **options)

    def job_rows(self) -> list[dict]:
        return sorted(self.jobs.scan(ConsistentRead=True)['Items'], key=lambda row: (row['pk'], row['sk']))

    def all_rows(self) -> tuple[list[dict], list[dict], list[dict]]:
        return self.job_rows(), self.world.rows(), self.world.counters()


@pytest.fixture
def world(products: World, monkeypatch: pytest.MonkeyPatch) -> JobWorld:
    jobs = pk_sk_table('jobs')
    for pk, word in SCOPES.values():
        jobs.put_item(Item={'pk': pk, 'sk': 'JOB#job_1', 'job_id': 'job_1', 'job_type': 'generate_prd',
                            'status': 'completed', 'current_step': f'{word} step', 'created_at': '2026-11-28T09:00'})
    monkeypatch.setattr(projects_handler, 'get_jobs_table', lambda: jobs)
    monkeypatch.setattr(job_store, 'get_jobs_table', lambda: jobs)
    invoke = MagicMock(name='invoke_lambda_async')
    monkeypatch.setattr(projects_handler, 'invoke_lambda_async', invoke)
    return JobWorld(products, jobs, invoke)


#: Each threaded job route (projects_handler.JOB_ROUTES) by a short id: its method, template, path after the project
#: and body.
ROUTES: Final[dict[str, tuple[str, str, str, dict | None]]] = {
    'list': ('GET', '/projects/<project_id>/jobs', '/jobs', None),
    'status': ('GET', '/projects/<project_id>/jobs/<job_id>', '/jobs/job_1', None),
    'extract': ('POST', '/projects/<project_id>/product-extract', '/product-extract', {}),
}


def _call(world: JobWorld, name: str, claims: dict, project_id: str, ws: str | None) -> tuple[int, Any]:
    method, _, rest, body = ROUTES[name]
    return world(method, f'/projects/{project_id}{rest}', claims, ws=ws, body=body)


def test_every_threaded_job_route_has_its_isolation_case():
    assert {(method, template) for method, template, _, _ in ROUTES.values()} == projects_handler.JOB_ROUTES
    assert projects_handler.JOB_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.JOB_ROUTES.isdisjoint(projects_handler.NOT_YET)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

#: Who names a workspace for A's project from outside it: their claims and the workspace they name.
OUTSIDERS: Final[dict[str, tuple[dict, str]]] = {'b-admin-naming-a': (BEA, WS_A), 'deployment-admin': (DAN, WS_A),
                                                 'a-editor-naming-b': (ED, WS_B)}


@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_nothing_is_touched(world, name, outsider):
    claims, ws = OUTSIDERS[outsider]
    before = world.all_rows()
    with patch.object(projects_handler.project_gate, 'read_gate_meta', side_effect=AssertionError('gate read')):
        answers = [_call(world, name, claims, P_A, each) for each in (ws, WS_NONE)]
    assert answers == [NO_WORKSPACE, NO_WORKSPACE]
    assert world.all_rows() == before
    world.invoke.assert_not_called()


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404_for_its_jobs(world, name):
    """B's admin, in B, addressing A's project: what a project id that exists nowhere gets, nothing started."""
    before = world.all_rows()
    refused, nowhere = (_call(world, name, BEA, project_id, WS_B) for project_id in (P_A, UNKNOWN))
    assert (refused[0], refused) == (404, nowhere)
    assert world.all_rows() == before
    world.invoke.assert_not_called()


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_members_job_list_holds_their_workspaces_jobs_only(world):
    status, answer = _call(world, 'list', ED, P_A, WS_A)
    assert (status, [(job['job_id'], job['current_step']) for job in answer['jobs']]) == (
        200, [('job_1', 'alderbrook step')])


def test_a_members_job_status_is_their_workspaces_row(world):
    status, answer = _call(world, 'status', ED, P_A, WS_A)
    assert (status, answer.get('current_step')) == (200, 'alderbrook step')
    world.jobs.delete_item(Key={'pk': SCOPES['A'][0], 'sk': 'JOB#job_1'})
    assert _call(world, 'status', ED, P_A, WS_A) == (404, {'success': False, 'error': 'Job not found'})


def test_a_members_extract_starts_its_job_in_their_workspace(world):
    """The job row, the extract's lock and its counters are A's; the generator's event names A; nothing of B or the
    deployment changes."""
    others = [row for row in world.job_rows() if not row['pk'].startswith(f'WS#{WS_A}#')]
    status, answer = _call(world, 'extract', ED, P_A, WS_A)
    assert status == 202
    job_id = answer['job_id']
    row = world.jobs.get_item(Key={'pk': SCOPES['A'][0], 'sk': f'JOB#{job_id}'})['Item']
    assert (row['job_type'], row['initiated_by'], row['gsi1pk']) == (
        product_proposal_routes.EXTRACT_JOB_TYPE, 'sub-ed', f'WS#{WS_A}#STATUS#pending')
    [(function, event)] = [entry.args for entry in world.invoke.call_args_list]
    assert function == projects_handler.DOCUMENT_GENERATOR_FUNCTION
    assert (event.get('workspace_id'), event['project_id'], event['job_id'], event['doc_config']['doc_type']) == (
        WS_A, P_A, job_id, 'product_extract')
    lock = world.world.row(WS_A, P_A, 'PRODUCT_EXTRACT')
    assert lock is not None
    assert (lock['job_id'], lock['started_by']) == (job_id, 'sub-ed')
    assert {row['pk'].split('#PRODUCTX#')[0] for row in world.world.counters() if 'PRODUCTX#' in row['pk']} == {
        f'WS#{WS_A}'}
    assert [row for row in world.job_rows() if not row['pk'].startswith(f'WS#{WS_A}#')] == others
    assert world.world.row(None, P_DEP, 'PRODUCT_EXTRACT') is None


def test_a_workspace_viewer_reads_the_jobs_and_starts_no_extract(world):
    before = world.all_rows()
    assert _call(world, 'list', VI, P_A, WS_A)[0] == 200
    assert _call(world, 'status', VI, P_A, WS_A)[0] == 200
    assert _call(world, 'extract', VI, P_A, WS_A)[0] == 403
    assert world.all_rows() == before
    world.invoke.assert_not_called()


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('name', ['list', 'status'])
def test_with_the_seam_off_a_jobs_read_is_the_deployments_whatever_the_header(world, monkeypatch, name):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    answers = {ws: _call(world, name, DAN, P_DEP, ws) for ws in (WS_A, None)}
    assert answers[WS_A] == answers[None]
    body = answers[None][1]
    steps = [job['current_step'] for job in body['jobs']] if name == 'list' else [body['current_step']]
    assert steps == ['deployment step']


def test_with_the_seam_off_an_extract_starts_the_deployments_job_whatever_the_header(world, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, answer = _call(world, 'extract', DAN, P_DEP, WS_A)
    assert status == 202
    assert world.jobs.get_item(Key={'pk': SCOPES['deployment'][0], 'sk': f'JOB#{answer["job_id"]}'}).get('Item')
    [(_, event)] = [entry.args for entry in world.invoke.call_args_list]
    assert 'workspace_id' not in event
    assert world.world.row(None, P_DEP, 'PRODUCT_EXTRACT') is not None
    assert world.world.row(WS_A, P_A, 'PRODUCT_EXTRACT') is None

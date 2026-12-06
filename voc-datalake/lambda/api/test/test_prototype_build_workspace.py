"""A prototype's build in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S7's build).

The build route (projects_handler ``BUILD_ROUTES``: ``POST /projects/{id}/build-prototype``) takes the request's scope
from shared/project_request_scope.py ``project_scope``: every source id it is sent (the PRD and PR/FAQ, research,
visuals and the base a revision names) is checked in the workspace's own project, the job row is in the workspace's
jobs partition and its event names the workspace, so the document generator runs it there
(jobs/document_generator/test/test_prototype_build_workspace.py). Until the flip (3h-S12) ``RESOLVE`` is off, so every
build is the deployment's exactly as before. These cases turn ``RESOLVE`` on, in moto, over the prototype routes'
world (A, B and the deployment each holding a first version of a prototype under the same ids), each scope also
holding a PRD of its own.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import MagicMock

import pytest
from moto_helpers import pk_sk_table
from test_project_routes_workspace import BEA, ED, P_A, UNKNOWN, WS_A, WS_B
from test_project_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_prototype_routes_workspace import SCOPES, ProtoWorld, _doc, decisions, seam_world
from test_prototype_routes_workspace import world as proto_world

import projects_handler
from shared import jobs as job_store
from shared.document_versions import persist_versioned_document, versioned_document_id
from shared.project_keys import PRODUCT_DOC_SK_PREFIX, document_listing, project_pk

__all__ = ['decisions', 'proto_world', 'seam_world']  # the fixtures this file's world builds on

PATH: Final = '/projects/{project_id}/build-prototype'
STAMP: Final = '2026-12-06T09:00:00+00:00'
#: Each scope's PRD, under the same allocation (so the same document id) everywhere.
PRD_ID: Final = versioned_document_id(P_A, 'prd', 'job_prd')
#: A PRD only the deployment's project of A's id holds (its partition ``PROJECT#{P_A}``, the twin of A's project).
DEPLOYMENT_ONLY_PRD: Final = versioned_document_id(P_A, 'prd', 'job_deployment_only')
#: A prototype and a PR/FAQ only the deployment's project of A's id holds (as above), and a research report.
DEPLOYMENT_ONLY_PROTOTYPE: Final = versioned_document_id(P_A, 'prototype', 'job_deployment_only')
DEPLOYMENT_ONLY_PRFAQ: Final = versioned_document_id(P_A, 'prfaq', 'job_deployment_only')
DEPLOYMENT_ONLY_RESEARCH: Final = 'research_deployment_only'
#: An uploaded visual only the deployment's project of A's id holds.
DEPLOYMENT_ONLY_VISUAL: Final = 'vis_deployment_only'


class BuildWorld:
    """The prototype routes' world, voc-jobs and the document generator's recorded invokes."""

    def __init__(self, proto: ProtoWorld, jobs: Any, invoke: MagicMock) -> None:
        self.proto, self.jobs, self.invoke = proto, jobs, invoke

    def __call__(self, claims: dict, project_id: str, ws: str | None, body: dict) -> tuple[int, Any]:
        return self.proto('POST', PATH.format(project_id=project_id), claims, ws=ws, body=body)

    def everything(self) -> tuple[Any, ...]:
        jobs = sorted(self.jobs.scan(ConsistentRead=True)['Items'], key=lambda row: (row['pk'], row['sk']))
        return (*self.proto.everything(), jobs)


def _prd(world: ProtoWorld, scope: str, allocation: str = 'job_prd') -> None:
    project_id, workspace = SCOPES[scope]
    persist_versioned_document(world.world.table, project_id, 'prd', 'Checkout', allocation, {
        'content': f'{scope} PRD', 'created_at': STAMP, **document_listing(project_id, STAMP, workspace=workspace),
    }, workspace=workspace)


def _deployment_twin(world: ProtoWorld) -> None:
    """The deployment's project under A's project id (``PROJECT#{P_A}``), holding a PRD, a PR/FAQ, a prototype, a
    research report and a visual A's does not: an id of them sent in A must be refused, so a check that read the
    deployment's project would let it in."""
    table = world.world.table
    table.put_item(Item={'pk': project_pk(P_A, workspace=None), 'sk': 'META', 'project_id': P_A, 'name': 'twin',
                         'status': 'active', 'document_count': 0})
    for doc_type in ('prd', 'prfaq', 'prototype'):
        persist_versioned_document(table, P_A, doc_type, 'Twin', 'job_deployment_only', {
            'content': 'twin', 'created_at': STAMP, **document_listing(P_A, STAMP, workspace=None),
        }, workspace=None)
    table.put_item(Item={'pk': project_pk(P_A, workspace=None), 'sk': f'RESEARCH#{DEPLOYMENT_ONLY_RESEARCH}',
                         'document_id': DEPLOYMENT_ONLY_RESEARCH, 'content': 'twin research', 'created_at': STAMP})
    table.put_item(Item={'pk': project_pk(P_A, workspace=None), 'sk': f'{PRODUCT_DOC_SK_PREFIX}{DEPLOYMENT_ONLY_VISUAL}',
                         'doc_id': DEPLOYMENT_ONLY_VISUAL, 'status': 'ready', 'content_type': 'image/png',
                         'created_at': STAMP})


@pytest.fixture
def world(proto_world: ProtoWorld, monkeypatch: pytest.MonkeyPatch) -> BuildWorld:
    for scope in SCOPES:
        _prd(proto_world, scope)
    _deployment_twin(proto_world)
    jobs = pk_sk_table('jobs')
    invoke = MagicMock(name='invoke_lambda_async')
    for module in (projects_handler, job_store):
        monkeypatch.setattr(module, 'get_jobs_table', lambda: jobs)
    monkeypatch.setattr(projects_handler, 'invoke_lambda_async', invoke)
    return BuildWorld(proto_world, jobs, invoke)


#: Who names a workspace for A's project from outside it: their claims and the workspace they name.
OUTSIDERS: Final[dict[str, tuple[dict, str]]] = {'a-editor-naming-b': (ED, WS_B), 'deployment-admin': (DAN, WS_A)}


def test_the_build_route_has_its_isolation_case():
    assert frozenset({('POST', '/projects/<project_id>/build-prototype')}) == projects_handler.BUILD_ROUTES
    assert projects_handler.THREADED_FAMILIES['test_prototype_build_workspace.py'] == projects_handler.BUILD_ROUTES
    assert projects_handler.BUILD_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.BUILD_ROUTES.isdisjoint(projects_handler.NOT_YET)


@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_nothing_is_touched(world, outsider):
    claims, ws = OUTSIDERS[outsider]
    before = world.everything()
    status, answer = world(claims, P_A, ws, {})
    assert (status, answer.get('error')) == (404, 'Workspace not found')
    assert world.everything() == before
    world.invoke.assert_not_called()


def test_another_workspaces_member_gets_a_missing_projects_404(world):
    """B's admin, in B, addressing A's project: the 404 of a project id that exists nowhere, nothing changed."""
    before = world.everything()
    refused = world(BEA, P_A, WS_B, {})
    assert refused == world(BEA, UNKNOWN, WS_B, {})
    assert refused[0] == 404
    assert world.everything() == before
    world.invoke.assert_not_called()


def _refused_before_any_job(world: BuildWorld, field: str, value: Any) -> None:
    """``field`` naming ``value``, an id A's project does not hold, is the 404 of an id of no document in this
    project, before any job row."""
    before = world.everything()
    status, answer = world(ED, P_A, WS_A, {field: value, 'use_research': True})
    assert status == 404, answer
    assert str(answer.get('error', '')).startswith(f'{field}: no such document')
    assert world.everything() == before
    world.invoke.assert_not_called()


# One case per source, each its own test: the registry holds one case of a function per item, and a named test per
# source reports every source a break reaches (one test looping over them would stop at the first). Each scope case,
# the deployment's document of A's project id, is red with the deployment's project read for that source's check, as
# before 3h-S7's build.
def test_a_prd_only_the_deployments_project_holds_is_refused_and_no_job_starts(world):
    _refused_before_any_job(world, 'source_prd_id', DEPLOYMENT_ONLY_PRD)


def test_a_prfaq_only_the_deployments_project_holds_is_refused_and_no_job_starts(world):
    _refused_before_any_job(world, 'source_prfaq_id', DEPLOYMENT_ONLY_PRFAQ)


def test_research_only_the_deployments_project_holds_is_refused_and_no_job_starts(world):
    _refused_before_any_job(world, 'selected_research_ids', [DEPLOYMENT_ONLY_RESEARCH])


def test_a_base_only_the_deployments_project_holds_is_refused_and_no_job_starts(world):
    _refused_before_any_job(world, 'base_prototype_id', DEPLOYMENT_ONLY_PROTOTYPE)


def test_a_base_only_b_holds_is_refused_and_no_job_starts(world):
    """B's prototype is of B's project (its id names P_B), so no scope holds it under A's project id: the refusal of
    another project's id, kept beside the scope cases, and no scope pin of its own (not registered as one)."""
    _refused_before_any_job(world, 'base_prototype_id', _doc('B'))


def test_a_visual_only_the_deployments_project_holds_is_refused_and_no_job_starts(world):
    _refused_before_any_job(world, 'selected_product_doc_ids', [DEPLOYMENT_ONLY_VISUAL])


def test_a_members_build_starts_in_their_workspace_on_their_sources(world):
    """A's editor builds from A's own PRD: the job row is A's (its partition) and its event names A, so the document
    generator runs it there."""
    status, answer = world(ED, P_A, WS_A, {'source_prd_id': PRD_ID})
    assert status == 200, answer
    key = {'pk': project_pk(P_A, workspace=SCOPES['A'][1]), 'sk': 'JOB#' + str(answer.get('job_id'))}
    row = world.jobs.get_item(Key=key).get('Item', {})
    assert (row.get('job_type'), row.get('doc_config', {}).get('source_prd_id')) == ('build_prototype', PRD_ID)
    [(_function, event)] = [call.args for call in world.invoke.call_args_list]
    assert event.get('workspace_id') == WS_A
    assert world.jobs.get_item(Key={'pk': project_pk(P_A, workspace=None),
                                    'sk': 'JOB#' + str(answer.get('job_id'))}).get('Item') is None

"""The company persona library's jobs start in the request's workspace, through the real start functions the handler
binds (3h-S3c part 4; test_company_personas_workspace.py covers the routes with those starts recorded).

A workspace admin's generate in their workspace writes the job row under that workspace's library,
``WS#{ws}#PROJECT#company_personas`` in voc-jobs, and hands the persona generator an event naming the workspace; with
the seam off, the deployment's library and an event naming none, exactly as before. In moto, on
test_product_routes_workspace.py's worlds (B's admin, Bea, is the one workspace admin there), with voc-jobs and the
feedback beside them (test_jobs_workspace.py, test_job_work_routes_workspace.py), the generator's invoke recorded.
"""
from __future__ import annotations

from typing import Any

import pytest
from test_job_work_routes_workspace import world as job_work_world
from test_jobs_workspace import JobWorld
from test_jobs_workspace import world as job_world
from test_product_routes_workspace import BEA, WS_B
from test_product_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_product_routes_workspace import world as product_world
from workspace_route_cases import the_one_invoke

import projects_handler
from shared import company_personas_routes, project_request_scope

#: The worlds this file's own ``world`` builds on, under the names each one's fixture asks for.
products = product_world
jobs_world = job_world
feedback_world = job_work_world

LIBRARY = 'company_personas'


@pytest.fixture
def world(feedback_world: JobWorld, monkeypatch: pytest.MonkeyPatch) -> JobWorld:
    """The job world, the library's routes reading its projects table."""
    monkeypatch.setattr(company_personas_routes, 'projects_table', lambda: feedback_world.world.projects)
    return feedback_world


def _job_row(world: JobWorld, pk: str, job_id: str) -> dict[str, Any] | None:
    return world.jobs.get_item(Key={'pk': pk, 'sk': f'JOB#{job_id}'}).get('Item')


def test_a_workspace_admins_generate_is_its_librarys_job_and_its_event_names_the_workspace(world):
    status, body = world('POST', '/company-personas/generate', BEA, ws=WS_B, body={'persona_count': 2})
    assert status in (200, 202), body
    row = _job_row(world, f'WS#{WS_B}#PROJECT#{LIBRARY}', body['job_id'])
    assert row is not None
    assert row['initiated_by'] == 'sub-bramblewood-bea'
    assert _job_row(world, f'PROJECT#{LIBRARY}', body['job_id']) is None
    function, event = the_one_invoke(world)
    assert function == projects_handler.PERSONA_GENERATOR_FUNCTION
    assert (event.get('workspace_id'), event['project_id'], event['job_id']) == (WS_B, LIBRARY, body['job_id'])
    assert world.world.projects.get_item(Key={'pk': f'WS#{WS_B}#PROJECT#{LIBRARY}', 'sk': 'META'})['Item']['kind'] \
        == 'company_personas'


def test_with_the_seam_off_the_generate_is_the_deployments_librarys_job_whatever_the_header(world, monkeypatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, body = world('POST', '/company-personas/generate', DAN, ws=WS_B, body={'persona_count': 2})
    assert status in (200, 202), body
    assert _job_row(world, f'PROJECT#{LIBRARY}', body['job_id']) is not None
    assert _job_row(world, f'WS#{WS_B}#PROJECT#{LIBRARY}', body['job_id']) is None
    _function, event = the_one_invoke(world)
    assert 'workspace_id' not in event

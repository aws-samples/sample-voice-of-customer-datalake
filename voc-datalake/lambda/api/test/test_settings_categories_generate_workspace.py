"""The categories' AI suggestions inside and outside a workspace (8.00.00): with ``X-Workspace-Id`` the workspace's
admins start the workspace's own assist job (``WS#{ws}#ASSIST#{sub}``, counted to it), its viewers are refused even in
the deployment's ``admins`` group, and the starter polls it inside the workspace only; without the header the
deployment's ``admins`` and the deployment's job, as before (the cross-workspace suite holds B's ids and rows apart).
"""
from __future__ import annotations

import boto3
import pytest
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY, WORLDS, WS_A

VIC_ADMINS = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': '[admins, users]'}
BODY = {'company_description': 'Trail bikes and repairs'}


@pytest.fixture
def world(lambda_context):
    with WORLDS['settings_handler.py'](lambda_context) as built:
        yield built


def _job(pk: str, job_id: str) -> dict:
    jobs = boto3.resource('dynamodb', region_name='us-east-1').Table('jobs')
    return jobs.get_item(Key={'pk': pk, 'sk': f'JOB#{job_id}'}, ConsistentRead=True).get('Item') or {}


def test_the_workspaces_admin_starts_the_workspaces_own_job_and_polls_it_there(world):
    status, started = world.call('POST', '/settings/categories/generate', ws=WS_A, caller=ADA_MEMBER_ONLY, body=BODY)

    assert status == 202, started
    row = _job(f'WS#{WS_A}#ASSIST#sub-ada', started['job_id'])
    assert row['job_type'] == 'assist_categories'
    assert _job('ASSIST#sub-ada', started['job_id']) == {}
    assert world.call('GET', f"/settings/jobs/{started['job_id']}", ws=WS_A, caller=ADA_MEMBER_ONLY)[0] == 200
    assert world.call('GET', f"/settings/jobs/{started['job_id']}", ws=None, caller=ADA_MEMBER_ONLY)[0] == 404


def test_a_workspace_viewer_is_refused_even_in_the_deployments_admins_group(world):
    status, _ = world.call('POST', '/settings/categories/generate', ws=WS_A, caller=VIC_ADMINS, body=BODY)

    assert status == 403
    world.doubles['assist'].assert_not_called()


def test_without_the_header_the_deployments_admins_start_the_deployments_job(world):
    status, started = world.call('POST', '/settings/categories/generate', ws=None, caller=ADA, body=BODY)
    refused, _ = world.call('POST', '/settings/categories/generate', ws=None, caller=ADA_MEMBER_ONLY, body=BODY)

    assert (status, refused) == (202, 403)
    assert _job('ASSIST#sub-ada', started['job_id'])['job_type'] == 'assist_categories'


def test_the_workspaces_job_is_run_by_the_twin():
    """The work reads only its job's description (``per_workspace``): the twin runs a workspace's job."""
    import settings_handler

    assert settings_handler.ASSIST_WORK[settings_handler.CATEGORIES_JOB].per_workspace is True

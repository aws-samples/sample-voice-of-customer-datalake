"""The URL analysis (``POST /scrapers/analyze-url``) inside and outside a workspace (8.00.00): with ``X-Workspace-Id``
the workspace's admins start the workspace's own assist job (``WS#{ws}#ASSIST#{sub}``, its model call counted to it,
the worker's event naming the workspace) and the starter polls it inside the workspace only; without the header the
deployment's ``admins`` and the caller's own job outside any workspace, as before (the cross-workspace suite holds B's
ids and rows apart).
"""
from __future__ import annotations

import boto3
import pytest
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY, WORLDS, WS_A

BODY = {'url': 'https://reviews.example.com/t'}


@pytest.fixture
def world(lambda_context):
    with WORLDS['scrapers_handler.py'](lambda_context) as built:
        yield built


def _job(pk: str, job_id: str) -> dict:
    jobs = boto3.resource('dynamodb', region_name='us-east-1').Table('jobs')
    return jobs.get_item(Key={'pk': pk, 'sk': f'JOB#{job_id}'}, ConsistentRead=True).get('Item') or {}


def test_the_workspaces_admin_starts_the_workspaces_own_job_and_polls_it_there(world):
    status, started = world.call('POST', '/scrapers/analyze-url', ws=WS_A, caller=ADA_MEMBER_ONLY, body=BODY)

    assert status == 202, started
    assert _job(f'WS#{WS_A}#ASSIST#sub-ada', started['job_id'])['job_type'] == 'assist_analyze_url'
    assert _job('ASSIST#sub-ada', started['job_id']) == {}
    _function, payload = world.doubles['assist'].call_args.args
    assert payload['workspace_id'] == WS_A
    assert world.call('GET', f"/scrapers/jobs/{started['job_id']}", ws=WS_A, caller=ADA_MEMBER_ONLY)[0] == 200
    assert world.call('GET', f"/scrapers/jobs/{started['job_id']}", ws=None, caller=ADA_MEMBER_ONLY)[0] == 404


def test_without_the_header_the_deployments_admins_start_their_own_job(world):
    status, started = world.call('POST', '/scrapers/analyze-url', ws=None, caller=ADA, body=BODY)
    refused, _ = world.call('POST', '/scrapers/analyze-url', ws=None, caller=ADA_MEMBER_ONLY, body=BODY)

    assert (status, refused) == (202, 403)
    assert _job('ASSIST#sub-ada', started['job_id'])['job_type'] == 'assist_analyze_url'
    _function, payload = world.doubles['assist'].call_args.args
    assert 'workspace_id' not in payload


def test_the_workspaces_job_is_run_by_the_twin():
    """The work reads only its job's URL (``per_workspace``): the twin runs a workspace's job, counted to it."""
    import scrapers_handler

    assert scrapers_handler.ASSIST_WORK[scrapers_handler.ANALYZE_URL_JOB].per_workspace is True

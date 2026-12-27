"""POST /settings/erasure/{job_id}/resolve-participants (8.00.00; shared/erasure_resolution.py, docs/source-policies.md).

A completed erasure by email whose participants part the worker could not finish (``participants_complete: false``)
is resolved by an admin of its scope with a reason, so the job ends complete or explicitly resolved: the resolution is
recorded first (the deployment's ``AUDIT#erasure_resolutions`` / ``{job_id}``, a workspace's own ``AUDIT#WS#{ws}``),
with the job's legal basis kept, then the job row gets ``participants_resolution``. A job of another scope is the one
404; one that is complete, still running or resolved already is a 409; a reason holding personal data is a 400.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws
from moto_helpers import pk_sk_table

import settings_handler
from settings_handler import lambda_handler
from shared import erasure_scope
from shared.test.moto_tables import create_aggregates_table_with_metric_index
from shared.workspace_request import RequestWorkspace

WS_A: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
JOB: Final = 'er_00000000beef'
BASIS: Final = 'GDPR art. 17 request #123'
REASON: Final = 'Ticket SEC-42: the kept index row was mended by the operator'
ADMIN_A: Final = {'sub': 'sub-ad', 'cognito:groups': 'users', 'cognito:username': 'ad'}
EDITOR_A: Final = {'sub': 'sub-ed', 'cognito:groups': 'users', 'cognito:username': 'ed'}
DEPLOYMENT_ADMIN: Final = {'sub': 'sub-dep', 'cognito:groups': 'admins', 'cognito:username': 'dep'}
USER: Final = {'sub': 'sub-us', 'cognito:groups': 'users', 'cognito:username': 'us'}


@pytest.fixture
def world() -> Iterator[tuple[Any, Any]]:
    with mock_aws():
        aggregates = create_aggregates_table_with_metric_index('test-aggregates-erasure-resolution')
        workspaces = pk_sk_table('workspaces')
        for ws in (WS_A, WS_B):
            workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': 'active', 'name': ws, 'slug': ws[-6:]})
        for member, role in ((ADMIN_A, 'admin'), (EDITOR_A, 'editor')):
            workspaces.put_item(Item={'pk': f'WS#{WS_A}', 'sk': f"MEMBER#{member['sub']}", 'role': role})
        resolver = RequestWorkspace(table=lambda: workspaces,
                                    confirm_platform_admin=erasure_scope.no_platform_admin_entry)
        with patch.object(settings_handler, 'aggregates_table', aggregates), \
                patch.object(settings_handler, '_erasure_workspace', resolver), \
                patch.object(settings_handler, 'get_workspaces_table', return_value=workspaces), \
                patch.object(settings_handler, 'invoke_lambda_async', MagicMock()):
            yield aggregates, workspaces


@pytest.fixture
def route(api_gateway_event, lambda_context):
    """``route(claims=…, ws=None, job=JOB, body=…)`` -> ``(status, decoded body)``."""
    def call(*, claims: dict, ws: str | None = None, job: str = JOB, body: dict | None = None) -> tuple[int, Any]:
        headers = {'X-Workspace-Id': ws} if ws is not None else {}
        response, answer = call_route(lambda_handler, api_gateway_event, lambda_context, method='POST',
                                      path=f'/settings/erasure/{job}/resolve-participants',
                                      body={'reason': REASON} if body is None else body, claims=claims,
                                      headers=headers, path_params={'job_id': job})
        return response['statusCode'], answer
    return call


def _partition(ws: str | None) -> str:
    return 'JOB#erasure' if ws is None else f'WS#{ws}#JOB#erasure'


def _job(aggregates: Any, ws: str | None = None, **fields: Any) -> None:
    """A completed erasure by email whose participants part did not finish (one person refused)."""
    aggregates.put_item(Item={
        'pk': _partition(ws), 'sk': JOB, 'job_id': JOB, 'status': 'completed', 'field': 'email',
        'legal_basis': BASIS, 'participants_walked': True, 'participants_complete': False,
        'participants_not_erased': 1, **({'workspace_id': ws} if ws else {}), **fields})


def _row(aggregates: Any, ws: str | None = None) -> dict:
    return aggregates.get_item(Key={'pk': _partition(ws), 'sk': JOB})['Item']


def _workspace_audit(workspaces: Any, ws: str) -> list[dict]:
    return [row for row in workspaces.scan()['Items'] if row['pk'] == f'AUDIT#WS#{ws}']


class TestTheDeploymentsJob:
    def test_its_admin_resolves_it_recorded_first_with_the_legal_basis_kept(self, world, route):
        aggregates, _ = world
        _job(aggregates)

        status, answer = route(claims=DEPLOYMENT_ADMIN)

        assert status == 200, answer
        resolution = answer['participants_resolution']
        assert (resolution['by'], resolution['reason']) == ('sub-dep', REASON)
        row = _row(aggregates)
        assert row['participants_resolution'] == resolution
        # What the worker did stays as it was; the legal basis is the job's own.
        assert (row['participants_complete'], row['legal_basis']) == (False, BASIS)
        record = aggregates.get_item(Key={'pk': 'AUDIT#erasure_resolutions', 'sk': JOB})['Item']
        assert {name: record[name] for name in ('kind', 'job_id', 'field', 'legal_basis', 'reason', 'by')} == {
            'kind': 'erasure_participants_resolved', 'job_id': JOB, 'field': 'email', 'legal_basis': BASIS,
            'reason': REASON, 'by': 'sub-dep'}
        assert record['participants_not_erased'] == 1

    def test_the_job_list_shows_the_resolution(self, world, route, api_gateway_event, lambda_context):
        aggregates, _ = world
        _job(aggregates)
        route(claims=DEPLOYMENT_ADMIN)

        response, listed = call_route(lambda_handler, api_gateway_event, lambda_context, method='GET',
                                      path='/settings/erasure', claims=DEPLOYMENT_ADMIN)

        assert response['statusCode'] == 200
        [job] = listed['jobs']
        assert job['participants_resolution']['reason'] == REASON

    def test_a_second_resolution_is_a_409_and_changes_nothing(self, world, route):
        aggregates, _ = world
        _job(aggregates)
        route(claims=DEPLOYMENT_ADMIN)
        before = _row(aggregates)

        status, answer = route(claims=DEPLOYMENT_ADMIN, body={'reason': 'Another reason'})

        assert (status, answer.get('code')) == (409, 'already_resolved')
        assert _row(aggregates) == before

    @pytest.mark.parametrize('fields', [{'participants_complete': True}, {'status': 'running'}, {'status': 'failed'}])
    def test_a_job_that_needs_no_resolution_is_a_409_and_records_nothing(self, world, route, fields):
        aggregates, _ = world
        _job(aggregates, **fields)

        status, answer = route(claims=DEPLOYMENT_ADMIN)

        assert (status, answer.get('code')) == (409, 'not_resolvable')
        assert aggregates.get_item(Key={'pk': 'AUDIT#erasure_resolutions', 'sk': JOB}).get('Item') is None
        assert 'participants_resolution' not in _row(aggregates)

    def test_a_job_whose_participants_field_is_missing_is_not_resolvable(self, world, route):
        aggregates, _ = world
        aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': JOB, 'job_id': JOB, 'status': 'completed',
                                  'field': 'author', 'legal_basis': BASIS})

        status, _ = route(claims=DEPLOYMENT_ADMIN)

        assert status == 409

    @pytest.mark.parametrize('reason', ['', '   ', 'Asked by jane@example.com', 'x' * 301, 7])
    def test_a_reason_the_legal_basis_rules_refuse_is_a_400(self, world, route, reason):
        aggregates, _ = world
        _job(aggregates)

        status, _ = route(claims=DEPLOYMENT_ADMIN, body={'reason': reason})

        assert status == 400
        assert 'participants_resolution' not in _row(aggregates)

    @pytest.mark.parametrize('job', ['er_00000000dead', 'not-a-job'])
    def test_an_unknown_job_is_a_404(self, world, route, job):
        _job(world[0])

        status, _ = route(claims=DEPLOYMENT_ADMIN, job=job)

        assert status == 404

    def test_a_signed_in_user_who_is_no_admin_is_refused(self, world, route):
        aggregates, _ = world
        _job(aggregates)

        status, _ = route(claims=USER)

        assert status == 403
        assert 'participants_resolution' not in _row(aggregates)


class TestAWorkspacesJob:
    def test_its_admin_resolves_it_in_its_own_partition_and_audit(self, world, route):
        aggregates, workspaces = world
        _job(aggregates, WS_A)

        status, answer = route(claims=ADMIN_A, ws=WS_A)

        assert status == 200, answer
        assert _row(aggregates, WS_A)['participants_resolution']['reason'] == REASON
        [record] = _workspace_audit(workspaces, WS_A)
        assert (record['kind'], record['job_id'], record['legal_basis'], record['reason'], record['by']) == (
            'erasure_participants_resolved', JOB, BASIS, REASON, 'sub-ad')
        # The deployment's record partition holds nothing of a workspace's job.
        assert aggregates.get_item(Key={'pk': 'AUDIT#erasure_resolutions', 'sk': JOB}).get('Item') is None

    def test_the_deployments_job_of_the_same_id_is_not_the_workspaces(self, world, route):
        aggregates, workspaces = world
        _job(aggregates)

        status, _ = route(claims=ADMIN_A, ws=WS_A)

        assert status == 404
        assert 'participants_resolution' not in _row(aggregates)
        assert _workspace_audit(workspaces, WS_A) == []

    def test_a_workspace_job_is_not_reached_without_its_header(self, world, route):
        aggregates, _ = world
        _job(aggregates, WS_A)

        status, _ = route(claims=DEPLOYMENT_ADMIN)

        assert status == 404
        assert 'participants_resolution' not in _row(aggregates, WS_A)

    @pytest.mark.parametrize('claims', [EDITOR_A, DEPLOYMENT_ADMIN])
    def test_an_editor_or_a_non_member_is_refused(self, world, route, claims):
        aggregates, _ = world
        _job(aggregates, WS_A)

        status, _ = route(claims=claims, ws=WS_A)

        assert status in (403, 404)
        assert 'participants_resolution' not in _row(aggregates, WS_A)

    def test_another_workspaces_admin_names_it_from_their_own_and_gets_the_404(self, world, route):
        aggregates, workspaces = world
        workspaces.put_item(Item={'pk': f'WS#{WS_B}', 'sk': f"MEMBER#{ADMIN_A['sub']}", 'role': 'admin'})
        _job(aggregates, WS_A)

        status, _ = route(claims=ADMIN_A, ws=WS_B)

        assert status == 404
        assert 'participants_resolution' not in _row(aggregates, WS_A)

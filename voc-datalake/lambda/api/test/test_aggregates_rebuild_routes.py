"""Replay limits on the settings API (8.00.00, G135; shared/aggregates_rebuild_routes.py) on the deployment's path
against moto: the reprocess comparison's read, the rebuild's start (admins only, a range checked, one replay of the
scope at a time with a reprocess, recorded) and its read with the newest daily check. The workspace path's isolation is
the cross-workspace suite's (cross_workspace_worlds.py)."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws
from test_settings_app_feedback import ADMIN, USER

import settings_handler
from shared import aggregates_rebuild_jobs as rebuild_jobs
from shared import reprocess_changes, reprocess_jobs
from shared.test.moto_tables import create_pk_sk_table

NOW = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        table = create_pk_sk_table('test-aggregates')
        with patch.object(settings_handler, 'aggregates_table', table):
            yield table


@pytest.fixture
def invoke() -> Iterator[MagicMock]:
    with patch('shared.aggregates_rebuild_routes.invoke_lambda_async') as invoked, \
            patch.dict('os.environ', {'AGGREGATES_REBUILD_FUNCTION': 'voc-aggregates-rebuild'}):
        yield invoked


def _call(api_gateway_event, lambda_context, method: str, path: str, body=None, claims=ADMIN) -> tuple[int, Any]:
    response, answer = call_route(settings_handler.lambda_handler, api_gateway_event, lambda_context, method=method,
                                  path=path, body=body, claims=claims)
    return response['statusCode'], answer


REBUILD = '/settings/aggregates/rebuild'
RANGE = {'date_from': '2026-11-01', 'date_to': '2026-11-03'}


@pytest.mark.usefixtures('table')
class TestTheRebuildStart:
    def test_an_admin_starts_one_job_recorded_and_its_worker_is_invoked_with_it(
            self, table, invoke, api_gateway_event, lambda_context):
        status, body = _call(api_gateway_event, lambda_context, 'POST', REBUILD, RANGE)
        assert status == 202
        job = body['job']
        assert (job['status'], job['date_from'], job['date_to'], job['days_total']) == (
            'queued', '2026-11-01', '2026-11-03', 3)
        assert job['started_by'] == 'alice'
        assert rebuild_jobs.is_job_id(job['job_id'])
        invoke.assert_called_once_with('voc-aggregates-rebuild', {'job_id': job['job_id']})
        stored = table.get_item(Key={'pk': 'JOB#category_reprocess', 'sk': job['job_id']})['Item']
        assert (stored['kind'], stored['started_by_sub']) == ('aggregates_rebuild', 'admin-sub')
        lock = table.get_item(Key={'pk': 'JOB#category_reprocess', 'sk': 'LOCK'})['Item']
        assert lock['active_job_id'] == job['job_id']

    def test_a_user_who_is_no_admin_is_refused_and_nothing_is_written(
            self, table, invoke, api_gateway_event, lambda_context):
        assert _call(api_gateway_event, lambda_context, 'POST', REBUILD, RANGE, claims=USER)[0] == 403
        invoke.assert_not_called()
        assert table.scan()['Items'] == []

    @pytest.mark.parametrize('body', [
        {'date_from': '2026-11-03', 'date_to': '2026-11-01'},
        {'date_from': '2026-01-01', 'date_to': '2026-12-01'},
        {'date_from': '2026-11-31', 'date_to': '2026-12-01'},
        {'date_from': '2026-11-01'},
        {**RANGE, 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'},
        {'date_from': '2026-11-01', 'date_to': '2099-01-01'},
    ], ids=['reversed', 'too-wide', 'no-such-day', 'no-end', 'unknown-field', 'future'])
    def test_a_range_that_is_not_a_bounded_past_one_is_a_400(self, invoke, body, api_gateway_event, lambda_context):
        assert _call(api_gateway_event, lambda_context, 'POST', REBUILD, body)[0] == 400
        invoke.assert_not_called()

    def test_a_running_reprocess_holds_the_scope_so_the_rebuild_is_a_409(
            self, table, invoke, api_gateway_event, lambda_context):
        assert reprocess_jobs.start_job(table, mode='processed', days=0, include_manual=False, started_by='x',
                                        now=datetime.now(UTC)) is not None
        assert _call(api_gateway_event, lambda_context, 'POST', REBUILD, RANGE)[0] == 409
        invoke.assert_not_called()

    @pytest.mark.usefixtures('invoke')
    def test_a_running_rebuild_holds_the_scope_so_a_reprocess_cannot_start(self, table):
        assert rebuild_jobs.start_job(table, date_from='2026-11-01', date_to='2026-11-01', started_by='a',
                                      started_by_sub='s', now=datetime.now(UTC)) is not None
        assert reprocess_jobs.start_job(table, mode='processed', days=0, include_manual=False, started_by='x',
                                        now=datetime.now(UTC)) is None

    def test_a_worker_that_cannot_be_invoked_fails_the_job_and_frees_the_lock(
            self, table, invoke, api_gateway_event, lambda_context):
        invoke.side_effect = RuntimeError('throttled')
        assert _call(api_gateway_event, lambda_context, 'POST', REBUILD, RANGE)[0] == 500
        latest = rebuild_jobs.latest_job(table)
        assert latest is not None
        assert latest['status'] == 'failed'
        assert 'active_job_id' not in table.get_item(Key={'pk': 'JOB#category_reprocess', 'sk': 'LOCK'})['Item']


@pytest.mark.usefixtures('table')
class TestTheRebuildRead:
    def test_no_job_and_no_check_read_as_nulls(self, api_gateway_event, lambda_context):
        assert _call(api_gateway_event, lambda_context, 'GET', REBUILD) == (200, {'job': None, 'last_check': None})

    def test_the_newest_rebuild_and_the_newest_check_are_answered_never_a_reprocess_job(
            self, table, api_gateway_event, lambda_context):
        reprocess_jobs.start_job(table, mode='processed', days=0, include_manual=False, started_by='x', now=NOW)
        reprocess_jobs.release_lock(table, reprocess_jobs.new_job_id(NOW))
        job = rebuild_jobs.start_job(table, date_from='2026-11-01', date_to='2026-11-02', started_by='alice',
                                     started_by_sub='admin-sub', now=NOW)
        assert job is not None
        for day, status in (('2026-12-08', 'match'), ('2026-12-09', 'mismatch')):
            table.put_item(Item={'pk': 'AGGREGATES_CHECK', 'sk': day, 'day': day, 'status': status,
                                 'checked_at': f'{day}T04:20:00+00:00', 'items': Decimal(4), 'rows_checked': Decimal(9),
                                 'mismatched_rows': Decimal(1), 'repair': 'Rebuild the counters of 2026-12-09',
                                 'mismatches': [{'pk': 'METRIC#daily_total', 'day': day, 'field': 'count',
                                                 'stored': Decimal(3), 'expected': Decimal(4)}]})
        status, body = _call(api_gateway_event, lambda_context, 'GET', REBUILD)
        assert status == 200
        assert body['job']['job_id'] == job['sk']
        assert body['last_check']['day'] == '2026-12-09'
        assert body['last_check']['mismatches'] == [{'pk': 'METRIC#daily_total', 'day': '2026-12-09',
                                                     'field': 'count', 'stored': 3.0, 'expected': 4.0}]

    def test_a_user_who_is_no_admin_cannot_read_it(self, api_gateway_event, lambda_context):
        assert _call(api_gateway_event, lambda_context, 'GET', REBUILD, claims=USER)[0] == 403


@pytest.mark.usefixtures('table')
class TestTheReprocessComparison:
    def test_an_admin_reads_what_a_job_changed(self, table, api_gateway_event, lambda_context):
        job = reprocess_jobs.start_job(table, mode='processed', days=0, include_manual=False, started_by='x', now=NOW)
        assert job is not None
        log = reprocess_changes.ChangeLog(job['sk'])
        log.add({'feedback_id': 'fb1', 'source_platform': 'web', 'category': 'delivery', 'normalized_text': 'old'},
                {'category': 'pricing', 'normalized_text': 'new words'})
        log.flush(table)
        status, body = _call(api_gateway_event, lambda_context, 'GET',
                             f"/settings/categories/reprocess/{job['sk']}/changes")
        assert status == 200
        assert body['total'] == 1
        assert body['truncated'] is False
        assert body['items'] == [{'feedback_id': 'fb1', 'source_platform': 'web', 'fields': [
            {'field': 'category', 'values_kept': True, 'before': 'delivery', 'after': 'pricing'},
            {'field': 'normalized_text', 'values_kept': False}]}]

    @pytest.mark.parametrize('job_id', ['rp_0000000000ff', 'not-a-job'])
    def test_an_id_that_is_no_job_of_the_scope_is_a_404(self, job_id, api_gateway_event, lambda_context):
        assert _call(api_gateway_event, lambda_context, 'GET',
                     f'/settings/categories/reprocess/{job_id}/changes')[0] == 404

    def test_a_user_who_is_no_admin_cannot_read_it(self, table, api_gateway_event, lambda_context):
        job = reprocess_jobs.start_job(table, mode='processed', days=0, include_manual=False, started_by='x', now=NOW)
        assert job is not None
        assert _call(api_gateway_event, lambda_context, 'GET', f"/settings/categories/reprocess/{job['sk']}/changes",
                     claims=USER)[0] == 403

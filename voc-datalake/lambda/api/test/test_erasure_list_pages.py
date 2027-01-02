"""``GET /settings/erasure`` (8.00.00, tenet 4; shared/erasure_listing.py): every job past the newest 20 is reachable
by ``cursor``, each job carries its report (the follow-up rules computed by the API, never only by the web app),
reports read the jobs around their page, and the deployment's owed lineage row resolves owed marks a daily window
made."""
from unittest.mock import patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws

import settings_handler
from jobs.retention import registries
from settings_handler import lambda_handler
from shared import erasure_listing
from shared.test.moto_tables import create_aggregates_table_with_metric_index


@pytest.fixture
def table():
    with mock_aws():
        moto_table = create_aggregates_table_with_metric_index('test-aggregates-erasure-pages')
        with patch.object(settings_handler, 'aggregates_table', moto_table):
            yield moto_table


@pytest.fixture
def listed(api_gateway_event, lambda_context):
    def get(cursor: str | None = None) -> tuple[int, dict]:
        response, body = call_route(lambda_handler, api_gateway_event, lambda_context, method='GET',
                                    path='/settings/erasure', query_params={'cursor': cursor} if cursor else None)
        return response['statusCode'], body
    return get


def _job_id(n: int) -> str:
    return f'er_{n:012x}'


def _put(table, n: int, **fields) -> None:
    minute = f'{n:02d}'
    table.put_item(Item={'pk': 'JOB#erasure', 'sk': _job_id(n), 'job_id': _job_id(n), 'status': 'completed',
                         'field': 'author', 'value_hash': f'h{n}', 'created_at': f'2026-12-01T10:{minute}:00Z',
                         'finished_at': f'2026-12-01T10:{minute}:30Z', **fields})


def test_older_jobs_page_by_cursor_newest_first(table, listed):
    for n in range(1, 26):
        _put(table, n)
    status, first = listed()
    assert status == 200
    assert [job['job_id'] for job in first['jobs']] == [_job_id(n) for n in range(25, 5, -1)]
    assert first['next_cursor'] == _job_id(6)
    status, second = listed(first['next_cursor'])
    assert status == 200
    assert [job['job_id'] for job in second['jobs']] == [_job_id(n) for n in range(5, 0, -1)]
    assert second['next_cursor'] is None


def test_every_job_carries_its_report(table, listed):
    _put(table, 1, files_needing_review={'count': 1, 'keys': ['raw/csv_upload/a.csv'], 'more': False})
    _, body = listed()
    assert body['jobs'][0]['report'] == {'steps': [{'kind': 'filesToReview'}], 'resolved': [], 'rerun_done': False,
                                         'outcome': 'filesToReview'}


def test_a_report_on_an_older_page_is_resolved_by_a_newer_job(table, listed):
    # Job 1 owes lineage; job 25, on the first page, read complete registries owing nothing: the marks were made.
    _put(table, 1, lineage_owed=True, lineage_owed_reason='not_backfilled', review_registries='not_backfilled')
    for n in range(2, 25):
        _put(table, n)
    _put(table, 25, review_registries='complete')
    # The owed row could not tell (it dropped older runs): only the newer job proves it.
    table.put_item(Item={**erasure_listing.OWED_ROW_KEY, 'sources': ['web'], 'runs': [], 'runs_more': True})
    _, first = listed()
    _, second = listed(first['next_cursor'])
    owed = next(job for job in second['jobs'] if job['job_id'] == _job_id(1))
    assert owed['report']['resolved'] == ['lineage']


def test_a_window_s_replay_shows_through_the_owed_row(table, listed):
    _put(table, 1, lineage_owed=True, lineage_owed_reason='not_backfilled', review_registries='not_backfilled')
    # A daily window replayed and emptied the row; no later erasure job exists.
    table.put_item(Item={**erasure_listing.OWED_ROW_KEY, 'sources': [], 'runs': [], 'runs_more': False,
                         'updated_at': '2026-12-02T03:00:00Z'})
    _, body = listed()
    assert body['jobs'][0]['report']['resolved'] == ['lineage']
    assert body['lineage'] == {'owing': False, 'sources': 0, 'runs': 0, 'runs_more': False,
                               'updated_at': '2026-12-02T03:00:00Z'}


@pytest.mark.usefixtures('table')
def test_a_cursor_that_is_no_job_id_is_refused(listed):
    status, body = listed('WS#other')
    assert (status, body['success']) == (400, False)


def test_the_owed_row_key_is_the_retention_worker_s():
    assert erasure_listing.OWED_ROW_KEY == registries.OWED_KEY

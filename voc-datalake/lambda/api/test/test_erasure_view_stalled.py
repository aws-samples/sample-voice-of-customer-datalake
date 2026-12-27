"""(8.00.00, G80) ``GET /settings/erasure`` shows a job that stopped moving as failed, as the export's view does
(shared/export_jobs.py ``job_view``): a queued or running erasure job whose row has not moved (``progress_at``, else
``created_at``) for ``STALE_AFTER`` (an hour) died or had its hand-over dropped past the worker's ``maxEventAge``, so
the admin is told to start it again (shared/erasure_jobs.py ``job_stalled``). A job that moved within the hour, and a
finished one however old, read as stored."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from settings_handler import erasure_job_view
from shared.erasure_jobs import NOT_STARTED_ERROR, STALLED_ERROR, job_stalled
from shared.source_erasure import STALE_AFTER


def _ago(delta: timedelta) -> str:
    return (datetime.now(UTC) - delta).isoformat()


LONG_AGO = STALE_AFTER + timedelta(minutes=5)


def test_a_running_job_that_has_not_moved_for_an_hour_reads_failed_with_why():
    view = erasure_job_view({'job_id': 'er_000000000001', 'status': 'running', 'created_at': _ago(LONG_AGO * 2),
                             'started_at': _ago(LONG_AGO * 2), 'progress_at': _ago(LONG_AGO)})
    assert (view['status'], view['error']) == ('failed', STALLED_ERROR)


def test_a_queued_job_the_worker_never_claimed_reads_failed_as_not_started():
    view = erasure_job_view({'job_id': 'er_000000000001', 'status': 'queued', 'created_at': _ago(LONG_AGO)})
    assert (view['status'], view['error']) == ('failed', NOT_STARTED_ERROR)


@pytest.mark.parametrize('status', ['queued', 'running'])
def test_a_job_that_moved_within_the_hour_reads_as_stored(status: str):
    view = erasure_job_view({'job_id': 'er_000000000001', 'status': status, 'created_at': _ago(LONG_AGO * 2),
                             'progress_at': _ago(timedelta(minutes=10))})
    assert view['status'] == status
    assert 'error' not in view


@pytest.mark.parametrize('status', ['completed', 'failed'])
def test_a_finished_job_reads_as_stored_however_old(status: str):
    view = erasure_job_view({'job_id': 'er_000000000001', 'status': status, 'created_at': _ago(LONG_AGO * 20)})
    assert view['status'] == status
    assert 'error' not in view


def test_the_last_move_is_the_progress_stamp_then_the_creation_and_a_row_with_neither_is_stalled():
    now = datetime.now(UTC)
    fresh, old = (now - timedelta(minutes=1)).isoformat(), (now - LONG_AGO).isoformat()
    assert not job_stalled({'status': 'running', 'created_at': old, 'progress_at': fresh}, now)
    assert job_stalled({'status': 'running', 'created_at': fresh, 'progress_at': old}, now)
    assert not job_stalled({'status': 'queued', 'created_at': fresh}, now)
    assert job_stalled({'status': 'running'}, now)
    assert not job_stalled({'status': 'running'}, now, undated_stalled=False)   # the worker's reading
    assert job_stalled({'status': 'running', 'progress_at': old}, now, undated_stalled=False)
    assert not job_stalled({'status': 'completed'}, now)

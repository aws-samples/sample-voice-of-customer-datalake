"""(8.01.00, G80) voc-retention's hand-overs and a stalled job, as the export job's are (shared/export_jobs.py).

The worker drops an invoke older than its ``maxEventAge`` (40 minutes, lib/stacks/retention-worker.ts): with the
15-minute timeout a chain stays inside the erasure locks' hour (``STALE_AFTER``). So:

1. every hand-over moves the job row's ``progress_at``, whatever the progress throttle says (``_hand_over``), and so
   does a hand-over that carries the run on unchanged without waiting (``_hand_over_unchanged``): a live chain never
   reads stale;
2. an invocation of generation 1 or more whose job row has not moved for ``STALE_AFTER`` runs nothing (its locks may
   be another job's now) and ends the job failed, by name (``JobStalled``); one that moved within the hour runs on.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Final

from jobs.retention import handler, runs
from jobs.retention.test.conftest import erasure_job, put_feedback
from shared import retention
from shared.retention import ERASURE_JOB_PK
from shared.source_erasure import STALE_AFTER

JOB_ID: Final = 'er_00000000a0b1'
OLD: Final = STALE_AFTER + timedelta(minutes=10)


def _ago(delta: timedelta) -> str:
    return (datetime.now(UTC) - delta).isoformat()


def _job(aws: dict[str, Any]) -> dict[str, Any]:
    return aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']


def _set_job(aws: dict[str, Any], **fields: str) -> None:
    names = {f'#f{n}': name for n, name in enumerate(fields)}
    values = {f':f{n}': value for n, value in enumerate(fields.values())}
    aws['aggregates'].update_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID},
                                  UpdateExpression='SET ' + ', '.join(f'#f{n} = :f{n}' for n in range(len(fields))),
                                  ExpressionAttributeNames=names, ExpressionAttributeValues=values)


def _running_run(aws: dict[str, Any]) -> dict[str, Any]:
    """A running erasure job whose row last moved more than an hour ago, and its run (which just wrote progress, so
    the throttle would skip the next write)."""
    erasure_job(aws, JOB_ID, 'author', 'Jane', legal_basis='GDPR')
    _set_job(aws, status='running')
    run = runs.new_run({}, 'erase')
    run['job_id'] = JOB_ID
    runs.record_progress(aws['aggregates'], run, handler.PHASE_ITEMS)
    _set_job(aws, progress_at=_ago(OLD))
    return run


def _walk(run: dict[str, Any], context: Any) -> handler.Walk:
    return handler.Walk(handler._tables(), context, {'mode': 'erase', 'job_id': JOB_ID}, run,
                        lambda store: retention.erase_filter('author', 'Jane', None, store), None,
                        handler._lambda_clock(context))


def _moved_within_a_minute(aws: dict[str, Any]) -> bool:
    moved = datetime.fromisoformat(str(_job(aws)['progress_at']))
    return datetime.now(UTC) - moved < timedelta(minutes=1)


def test_a_hand_over_moves_the_job_row_even_when_the_throttle_would_skip_it(aws, worker_context, invoke_mock):
    run = _running_run(aws)
    assert handler._hand_over(_walk(run, worker_context), handler.PHASE_ITEMS, None)['status'] == 'continued'
    assert invoke_mock.call_count == 1
    assert _moved_within_a_minute(aws)
    assert _job(aws)['phase'] == handler.PHASE_ITEMS


def test_a_hand_over_unchanged_without_a_wait_moves_the_job_row_too(aws, worker_context, invoke_mock):
    run = _running_run(aws)
    event = {'mode': 'erase', 'job_id': JOB_ID, 'value': 'Jane'}
    result = handler._hand_over_unchanged(aws['aggregates'], worker_context, event, run, waiting=False)
    assert result['status'] == 'continued'
    assert invoke_mock.call_count == 1
    assert _moved_within_a_minute(aws)
    assert 'waiting_for' not in _job(aws)


def test_a_finished_job_row_is_never_moved_by_a_hand_over(aws):
    run = _running_run(aws)
    _set_job(aws, status='failed', progress_at=_ago(OLD))
    runs.note_moved(aws['aggregates'], run)
    assert not _moved_within_a_minute(aws)


def _handed_over(aws: dict[str, Any], moved: timedelta) -> dict[str, Any]:
    """The event of generation 1 of the job, its row running and last moved ``moved`` ago."""
    event = erasure_job(aws, JOB_ID, 'author', 'Jane', legal_basis='GDPR')
    _set_job(aws, status='running', started_at=_ago(OLD * 2), progress_at=_ago(moved))
    return {**event, 'phase': handler.PHASE_ITEMS, 'cursor': None,
            'run': {'run_id': 'a0b1c2d3e4f5', 'started_at': _ago(OLD * 2), 'generation': 1}}


def test_a_hand_over_that_finds_its_job_stalled_runs_nothing_and_fails_it_by_name(aws, worker_context, invoke_mock):
    put_feedback(aws, 'hit', author='Jane')
    result = handler.handle_event(_handed_over(aws, OLD), worker_context)
    assert result['status'] == 'failed'
    job = _job(aws)
    assert job['status'] == 'failed'
    assert str(job['error']).startswith('Run failed (JobStalled): ')
    assert job['deleted_items'] == 0
    assert aws['feedback'].get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#hit'}).get('Item') is not None
    assert invoke_mock.call_count == 0


def test_a_hand_over_whose_job_moved_within_the_hour_runs_on(aws, worker_context, invoke_mock):
    put_feedback(aws, 'hit', author='Jane')
    result = handler.handle_event(_handed_over(aws, timedelta(minutes=20)), worker_context)
    assert result['status'] == 'completed'
    assert _job(aws)['status'] == 'completed'
    assert aws['feedback'].get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#hit'}).get('Item') is None
    assert invoke_mock.call_count == 0


def test_a_first_invocation_is_never_stalled_however_old_its_row(aws, worker_context, invoke_mock):
    """Generation 0 is the row's first move: a queued row older than the hour is claimed and run (the worker's
    ``maxEventAge`` never lets one arrive that late; the view shows such a row as not started meanwhile)."""
    put_feedback(aws, 'hit', author='Jane')
    event = erasure_job(aws, JOB_ID, 'author', 'Jane', legal_basis='GDPR', created_at=_ago(OLD))
    assert handler.handle_event(event, worker_context)['status'] == 'completed'
    assert invoke_mock.call_count == 0

"""voc-retention holds the migration lock (jobs/retention/migration_hold.py; precondition 7): a run of the deployment's
scope takes it before its first phase and frees it at its finish; while another holder has it the run waits, bounded,
then hands over unchanged, failing (named) only past its cap of waits; a workspace's own erasure neither takes nor waits for it."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from jobs.retention import handler, migration_hold
from jobs.retention.test.conftest import erasure_job, put_feedback
from shared import migration_lock
from shared.export_jobs import ERASURE_HOLDER_PREFIX
from shared.retention import ERASURE_JOB_PK
from shared.scheduled_runs import live_runs

MIGRATION = 'migration-m2-page-1'
JOB_ID = 'er_00000000a7a7'


def _lock_row(aws: dict[str, Any]) -> dict[str, Any]:
    row = aws['aggregates'].get_item(Key=dict(migration_lock.MIGRATION_LOCK_KEY)).get('Item')
    assert row is not None, 'no migration lock row'
    return row


def _janes_erasure(aws: dict[str, Any]) -> dict[str, Any]:
    """Jane's review, and the queued erasure of her address: the event that runs it."""
    put_feedback(aws, 'f1', metadata={'email': 'jane@example.com'})
    return erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR')


def _held_by_the_migration(aws: dict[str, Any]) -> None:
    migration_lock.take(aws['aggregates'], MIGRATION, datetime.now(UTC))


def _janes_erasure_under_the_migration(aws: dict[str, Any]) -> dict[str, Any]:
    """Jane's review, the migration holding the lock, and the queued erasure of her address: the event that runs it."""
    put_feedback(aws, 'f1', metadata={'email': 'jane@example.com'})
    _held_by_the_migration(aws)
    return erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR')


# ── The wait, bounded ────────────────────────────────────────────────────────

def _run(**extra: Any) -> dict[str, Any]:
    return {'run_id': 'r1', 'mode': 'erase', **extra}


def test_a_run_of_the_deployments_scope_holds_it_a_workspaces_job_does_not():
    assert migration_hold.holds(_run()) is True
    assert migration_hold.holds(_run(job_id=JOB_ID, workspace_id='ws_01HZY5W2X3C4V5B6N7M8K9J0H1')) is False
    assert migration_hold.holds({'mode': 'retention'}) is False  # no run id: nothing to name
    assert migration_hold.holder_id(_run()) == 'erasure-r1'


def test_a_held_lock_is_tried_again_until_it_is_freed():
    table, slept, tries = MagicMock(), [], []

    def take(_table, holder, _now, **asked):
        tries.append((holder, asked.get('mark', 'its default')))
        if len(tries) < 3:
            raise migration_lock.MigrationLockHeld

    with patch.object(migration_lock, 'take', take):
        assert migration_hold.take(table, _run(), lambda: True, sleep=slept.append) == migration_hold.HELD_AFTER_WAIT
    # a run that waits marks the lock as wanted at each refused try: never asked mark=False, so migration_lock.take's
    # own default (mark=True) holds
    assert tries == [('erasure-r1', 'its default')] * 3
    assert slept == [migration_hold.WAIT_SECONDS] * 2


def test_a_lock_taken_after_a_wait_with_too_little_time_left_hands_over():
    clock = iter([True, False])  # time for one sleep; then too little left once it is taken
    tries: list[int] = []

    def take(_table, _holder, _now, **_mark):
        tries.append(1)
        if len(tries) == 1:
            raise migration_lock.MigrationLockHeld

    with patch.object(migration_lock, 'take', take):
        assert migration_hold.take(MagicMock(), _run(), lambda: next(clock), sleep=lambda _s: None) == migration_hold.HELD_LATE


def test_a_lock_taken_at_once_never_asks_the_clock():
    with patch.object(migration_lock, 'take'):
        assert migration_hold.take(MagicMock(), _run(), lambda: False, sleep=lambda _s: None) == migration_hold.HELD


@pytest.mark.parametrize('status', ['completed', 'failed'])
def test_a_job_that_finishes_while_its_row_says_waiting_keeps_no_note(aws, status):
    """A finish never leaves ``waiting_for`` or ``waiting_until``: a duplicate delivery that waited behind the real run,
    or a run that failed after a wait (the lock's, or its exports phase's), finishes a row that says nothing of it."""
    from jobs.retention import runs

    erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR')
    aws['aggregates'].update_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID}, UpdateExpression='SET #s = :r',
                                  ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':r': 'running'})
    run = {**runs.new_run({'mode': 'erase'}, 'erase'), 'job_id': JOB_ID}
    runs.note_waiting(aws['aggregates'], run, waiting=True)
    runs.note_exports_wait(aws['aggregates'], run, datetime.now(UTC) + timedelta(minutes=5))
    waiting = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
    assert (bool(waiting['waiting_for']), bool(waiting['waiting_until'])) == (True, True)
    runs.finish_erasure_job(aws['aggregates'], run, status)
    job = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
    assert (job['status'], 'waiting_for' in job, 'waiting_until' in job) == (status, False, False)


def test_a_finished_or_gone_job_row_is_never_marked_waiting(aws):
    from jobs.retention import runs

    erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR')  # queued: not running
    run = {**runs.new_run({'mode': 'erase'}, 'erase'), 'job_id': JOB_ID}
    runs.note_waiting(aws['aggregates'], run, waiting=True)
    runs.note_waiting(aws['aggregates'], {**run, 'job_id': 'er_00000000ffff'}, waiting=True)  # no row
    assert 'waiting_for' not in aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
    assert aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': 'er_00000000ffff'}).get('Item') is None


def test_tries_are_held_to_one_at_least_and_max_tries_at_most():
    with patch.object(migration_lock, 'take') as free:
        assert migration_hold.take(MagicMock(), _run(), lambda: True, tries=0) == migration_hold.HELD
    assert free.call_count == 1  # never skipped without a try
    with patch.object(migration_lock, 'take', side_effect=migration_lock.MigrationLockHeld) as held:
        assert migration_hold.take(MagicMock(), _run(), lambda: True, sleep=lambda _s: None,
                                   tries=migration_hold.MAX_TRIES + 5) == migration_hold.LOCKED_OUT
    assert held.call_count == migration_hold.MAX_TRIES  # never past the cap


def test_the_wait_ends_after_its_tries_even_when_the_clock_never_runs_out():
    slept: list[float] = []
    with patch.object(migration_lock, 'take', side_effect=migration_lock.MigrationLockHeld) as take:
        assert migration_hold.take(MagicMock(), _run(), lambda: True, sleep=slept.append) == migration_hold.LOCKED_OUT
    assert take.call_count == migration_hold.MAX_TRIES
    assert len(slept) == migration_hold.MAX_TRIES - 1  # no sleep after the last try
    assert migration_hold.WAIT_SECONDS * migration_hold.MAX_TRIES < 15 * 60  # inside one invocation


def test_the_wait_ends_when_the_invocation_runs_low():
    slept: list[float] = []
    with patch.object(migration_lock, 'take', side_effect=migration_lock.MigrationLockHeld) as take:
        assert migration_hold.take(MagicMock(), _run(), lambda: False, sleep=slept.append) == migration_hold.LOCKED_OUT
    assert (take.call_count, slept) == (1, [])


def test_a_workspaces_job_never_touches_the_lock():
    run = _run(job_id=JOB_ID, workspace_id='ws_01HZY5W2X3C4V5B6N7M8K9J0H1')
    with patch.object(migration_lock, 'take') as take, patch.object(migration_lock, 'renew') as renew, \
            patch.object(migration_lock, 'release') as release:
        assert migration_hold.take(MagicMock(), run, lambda: True, sleep=lambda _s: None) == migration_hold.HELD
        migration_hold.renew(MagicMock(), run)
        migration_hold.release(MagicMock(), run)
    take.assert_not_called()
    renew.assert_not_called()
    release.assert_not_called()


def test_a_failed_renewal_or_release_is_logged_never_raised():
    from botocore.exceptions import ClientError

    error = ClientError({'Error': {'Code': 'InternalServerError'}}, 'UpdateItem')
    with patch.object(migration_lock, 'renew', side_effect=error), \
            patch.object(migration_lock, 'release', side_effect=error), \
            patch.object(migration_hold.logger, 'warning') as warning:
        migration_hold.renew(MagicMock(), _run())
        migration_hold.release(MagicMock(), _run())
    assert [call.kwargs['extra'] for call in warning.call_args_list] == [
        {'action': 'renew', 'error_type': 'ClientError'}, {'action': 'release', 'error_type': 'ClientError'}]


# ── The worker, end to end ───────────────────────────────────────────────────

def test_an_erasure_takes_the_lock_for_its_run_and_frees_it_at_the_end(aws, worker_context):
    put_feedback(aws, 'f1', metadata={'email': 'jane@example.com'})
    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR'),
                                  worker_context)
    assert result['status'] == 'completed'
    row = _lock_row(aws)
    assert row is not None
    assert row['job_id'] == f"erasure-{result['run_id']}"
    assert row.get('released_at')
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_an_erasure_waits_while_the_migration_holds_the_lock_and_deletes_nothing(aws, worker_context, invoke_mock):
    event = _janes_erasure_under_the_migration(aws)
    with patch.object(migration_hold, 'MAX_TRIES', 2), patch.object(migration_hold.time, 'sleep'):
        result = handler.handle_event(event, worker_context)
    assert result['status'] == 'waiting'
    # Nothing deleted, the job still running (never failed), the migration's lock untouched.
    assert aws['feedback'].get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1'}).get('Item') is not None
    job = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
    assert job['status'] == 'running'
    assert job['waiting_for'] == 'migration_lock'  # an admin tells it from a stalled job
    assert job.get('progress_at')
    assert _lock_row(aws)['job_id'] == MIGRATION
    # Its refused tries marked the lock as wanted by it (a copy step yields to the mark before its next page).
    assert migration_lock.wanted(aws['aggregates'], datetime.now(UTC)) == f"erasure-{result['run_id']}"
    # Handed over unchanged: the same event, the run carried one generation on.
    handed = invoke_mock.call_args.args[1]
    assert {key: handed[key] for key in event} == event
    assert handed['run']['run_id'] == result['run_id']
    # A wait is counted apart: it never spends the runaway guard the run's work needs.
    assert (handed['run']['generation'], handed['run']['lock_waits']) == (0, 1)
    assert handed[handler.WAITED] is True


def test_waits_are_counted_across_hand_overs_and_past_their_cap_the_run_fails_named(aws, worker_context,
                                                                                    invoke_mock):
    _held_by_the_migration(aws)
    event = erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR')
    with patch.object(migration_hold, 'MAX_TRIES', 1), patch.object(handler, 'MAX_LOCK_WAITS', 2):
        assert handler.handle_event(event, worker_context)['status'] == 'waiting'
        second = invoke_mock.call_args.args[1]
        assert handler.handle_event(second, worker_context)['status'] == 'waiting'
        third = invoke_mock.call_args.args[1]
        assert (third['run']['generation'], third['run']['lock_waits']) == (0, 2)
        result = handler.handle_event(third, worker_context)
    assert result['status'] == 'failed'
    job = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
    assert job['status'] == 'failed'
    assert 'WaitedTooLong' in job['error']
    assert 'waiting_for' not in job
    assert _lock_row(aws)['job_id'] == MIGRATION  # the migration's lock never touched


def test_once_the_migration_frees_the_lock_the_waiting_erasure_runs_to_its_end(aws, worker_context, invoke_mock):
    event = _janes_erasure_under_the_migration(aws)
    with patch.object(migration_hold, 'MAX_TRIES', 1):
        assert handler.handle_event(event, worker_context)['status'] == 'waiting'
    migration_lock.release(aws['aggregates'], MIGRATION, datetime.now(UTC))
    with patch.object(handler, 'has_time_left', return_value=False):  # it removes the note, then hands over
        resumed = handler.handle_event(invoke_mock.call_args.args[1], worker_context)
    assert resumed['status'] == 'continued'
    job = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
    assert 'waiting_for' not in job
    assert handler.WAITED not in invoke_mock.call_args.args[1]  # its later hand-overs do not carry the flag
    result = handler.handle_event(invoke_mock.call_args.args[1], worker_context)
    assert result['status'] == 'completed'
    assert aws['feedback'].get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1'}).get('Item') is None
    assert _lock_row(aws)['released_at']


def test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued(aws, worker_context, invoke_mock):
    """The next day's run covers the same windows: a lock still held after its tries in its first invocation ends it,
    run nothing, its audit row saying why; it never starts a chain of waiting windows. (7.612.00, voc-lead's 05:48: it
    tries as an erasure does within that invocation, its sleeps between tries, and marks the lock wanted, so a holder
    that yields lets it run that day; this holder does not.)"""
    from boto3.dynamodb.conditions import Key

    from jobs.retention import runs

    _held_by_the_migration(aws)
    with patch.object(migration_hold.time, 'sleep') as slept, \
            patch.object(handler, '_retention_setup', return_value=lambda _store: MagicMock()), \
            patch.object(handler, '_walk_phases') as walk:
        result = handler.handle_event({'mode': 'retention'}, worker_context)
    assert result['status'] == 'completed'  # still held after its tries: skipped
    assert slept.call_count == migration_hold.MAX_TRIES - 1   # a sleep between two tries, never after the last
    walk.assert_not_called()
    invoke_mock.assert_not_called()
    audits = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(runs.AUDIT_PK))['Items']
    assert [(row['status'], row.get('skipped')) for row in audits] == [('completed', 'migration_lock')]
    assert _lock_row(aws)['job_id'] == MIGRATION
    assert 'wanted_by' in _lock_row(aws)   # marked: a holder that yields (M2's steps, the gone-copies job) would


def test_a_daily_window_past_its_first_invocation_waits_like_an_erasure(aws, worker_context, invoke_mock):
    _held_by_the_migration(aws)
    with patch.object(migration_hold, 'MAX_TRIES', 1), \
            patch.object(handler, '_retention_setup', return_value=lambda _store: MagicMock()):
        result = handler.handle_event({'mode': 'retention', 'run': {'run_id': 'r9', 'generation': 3}}, worker_context)
    assert result['status'] == 'waiting'
    assert invoke_mock.call_args.args[1]['mode'] == 'retention'
    assert _lock_row(aws)['wanted_by'] == 'erasure-r9'  # past its first invocation it tries again: it marks


def test_an_erasure_that_waits_past_its_cap_says_what_to_do():
    assert issubclass(migration_hold.WaitedTooLong, handler.registries.NeedsAnAdmin)
    assert 'start this erasure again' in migration_hold.WaitedTooLong.what_to_do


def test_a_stale_migration_lock_does_not_stop_an_erasure(aws, worker_context):
    put_feedback(aws, 'f1', metadata={'email': 'jane@example.com'})
    migration_lock.take(aws['aggregates'], MIGRATION,
                        datetime.now(UTC) - migration_lock.STALE_AFTER - timedelta(minutes=1))
    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR'),
                                  worker_context)
    assert result['status'] == 'completed'


@pytest.mark.usefixtures('invoke_mock')
def test_a_hand_over_renews_the_runs_hold(aws, worker_context):
    put_feedback(aws, 'f1', metadata={'email': 'jane@example.com'})
    taken_at = datetime(2026, 12, 5, 1, 0, tzinfo=UTC)
    real_take = migration_lock.take
    with patch.object(handler, 'has_time_left', return_value=False), \
            patch.object(migration_lock, 'take', lambda table, holder, _now, **mark: real_take(table, holder, taken_at, **mark)):
        result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR'),
                                      worker_context)
    assert result['status'] == 'continued'
    row = _lock_row(aws)
    assert row['job_id'] == f"erasure-{result['run_id']}"
    assert 'released_at' not in row  # held across the hand-over
    assert row['locked_at'] > taken_at.isoformat()  # and renewed by it


def test_a_retention_window_releases_the_lock_when_it_ends(aws, worker_context):
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=True), \
            patch.object(handler, '_walk_phases', return_value=None):
        result = handler.handle_event({'mode': 'retention'}, worker_context)
    assert result['status'] == 'completed'
    row = _lock_row(aws)
    assert row['job_id'] == f"erasure-{result['run_id']}"
    assert row.get('released_at')


@pytest.mark.usefixtures('invoke_mock')
def test_a_retention_window_between_two_invocations_is_seen_by_the_migration_lock(aws, worker_context):
    """M1 item 6 (``scheduled_job_runs``): each invocation of the daily window writes its run row
    (test_retention_recorded.py), and between two invocations the migration lock covers it. A window that handed over
    is between two invocations, with no Lambda of it running and no live row, and the lock still names it, live:
    the holder migrate_default.py's ``migration_lock_check`` (precondition 7) refuses on as "an erasure or a retention
    window of the deployment", and M3 cannot take the lock while the window holds it."""
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=True), \
            patch.object(handler, '_walk_phases', side_effect=lambda walk: handler._hand_over(walk, 'items', None)):
        result = handler.handle_event({'mode': 'retention'}, worker_context)
    assert result['status'] == 'continued'
    holder = migration_lock.holder(aws['aggregates'], datetime.now(UTC))
    assert holder == f"erasure-{result['run_id']}"
    assert holder is not None
    assert holder.startswith(ERASURE_HOLDER_PREFIX)
    assert 'released_at' not in _lock_row(aws)
    assert live_runs(aws['aggregates'], datetime.now(UTC), 100) == {}  # no row between invocations: the lock alone
    with pytest.raises(migration_lock.MigrationLockHeld):
        migration_lock.take(aws['aggregates'], MIGRATION, datetime.now(UTC))  # M3 cannot take it meanwhile


@pytest.mark.usefixtures('invoke_mock')
def test_a_waiting_run_renews_its_source_and_export_locks(aws, worker_context):
    _held_by_the_migration(aws)
    event = erasure_job(aws, JOB_ID, 'email', 'jane@example.com', legal_basis='GDPR')
    with patch.object(migration_hold, 'MAX_TRIES', 1), \
            patch.object(handler, '_whole_source_lock_call') as source, \
            patch.object(handler, '_renew_export_locks') as export_locks:
        assert handler.handle_event(event, worker_context)['status'] == 'waiting'
    assert [call.args[3] for call in source.call_args_list] == ['renew']
    assert source.call_args.args[2] is handler.refresh_source_lock
    export_locks.assert_called_once()


def test_the_waits_stay_counted_across_a_working_hand_over(aws, worker_context, invoke_mock):
    event = _janes_erasure_under_the_migration(aws)
    with patch.object(migration_hold, 'MAX_TRIES', 1):
        handler.handle_event(event, worker_context)
    migration_lock.release(aws['aggregates'], MIGRATION, datetime.now(UTC))
    with patch.object(handler, 'has_time_left', return_value=False):
        assert handler.handle_event(invoke_mock.call_args.args[1], worker_context)['status'] == 'continued'
    worked = invoke_mock.call_args.args[1]['run']
    assert (worked['lock_waits'], worked['generation']) == (1, 1)


def _finished_meanwhile(aws: dict[str, Any], answer: str):
    """A take (``answer``) before which another delivery of the job finished it (its row reads completed)."""
    def take(_table, _run, _time_left, **_kwargs):
        aws['aggregates'].update_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID}, UpdateExpression='SET #s = :c',
                                      ExpressionAttributeNames={'#s': 'status'},
                                      ExpressionAttributeValues={':c': 'completed'})
        return answer
    return take


@pytest.mark.usefixtures('invoke_mock')
@pytest.mark.parametrize('answer', [migration_hold.HELD_AFTER_WAIT, migration_hold.HELD])
def test_a_duplicate_whose_job_finished_before_it_held_the_lock_runs_nothing(aws, worker_context, answer):
    from boto3.dynamodb.conditions import Key

    from jobs.retention import runs

    event = _janes_erasure(aws)
    with patch.object(migration_hold, 'take', _finished_meanwhile(aws, answer)), \
            patch.object(migration_hold, 'release') as release, \
            patch.object(handler, '_walk_phases') as walk:
        result = handler.handle_event(event, worker_context)
    assert result == {'status': 'nothing_to_do'}
    walk.assert_not_called()
    release.assert_called_once()  # the lock it took is freed
    job = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
    assert job['status'] == 'completed'
    assert 'finished_at' not in job  # never written over
    assert aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(runs.AUDIT_PK))['Items'] == []


@pytest.mark.usefixtures('invoke_mock')
def test_a_job_still_running_after_its_wait_goes_on(aws, worker_context):
    event = _janes_erasure(aws)
    with patch.object(migration_hold, 'take', return_value=migration_hold.HELD_AFTER_WAIT):
        result = handler.handle_event(event, worker_context)
    assert result['status'] == 'completed'
    assert aws['feedback'].get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1'}).get('Item') is None


def test_a_lock_taken_late_hands_over_holding_it_never_counted_or_noted_as_a_wait(aws, worker_context, invoke_mock):
    event = _janes_erasure(aws)
    with patch.object(migration_hold, 'take', return_value=migration_hold.HELD_LATE):
        result = handler.handle_event(event, worker_context)
    assert result['status'] == 'continued'
    handed = invoke_mock.call_args.args[1]
    assert (handed['run']['generation'], 'lock_waits' in handed['run'], handler.WAITED in handed) == (0, False, False)
    job = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
    assert 'waiting_for' not in job
    assert aws['feedback'].get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1'}).get('Item') is not None


def test_one_invocations_waits_fill_most_of_its_budget():
    """26 tries 30 s apart: 12.5 of the 15 minutes, so a waiting run starts a new invocation about every 13 minutes
    (2000 waits: some 17 days), never in a tight loop."""
    waited = migration_hold.WAIT_SECONDS * (migration_hold.MAX_TRIES - 1)
    assert 12 * 60 <= waited < 15 * 60 - handler.TIME_RESERVE_MS / 1000
    assert 17 * 24 * 3600 <= handler.MAX_LOCK_WAITS * waited < 18 * 24 * 3600

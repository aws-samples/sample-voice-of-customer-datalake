"""voc-retention's daily window records each invocation for the migration (3h-M1 item 6, ``scheduled_job_runs``;
shared/scheduled_runs.py): every invocation of the window (``mode: retention``) runs inside
``deployment_run('retention_window', …)``, from before its first read (the lock's take) to after its last write (the
version bumps), ended however it ends, a hand-over, a failure and the hand-over cap included; a row that cannot be
written runs nothing and fails like any failure, counted and its lineage owed. Between
two invocations no row is live; the migration lock, held from the window's first step to its last, covers that gap
(test_migration_hold.py, precondition 7). An erasure is no schedule and writes none: the lock covers one of the
deployment's, and a workspace's own erasure walks that workspace only."""
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from jobs.retention import handler
from jobs.retention.test.conftest import erasure_job, put_feedback
from shared import migration_lock
from shared.scheduled_runs import RUNS_PARTITION, live_runs


def _rows(aws: dict[str, Any]) -> list[dict]:
    return aws['aggregates'].query(KeyConditionExpression='pk = :p',
                                   ExpressionAttributeValues={':p': RUNS_PARTITION})['Items']


def _live(aws: dict[str, Any]) -> dict[str, int]:
    return live_runs(aws['aggregates'], datetime.now(UTC), 100)


def test_a_window_invocation_is_live_while_it_works_and_ended_after(aws, worker_context):
    seen: list[dict[str, int]] = []
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=True), \
            patch.object(handler, '_walk_phases', side_effect=lambda _walk: seen.append(_live(aws))):
        assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'completed'
    assert seen == [{'retention_window': 1}]
    [row] = _rows(aws)
    assert row['job'] == 'retention_window'
    assert row.get('ended_at')
    assert _live(aws) == {}


@pytest.mark.usefixtures('invoke_mock')
def test_a_window_that_hands_over_ends_its_invocations_row(aws, worker_context):
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=True), \
            patch.object(handler, '_walk_phases', side_effect=lambda walk: handler._hand_over(walk, 'items', None)):
        assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'continued'
    [row] = _rows(aws)
    assert row.get('ended_at')  # the next invocation records its own; the lock covers the gap


def test_a_window_that_fails_still_ends_its_row(aws, worker_context):
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=True), \
            patch.object(handler, '_walk_phases', side_effect=RuntimeError('walk failed')):
        handler.handle_event({'mode': 'retention'}, worker_context)
    [row] = _rows(aws)
    assert row.get('ended_at')


def test_an_erasure_writes_no_run_row(aws, worker_context):
    put_feedback(aws, 'f1', metadata={'email': 'jane@example.com'})
    result = handler.handle_event(erasure_job(aws, 'er_00000000b1b1', 'email', 'jane@example.com', legal_basis='GDPR'),
                                  worker_context)
    assert result['status'] == 'completed'
    assert _rows(aws) == []


def _observed(name: str, aws: dict[str, Any], seen: list[dict[str, int]]):
    """``handler.<name>`` patched to note the live runs, then do what it does."""
    real = getattr(handler, name)
    return patch.object(handler, name, side_effect=lambda *args, **kwargs: seen.append(_live(aws)) or real(*args, **kwargs))


def test_the_row_is_live_when_the_window_takes_the_migration_lock(aws, worker_context):
    at_take: list[dict[str, int]] = []
    real_take = handler.migration_hold.take
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=True), \
            patch.object(handler, '_walk_phases', return_value=None), \
            patch.object(handler.migration_hold, 'take',
                         side_effect=lambda *args, **kwargs: at_take.append(_live(aws)) or real_take(*args, **kwargs)):
        handler.handle_event({'mode': 'retention'}, worker_context)
    assert at_take
    assert all(counted == {'retention_window': 1} for counted in at_take)


def test_the_row_is_live_when_a_window_with_nothing_retained_writes_its_audit(aws, worker_context):
    at_finish: list[dict[str, int]] = []
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=False), \
            _observed('_finish', aws, at_finish):
        handler.handle_event({'mode': 'retention'}, worker_context)
    assert at_finish == [{'retention_window': 1}]
    assert _live(aws) == {}


def test_the_hand_over_cap_is_recorded_too(aws, worker_context):
    at_finish: list[dict[str, int]] = []
    with _observed('_finish', aws, at_finish):
        result = handler.handle_event({'mode': 'retention', 'run': {'generation': handler.MAX_GENERATIONS}},
                                      worker_context)
    assert result['status'] == 'failed'
    assert at_finish == [{'retention_window': 1}]


def test_the_version_bump_after_a_delete_is_inside_the_record(aws, worker_context):
    at_bump: list[dict[str, int]] = []

    def deleting_run(_tables, _context, _event, state):
        state['deleted_items'] += 1
        return {'status': 'completed', 'run_id': state['run_id']}

    with patch.object(handler, '_run', side_effect=deleting_run), \
            patch.object(handler, 'bump_data_version', side_effect=lambda *_args: at_bump.append(_live(aws))):
        handler.handle_event({'mode': 'retention'}, worker_context)
    assert at_bump == [{'retention_window': 1}]


def test_the_rows_deadline_is_the_functions_timeout(aws, worker_context):
    worker_context.aws_request_id = 'req-9'
    # Two minutes left in this invocation: the deadline is still the function's timeout, never the remaining time.
    worker_context.get_remaining_time_in_millis.return_value = 120_000
    before = datetime.now(UTC)
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=False):
        handler.handle_event({'mode': 'retention'}, worker_context)
    [row] = _rows(aws)
    assert row['sk'].startswith('retention_window#req-9#')
    ends_by = datetime.fromisoformat(row['ends_by'])
    assert before + handler.RUN_DEADLINE <= ends_by <= datetime.now(UTC) + handler.RUN_DEADLINE


def test_a_window_that_raises_out_of_its_run_still_ends_its_row(aws, worker_context):
    # A KeyError is no failure `_run` turns into a result: it is counted, then raised (the record's exit on a raise).
    with patch.object(handler, '_retention_setup', return_value=None), \
            patch.object(handler.registries, 'owes', return_value=True), \
            patch.object(handler, '_walk_phases', side_effect=KeyError('cursor')), \
            pytest.raises(KeyError):
        handler.handle_event({'mode': 'retention'}, worker_context)
    [row] = _rows(aws)
    assert row.get('ended_at')
    assert _live(aws) == {}


def _audit_rows(aws: dict[str, Any]) -> list[dict]:
    return aws['aggregates'].query(KeyConditionExpression='pk = :p',
                                   ExpressionAttributeValues={':p': 'AUDIT#retention'})['Items']


def test_a_window_whose_row_cannot_be_written_runs_nothing_and_fails_named(aws, worker_context):
    # The chain's carried hold (a later generation's): released, so the migration is never blocked by a chain that ended.
    migration_lock.take(aws['aggregates'], 'erasure-r7', datetime.now(UTC))
    aggregates = aws['aggregates']
    real_put = aggregates.put_item
    throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'PutItem')

    def put(**kwargs):  # the real helper's first put of the run row is refused; every other put goes through
        if kwargs['Item']['pk'] == RUNS_PARTITION:
            raise throttled
        return real_put(**kwargs)

    walk, take = MagicMock(), MagicMock()
    real_tables = handler._tables
    with patch.object(handler, '_tables', side_effect=lambda: {**real_tables(), 'aggregates': aggregates}), \
            patch.object(aggregates, 'put_item', side_effect=put), \
            patch.object(handler, '_walk_phases', walk), \
            patch.object(handler.migration_hold, 'take', take), \
            patch.object(handler.registries, 'emit') as emit, \
            patch.object(handler, '_owe_after_failure') as owe:
        result = handler.handle_event({'mode': 'retention', 'run': {'run_id': 'r7', 'generation': 2}}, worker_context)
    assert result['status'] == 'failed'
    emit.assert_any_call(handler.registries.FAILED_METRIC, 'RunNotRecorded')
    owe.assert_called_once()
    walk.assert_not_called()
    take.assert_not_called()
    assert _rows(aws) == []
    [audit] = _audit_rows(aws)
    assert audit['status'] == 'failed'
    assert audit['error'] == 'The run could not be recorded for the migration'
    assert aws['aggregates'].get_item(Key=dict(migration_lock.MIGRATION_LOCK_KEY))['Item'].get('released_at')

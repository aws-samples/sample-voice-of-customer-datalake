"""The retention window is deferred, not skipped, while the migration holds its lock (M3's schedule rule, 7.426.00;
scripts/workspaces/migration_quiet.py ``SCHEDULE_DEFERS``; docs/multi-workspace.md "M3's schedule rule"): through
the real handler, its setup and walk unpatched, an item past its platform window is deleted by a window run with the
lock free, and kept, with nothing walked, by a daily window and by a later invocation while the migration holds it.
Against moto."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

from boto3.dynamodb.conditions import Key

from jobs.retention import handler, migration_hold
from jobs.retention.test.conftest import days_ago
from shared import migration_lock
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED

MIGRATION = 'migration-m3-freeze'


def _expired_and_fresh(aws) -> None:
    """A platform window of 30 days, one review past it and one inside it."""
    aws['aggregates'].put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': STATE_STRIPPED,
                                     'written_at': '2026-11-28T00:00:00+00:00',
                                     'windows': [{'id': 'tickets', 'retention_days': 30,
                                                  'retention_legal_basis': 'Support terms'}]})
    for feedback_id, age in (('old', 31), ('fresh', 29)):
        aws['feedback'].put_item(Item={'pk': 'SOURCE#tickets', 'sk': f'FEEDBACK#{feedback_id}',
                                       'feedback_id': feedback_id, 'source_id': feedback_id,
                                       'source_platform': 'tickets', 'date': days_ago(age)})


def _ids(aws) -> set[str]:
    return {item['feedback_id'] for item in aws['feedback'].scan()['Items']}


def _audits(aws) -> list[tuple[str, str | None]]:
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#retention'))['Items']
    return [(row['status'], row.get('skipped')) for row in rows]


def test_with_the_lock_free_the_window_deletes_the_expired_item(aws, worker_context):
    """The control: the same seed and run delete, so the cases below keep the item because of the lock alone."""
    _expired_and_fresh(aws)
    assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'completed'
    assert _ids(aws) == {'fresh'}
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None  # freed at its end


def test_a_daily_window_under_the_migrations_lock_deletes_nothing_and_says_why(aws, worker_context, invoke_mock):
    """A holder that never yields (here, all its tries): skipped at the end of its tries, never queued (7.612.00: it
    tries again within its invocation first, its sleep stubbed here)."""
    _expired_and_fresh(aws)
    migration_lock.take(aws['aggregates'], MIGRATION, datetime.now(UTC))
    with patch.object(migration_hold.time, 'sleep'):
        assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'completed'
    assert _ids(aws) == {'old', 'fresh'}
    assert _audits(aws) == [('completed', 'migration_lock')]
    invoke_mock.assert_not_called()  # no chain of waiting windows
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) == MIGRATION  # the migration keeps it


def test_a_later_invocation_under_the_migrations_lock_waits_and_deletes_nothing(aws, worker_context, invoke_mock):
    _expired_and_fresh(aws)
    migration_lock.take(aws['aggregates'], MIGRATION, datetime.now(UTC))
    with patch.object(migration_hold, 'MAX_TRIES', 1):  # one try, no sleep between tries (the wait's own tests)
        result = handler.handle_event({'mode': 'retention', 'run': {'run_id': 'r9', 'generation': 3}},
                                      worker_context)
    assert result['status'] == 'waiting'
    assert _ids(aws) == {'old', 'fresh'}
    assert invoke_mock.call_args.args[1]['mode'] == 'retention'  # handed over unchanged, to try again
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) == MIGRATION

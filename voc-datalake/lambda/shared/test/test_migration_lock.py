"""The migration lock (shared/migration_lock.py; docs/multi-workspace.md, precondition 7): one deployment-wide row,
one holder at a time, taken while free (no row, released, stale) or already the taker's, renewed and released only by
its holder, its live holder readable by the migration's dry run."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import migration_lock as lock
from shared.source_erasure import STALE_AFTER
from shared.test.moto_tables import create_pk_sk_table

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
ME, OTHER = 'erasure-run-1', 'migration-m2-page'


@pytest.fixture
def table():
    with mock_aws():
        yield create_pk_sk_table('voc-aggregates')


def _row(table):
    return table.get_item(Key=dict(lock.MIGRATION_LOCK_KEY)).get('Item')


def test_the_lock_is_one_deployment_row_in_voc_aggregates():
    assert dict(lock.MIGRATION_LOCK_KEY) == {'pk': 'MIGRATION#lock', 'sk': 'LOCK'}
    assert not lock.MIGRATION_LOCK_KEY['pk'].startswith('WS#')  # the deployment's, never a workspace's


def test_a_free_lock_is_taken_and_names_its_holder(table):
    lock.take(table, ME, NOW)
    assert _row(table) == {**lock.MIGRATION_LOCK_KEY, 'job_id': ME, 'locked_at': NOW.isoformat()}
    assert lock.holder(table, NOW) == ME


def test_a_holder_takes_its_own_lock_again(table):
    lock.take(table, ME, NOW)
    lock.take(table, ME, NOW + timedelta(minutes=5))  # a hand-over
    assert _row(table)['locked_at'] == (NOW + timedelta(minutes=5)).isoformat()


def test_another_holders_live_lock_is_refused_and_left_as_it_was(table):
    lock.take(table, OTHER, NOW)
    with pytest.raises(lock.MigrationLockHeld):
        lock.take(table, ME, NOW + STALE_AFTER - timedelta(seconds=1))
    assert _row(table)['job_id'] == OTHER


@pytest.mark.parametrize('freed', ['released', 'stale'])
def test_a_released_or_stale_lock_is_free(table, freed):
    lock.take(table, OTHER, NOW)
    later = NOW + timedelta(minutes=1)
    if freed == 'released':
        lock.release(table, OTHER, NOW)
    else:
        later = NOW + STALE_AFTER + timedelta(seconds=1)
    assert lock.holder(table, later) is None
    lock.take(table, ME, later)
    row = _row(table)
    assert (row['job_id'], 'released_at' in row) == (ME, False)  # a fresh put: the old release gone


def test_at_the_stale_boundary_itself_the_lock_is_still_held(table):
    lock.take(table, OTHER, NOW)
    assert lock.holder(table, NOW + STALE_AFTER) == OTHER
    with pytest.raises(lock.MigrationLockHeld):
        lock.take(table, ME, NOW + STALE_AFTER)


def test_only_the_holder_renews_or_releases(table):
    lock.take(table, OTHER, NOW)
    lock.renew(table, ME, NOW + timedelta(minutes=9))
    lock.release(table, ME, NOW + timedelta(minutes=9))
    assert _row(table) == {**lock.MIGRATION_LOCK_KEY, 'job_id': OTHER, 'locked_at': NOW.isoformat()}
    lock.renew(table, OTHER, NOW + timedelta(minutes=9))
    assert _row(table)['locked_at'] == (NOW + timedelta(minutes=9)).isoformat()
    lock.release(table, OTHER, NOW + timedelta(minutes=10))
    assert _row(table)['released_at'] == (NOW + timedelta(minutes=10)).isoformat()


def test_a_released_lock_is_never_renewed_back_to_held(table):
    lock.take(table, ME, NOW)
    lock.release(table, ME, NOW)
    lock.renew(table, ME, NOW + timedelta(minutes=1))
    assert lock.holder(table, NOW + timedelta(minutes=1)) is None
    assert _row(table)['locked_at'] == NOW.isoformat()  # the renewal wrote nothing on a released row


def test_a_row_with_no_locked_at_is_free_to_the_taker_as_to_the_reader(table):
    table.put_item(Item={**lock.MIGRATION_LOCK_KEY, 'job_id': OTHER})
    assert lock.holder(table, NOW) is None
    lock.take(table, ME, NOW)
    assert _row(table)['job_id'] == ME


def test_renew_and_release_of_no_lock_write_nothing(table):
    lock.renew(table, ME, NOW)
    lock.release(table, ME, NOW)
    assert _row(table) is None


def test_no_row_has_no_holder(table):
    assert lock.holder(table, NOW) is None


def test_the_holder_is_read_strongly_consistent_and_a_failed_read_raises():
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with pytest.raises(ClientError):
        lock.holder(table, NOW)  # never read as free
    assert table.get_item.call_args.kwargs['ConsistentRead'] is True


@pytest.mark.parametrize('row', [
    {'job_id': ME},  # no locked_at: never trusted as held
    {'job_id': '', 'locked_at': NOW.isoformat()},
    {'locked_at': NOW.isoformat()},
])
def test_a_row_that_names_no_live_holder_has_none(row):
    table = MagicMock()
    table.get_item.return_value = {'Item': {**lock.MIGRATION_LOCK_KEY, **row}}
    assert lock.holder(table, NOW) is None


def test_a_take_names_a_holder():
    with pytest.raises(ValueError, match='a migration lock holder is named'):
        lock.take(MagicMock(), '', NOW)


def test_an_aws_error_other_than_the_condition_raises_as_itself():
    table = MagicMock()
    table.put_item.side_effect = ClientError({'Error': {'Code': 'InternalServerError'}}, 'PutItem')
    with pytest.raises(ClientError):
        lock.take(table, ME, NOW)

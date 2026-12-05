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
    assert lock.renew(table, ME, NOW + timedelta(minutes=9)) is False  # not ME's: nothing written, said
    lock.release(table, ME, NOW + timedelta(minutes=9))
    assert _row(table) == {**lock.MIGRATION_LOCK_KEY, 'job_id': OTHER, 'locked_at': NOW.isoformat()}
    assert lock.renew(table, OTHER, NOW + timedelta(minutes=9)) is True
    assert _row(table)['locked_at'] == (NOW + timedelta(minutes=9)).isoformat()
    lock.release(table, OTHER, NOW + timedelta(minutes=10))
    assert _row(table)['released_at'] == (NOW + timedelta(minutes=10)).isoformat()


def test_a_released_lock_is_never_renewed_back_to_held(table):
    lock.take(table, ME, NOW)
    lock.release(table, ME, NOW)
    assert lock.renew(table, ME, NOW + timedelta(minutes=1)) is False
    assert lock.holder(table, NOW + timedelta(minutes=1)) is None
    assert _row(table)['locked_at'] == NOW.isoformat()  # the renewal wrote nothing on a released row


def test_a_row_with_no_locked_at_is_free_to_the_taker_as_to_the_reader(table):
    table.put_item(Item={**lock.MIGRATION_LOCK_KEY, 'job_id': OTHER})
    assert lock.holder(table, NOW) is None
    lock.take(table, ME, NOW)
    assert _row(table)['job_id'] == ME


def test_a_renewal_s_other_aws_error_raises_never_read_as_lost():
    table = MagicMock()
    table.update_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}},
                                                'UpdateItem')
    with pytest.raises(ClientError):
        lock.renew(table, ME, NOW)


def test_renew_and_release_of_no_lock_write_nothing(table):
    assert lock.renew(table, ME, NOW) is False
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
    table.update_item.side_effect = ClientError({'Error': {'Code': 'InternalServerError'}}, 'UpdateItem')
    with pytest.raises(ClientError):
        lock.take(table, ME, NOW)
    assert table.update_item.call_count == 1  # a fault is no refusal: nothing marked


# ── 7.344.00: a refused taker marks the row as wanted ────────────────────────

def test_a_refused_taker_marks_the_row_as_wanted_and_the_next_take_clears_it(table):
    lock.take(table, OTHER, NOW)
    with pytest.raises(lock.MigrationLockHeld):
        lock.take(table, ME, NOW)
    assert _row(table) == {**lock.MIGRATION_LOCK_KEY, 'job_id': OTHER, 'locked_at': NOW.isoformat(),
                           'wanted_by': ME, 'wanted_at': NOW.isoformat()}  # the holder left as it was
    assert lock.wanted(table, NOW) == ME
    lock.release(table, OTHER, NOW)
    assert lock.wanted(table, NOW) == ME  # a release keeps the mark: the one refused has not taken it yet
    lock.take(table, ME, NOW)
    assert lock.wanted(table, NOW) is None  # it took the lock: it cleared its own mark
    assert _row(table) == {**lock.MIGRATION_LOCK_KEY, 'job_id': ME, 'locked_at': NOW.isoformat()}


def test_another_holders_take_keeps_the_mark_so_a_step_sees_it_before_its_next_page(table):
    """An erasure refused between M2's check and M2's take of a page: its mark survives M2's take."""
    lock.take(table, OTHER, NOW)
    with pytest.raises(lock.MigrationLockHeld):
        lock.take(table, ME, NOW)
    lock.release(table, OTHER, NOW)
    lock.take(table, OTHER, NOW)  # the step's next page, after its check: the mark stays
    assert lock.wanted(table, NOW) == ME
    assert (_row(table)['job_id'], 'released_at' in _row(table)) == (OTHER, False)  # held again, unreleased


def test_a_mark_naming_the_rows_own_holder_is_satisfied():
    table = MagicMock()
    table.get_item.return_value = {'Item': {**lock.MIGRATION_LOCK_KEY, 'job_id': ME, 'wanted_by': ME,
                                            'wanted_at': NOW.isoformat()}}  # its own clear failed
    assert lock.wanted(table, NOW) is None
    assert table.get_item.call_args.kwargs['ExpressionAttributeNames'] == {
        '#a0': 'pk', '#a1': 'wanted_by', '#a2': 'wanted_at', '#a3': 'job_id'}


def test_a_take_clears_only_its_own_mark_and_a_failed_clear_is_dropped():
    table = MagicMock()
    table.update_item.side_effect = [{'Attributes': {'wanted_by': ME}},
                                     ClientError({'Error': {'Code': 'ConditionalCheckFailedException'}}, 'UpdateItem')]
    lock.take(table, ME, NOW)  # another marked it between the take and the clear: theirs stays, nothing raised
    assert table.update_item.call_args.kwargs == {
        'Key': dict(lock.MIGRATION_LOCK_KEY), 'UpdateExpression': 'REMOVE #wanted_by, #wanted_at',
        'ConditionExpression': '#wanted_by = :me',
        'ExpressionAttributeNames': {'#wanted_by': 'wanted_by', '#wanted_at': 'wanted_at'},
        'ExpressionAttributeValues': {':me': ME}}
    other = MagicMock()
    other.update_item.return_value = {'Attributes': {'wanted_by': OTHER}}
    lock.take(other, ME, NOW)
    assert other.update_item.call_count == 1  # another's mark: never cleared by this take
    assert other.update_item.call_args.kwargs['ReturnValues'] == 'ALL_OLD'


def test_a_taker_that_will_not_try_again_is_refused_unmarked(table):
    lock.take(table, OTHER, NOW)
    with pytest.raises(lock.MigrationLockHeld):
        lock.take(table, ME, NOW, mark=False)  # a daily window starting: it skips the day
    assert lock.wanted(table, NOW) is None


def test_a_mark_stands_for_wanted_for_and_lapses_after(table):
    lock.take(table, OTHER, NOW)
    with pytest.raises(lock.MigrationLockHeld):
        lock.take(table, ME, NOW)
    assert lock.wanted(table, NOW + timedelta(minutes=2)) == ME  # WANTED_FOR's boundary itself: still wanted
    assert lock.wanted(table, NOW + timedelta(minutes=2, seconds=1)) is None


def test_no_row_or_no_mark_is_wanted_by_none(table):
    assert lock.wanted(table, NOW) is None
    lock.take(table, OTHER, NOW)
    assert lock.wanted(table, NOW) is None


@pytest.mark.parametrize('row', [
    {'wanted_by': ME},  # no time: never trusted
    {'wanted_by': '', 'wanted_at': NOW.isoformat()},
    {'wanted_at': NOW.isoformat()},
])
def test_a_row_that_names_no_recent_taker_is_wanted_by_none(row):
    table = MagicMock()
    table.get_item.return_value = {'Item': {**lock.MIGRATION_LOCK_KEY, **row}}
    assert lock.wanted(table, NOW) is None


def test_the_mark_is_read_strongly_consistent_and_a_failed_read_raises():
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with pytest.raises(ClientError):
        lock.wanted(table, NOW)
    assert table.get_item.call_args.kwargs['ConsistentRead'] is True


def test_a_network_fault_on_the_mark_or_the_clear_is_dropped():
    from botocore.exceptions import EndpointConnectionError

    fault = EndpointConnectionError(endpoint_url='https://dynamodb.invalid')
    refused = MagicMock()
    refused.update_item.side_effect = [
        ClientError({'Error': {'Code': 'ConditionalCheckFailedException'}}, 'UpdateItem'), fault]
    with pytest.raises(lock.MigrationLockHeld):  # the erasure waits, never fails on its advisory mark
        lock.take(refused, ME, NOW)
    taken = MagicMock()
    taken.update_item.side_effect = [{'Attributes': {'wanted_by': ME}}, fault]
    lock.take(taken, ME, NOW)  # held: a clear that cannot be sent changes nothing
    assert taken.update_item.call_count == 2


def test_a_mark_that_fails_leaves_the_refusal_standing():
    table = MagicMock()
    table.update_item.side_effect = [
        ClientError({'Error': {'Code': 'ConditionalCheckFailedException'}}, 'UpdateItem'),  # the take: refused
        ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'UpdateItem')]  # the mark
    with pytest.raises(lock.MigrationLockHeld):  # never the mark's own error: the erasure waits as before
        lock.take(table, ME, NOW)
    # Only a row that still exists and is another's is marked: a mark never makes a row, nor marks its own.
    assert table.update_item.call_args.kwargs == {
        'Key': dict(lock.MIGRATION_LOCK_KEY), 'UpdateExpression': 'SET #wanted_by = :me, #wanted_at = :now',
        'ConditionExpression': 'attribute_exists(pk) AND #holder <> :me',
        'ExpressionAttributeNames': {'#wanted_by': 'wanted_by', '#wanted_at': 'wanted_at', '#holder': 'job_id'},
        'ExpressionAttributeValues': {':me': ME, ':now': NOW.isoformat()}}

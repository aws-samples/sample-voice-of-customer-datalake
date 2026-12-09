"""``scripts/workspaces/migrate_close.py`` (M3-5, step 7's close): the opening's last transaction against moto, from
the world the mark leaves (default ``active``, its listing row ``migrating``, the freeze row and the lock this run's).
Written, default's listing row reads ``active`` and the freeze row is gone, the mark kept; refused, named, nothing
written: no mark or one naming another workspace, a lock that is not this run's live hold, default not ``active``, a
listing row not ``migrating`` or not default's, a freeze row another run holds; a cancellation for another cause,
``close_cancelled``."""
from __future__ import annotations

from datetime import datetime, timedelta

import boto3
import pytest
from botocore.exceptions import ClientError

from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY
from shared.migration_lock import MIGRATION_LOCK_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO, mark_names
from shared.platform_workspaces import LISTING_PK, new_workspace_id
from shared.test.test_migrate_cutover_paths import cutover_script  # noqa: F401  (script: a fixture, taken by name)
from shared.test.test_migrate_mark_writer import (  # noqa: F401  (aws, writer: fixtures, taken by name)
    HOLDER,
    NOW,
    _write,
    mark_writer,
    tables,
)


@pytest.fixture(autouse=True)
def _marked(writer, aws) -> None:
    """The world the mark leaves (the mark's own tests' world, the mark written through its own writer): default
    marked and ``active``, its listing row ``migrating``, the freeze row and the lock this run's."""
    assert _write(writer, aws) is None


def _name(aws) -> str:
    return str(aws['workspaces'].get_item(Key={'pk': f'WS#{aws["default"]}', 'sk': 'META'})['Item']['name'])


def _close(script, aws, *, freeze_holder: str = HOLDER, holder: str = HOLDER, now: datetime = NOW,
           default: str | None = None):
    closer = script.closer
    target = default or aws['default']
    items = closer.close_items(target, closer.listing_key(target, _name(aws)), workspaces_table='voc-workspaces',
                               aggregates_table='voc-aggregates', freeze_holder=freeze_holder, holder=holder, now=now)
    return closer.write_close(aws['workspaces'].meta.client.transact_write_items, items, holder)


def _listing_status(aws) -> str:
    rows = aws['workspaces'].query(KeyConditionExpression='pk = :pk',
                                   ExpressionAttributeValues={':pk': LISTING_PK})['Items']
    return str(next(row['status'] for row in rows if row['workspace_id'] == aws['default']))


def _frozen(aws) -> bool:
    return 'Item' in aws['workspaces'].get_item(Key=dict(FREEZE_KEY))


def _unchanged(aws) -> None:
    """Nothing of the close written: the listing row still ``migrating``, the freeze row standing."""
    assert (_listing_status(aws), _frozen(aws)) == ('migrating', True)


def test_the_close_opens_default_lifting_the_freeze_in_one_write(script, aws):
    assert _close(script, aws) is None
    assert (_listing_status(aws), _frozen(aws)) == ('active', False)   # the schedules take default; writes open
    assert mark_names(aws['workspaces']) == aws['default']   # the mark stays for good (forward-only from here)
    assert migration_lock.holder(aws['aggregates'], NOW) == HOLDER   # the lock stays the run's, for its release


def test_every_entry_of_the_transaction_has_its_named_refusal(script, aws):
    closer = script.closer
    listing = closer.listing_key(aws['default'], _name(aws))
    items = closer.close_items(aws['default'], listing, workspaces_table='voc-workspaces',
                               aggregates_table='voc-aggregates', freeze_holder=HOLDER, holder=HOLDER, now=NOW)
    keys = [next(iter(item.values()))['Key'] for item in items]
    assert keys == [MARK_KEY, MIGRATION_LOCK_KEY, {'pk': f'WS#{aws["default"]}', 'sk': 'META'}, listing, FREEZE_KEY]
    assert closer.REASONS == ('mark_not_default', 'lock_lost', 'default_not_active', 'listing_not_migrating',
                              'freeze_foreign')


def test_a_mark_naming_another_workspace_is_refused(script, aws):
    aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: new_workspace_id()})
    assert _close(script, aws) == 'mark_not_default'
    _unchanged(aws)


def test_no_mark_at_all_is_refused(script, aws):
    aws['workspaces'].delete_item(Key=dict(MARK_KEY))
    assert _close(script, aws) == 'mark_not_default'   # the close never opens a workspace no mark names
    _unchanged(aws)


def test_a_lock_that_is_not_this_runs_live_hold_is_refused(script, aws):
    assert _close(script, aws, now=NOW + timedelta(hours=2)) == 'lock_lost'   # its last renewal gone stale
    migration_lock.release(aws['aggregates'], HOLDER, NOW)
    migration_lock.take(aws['aggregates'], 'migration-m3-other1', NOW)
    assert _close(script, aws) == 'lock_lost'   # another run's live hold
    _unchanged(aws)


def test_this_runs_own_lock_released_is_refused(script, aws):
    migration_lock.release(aws['aggregates'], HOLDER, NOW)   # its job_id still this run's, released, not stale
    assert _close(script, aws) == 'lock_lost'
    _unchanged(aws)


class _Aws:
    """``store_for``'s ``aws``: moto's DynamoDB resource (no other client is reached by the close)."""

    @staticmethod
    def resource(_name: str):
        return boto3.resource('dynamodb', region_name='us-east-1')


def _wired(script):
    deployment = script.m1.Deployment(resources=[], tables={'workspaces': 'voc-workspaces'},
                                      family_tables={'voc-aggregates': 'voc-aggregates'})
    return script.store_for(_Aws(), deployment, now=lambda: NOW)


def test_the_wired_store_closes_default_by_its_name_read_from_meta(script, aws):
    """Round 1's B-1: the close through ``store_for``'s own wiring (``meta``'s read projects no name, so the name is
    ``listing_name``'s), the writer's arguments in their order."""
    answer = script.close_held(_wired(script), None, HOLDER, aws['default'], HOLDER,
                               last_check=lambda _held, _holder: {'status': 'ready'})
    assert answer == {'status': 'ready', 'outcome': 'writes_open', 'freeze_lifted': True}
    assert (_listing_status(aws), _frozen(aws)) == ('active', False)


def test_the_wired_store_names_a_refusal_and_writes_nothing(script, aws):
    answer = script.close_held(_wired(script), None, HOLDER, aws['default'], 'migration-m3-earlier',
                               last_check=lambda _held, _holder: {'status': 'ready'})
    assert (answer['reason'], answer['stopped_at']) == ('freeze_foreign', 'close')
    _unchanged(aws)


def test_the_wired_name_read_returns_the_name_or_none(script, aws):
    assert script.read_workspace_name(aws['workspaces'], aws['default']) == _name(aws)
    assert script.read_workspace_name(aws['workspaces'], new_workspace_id()) is None   # no META


def test_a_default_not_active_is_refused(script, aws):
    aws['workspaces'].update_item(Key={'pk': f'WS#{aws["default"]}', 'sk': 'META'}, UpdateExpression='SET #s = :d',
                                  ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':d': 'deleting'})
    assert _close(script, aws) == 'default_not_active'
    _unchanged(aws)


def test_a_listing_row_no_longer_migrating_is_refused(script, aws):
    rows = aws['workspaces'].query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': LISTING_PK})
    key = next({'pk': row['pk'], 'sk': row['sk']} for row in rows['Items'] if row['workspace_id'] == aws['default'])
    aws['workspaces'].update_item(Key=key, UpdateExpression='SET #s = :d', ExpressionAttributeNames={'#s': 'status'},
                                  ExpressionAttributeValues={':d': 'deleting'})
    assert _close(script, aws) == 'listing_not_migrating'
    assert _frozen(aws)


def test_a_listing_row_that_is_not_defaults_is_refused(script, aws):
    rows = aws['workspaces'].query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': LISTING_PK})
    key = next({'pk': row['pk'], 'sk': row['sk']} for row in rows['Items'] if row['workspace_id'] == aws['default'])
    aws['workspaces'].update_item(Key=key, UpdateExpression='SET workspace_id = :o',
                                  ExpressionAttributeValues={':o': new_workspace_id()})
    assert _close(script, aws) == 'listing_not_migrating'   # the key's name and id, a row naming another workspace
    assert _frozen(aws)


def test_a_freeze_another_run_holds_is_refused(script, aws):
    assert _close(script, aws, freeze_holder='migration-m3-earlier') == 'freeze_foreign'
    _unchanged(aws)


def test_a_cancellation_for_another_cause_is_named_and_wrote_nothing(script):
    def conflicted(**_request):
        raise ClientError({'Error': {'Code': 'TransactionCanceledException', 'Message': 'conflict'},
                           'CancellationReasons': [{'Code': 'TransactionConflict'}, {'Code': 'None'}, {'Code': 'None'},
                                                   {'Code': 'None'}, {'Code': 'None'}]},
                          'TransactWriteItems')

    assert script.closer.write_close(conflicted, [], HOLDER) == 'close_cancelled'


def test_any_other_error_raises(script):
    def throttled(**_request):
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow'}},
                          'TransactWriteItems')

    with pytest.raises(ClientError, match='ProvisionedThroughputExceeded'):
        script.closer.write_close(throttled, [], HOLDER)


def test_the_token_is_the_runs_own_never_the_marks(script):
    sent: list[str] = []
    script.closer.write_close(lambda **request: sent.append(request['ClientRequestToken']), [], HOLDER)
    assert sent == [script.closer.close_token(HOLDER)]
    assert (len(sent[0]), sent[0] != HOLDER) == (36, True)   # DynamoDB's limit; distinct from the mark's (the holder)
    assert script.closer.close_token(HOLDER) != script.closer.close_token('migration-m3-other1')


def test_a_listing_key_needs_a_workspace_id_and_a_name(script):
    with pytest.raises(ValueError, match='workspace id only'):
        script.closer.listing_key('not-a-workspace', 'Default')
    with pytest.raises(ValueError, match="default's name"):
        script.closer.listing_key(new_workspace_id(), '')

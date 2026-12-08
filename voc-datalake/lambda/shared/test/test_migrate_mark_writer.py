"""``scripts/workspaces/migrate_mark.py`` (M3-4 part 2): the mark's one transaction against moto. Written, the mark
names default, default's ``META`` reads ``active`` and its listing row stays ``migrating``; refused, named, nothing
written: a mark already there, a freeze row another run holds, a lock that is not this run's live hold, a default no
longer ``migrating``; a cancellation for another cause, ``mark_cancelled``."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import migration_lock
from shared.migration_freeze import FREEZE_KEY
from shared.migration_lock import MIGRATION_LOCK_KEY
from shared.migration_mark import MARK_KEY, mark_names
from shared.platform_workspaces import LISTING_PK, create_default
from shared.source_erasure import STALE_AFTER
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

HOLDER = 'migration-m3-run777'
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


@pytest.fixture(scope='module', name='writer')
def mark_writer():
    for script in loaded_script('migrate_cutover', repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py',
                                (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover')):
        yield script.mark_writer


@pytest.fixture(name='aws')
def tables() -> Iterator[dict]:
    with mock_aws():
        workspaces = create_pk_sk_table('voc-workspaces')
        aggregates = create_pk_sk_table('voc-aggregates')
        default = create_default(workspaces, '2026-12-01T00:00:00+00:00')
        workspaces.put_item(Item={**FREEZE_KEY, 'holder': HOLDER})
        migration_lock.take(aggregates, HOLDER, NOW)
        yield {'workspaces': workspaces, 'aggregates': aggregates, 'default': default}


def _write(writer, aws, *, freeze_holder: str = HOLDER, holder: str = HOLDER, now: datetime = NOW):
    default = aws['default']
    row = writer.mark_row_for(default, holder, now, release='7.476.0', operator='op', summary={'families': 3})
    items = writer.mark_items(row, workspaces_table='voc-workspaces', aggregates_table='voc-aggregates',
                              freeze_holder=freeze_holder, holder=holder, now=now)
    return writer.write_mark(aws['workspaces'].meta.client.transact_write_items, items, holder)


def _statuses(aws) -> list[str]:
    default = aws['default']
    meta = aws['workspaces'].get_item(Key={'pk': f'WS#{default}', 'sk': 'META'})['Item']
    listing = aws['workspaces'].query(KeyConditionExpression='pk = :pk',
                                      ExpressionAttributeValues={':pk': LISTING_PK})['Items']
    return [meta['status'], *[row['status'] for row in listing if row['workspace_id'] == default]]


def test_the_mark_names_default_and_default_turns_active_in_one_write(writer, aws):
    assert _write(writer, aws) is None
    assert mark_names(aws['workspaces']) == aws['default']
    mark = aws['workspaces'].get_item(Key=dict(MARK_KEY))['Item']
    assert (mark['holder'], mark['release'], mark['summary']) == (HOLDER, '7.476.0', {'families': 3})
    # META active (its members read); the listing row stays migrating until step 7, so no scheduled worker takes it
    assert _statuses(aws) == ['active', 'migrating']


def test_every_entry_of_the_transaction_has_its_named_refusal(writer, aws):
    row = writer.mark_row_for(aws['default'], HOLDER, NOW, release='r', operator='op', summary={'families': 3})
    items = writer.mark_items(row, workspaces_table='voc-workspaces', aggregates_table='voc-aggregates',
                              freeze_holder=HOLDER, holder=HOLDER, now=NOW)
    bodies = [next(iter(item.values())) for item in items]   # each entry's one body: Put, ConditionCheck or Update
    keys = [body.get('Key') or {name: body['Item'][name] for name in ('pk', 'sk')} for body in bodies]
    assert keys == [MARK_KEY, FREEZE_KEY, MIGRATION_LOCK_KEY, {'pk': f'WS#{aws["default"]}', 'sk': 'META'}]
    assert writer.REASONS == ('marked', 'freeze_foreign', 'lock_lost', 'default_not_migrating')


def test_a_lock_another_run_holds_live_is_refused(writer, aws):
    migration_lock.release(aws['aggregates'], HOLDER, NOW)
    migration_lock.take(aws['aggregates'], 'migration-m3-other1', NOW)
    assert _write(writer, aws) == 'lock_lost'   # this run's freeze, another's live hold
    assert mark_names(aws['workspaces']) is None


def test_a_hold_renewed_exactly_at_the_stale_boundary_is_still_live(writer, aws):
    assert migration_lock.holder(aws['aggregates'], NOW + STALE_AFTER) == HOLDER   # the lock's own reader: live
    assert _write(writer, aws, now=NOW + STALE_AFTER) is None   # and the mark's check agrees


def test_a_cancellation_for_another_cause_is_named_and_wrote_nothing(writer):
    def conflicted(**_request):
        raise ClientError({'Error': {'Code': 'TransactionCanceledException', 'Message': 'conflict'},
                           'CancellationReasons': [{'Code': 'TransactionConflict'}, {'Code': 'None'},
                                                   {'Code': 'None'}, {'Code': 'None'}]}, 'TransactWriteItems')

    assert writer.write_mark(conflicted, [], HOLDER) == 'mark_cancelled'


def test_a_second_mark_is_refused_marked(writer, aws):
    assert _write(writer, aws) is None
    other = 'migration-m3-other1'   # a later run, holding the lock and the same freeze row
    migration_lock.release(aws['aggregates'], HOLDER, NOW)
    migration_lock.take(aws['aggregates'], other, NOW)
    assert _write(writer, aws, holder=other) == 'marked'


def test_a_freeze_another_run_holds_is_refused_and_nothing_written(writer, aws):
    assert _write(writer, aws, freeze_holder='migration-m3-earlier') == 'freeze_foreign'
    assert mark_names(aws['workspaces']) is None
    assert _statuses(aws) == ['migrating', 'migrating']


def test_a_lock_that_is_not_this_runs_live_hold_is_refused(writer, aws):
    assert _write(writer, aws, now=NOW + timedelta(hours=2)) == 'lock_lost'   # its last renewal gone stale
    migration_lock.release(aws['aggregates'], HOLDER, NOW)
    assert _write(writer, aws) == 'lock_lost'   # released
    assert mark_names(aws['workspaces']) is None


def test_a_default_no_longer_migrating_is_refused(writer, aws):
    default = aws['default']
    aws['workspaces'].update_item(Key={'pk': f'WS#{default}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                  ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})
    assert _write(writer, aws) == 'default_not_migrating'
    assert mark_names(aws['workspaces']) is None


def test_a_mark_naming_no_workspace_id_is_never_written(writer):
    with pytest.raises(ValueError, match='workspace id only'):
        writer.mark_row_for('not-a-workspace', HOLDER, NOW, release='r', operator='op', summary={'families': 3})

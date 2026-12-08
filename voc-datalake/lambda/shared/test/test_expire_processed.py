"""Option C part 2's command (scripts/workspaces/expire_processed.py; voc-lead's 18:46 (b)): its opening checks, each
refusing by name with nothing written; a dry run counting what an apply would delete; an apply deleting each due copy
under one hold of the migration lock for a page that has one, each delete's record pending before and deleted after
(no key in it), a delete counted once it went through; a refusal or an AWS fault stopping it by name with its counts;
a completed apply confirming the records a stop left pending; an applied run recorded. On a store of fakes, and once
end to end on moto through ``store_for`` (the judging and the delete are migration_processed_expiry.py's)."""
from __future__ import annotations

import dataclasses
from datetime import UTC, datetime
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root

WS: Final = 'ws_01M98602E47SBH5HYT2TQGZP8M'
NOW: Final = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
HOLDER: Final = 'migration-m4-abc123'
KEY: Final = b'k' * 32
OPERATOR: Final = 'arn:aws:sts::111122223333:assumed-role/Operator'


@pytest.fixture(scope='module')
def command():
    yield from loaded_script('expire_processed', repo_root() / 'scripts' / 'workspaces' / 'expire_processed.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_copy', 'migration_copy', 'migration_objects',
                              'migration_processed_expiry'))


class World:
    """A store of fakes: pages of copies by verdict, the lock's takes and releases, the deletes and the records, in
    order; ``outcomes`` overrides a key's delete (``changed``, or an exception raised)."""

    def __init__(self, command, pages: list[list[tuple[str, str]]]) -> None:
        self.command, self.pages, self.events = command, pages, []
        self.lock_held = self.erasure = False
        self.outcomes: dict[str, Any] = {}
        self.pending: list[dict[str, Any]] = []
        self.runs: list[dict[str, Any]] = []
        self.run_written = True

    def page(self, ws: str, after: str | None, _at: datetime) -> tuple[list[Any], str | None]:
        assert ws == WS
        index = 0 if after is None else int(after) + 1
        expiry = self.command.expiry
        judged = [expiry.Judged(key, f'v-{key}', verdict, NOW if verdict in ('due', 'waiting') else None,
                                '2026-09-01T10:30:00+00:00' if verdict in ('due', 'waiting') else None)
                  for key, verdict in self.pages[index]]
        return judged, (str(index) if index + 1 < len(self.pages) else None)

    def delete(self, _ws: str, copy: Any, record: Any) -> str:
        outcome = self.outcomes.get(copy.key, 'deleted')
        if outcome == 'changed':
            return outcome
        record(copy, 'pending')
        if isinstance(outcome, BaseException):
            raise outcome  # the record left pending, as the logic leaves it
        self.events.append(('delete', copy.key))
        record(copy, 'deleted')
        return 'deleted'

    def take(self, holder: str) -> None:
        if self.lock_held:
            raise self.command.migration_lock.MigrationLockHeld('another')
        self.events.append(('take', holder))

    def store(self, **changes: Any) -> Any:
        lock = self.command.Lock(take_lock=self.take,
                                 release_lock=lambda holder: self.events.append(('release', holder)),
                                 erasure_waiting=lambda: self.erasure)
        base = self.command.Store(
            lock=lock, marked=lambda: WS, moved=lambda: True, default_holder=lambda: WS,
            meta=lambda _ws: {'status': 'active'}, migration_key=lambda _ws: KEY, page=self.page, delete=self.delete,
            put_record=lambda row: self.events.append(('record', row['state'], row['sk'])),
            pending_records=lambda _ws: self.pending, operator=lambda: OPERATOR, release=lambda: '7.0',
            record_run=self.record_run)
        return dataclasses.replace(base, **changes)

    def record_run(self, holder: str, report: Any) -> bool:
        self.runs.append({'holder': holder, **report})
        return self.run_written


def _run(command, store, *, apply: bool = True, max_pages: int = 10) -> dict[str, Any]:
    return command.expire_processed_step(store, apply=apply, holder=HOLDER, now=lambda: NOW, max_pages=max_pages)


PAGES: Final = [[('a', 'due'), ('b', 'waiting')], [('c', 'due'), ('d', 'unstamped'), ('e', 'malformed')]]


@pytest.mark.parametrize(('changes', 'reason'), [
    ({'marked': lambda: None}, 'not_marked'),
    ({'moved': lambda: False}, 'writes_not_open'),
    ({'default_holder': lambda: 'ws_other'}, 'default_not_the_migrations'),
    ({'meta': lambda _ws: {'status': 'migrating'}}, 'default_not_active'),
    ({'meta': lambda _ws: None}, 'default_not_active'),
])
@pytest.mark.parametrize('apply', [False, True], ids=['dry-run', 'apply'])
def test_each_opening_check_refuses_by_name_with_nothing_written(command, changes, reason, apply):
    world = World(command, PAGES)

    report = _run(command, world.store(**changes), apply=apply)

    assert (report['status'], report['reason'], world.events) == ('refused', reason, [])


def test_without_the_migrations_key_the_apply_deletes_nothing(command):
    world = World(command, PAGES)

    report = _run(command, world.store(migration_key=lambda _ws: b''))

    assert (report['status'], report['reason'], world.events) == ('refused', 'no_migration_key', [])


def test_a_dry_run_counts_what_the_apply_would_delete_and_writes_nothing(command):
    world = World(command, PAGES)

    report = _run(command, world.store(), apply=False)

    assert (report['status'], report['outcome'], report['pages']) == ('ready', 'would_expire', 2)
    assert report['processed'] == {'would_expire': 2, 'waiting': 1, 'unstamped': 1, 'malformed': 1,
                                   'next_due': NOW.isoformat()}
    assert (world.events, world.runs, 'operator' in report) == ([], [], False)


def test_the_apply_deletes_each_due_copy_under_a_hold_per_page_with_its_record_before_and_after(command):
    world = World(command, PAGES)

    report = _run(command, world.store())

    assert (report['status'], report['outcome'], report['operator']) == ('ready', 'expired', OPERATOR)
    assert report['processed'] == {'expired': 2, 'due': 2, 'changed': 0, 'waiting': 1, 'unstamped': 1,
                                   'malformed': 1, 'next_due': NOW.isoformat()}
    kinds = [event[:2] for event in world.events]
    assert kinds == [('take', HOLDER), ('record', 'pending'), ('delete', 'a'), ('record', 'deleted'),
                     ('release', HOLDER), ('take', HOLDER), ('record', 'pending'), ('delete', 'c'),
                     ('record', 'deleted'), ('release', HOLDER)]


def test_a_page_with_nothing_due_takes_no_lock(command):
    world = World(command, [[('b', 'waiting'), ('d', 'unstamped')]])
    world.erasure = True  # nothing to yield to: no hold is asked for

    report = _run(command, world.store())

    assert (report['status'], world.events) == ('ready', [])


def test_a_copy_changed_since_its_read_is_counted_and_left(command):
    world = World(command, PAGES)
    world.outcomes['a'] = 'changed'

    report = _run(command, world.store())

    assert (report['processed']['expired'], report['processed']['changed']) == (1, 1)
    assert ('delete', 'a') not in world.events


def test_a_record_names_its_copy_and_version_by_keyed_digest_and_says_who_and_why(command):
    """Who is the run's holder: the operator stands in that run's record, the deployment's, never in default's rows."""
    copy = command.expiry.Judged('ws/x/processed/reviews_a/a.csv', 'v1', 'due', NOW, '2026-09-01T10:30:00+00:00')

    row = command.record_row(WS, KEY, copy, 'pending', holder=HOLDER, release='7.0', at=NOW.isoformat())

    assert row == {'pk': f'WS#{WS}', 'sk': f"MIGRATION#expired#processed#{command.copier.keyed_digest(KEY, copy.key)}#v1",
                   'state': 'pending', 'at': NOW.isoformat(), 'holder': HOLDER,
                   'reason': 'import_staging_retention_90_days', 'source_date': '2026-09-01T10:30:00+00:00',
                   'due': NOW.isoformat(), 'version_id': 'v1', 'release': '7.0'}
    assert 'reviews_a' not in str(row)


def test_the_pages_stop_at_the_cap_for_a_rerun(command):
    world = World(command, PAGES)

    report = _run(command, world.store(), max_pages=1)

    assert (report['status'], report['outcome'], report['pages'], report['processed']['expired']) == (
        'ready', 'more_pages', 1, 1)


@pytest.mark.parametrize(('held', 'erasure', 'reason'), [(True, False, 'migration_lock'),
                                                         (False, True, 'erasure_waiting')])
def test_the_lock_held_or_an_erasure_waiting_stops_it_by_name_before_any_delete(command, held, erasure, reason):
    world = World(command, PAGES)
    world.lock_held, world.erasure = held, erasure

    report = _run(command, world.store())

    assert (report['status'], report['reason'], report['processed']['expired']) == ('refused', reason, 0)
    assert not [event for event in world.events if event[0] in ('delete', 'record')]


def test_a_delete_refused_stops_by_its_reason_with_the_deletes_so_far(command):
    world = World(command, [[('a', 'due'), ('b', 'due')]])
    world.outcomes['b'] = command.m2.objects.ObjectRefused('processed', 'copy_unversioned')

    report = _run(command, world.store())

    assert (report['status'], report['reason'], report['processed']['expired']) == ('refused', 'copy_unversioned', 1)
    assert [event[:2] for event in world.events[-2:]] == [('record', 'pending'), ('release', HOLDER)]


def test_an_aws_fault_during_a_delete_stops_with_its_code_the_deletes_so_far_and_the_lock_released(command):
    from botocore.exceptions import ClientError

    world = World(command, [[('a', 'due'), ('b', 'due')]])
    world.outcomes['b'] = ClientError({'Error': {'Code': 'RequestTimeout', 'Message': 'x'}}, 'DeleteObject')

    report = _run(command, world.store())

    assert (report['status'], report['error_code'], report['processed']['expired']) == ('error', 'RequestTimeout', 1)
    assert world.events[-1] == ('release', HOLDER)


def test_a_lock_that_cannot_be_released_is_said_in_the_report_and_the_run_goes_on(command):
    """It frees itself once stale; the deletes made stand."""
    from botocore.exceptions import ClientError

    world = World(command, PAGES)

    def fails(_holder: str) -> None:
        raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'x'}}, 'UpdateItem')

    store = world.store()
    report = _run(command, dataclasses.replace(store, lock=dataclasses.replace(store.lock, release_lock=fails)))

    assert (report['status'], report['lock_released'], report['processed']['expired']) == ('ready', False, 2)


def test_a_fault_settling_the_pending_records_stops_with_its_code_and_the_counts(command):
    from botocore.exceptions import ClientError

    def fails(_ws: str) -> list[dict[str, Any]]:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'Query')

    world = World(command, PAGES)

    report = _run(command, world.store(pending_records=fails))

    assert (report['status'], report['error_code'], report['processed']['expired']) == (
        'error', 'ProvisionedThroughputExceededException', 2)


def test_an_aws_fault_reading_a_page_stops_with_its_code_and_the_counts_so_far(command):
    from botocore.exceptions import ClientError

    world = World(command, PAGES)
    first = world.page

    def page(ws: str, after: str | None, at: datetime) -> tuple[list[Any], str | None]:
        if after is not None:
            raise ClientError({'Error': {'Code': 'SlowDown', 'Message': 'x'}}, 'ListObjectsV2')
        return first(ws, after, at)

    report = _run(command, world.store(page=page))

    assert (report['status'], report['error_code'], report['pages'], report['processed']['expired']) == (
        'error', 'SlowDown', 1, 1)
    assert world.runs[-1]['error_code'] == 'SlowDown'


def test_a_completed_apply_settles_the_records_a_stop_left_pending_as_not_current(command):
    """Never claimed deleted: the record names no key, so all it shows is that the version read is not current."""
    world = World(command, PAGES)
    world.pending = [{'pk': f'WS#{WS}', 'sk': 'MIGRATION#expired#processed#x#v9', 'state': 'pending'}]

    report = _run(command, world.store())

    assert world.events[-1] == ('record', 'not_current', 'MIGRATION#expired#processed#x#v9')
    assert report['not_current'] == 1


def test_a_stopped_apply_settles_nothing(command):
    world = World(command, PAGES)
    world.pending = [{'pk': f'WS#{WS}', 'sk': 'MIGRATION#expired#processed#x#v9', 'state': 'pending'}]

    report = _run(command, world.store(), max_pages=1)

    assert (report['outcome'], report['not_current']) == ('more_pages', 0)


@pytest.mark.parametrize('written', [True, False])
def test_an_applied_run_is_recorded_with_its_operator_and_a_dry_run_is_not(command, written):
    world = World(command, PAGES)
    world.run_written = written

    _run(command, world.store(), apply=False)
    report = _run(command, world.store())

    assert (len(world.runs), world.runs[0]['operator'], report['run_recorded']) == (1, OPERATOR, written)
    assert {'operator', 'processed', 'not_current', 'pages'} <= set(command.RUN_FIELDS)


def test_the_earliest_waiting_date_over_pages_is_reported(command):
    """The earliest date wins whichever page holds it: it is on the first page here, a later one on the second."""
    later = datetime(2027, 1, 9, tzinfo=UTC)
    world = World(command, PAGES)
    first = world.page

    def page(ws: str, after: str | None, at: datetime) -> tuple[list[Any], str | None]:
        judged, last = first(ws, after, at)
        return judged + ([command.expiry.Judged('e', 'v', 'waiting', later)] if after else []), last

    report = _run(command, world.store(page=page), apply=False)

    assert report['processed']['next_due'] == NOW.isoformat()


IMPORT: Final = 'voc-import-exp'
STAMP: Final = 'voc-source-uploaded'


def test_the_wired_store_expires_a_due_copy_in_moto_and_keeps_its_record(command):
    """``store_for`` on moto: the mark naming default, default active, the migration's key; the due copy under a
    delete marker (its version kept noncurrent), the waiting one kept, the record confirmed with who and why, the
    run recorded, the lock released."""
    from types import SimpleNamespace

    import boto3

    from shared.test.migrate_scripts import OPERATOR_ARN, copy_deployment

    m2 = command.m2
    for world in copy_deployment(m2, ()):
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=IMPORT)
        s3.put_bucket_versioning(Bucket=IMPORT, VersioningConfiguration={'Status': 'Enabled'})
        due, waiting = (f'ws/{world.ws}/processed/reviews_a/{name}.csv' for name in ('old', 'new'))
        s3.put_object(Bucket=IMPORT, Key=due, Body=b'x', Metadata={STAMP: '2026-09-01T10:30:00+00:00'})
        s3.put_object(Bucket=IMPORT, Key=waiting, Body=b'x', Metadata={STAMP: '2026-11-30T10:30:00+00:00'})
        world.workspaces.put_item(Item={'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': world.ws})
        world.workspaces.update_item(Key={'pk': f'WS#{world.ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                     ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':a': 'active'})
        kms = boto3.client('kms', region_name='us-east-1')
        cmk = kms.list_keys()['Keys'][0]['KeyId']
        m2.migration_key(world.workspaces, kms, cmk, world.ws, True)
        clients = {'kms': kms, 's3': s3, 'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
        aws = SimpleNamespace(resource=lambda _name: boto3.resource('dynamodb', region_name='us-east-1'),
                              client=clients.__getitem__)
        deployment = command.m1.Deployment(
            resources=[{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey1A2B3C4D',
                        'PhysicalResourceId': cmk},
                       {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'S3ImportBucket1A2B3C4D',
                        'PhysicalResourceId': IMPORT},
                       {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucket1A2B3C4D',
                        'PhysicalResourceId': 'voc-raw-exp'}],
            tables={'workspaces': 'voc-workspaces'}, family_tables={'voc-aggregates': 'voc-aggregates'})

        report = _run(command, command.store_for(aws, deployment, now=lambda: NOW))

        assert (report['status'], report['processed']['expired'], report['processed']['waiting']) == (
            'ready', 1, 1)
        listing = s3.list_object_versions(Bucket=IMPORT, Prefix=due)
        assert (len(listing.get('Versions', [])), len(listing.get('DeleteMarkers', []))) == (1, 1)
        assert 'Versions' in s3.list_object_versions(Bucket=IMPORT, Prefix=waiting)
        records = [row for row in world.workspaces.scan()['Items']
                   if str(row['sk']).startswith('MIGRATION#expired#processed#')]
        assert [(row['pk'], row['state'], row['holder'], row['reason']) for row in records] == [
            (f'WS#{world.ws}', 'deleted', HOLDER, 'import_staging_retention_90_days')]
        assert 'operator' not in records[0]
        assert 'reviews_a' not in str(records)
        runs = [row for row in world.aggregates.scan()['Items'] if row['pk'] == 'MIGRATION#runs']
        assert [(run['holder'], run['step'], run['outcome'], bool(run['operator'])) for run in runs] == [
            (HOLDER, 'expire-processed', 'expired', True)]
        assert report['run_recorded'] is True
        assert command.migration_lock.holder(world.aggregates, NOW) is None  # released after the page


def test_its_holders_are_the_migrations_m4_ones(command):
    expected = f'{command.migration_lock.MIGRATION_HOLDER_PREFIX}m4-'
    assert expected == command.HOLDER_PREFIX

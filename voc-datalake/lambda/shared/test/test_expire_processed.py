"""Option C part 2's command (scripts/workspaces/expire_processed.py; voc-lead's 18:46 (b)): its opening checks, each
refusing by name with nothing written; a dry run counting what an apply would delete; an apply deleting each due copy
under one hold of the migration lock for a page that has one, each delete's record pending before and deleted after
(no key in it), a delete counted once it went through; a refusal or an AWS fault stopping it by name with its counts;
a completed apply settling, under one hold, each record a stop left open by its key's versions, each settle a write of
its own while the record is still open; an applied run recorded. On a store of fakes, and end to end on moto through
``store_for`` (the judging, the delete and the settle's rule are migration_processed_expiry.py's)."""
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
        #: The open records' keys by digest, each key's history (none: the key gone), the records found open again
        #: under the hold (default: the same), and whether a settle's write goes through.
        self.names: dict[str, str] = {'x': 'ws/k'}
        self.histories: dict[str, Any] = {}
        self.reread: list[dict[str, Any]] | None = None
        self.open_reads = 0
        self.settles = True
        self.settled: list[dict[str, Any]] = []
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
            open_records=self.open_records, key_names=self.key_names, history=self.history,
            remove_marker=self.remove_marker, settle=self.settle, operator=lambda: OPERATOR, release=lambda: '7.0',
            record_run=self.record_run)
        return dataclasses.replace(base, **changes)

    def paged_store(self, wrap: Any) -> Any:
        """The store whose page read is ``wrap(page, ws, after, at)``, ``page`` this world's own."""
        return self.store(page=lambda ws, after, at: wrap(self.page, ws, after, at))

    def open_records(self, _ws: str) -> list[dict[str, Any]]:
        self.open_reads += 1
        return self.reread if self.open_reads > 1 and self.reread is not None else self.pending

    def key_names(self, ws: str, key: bytes, digests: Any, _pages: int) -> dict[str, str]:
        assert (ws, key) == (WS, KEY)
        self.events.append(('key_names', sorted(digests)))
        return {digest: name for digest, name in self.names.items() if digest in digests}

    def history(self, ws: str, name: str, _pages: int) -> Any:
        assert ws == WS
        self.events.append(('history', name))
        return self.histories.get(name)

    def remove_marker(self, _ws: str, key: str, marker: str) -> None:
        self.events.append(('remove_marker', key, marker))

    def settle(self, row: dict[str, Any], read: dict[str, Any]) -> bool:
        assert read['sk'] == row['sk']
        self.events.append(('settle', row['state'], row['sk']))
        self.settled.append(row)
        return self.settles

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

    report = _run(command, world.store(open_records=fails))

    assert (report['status'], report['error_code'], report['processed']['expired']) == (
        'error', 'ProvisionedThroughputExceededException', 2)


def test_an_aws_fault_reading_a_page_stops_with_its_code_and_the_counts_so_far(command):
    from botocore.exceptions import ClientError

    world = World(command, PAGES)

    def page(first: Any, ws: str, after: str | None, at: datetime) -> tuple[list[Any], str | None]:
        if after is not None:
            raise ClientError({'Error': {'Code': 'SlowDown', 'Message': 'x'}}, 'ListObjectsV2')
        return first(ws, after, at)

    report = _run(command, world.paged_store(page))

    assert (report['status'], report['error_code'], report['pages'], report['processed']['expired']) == (
        'error', 'SlowDown', 1, 1)
    assert world.runs[-1]['error_code'] == 'SlowDown'


OPEN_SK: Final = 'MIGRATION#expired#processed#x#v9'


def _open(world: World, state: str = 'pending', **fields: Any) -> None:
    """One record a stop left open, of the copy whose keyed digest is ``x`` and whose version read was ``v9``."""
    world.pending = [{'pk': f'WS#{WS}', 'sk': OPEN_SK, 'state': state, 'version_id': 'v9', 'holder': 'migration-m4-old',
                      'release': '6.9', 'at': '2026-12-07T09:00:00+00:00', **fields}]


def _settled(report: dict[str, Any], **counts: int) -> bool:
    return report['settled'] == {'deleted': 0, 'changed': 0, 'not_current': 0, 'still_current': 0, 'unresolved': 0,
                                 **counts}


def _history(command, latest: str, is_marker: bool, versions: tuple[str, ...], markers: tuple[str, ...]) -> Any:
    return command.expiry.History('ws/k', latest, is_marker, versions, frozenset(markers))


def test_a_completed_apply_settles_an_open_record_under_its_own_hold(command):
    """After the last page's hold is released: the keys listed before any hold, then its own hold, the key's history
    read under it and the settle."""
    world = World(command, PAGES)
    _open(world)
    world.histories['ws/k'] = _history(command, 'm9', True, ('v9',), ('m9',))

    report = _run(command, world.store())

    assert world.events[-5:] == [('key_names', ['x']), ('take', HOLDER), ('history', 'ws/k'),
                                 ('settle', 'deleted', OPEN_SK), ('release', HOLDER)]
    assert (report['status'], _settled(report, deleted=1)) == ('ready', True)


def test_a_settles_write_is_its_own_with_the_deletes_kept_beside_it(command):
    world = World(command, PAGES)
    _open(world, 'marked', marker='m9')

    _run(command, world.store())

    (row,) = world.settled
    assert {name: row[name] for name in ('state', 'holder', 'release', 'at', 'settle_reason', 'settled_from',
                                         'delete_holder', 'delete_release', 'delete_at', 'marker', 'version_id')} == {
        'state': 'not_current', 'holder': HOLDER, 'release': '7.0', 'at': NOW.isoformat(),
        'settle_reason': 'open_after_a_stop', 'settled_from': 'marked', 'delete_holder': 'migration-m4-old',
        'delete_release': '6.9', 'delete_at': '2026-12-07T09:00:00+00:00', 'marker': 'm9', 'version_id': 'v9'}


def test_the_records_own_marker_over_an_upload_is_taken_off_before_the_settle(command):
    world = World(command, PAGES)
    _open(world, 'marked', marker='m9')
    world.histories['ws/k'] = _history(command, 'm9', True, ('v10', 'v9'), ('m9',))

    report = _run(command, world.store())

    assert world.events[-3:-1] == [('remove_marker', 'ws/k', 'm9'), ('settle', 'changed', OPEN_SK)]
    assert _settled(report, changed=1)


def test_a_record_that_cannot_be_told_is_left_open_and_the_run_refuses_naming_it(command):
    """Every other record settled first; this one named by its digest and version (no key) with the day the upload it
    may hide can be gone by (its delete's time plus the bucket's 7 noncurrent days)."""
    world = World(command, PAGES)
    _open(world)
    world.histories['ws/k'] = _history(command, 'm8', True, ('v10', 'v9'), ('m8',))

    report = _run(command, world.store())

    assert ('remove_marker', 'ws/k', 'm8') not in world.events
    assert [(row['state'], row['unresolved_at'], row['holder']) for row in world.settled] == [
        ('pending', NOW.isoformat(), 'migration-m4-old')]  # stamped once, still open as it was read
    assert (report['status'], report['reason'], _settled(report, unresolved=1)) == (
        'refused', 'settle_unresolved', True)
    assert report['unresolved_records'] == [{'record': 'x#v9', 'act_by': '2026-12-14T09:00:00+00:00'}]
    assert 'unresolved_records' in command.RUN_FIELDS


def test_a_record_once_unresolved_is_stamped_once_and_keeps_its_stamp_when_settled(command):
    """So a later not_current (its hidden upload aged out, or put back by hand) still says it was unresolved."""
    world = World(command, PAGES)
    _open(world, unresolved_at='2026-12-08T09:00:00+00:00')
    world.histories['ws/k'] = _history(command, 'm8', True, ('v10', 'v9'), ('m8',))

    _run(command, world.store())
    world.histories['ws/k'] = _history(command, 'v10', False, ('v10',), ())
    _run(command, world.store())

    assert [(row['state'], row['unresolved_at']) for row in world.settled] == [
        ('not_current', '2026-12-08T09:00:00+00:00')]


def test_an_open_records_deadline_is_none_when_its_time_does_not_read_as_one(command):
    row = {'sk': OPEN_SK, 'at': 'not a time'}
    assert command.unresolved_record(row) == {'record': 'x#v9', 'act_by': None}
    assert command.unresolved_record({'sk': OPEN_SK}) == {'record': 'x#v9', 'act_by': None}


def test_a_record_whose_delete_never_took_is_left_open_and_the_run_is_done(command):
    world = World(command, PAGES)
    _open(world)
    world.histories['ws/k'] = _history(command, 'v9', False, ('v9',), ())

    report = _run(command, world.store())

    assert (report['status'], _settled(report, still_current=1), world.settled) == ('ready', True, [])


def test_a_settle_refused_because_the_record_changed_since_it_was_read_is_not_counted(command):
    world = World(command, PAGES)
    _open(world)
    world.settles = False

    report = _run(command, world.store())

    assert (world.events[-2][:2], _settled(report)) == (('settle', 'not_current'), True)


def test_the_records_are_read_again_under_the_hold_and_one_opened_since_the_listing_is_left(command):
    """A record named its marker since the first read is judged as it is now; one opened since is the next run's."""
    world = World(command, PAGES)
    _open(world)
    world.reread = [{**world.pending[0], 'state': 'marked', 'marker': 'm9'},
                    {'pk': f'WS#{WS}', 'sk': 'MIGRATION#expired#processed#y#v1', 'state': 'pending'}]
    world.histories['ws/k'] = _history(command, 'm9', True, ('v10', 'v9'), ('m9',))

    report = _run(command, world.store())

    assert ('remove_marker', 'ws/k', 'm9') in world.events
    assert [row['sk'] for row in world.settled] == [OPEN_SK]
    assert _settled(report, changed=1)


def test_a_keys_history_past_the_page_cap_is_unresolved_never_guessed(command):
    world = World(command, PAGES)
    _open(world)

    def capped(*_args: Any) -> Any:
        raise command.expiry.MorePages

    report = _run(command, world.store(history=capped))

    assert (report['reason'], _settled(report, unresolved=1)) == ('settle_unresolved', True)
    assert [row['state'] for row in world.settled] == ['pending']  # its stamp only: never settled by a guess


def test_a_keys_listing_past_the_page_cap_settles_nothing_and_names_the_open_records(command):
    """Its own outcome (the versions listing fills before the walk's), each open record with its deadline."""
    world = World(command, PAGES)
    _open(world)

    def capped(*_args: Any) -> dict[str, str]:
        raise command.expiry.MorePages

    report = _run(command, world.store(key_names=capped))

    assert (report['status'], report['reason'], world.settled) == ('refused', 'settle_more_pages', [])
    assert report['open_records'] == [{'record': 'x#v9', 'act_by': '2026-12-14T09:00:00+00:00'}]
    assert 'open_records' in command.RUN_FIELDS
    assert [event[0] for event in world.events].count('take') == 2  # the two pages' holds only


def test_no_open_record_takes_no_hold_after_the_walk(command):
    world = World(command, PAGES)

    _run(command, world.store())

    assert world.events[-1] == ('release', HOLDER)
    assert [event[0] for event in world.events].count('take') == 2  # the two pages' holds only


@pytest.mark.parametrize(('held', 'erasure', 'reason'), [(True, False, 'migration_lock'),
                                                         (False, True, 'erasure_waiting')])
def test_the_lock_held_or_an_erasure_waiting_at_the_settle_stops_it_by_name_settling_nothing(command, held, erasure,
                                                                                          reason):
    world = World(command, [[('b', 'waiting')]])  # nothing due: the settle's is the run's only hold
    _open(world)
    world.lock_held, world.erasure = held, erasure

    report = _run(command, world.store())

    assert (report['status'], report['reason'], world.settled) == ('refused', reason, [])
    assert _settled(report)


def test_a_stopped_apply_settles_nothing(command):
    world = World(command, PAGES)
    _open(world)

    report = _run(command, world.store(), max_pages=1)

    assert (report['outcome'], _settled(report), world.settled) == ('more_pages', True, [])


@pytest.mark.parametrize('written', [True, False])
def test_an_applied_run_is_recorded_with_its_operator_and_a_dry_run_is_not(command, written):
    world = World(command, PAGES)
    world.run_written = written

    _run(command, world.store(), apply=False)
    report = _run(command, world.store())

    assert (len(world.runs), world.runs[0]['operator'], report['run_recorded']) == (1, OPERATOR, written)
    assert {'operator', 'processed', 'settled', 'pages'} <= set(command.RUN_FIELDS)


def test_the_earliest_waiting_date_over_pages_is_reported(command):
    """The earliest date wins whichever page holds it: it is on the first page here, a later one on the second."""
    later = datetime(2027, 1, 9, tzinfo=UTC)
    world = World(command, PAGES)

    def page(first: Any, ws: str, after: str | None, at: datetime) -> tuple[list[Any], str | None]:
        judged, last = first(ws, after, at)
        return judged + ([command.expiry.Judged('e', 'v', 'waiting', later)] if after else []), last

    report = _run(command, world.paged_store(page), apply=False)

    assert report['processed']['next_due'] == NOW.isoformat()


IMPORT: Final = 'voc-import-exp'
STAMP: Final = 'voc-source-uploaded'


def _on_moto(command) -> Any:
    """Each moto world (``copy_deployment``) with its versioned import bucket, the mark naming default, default
    active and the migration's key: ``(world, s3, store_for's store, the migration's key)``."""
    from types import SimpleNamespace

    import boto3

    from shared.test.migrate_scripts import OPERATOR_ARN, copy_deployment

    m2 = command.m2
    for world in copy_deployment(m2, ()):
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=IMPORT)
        s3.put_bucket_versioning(Bucket=IMPORT, VersioningConfiguration={'Status': 'Enabled'})
        world.workspaces.put_item(Item={'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': world.ws})
        world.workspaces.update_item(Key={'pk': f'WS#{world.ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                     ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':a': 'active'})
        kms = boto3.client('kms', region_name='us-east-1')
        cmk = kms.list_keys()['Keys'][0]['KeyId']
        key = m2.migration_key(world.workspaces, kms, cmk, world.ws, True)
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
        yield world, s3, command.store_for(aws, deployment, now=lambda: NOW), key


def _records(world) -> list[dict[str, Any]]:
    return [row for row in world.workspaces.scan()['Items']
            if str(row['sk']).startswith('MIGRATION#expired#processed#')]


def test_the_wired_store_expires_a_due_copy_in_moto_and_keeps_its_record(command):
    """``store_for`` on moto: the mark naming default, default active, the migration's key; the due copy under a
    delete marker (its version kept noncurrent), the waiting one kept, the record confirmed with who and why, the
    run recorded, the lock released."""
    for world, s3, store, _key in _on_moto(command):
        due, waiting = (f'ws/{world.ws}/processed/reviews_a/{name}.csv' for name in ('old', 'new'))
        s3.put_object(Bucket=IMPORT, Key=due, Body=b'x', Metadata={STAMP: '2026-09-01T10:30:00+00:00'})
        s3.put_object(Bucket=IMPORT, Key=waiting, Body=b'x', Metadata={STAMP: '2026-11-30T10:30:00+00:00'})

        report = _run(command, store)

        assert (report['status'], report['processed']['expired'], report['processed']['waiting']) == (
            'ready', 1, 1)
        listing = s3.list_object_versions(Bucket=IMPORT, Prefix=due)
        assert (len(listing.get('Versions', [])), len(listing.get('DeleteMarkers', []))) == (1, 1)
        assert 'Versions' in s3.list_object_versions(Bucket=IMPORT, Prefix=waiting)
        records = _records(world)
        assert [(row['pk'], row['state'], row['holder'], row['reason']) for row in records] == [
            (f'WS#{world.ws}', 'deleted', HOLDER, 'import_staging_retention_90_days')]
        assert 'operator' not in records[0]
        assert 'reviews_a' not in str(records)
        runs = [row for row in world.aggregates.scan()['Items'] if row['pk'] == 'MIGRATION#runs']
        assert [(run['holder'], run['step'], run['outcome'], bool(run['operator'])) for run in runs] == [
            (HOLDER, 'expire-processed', 'expired', True)]
        assert report['run_recorded'] is True
        assert command.migration_lock.holder(world.aggregates, NOW) is None  # released after the page


def _stopped_over_an_upload(command, world, s3, key: bytes, *, named: bool) -> str:
    """What a stop right after the delete leaves when an upload landed between the second HEAD and the delete: the
    version read, the upload, the marker over both, and the record open (``marked`` naming the marker, else
    ``pending``). The copy's key."""
    name = f'ws/{world.ws}/processed/reviews_a/old.csv'
    s3.put_object(Bucket=IMPORT, Key=name, Body=b'x', Metadata={STAMP: '2026-09-01T10:30:00+00:00'})
    head = s3.head_object(Bucket=IMPORT, Key=name)
    copy = command.expiry.judge(name, head, NOW)
    s3.put_object(Bucket=IMPORT, Key=name, Body=b'landed')
    marker = s3.delete_object(Bucket=IMPORT, Key=name)['VersionId']
    copy = dataclasses.replace(copy, marker=marker) if named else copy
    world.workspaces.put_item(Item=command.record_row(world.ws, key, copy, 'marked' if named else 'pending',
                                                      holder='migration-m4-old', release='6.9', at=NOW.isoformat()))
    return name


def _body(s3, name: str) -> bytes | None:
    try:
        return s3.get_object(Bucket=IMPORT, Key=name)['Body'].read()
    except s3.exceptions.NoSuchKey:
        return None


def test_a_stop_after_the_marker_never_leaves_an_upload_hidden(command):
    """The walk cannot see the key (its latest entry is the marker, which the listing leaves out); the settle reads its
    versions, takes the record's own marker off, and the upload stands again: the record ``changed``."""
    for world, s3, store, key in _on_moto(command):
        name = _stopped_over_an_upload(command, world, s3, key, named=True)

        report = _run(command, store)

        assert (report['status'], _settled(report, changed=1), _body(s3, name)) == ('ready', True, b'landed')
        assert [(row['state'], row['holder'], row['delete_holder']) for row in _records(world)] == [
            ('changed', HOLDER, 'migration-m4-old')]
        assert command.migration_lock.holder(world.aggregates, NOW) is None


def test_a_marker_the_record_does_not_name_is_left_with_the_record_open(command):
    """A stop before the record named its marker: whose marker hides the upload cannot be told, so nothing is
    guessed: the marker stays, the record stays ``pending``, and the run refuses ``settle_unresolved`` naming it."""
    for world, s3, store, key in _on_moto(command):
        name = _stopped_over_an_upload(command, world, s3, key, named=False)

        report = _run(command, store)

        assert (report['status'], report['reason'], _settled(report, unresolved=1), _body(s3, name)) == (
            'refused', 'settle_unresolved', True, None)
        assert [(row['state'], row['unresolved_at']) for row in _records(world)] == [('pending', NOW.isoformat())]
        assert [entry['record'] for entry in report['unresolved_records']] == [
            str(_records(world)[0]['sk']).removeprefix('MIGRATION#expired#processed#')]


def test_a_settle_is_written_only_over_the_record_as_it_was_read(command):
    """A write made since the read stands: a walk's delete under the same record, or the marker named since."""
    for world, _s3, _store, _key in _on_moto(command):
        pk = f'WS#{world.ws}'
        read = {'pk': pk, 'sk': OPEN_SK, 'state': 'pending', 'holder': 'migration-m4-first'}
        settled = {**read, 'state': 'not_current', 'holder': HOLDER}

        def stored(table: Any = world.workspaces, pk: str = pk) -> tuple[str, str]:
            row = table.get_item(Key={'pk': pk, 'sk': OPEN_SK})['Item']
            return row['state'], row['holder']

        world.workspaces.put_item(Item={**read, 'state': 'deleted'})
        assert (command.settle_record(world.workspaces, settled, read), stored()) == (
            False, ('deleted', 'migration-m4-first'))
        world.workspaces.put_item(Item={**read, 'state': 'marked', 'marker': 'm9'})
        assert (command.settle_record(world.workspaces, settled, read), stored()) == (
            False, ('marked', 'migration-m4-first'))
        world.workspaces.put_item(Item={**read, 'marker': 'm9'})  # the same state, a marker named since
        assert (command.settle_record(world.workspaces, settled, read), stored()) == (
            False, ('pending', 'migration-m4-first'))
        marked = {**read, 'state': 'marked', 'marker': 'm9'}
        world.workspaces.put_item(Item={**marked, 'marker': 'm8'})  # the same state, another marker
        assert (command.settle_record(world.workspaces, {**settled, 'marker': 'm9'}, marked), stored()) == (
            False, ('marked', 'migration-m4-first'))
        world.workspaces.put_item(Item=marked)
        assert (command.settle_record(world.workspaces, {**settled, 'marker': 'm9'}, marked), stored()) == (
            True, ('not_current', HOLDER))


def test_its_holders_are_the_migrations_m4_ones(command):
    expected = f'{command.migration_lock.MIGRATION_HOLDER_PREFIX}m4-'
    assert expected == command.HOLDER_PREFIX

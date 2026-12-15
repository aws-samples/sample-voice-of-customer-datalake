"""(7.603.00, voc-lead's ruling of 12-15 01:04) delta-gone's object half (scripts/workspaces/migration_objects_gone.py,
migrate_copy.py ``_walk_objects_gone``): a copy in default of a prefix walk's object whose source is gone from the
deployment since (an erasure that missed it, a delete marker over it) stops M3 named by family and source key, never
deleted; a source still there is never named; a processed copy its source's date says is due is the expiry runner's,
a note. The merge's listing jumps past what was never copied and is capped. Against moto's buckets through the real
step, and the merge on fake pages."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any, Final

import pytest

from shared.gone_labels import ERASED, NO_TOMBSTONE
from shared.test import test_migrate_copy_s3_prefixes as prefixes
from shared.test.delta_world import delta_tables
from shared.test.migrate_scripts import (
    answered,
    copy_deployment,
    loaded_script,
    object_written,
    run_copy_step,
    written,
)

HOLDER: Final = 'migration-m3-gone123'
FREEZE: Final = '2026-12-08T09:00:00+00:00'
RAW_ONE: Final = 'raw/web/2026/01/01/f1/0123456789abcdef.json'
RAW_TWO: Final = 'raw/web/2026/01/02/f1/fedcba9876543210.json'
SILVER: Final = 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'
LEFT_BEHIND: Final = 'raw/s3_import/reviews_a/original.csv'


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', prefixes._SCRIPT, (*prefixes.MODULES, 'migration_objects_gone'))


@pytest.fixture
def world(script) -> Iterator[SimpleNamespace]:
    yield from gone_world(script)


def gone_world(script) -> Iterator[SimpleNamespace]:
    """M2's three prefix walks done over two raw objects, a silver one, an import page and a processed file (an S3
    import original left behind); then the delta pass's store."""
    import boto3

    for found in copy_deployment(script, (), tables=delta_tables(script)):
        s3 = boto3.client('s3', region_name='us-east-1')
        for bucket in (prefixes.RAW, prefixes.IMPORT):
            s3.create_bucket(Bucket=bucket)
            s3.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={'Status': 'Enabled'})
        for key in (RAW_ONE, RAW_TWO, SILVER, LEFT_BEHIND, prefixes.PAGE):
            s3.put_object(Bucket=prefixes.RAW, Key=key, Body=b'{"x": 1}', ContentType='application/json')
        s3.put_object(Bucket=prefixes.IMPORT, Key=prefixes.PROCESSED, Body=b'id,text\n1,good\n', ContentType='text/csv')
        store = prefixes._wired(script, found.store, s3)
        for step in ('objects', 'memory-imports', 'import-processed'):
            assert run_copy_step(script, step, store, HOLDER).get('status') == 'ready', step
        yield SimpleNamespace(ws=found.ws, s3=s3, store=dataclasses.replace(store, delta=FREEZE), tables=found.tables,
                              workspaces=found.workspaces, aggregates=found.aggregates)


def _erase(world: Any, bucket: str, key: str) -> None:
    """Every version of ``key`` deleted (an erasure's own delete)."""
    for version in world.s3.list_object_versions(Bucket=bucket, Prefix=key).get('Versions', []):
        world.s3.delete_object(Bucket=bucket, Key=key, VersionId=version['VersionId'])


def _gone(script, world: Any, **options: Any) -> dict[str, Any]:
    return run_copy_step(script, 'delta-gone', world.store, HOLDER, **options)


def test_with_every_source_there_nothing_is_named(script, world):
    report = _gone(script, world)

    assert (report.get('status'), report.get('outcome')) == ('ready', 'checked')
    assert not {'objects_gone', 'objects_gone_named', 'objects_expired'} & set(report)


def test_an_erased_source_and_one_under_a_delete_marker_stop_m3_named_and_their_copies_kept(script, world):
    _erase(world, prefixes.RAW, RAW_ONE)
    world.s3.delete_object(Bucket=prefixes.RAW, Key=RAW_TWO)   # a delete marker: a retention sweep's kind

    report = _gone(script, world)

    assert (report.get('status'), report.get('reason')) == ('refused', 'delta_source_gone')
    assert report.get('objects_gone') == {'raw': 2}
    assert report.get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': NO_TOMBSTONE}, {'family': 'raw', 'key': RAW_TWO, 'kind': NO_TOMBSTONE}]
    for key in (RAW_ONE, RAW_TWO):   # never deleted
        assert object_written(world.s3, prefixes.RAW, f'ws/{world.ws}/{key}')['ContentLength'] > 0


def test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone(script, world):
    """The deployment's tombstone of the Silver version's item (shared/gone_labels.py): read through the store."""
    _erase(world, prefixes.RAW, SILVER)
    _erase(world, prefixes.RAW, RAW_TWO)
    world.aggregates.put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase',   # after the copy
                                    'deleted_at': (datetime.now(UTC) + timedelta(hours=1)).isoformat()})

    report = _gone(script, world)

    assert report.get('objects_gone_named') == [{'family': 'raw', 'key': RAW_TWO, 'kind': NO_TOMBSTONE},
                                                {'family': 'silver', 'key': SILVER, 'kind': ERASED}]


@pytest.mark.parametrize(('started_at', 'kind'), [('2099-01-01T00:00:00+00:00', ERASED),
                                                  ('2000-01-01T00:00:00+00:00', NO_TOMBSTONE)],
                         ids=['run-after-the-copy', 'run-before-the-copy'])
def test_a_whole_source_erasure_names_a_raw_source_erased_only_when_it_ran_after_the_copy(script, world, started_at,
                                                                                          kind):
    """The run row read from voc-aggregates, the copy's first version from S3: both through the store."""
    _erase(world, prefixes.RAW, RAW_ONE)
    world.aggregates.put_item(Item={'pk': 'AUDIT#retention', 'sk': f'{started_at}#r1', 'mode': 'erase',
                                    'field': 'source', 'source': 'web', 'status': 'completed',
                                    'started_at': started_at})

    assert _gone(script, world).get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': kind}]


def test_a_copys_versions_are_its_own_keys_versions_and_markers_across_pages(script, world):
    """Default's copy of the raw source key, written twice and deleted once, beside a key sharing its prefix."""
    copy = f'ws/{world.ws}/{RAW_ONE}'
    world.s3.put_object(Bucket=prefixes.RAW, Key=copy, Body=b'{"x": 2}')
    world.s3.delete_object(Bucket=prefixes.RAW, Key=copy)
    world.s3.put_object(Bucket=prefixes.RAW, Key=f'{copy}.other', Body=b'x')

    found = script.copy_versions(world.s3, prefixes.RAW, world.ws, RAW_ONE)

    assert {entry['Key'] for entry in found} == {copy}
    assert len(found) == 3   # M2's version, the second and the delete marker
    assert script.copy_versions(world.s3, prefixes.RAW, world.ws, 'processed/x.csv') == []   # no raw or Silver key


def test_a_label_read_that_fails_names_every_key_gone_no_tombstone_and_says_so(script, world):
    """The stop is still answered by name, never a crash; nothing reads as erased."""
    from botocore.exceptions import ClientError

    _erase(world, prefixes.RAW, SILVER)
    world.aggregates.put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase'})

    def throttled(_labels: Any) -> Any:
        raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'BatchGetItem')

    world.store = dataclasses.replace(world.store, gone_erased=throttled)
    report = answered(lambda: _gone(script, world), ClientError, 'a label read that fails')

    assert (report.get('reason'), report.get('objects_gone_labels'), report.get('objects_gone_labels_fault')) == (
        'delta_source_gone', 'unread', 'aws:ThrottlingException')
    assert report.get('objects_gone_named') == [{'family': 'silver', 'key': SILVER, 'kind': NO_TOMBSTONE}]


@pytest.mark.parametrize(('broken', 'fault'), [('too-many-runs', 'too_many_runs'), ('gone_erased', 'not_wired'),
                                               ('source_erasure_runs', 'not_wired'), ('copy_versions', 'not_wired'),
                                               ('tombstones-unread', 'tombstones_unread'), ('connection', 'aws')],
                         ids=['too-many-runs', 'unwired-tombstones', 'unwired-runs', 'unwired-versions',
                              'tombstones-unread', 'connection'])
def test_a_label_read_past_the_runs_cap_or_unwired_is_said_unread_by_name_never_erased(script, world, broken, fault):
    """Each read unwired refuses (never read as nothing erased); a run row makes the versions read asked for."""
    from botocore.exceptions import EndpointConnectionError

    from shared.gone_labels import SourceRunsTooMany, TombstonesUnreadable

    _erase(world, prefixes.RAW, RAW_ONE)
    world.aggregates.put_item(Item={'pk': 'AUDIT#retention', 'sk': '2099-01-01#r1', 'mode': 'erase', 'field': 'source',
                                    'source': 'web', 'status': 'completed', 'started_at': '2099-01-01T00:00:00Z'})

    def raising(error: Exception) -> Any:
        def read(*_args: Any) -> Any:
            raise error
        return read

    faulty = {'too-many-runs': ('source_erasure_runs', SourceRunsTooMany('AUDIT#retention')),
              'tombstones-unread': ('gone_erased', TombstonesUnreadable('1 key unread')),
              'connection': ('gone_erased', EndpointConnectionError(endpoint_url='https://dynamodb'))}
    unwired = {field.name: field.default for field in dataclasses.fields(script.Store)}
    world.store = dataclasses.replace(world.store, **(
        {faulty[broken][0]: raising(faulty[broken][1])} if broken in faulty else {broken: unwired[broken]}))
    report = answered(lambda: _gone(script, world), (Exception,), 'a label read that fails')

    assert (report.get('objects_gone_labels'), report.get('objects_gone_labels_fault')) == ('unread', fault)
    assert report.get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': NO_TOMBSTONE}]


@pytest.mark.parametrize(('bucket', 'key', 'family'), [(prefixes.RAW, SILVER, 'silver'),
                                                        (prefixes.RAW, prefixes.PAGE, 'memory-imports'),
                                                        (prefixes.IMPORT, prefixes.PROCESSED, 'processed')])
def test_each_prefix_walks_gone_source_is_named_by_its_family(script, world, bucket, key, family):
    _erase(world, bucket, key)

    report = _gone(script, world)

    assert report.get('objects_gone_named') == [{'family': family, 'key': key, 'kind': NO_TOMBSTONE}]


def test_a_processed_copy_its_sources_date_says_is_due_is_the_expiry_runners_a_note(script, world):
    _erase(world, prefixes.IMPORT, prefixes.PROCESSED)
    clock = script.m1.utc_now() + timedelta(days=95)

    report = _gone(script, world, now=lambda: clock)

    assert (report.get('status'), report.get('outcome')) == ('ready', 'checked')
    assert report.get('objects_expired') == {'processed': 1}
    assert 'objects_gone' not in report


def test_a_refused_walk_is_judged_again_once_the_source_is_back(script, world):
    body = world.s3.get_object(Bucket=prefixes.RAW, Key=RAW_ONE)['Body'].read()
    _erase(world, prefixes.RAW, RAW_ONE)
    assert _gone(script, world).get('reason') == 'delta_source_gone'
    world.s3.put_object(Bucket=prefixes.RAW, Key=RAW_ONE, Body=body, ContentType='application/json')

    assert _gone(script, world).get('outcome') == 'checked'


def test_the_walk_resumes_page_by_page_and_its_records_name_every_key(script, world):
    """One copy a page and one page a run: the raw walk stops at the cap after its first page, resumes, and names
    the source gone on its second page."""
    _erase(world, prefixes.RAW, RAW_TWO)
    copies = world.store.bucket_page
    world.store = dataclasses.replace(world.store, bucket_page=lambda bucket, prefix, after: (
        script.objects.listing_page(world.s3, bucket, prefix, after, limit=1)
        if prefix.startswith(f'ws/{world.ws}/') else copies(bucket, prefix, after)))
    raw = script.objects_gone_key(world.ws, 'raw', FREEZE)
    reports: list[dict[str, Any]] = []
    states: list[tuple[int, bool]] = []
    for _run in range(200):   # every table's walk, then each copy alone
        reports.append(_gone(script, world, max_pages=1))
        row = world.store.checkpoint(raw) or {}
        states.append((int(row.get('pages', 0)), bool(row.get('done'))))
        if reports[-1].get('outcome') != 'more_pages':
            break

    assert (1, False) in states   # stopped at the cap between the raw walk's two pages
    assert reports[-1].get('reason') == 'delta_source_gone'
    assert reports[-1].get('objects_gone_named') == [{'family': 'raw', 'key': RAW_TWO, 'kind': NO_TOMBSTONE}]
    assert script.objects_gone_keys(world.store, world.ws, 'raw') == [RAW_TWO]


def test_a_second_refused_walk_counts_and_names_each_gone_source_once(script, world):
    _erase(world, prefixes.RAW, RAW_ONE)
    _gone(script, world)

    again = _gone(script, world)

    assert again.get('objects_gone') == {'raw': 1}
    assert again.get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': NO_TOMBSTONE}]


def test_a_gone_source_outside_the_processed_walk_asks_no_head(script, world):
    _erase(world, prefixes.RAW, RAW_ONE)
    heads: list[str] = []
    store = world.store
    world.store = dataclasses.replace(store, bucket_head=lambda bucket, key: heads.append(key) or store.bucket_head(
        bucket, key))

    assert _gone(script, world).get('objects_gone') == {'raw': 1}
    assert heads == []


def test_the_engineering_walk_names_a_gone_source_through_the_real_step(script, world):
    """The engineering bucket's ``ws/default/…`` copied to ``ws/{d}/…``: an erased source's copy named by its key."""
    world.s3.create_bucket(Bucket='eng-bucket-gone')
    world.s3.put_bucket_versioning(Bucket='eng-bucket-gone', VersioningConfiguration={'Status': 'Enabled'})
    world.s3.put_object(Bucket='eng-bucket-gone', Key='ws/default/runs/r1/kept.json', Body=b'{}')
    for key in ('runs/r1/kept.json', 'runs/r1/erased.json'):
        world.s3.put_object(Bucket='eng-bucket-gone', Key=f'ws/{world.ws}/{key}', Body=b'{}')
    world.store = dataclasses.replace(world.store, engineering_bucket=lambda: 'eng-bucket-gone')

    report = _gone(script, world)

    assert report.get('objects_gone_named') == [{'family': 'engineering', 'key': 'ws/default/runs/r1/erased.json', 'kind': NO_TOMBSTONE}]


def test_a_walk_is_judged_though_m2_left_no_checkpoint_of_its_step(script, world):
    """M2 stopped before its objects step (the delta then copied them): the copies are judged all the same."""
    world.workspaces.delete_item(Key={'pk': f'WS#{world.ws}', 'sk': 'MIGRATION#raw-bucket#objects'})
    _erase(world, prefixes.RAW, RAW_ONE)

    assert _gone(script, world).get('objects_gone') == {'raw': 1}


def test_an_object_stop_says_apart_the_table_families_the_policy_applies(script, world):
    """A conversation gone (its copy is deleted by the apply) beside an erased object: the stop is the object's."""
    world.tables['voc-conversations'].put_item(Item={
        'pk': f'WS#{world.ws}#USER#u1', 'sk': 'CONV#c1', 'text': 'kept', 'migrated_from': {'pk': 'USER#u1',
                                                                                         'sk': 'CONV#c1'},
        'migrated_at': '2026-12-01T00:00:00+00:00'})
    _erase(world, prefixes.RAW, RAW_ONE)

    report = _gone(script, world)

    assert (report.get('reason'), report.get('gone')) == ('delta_source_gone', {})
    assert list(report.get('gone_to_apply') or {}) == ['conversations']
    assert report.get('objects_gone') == {'raw': 1}


def test_a_processed_copy_gone_between_its_listing_and_its_head_is_neither_named_nor_noted(script, world):
    _erase(world, prefixes.IMPORT, prefixes.PROCESSED)
    world.store = dataclasses.replace(world.store, bucket_head=lambda _bucket, _key: None)

    report = _gone(script, world)

    assert report.get('outcome') == 'checked'
    assert not {'objects_gone', 'objects_expired'} & set(report)


def test_an_unwired_head_refuses_and_names_or_notes_nothing(script, world):
    _erase(world, prefixes.IMPORT, prefixes.PROCESSED)
    unwired = next(field.default for field in dataclasses.fields(script.Store) if field.name == 'bucket_head')
    world.store = dataclasses.replace(world.store, bucket_head=unwired)

    report = _gone(script, world)

    assert (report.get('status'), report.get('reason')) == ('refused', 'object_head_not_wired')
    assert not {'objects_gone', 'objects_expired'} & set(report)


@pytest.mark.parametrize('reader', ['raw_bucket_name', 'import_bucket_name'])
def test_a_store_naming_no_raw_or_import_bucket_refuses_by_name(script, world, reader):
    world.store = dataclasses.replace(world.store, **{reader: lambda: ''})

    assert _gone(script, world).get('reason') == 'objects_bucket_missing'


def test_a_record_part_an_earlier_longer_walk_left_is_never_read(script, world):
    """A page walked again with fewer gone sources: its earlier walk's later part stays, unread."""
    _erase(world, prefixes.RAW, RAW_ONE)
    _gone(script, world)
    key = script.objects_gone_key(world.ws, 'raw', FREEZE)
    stale = script.objects_gone_records(key, 1, [f'raw/old/{number}' for number in range(script.GONE_PART + 1)])[1]
    world.store.put_checkpoint(written(world.store.checkpoint(key), key), [stale])

    assert script.objects_gone_keys(world.store, world.ws, 'raw') == [RAW_ONE]


def test_a_record_of_a_page_past_the_walks_count_is_never_read(script, world):
    """A walk again under way (its count back at one page) beside its earlier walk's second page's record."""
    _erase(world, prefixes.RAW, RAW_ONE)
    _gone(script, world)
    key = script.objects_gone_key(world.ws, 'raw', FREEZE)
    world.store.put_checkpoint(written(world.store.checkpoint(key), key), script.objects_gone_records(key, 2, ['raw/old/1']))

    assert script.objects_gone_keys(world.store, world.ws, 'raw') == [RAW_ONE]


def test_a_stopped_reset_after_an_object_stop_keeps_the_families_the_apply_waits_on(script, world):
    from botocore.exceptions import ClientError

    world.tables['voc-conversations'].put_item(Item={
        'pk': f'WS#{world.ws}#USER#u1', 'sk': 'CONV#c1', 'text': 'kept', 'migrated_from': {'pk': 'USER#u1',
                                                                                         'sk': 'CONV#c1'},
        'migrated_at': '2026-12-01T00:00:00+00:00'})
    _erase(world, prefixes.RAW, RAW_ONE)
    store = world.store

    def put_checkpoint(row: Any, records: Any) -> Any:
        if row.get('done') is False and 'cursor' not in row and row.get('read') == 0:   # the reset's writes
            raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'PutItem')
        return store.put_checkpoint(row, records)

    world.store = dataclasses.replace(store, put_checkpoint=put_checkpoint)
    report = _gone(script, world)

    assert (report.get('status'), report.get('judged')) == ('error', 'delta_source_gone')
    assert list(report.get('gone_to_apply') or {}) == ['conversations']


def test_the_run_record_keeps_the_object_stops_counts_never_a_key(script, world):
    _erase(world, prefixes.RAW, RAW_ONE)

    report = _gone(script, world)
    row = script.run_record('migration-m3-gone123', report, '7.603.0', '2026-12-08T09:30:00+00:00')

    assert row.get('objects_gone') == {'raw': 1}
    assert RAW_ONE not in str(row)


def test_the_apply_keeps_the_expired_note(script, world):
    """A gone conversation the apply deletes, beside a processed copy due for the expiry runner: the note stays."""
    world.tables['voc-conversations'].put_item(Item={
        'pk': f'WS#{world.ws}#USER#u1', 'sk': 'CONV#c1', 'text': 'kept', 'migrated_from': {'pk': 'USER#u1',
                                                                                         'sk': 'CONV#c1'},
        'migrated_at': '2026-12-01T00:00:00+00:00'})
    _erase(world, prefixes.IMPORT, prefixes.PROCESSED)
    clock = script.m1.utc_now() + timedelta(days=95)

    report = _gone(script, world, now=lambda: clock)

    assert report.get('status') == 'ready'
    assert report.get('objects_expired') == {'processed': 1}


def test_a_source_listing_that_never_reaches_its_copy_stops_the_step_by_name(script, world):
    copies = world.store.bucket_page
    world.store = dataclasses.replace(world.store, bucket_page=lambda bucket, prefix, after: (
        copies(bucket, prefix, after) if prefix.startswith(f'ws/{world.ws}/') else ([], 'raw/')))

    report = answered(lambda: _gone(script, world), script.objects_gone.SourceWalkTooLong, 'the walk too long')

    assert (report.get('status'), report.get('reason'), report.get('family')) == (
        'refused', 'objects_gone_walk_too_long', 'raw')


def test_more_gone_keys_than_a_report_names_are_all_in_the_records(script, world):
    for number in range(script.GONE_NAMED + 5):
        world.s3.put_object(Bucket=prefixes.RAW, Key=f'ws/{world.ws}/raw/extra/{number:04}.json', Body=b'x')

    report = _gone(script, world)

    assert report.get('objects_gone') == {'raw': script.GONE_NAMED + 5}
    assert len(report.get('objects_gone_named') or ()) == script.GONE_NAMED
    every = script.objects_gone_keys(world.store, world.ws, 'raw')
    assert every == [f'raw/extra/{number:04}.json' for number in range(script.GONE_NAMED + 5)]


# ── the merge, on fake pages ─────────────────────────────────────────────────

def _listing(keys: list[str], limit: int, calls: list[str | None]):
    def page(after: str | None):
        calls.append(after)
        later = [key for key in sorted(keys) if after is None or key > after]
        shown = later[:limit]
        return [SimpleNamespace(key=key) for key in shown], (shown[-1] if len(later) > limit else None)
    return page


@pytest.fixture(scope='module')
def gone(script):
    return script.objects_gone


def test_present_and_absent_sources_are_told_apart_across_pages(gone):
    calls: list[str | None] = []
    page = _listing(['raw/a', 'raw/b', 'raw/d', 'raw/e'], 2, calls)

    assert gone.sources_present(['raw/a', 'raw/c', 'raw/e'], page, 'raw') == {'raw/a', 'raw/e'}


def test_a_range_never_copied_is_jumped_not_listed_through(gone):
    """Ten thousand S3 import originals between two copies' sources: listed past in one jump."""
    originals = [f'raw/s3_import/{number:05}' for number in range(10_000)]
    calls: list[str | None] = []
    page = _listing(['raw/a', *originals, 'raw/zz'], 1000, calls)

    assert gone.sources_present(['raw/a', 'raw/zz'], page, 'raw') == {'raw/a', 'raw/zz'}
    assert len(calls) <= 3


def test_a_source_listing_past_its_cap_stops_by_name(gone):
    """Fifty sources between two copies' that no jump skips (each shares all of the next one's key but its end)."""
    calls: list[str | None] = []
    page = _listing(['raw/a', *(f'raw/a{number:04}' for number in range(50)), 'raw/b'], 1, calls)

    with pytest.raises(gone.SourceWalkTooLong) as stopped:
        gone.sources_present(['raw/a', 'raw/b'], page, 'raw', max_pages=10)
    assert stopped.value.family == 'raw'
    assert len(calls) == 10


def test_the_last_copy_matched_on_the_capped_page_is_no_stop(gone):
    """The tenth page matches the last source wanted while more follow: every source there, nothing raised."""
    calls: list[str | None] = []
    keys = ['raw/a', *(f'raw/a{number:04}' for number in range(8)), 'raw/b', 'raw/c']
    page = _listing(keys, 1, calls)

    found = answered(lambda: gone.sources_present(['raw/a', 'raw/b'], page, 'raw', max_pages=10),
                     gone.SourceWalkTooLong, 'the capped page that matched the last source wanted')
    assert found == {'raw/a', 'raw/b'}
    assert len(calls) == 10


def test_a_copy_key_maps_back_to_its_source_and_one_outside_is_refused(gone):
    raw = next(walk for walk in gone.WALKS if walk.family == 'raw')
    engineering = next(walk for walk in gone.WALKS if walk.family == 'engineering')

    assert raw.source_of('ws_d', 'ws/ws_d/raw/x/1.json') == 'raw/x/1.json'
    assert engineering.source_of('ws_d', 'ws/ws_d/runs/r1.json') == 'ws/default/runs/r1.json'
    with pytest.raises(ValueError, match='outside'):
        raw.source_of('ws_d', 'ws/ws_d/silver/x.json')


def test_every_prefix_walk_names_its_object_step(script):
    """Every prefix M2's object walks copy is judged, and nothing else: a prefix a walk gains is never left out."""
    objects = script.objects
    copied = {*objects.COPY_PREFIXES, *objects.MEMORY_IMPORTS_PREFIXES, *objects.PROCESSED_PREFIXES,
              script.ENGINEERING_FAMILY}
    assert {walk.family for walk in script.objects_gone.WALKS} == copied

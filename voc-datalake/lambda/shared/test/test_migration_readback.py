"""(7.603.00, voc-lead's ruling A of 12-15) M3's verify reads every copied object back (scripts/workspaces/
migration_readback.py ``verify_objects``): after the delta's object walks, run for real on moto, every copy's bytes,
headers and tags digest to what the walk recorded; one byte, one tag, a copy gone or one more refuses by family and
count, never a key; a lost hold stops and the read resumes at its next page, never reading a page twice or past it; a
processed copy due for the expiry runner whose source its rule removed is no copy more."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from datetime import timedelta
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from botocore.exceptions import ClientError

from shared.test import test_migrate_copy_s3_prefixes as prefixes
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    answered,
    loaded_script,
    object_written,
    run_copy_step,
    written,
)
from shared.test.repo_paths import repo_root
from shared.test.test_migration_objects_gone import HOLDER, RAW_ONE, RAW_TWO, gone_world

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_readback.py'
STEPS = ('objects', 'memory-imports', 'import-processed')


@pytest.fixture(scope='module')
def readback() -> Iterator[ModuleType]:
    yield from loaded_script('migration_readback', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_readback',
                                                             'migration_verify', 'migration_routes',
                                                             'migration_objects_gone'))


def _delta_world(readback: ModuleType) -> Iterator[SimpleNamespace]:
    for world in gone_world(readback.m2):
        for step in STEPS:
            assert run_copy_step(readback.m2, step, world.store, HOLDER).get('status') == 'ready', step
        yield world


@pytest.fixture
def world(readback):
    yield from _delta_world(readback)


def _now(readback: ModuleType, days: int = 0) -> str:
    return (readback.m2.m1.utc_now() + timedelta(days=days)).isoformat()


def _verify(readback: ModuleType, world: Any, renew: Any = lambda: True, **options: Any) -> dict[str, Any]:
    return readback.verify_objects(world.store, world.ws, renew, at=options.get('at') or _now(readback))


def _copy(world: Any, key: str) -> str:
    return f'ws/{world.ws}/{key}'


def test_every_copy_reads_back_as_the_delta_recorded_it(readback, world):
    assert _verify(readback, world) == {'status': 'ready', 'summary': {'objects_verified': 5, 'walks_verified': 4}}


def test_one_byte_changed_in_a_copy_refuses_by_family_never_by_key(readback, world):
    held = object_written(world.s3, prefixes.RAW, _copy(world, RAW_ONE))
    world.s3.put_object(Bucket=prefixes.RAW, Key=_copy(world, RAW_ONE), Body=b'{"x": 2}',
                        ContentType=held['ContentType'])

    answer = _verify(readback, world)

    assert answer == {'status': 'refused', 'reason': 'objects_differ', 'differences': [
        {'table': 'raw-bucket', 'family': 'raw', 'missing': 1, 'extra': 1}]}
    assert RAW_ONE not in str(answer)


def test_a_tag_changed_on_a_copy_refuses(readback, world):
    world.s3.put_object_tagging(Bucket=prefixes.RAW, Key=_copy(world, prefixes.PAGE),
                                Tagging={'TagSet': [{'Key': 'voc-hand', 'Value': 'edit'}]})

    assert _verify(readback, world).get('differences') == [
        {'table': 'raw-bucket', 'family': 'memory-imports', 'missing': 1, 'extra': 1}]


def test_a_copy_gone_and_one_more_each_count(readback, world):
    world.s3.delete_object(Bucket=prefixes.RAW, Key=_copy(world, RAW_TWO))
    world.s3.put_object(Bucket=prefixes.RAW, Key=_copy(world, 'silver/web/f1/extra.json'), Body=b'{}')

    assert _verify(readback, world).get('differences') == [
        {'table': 'raw-bucket', 'family': 'raw', 'missing': 1, 'extra': 0},
        {'table': 'raw-bucket', 'family': 'silver', 'missing': 0, 'extra': 1}]


def _one_copy_a_page(readback: ModuleType, world: Any) -> list[str]:
    """Every listing page of default's copies one key long; the keys read, in order."""
    pages = world.store.bucket_page
    reads: list[str] = []
    read = world.store.read_back_object

    def reading(bucket: str, key: str) -> Any:
        reads.append(key)
        return read(bucket, key)

    world.store = dataclasses.replace(world.store, read_back_object=reading, bucket_page=lambda bucket, prefix, after: (
        readback.objects.listing_page(world.s3, bucket, prefix, after, limit=1)
        if prefix.startswith(f'ws/{world.ws}/') else pages(bucket, prefix, after)))
    return reads


def test_a_lost_hold_stops_and_the_read_resumes_at_its_next_page_reading_none_twice(readback, world):
    reads = _one_copy_a_page(readback, world)
    calls: list[int] = []

    def renew_twice() -> bool:   # the first page's two renewals, then lost
        calls.append(1)
        return len(calls) <= 2

    assert _verify(readback, world, renew_twice) == {'status': 'refused', 'reason': 'lock_lost'}
    assert reads == [_copy(world, RAW_ONE)]   # one page, never past it

    assert _verify(readback, world).get('status') == 'ready'
    assert len(reads) == len(set(reads)) == 5   # the rest once each, the first page never again


def test_a_hold_lost_before_a_pages_record_writes_nothing_of_it(readback, world):
    _one_copy_a_page(readback, world)
    calls: list[int] = []
    answer = _verify(readback, world, lambda: (calls.append(1), len(calls) <= 1)[1])
    assert answer.get('reason') == 'lock_lost'

    row = world.store.checkpoint(readback.readback_key(world.ws, 'raw', world.store.delta))
    assert row is None


def test_a_page_ends_once_its_bytes_reach_the_cap(readback):
    listed = [readback.objects.Listed(f'ws/d/raw/{number}', readback.PAGE_BYTES // 2, '') for number in range(5)]

    page, cursor = readback._page_of(listed, 'ws/d/raw/9')

    assert ([entry.key for entry in page], cursor) == (['ws/d/raw/0', 'ws/d/raw/1'], 'ws/d/raw/1')
    assert readback._page_of(listed[:1], None) == (listed[:1], None)


def _expired_processed_source(readback: ModuleType, world: Any) -> None:
    """The processed source removed by its bucket's rule, then a later freeze's delta, which no longer lists it."""
    for version in world.s3.list_object_versions(Bucket=prefixes.IMPORT, Prefix=prefixes.PROCESSED)['Versions']:
        world.s3.delete_object(Bucket=prefixes.IMPORT, Key=prefixes.PROCESSED, VersionId=version['VersionId'])
    world.store = dataclasses.replace(world.store, delta='frz-later')
    for step in STEPS:
        run_copy_step(readback.m2, step, world.store, HOLDER)


def test_a_processed_copy_due_whose_source_its_rule_removed_is_no_copy_more(readback, world):
    _expired_processed_source(readback, world)

    assert (_verify(readback, world, at=_now(readback, 95)).get('summary') or {}).get('objects_verified') == 4


def test_a_processed_copy_not_yet_due_whose_source_is_gone_is_one_more(readback, world):
    _expired_processed_source(readback, world)

    assert _verify(readback, world).get('differences') == [
        {'table': 'import-bucket', 'family': 'processed', 'missing': 0, 'extra': 1}]


def test_a_processed_copy_due_whose_source_stands_is_matched(readback, world):
    assert (_verify(readback, world, at=_now(readback, 95)).get('summary') or {}).get('objects_verified') == 5


def test_a_copy_gone_before_its_read_is_none_and_counts_missing(readback, world):
    """A recorded copy listed, then deleted before its read: not held, so its recorded digest is missing."""
    assert readback.objects.read_back_copy(world.s3, prefixes.RAW, _copy(world, 'raw/never/there.json')) is None
    read = world.store.read_back_object

    def deleted_first(bucket: str, key: str) -> Any:
        if key == _copy(world, RAW_ONE):
            world.s3.delete_object(Bucket=bucket, Key=key)
        return read(bucket, key)

    world.store = dataclasses.replace(world.store, read_back_object=deleted_first)

    assert _verify(readback, world).get('differences') == [
        {'table': 'raw-bucket', 'family': 'raw', 'missing': 1, 'extra': 0}]


def test_a_copy_gone_between_its_get_and_its_tags_read_counts_missing(readback, world):
    """The import bucket's own rules may expire a copy mid-read: gone by its tags read is gone, never an error."""
    s3 = world.s3

    class GoneBeforeTags:
        def __getattr__(self, name: str) -> Any:
            return getattr(s3, name)

        def get_object_tagging(self, **request: Any) -> Any:
            if request['Key'] == _copy(world, RAW_ONE):
                s3.delete_object(Bucket=request['Bucket'], Key=request['Key'])
            return s3.get_object_tagging(**request)

    world.store = dataclasses.replace(world.store, read_back_object=lambda bucket, key: readback.objects.read_back_copy(
        GoneBeforeTags(), bucket, key))

    answer = answered(lambda: _verify(readback, world), ClientError, 'a copy gone before its tags read')
    assert answer.get('differences') == [{'table': 'raw-bucket', 'family': 'raw', 'missing': 1, 'extra': 0}]


def test_a_passed_read_back_is_read_again_by_the_next_run(readback, world):
    """Nothing of a completed read-back is kept: a copy changed after it passed is found by the next run."""
    assert _verify(readback, world).get('status') == 'ready'
    world.s3.put_object(Bucket=prefixes.RAW, Key=_copy(world, RAW_ONE), Body=b'{"x": 2}')

    assert _verify(readback, world).get('reason') == 'objects_differ'


def test_a_raw_copy_carrying_an_old_stamp_is_judged_as_any_other(readback, world):
    """Only the processed walk's copies are the expiry runner's: a raw copy with the stamp's metadata is one more."""
    world.s3.put_object(Bucket=prefixes.RAW, Key=_copy(world, 'raw/web/extra.json'), Body=b'{}',
                        Metadata={readback.objects.SOURCE_UPLOADED: '2020-01-01T00:00:00+00:00'})

    assert _verify(readback, world, at=_now(readback, 95)).get('differences') == [
        {'table': 'raw-bucket', 'family': 'raw', 'missing': 0, 'extra': 1}]


def test_a_held_record_past_the_read_backs_page_count_is_never_read(readback, world):
    assert _verify(readback, world).get('status') == 'ready'
    key = readback.readback_key(world.ws, 'raw', world.store.delta)
    world.store.put_checkpoint(written(world.store.checkpoint(key), key), [readback._held_record(key, 99, 'raw', [b'\x01' * 32], [])])

    assert _verify(readback, world).get('status') == 'ready'


def test_a_walk_the_delta_did_not_finish_refuses_by_step(readback):
    for world in gone_world(readback.m2):   # M2's walks only: no delta walk of this pass
        assert _verify(readback, world) == {'status': 'refused', 'reason': 'delta_not_done', 'table': 'raw-bucket',
                                            'step': 'objects'}


def test_outside_a_delta_with_no_key_or_without_a_bucket_nothing_is_read(readback, world):
    reads: list[str] = []
    watched = dataclasses.replace(world.store, read_back_object=lambda _bucket, key: reads.append(key))

    assert readback.verify_objects(dataclasses.replace(watched, delta=''), world.ws, lambda: True,
                                   at=_now(readback)) == {'status': 'refused', 'reason': 'delta_only'}
    assert readback.verify_objects(dataclasses.replace(watched, migration_key=lambda _ws, _create: None), world.ws,
                                   lambda: True, at=_now(readback)) == {'status': 'refused',
                                                                        'reason': 'no_migration_key'}

    def missing() -> str:
        raise readback.m2.m1.SetupError('no such bucket')

    assert readback.verify_objects(dataclasses.replace(watched, raw_bucket_name=missing), world.ws, lambda: True,
                                   at=_now(readback)) == {'status': 'refused', 'reason': 'objects_bucket_missing',
                                                          'family': 'raw'}
    assert reads == []


def test_an_engineering_bucket_without_its_delta_walk_refuses_by_its_step(readback, world):
    world.s3.create_bucket(Bucket='eng-bucket-readback')
    world.store = dataclasses.replace(world.store, engineering_bucket=lambda: 'eng-bucket-readback')

    assert _verify(readback, world) == {'status': 'refused', 'reason': 'delta_not_done',
                                        'table': readback.m2.ENGINEERING_OBJECTS_STORE,
                                        'step': readback.m2.ENGINEERING_OBJECTS}


def test_the_engineering_walks_copies_rewritten_json_included_read_back_against_its_records(readback, world):
    """M2's and the delta's engineering walks run for real: a rewritten JSON object and one copied as it is."""
    bucket = 'eng-bucket-readback'
    world.s3.create_bucket(Bucket=bucket)
    world.s3.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={'Status': 'Enabled'})
    world.s3.put_object(Bucket=bucket, Key='ws/default/runs/r1/manifest.json',
                        Body=b'{"artifact": "ws/default/runs/r1/out.jsonl"}')
    world.s3.put_object(Bucket=bucket, Key='ws/default/runs/r1/out.jsonl', Body=b'{"line": 1}\n')
    world.store = dataclasses.replace(world.store, engineering_bucket=lambda: bucket,
                                      erasure_reach=lambda: frozenset({world.ws}))
    for store in (dataclasses.replace(world.store, delta=''), world.store):   # M2's walk, then the delta's
        assert run_copy_step(readback.m2, 'engineering-objects', store, HOLDER).get('status') == 'ready'
    copied = object_written(world.s3, bucket, f'ws/{world.ws}/runs/r1/manifest.json')['Body'].read()
    assert world.ws.encode() in copied   # rewritten: the bytes the record digests are the rewritten ones

    assert _verify(readback, world).get('summary') == {'objects_verified': 7, 'walks_verified': 5}


def test_a_delta_not_done_is_refused_before_any_byte_and_a_verify_after_it_finishes_passes(readback):
    for world in gone_world(readback.m2):
        reads = _one_copy_a_page(readback, world)
        assert _verify(readback, world).get('reason') == 'delta_not_done'
        assert reads == []
        for step in STEPS:
            run_copy_step(readback.m2, step, world.store, HOLDER)

        assert _verify(readback, world).get('status') == 'ready'


def test_a_copy_set_right_after_a_refusal_passes_on_the_next_run_of_the_same_pass(readback, world):
    there = _copy(world, RAW_ONE)
    body = object_written(world.s3, prefixes.RAW, there)
    kept = {'Body': body['Body'].read(), 'ContentType': body['ContentType']}
    world.s3.put_object(Bucket=prefixes.RAW, Key=there, Body=b'{"x": 2}', ContentType=kept['ContentType'])
    assert _verify(readback, world).get('reason') == 'objects_differ'
    world.s3.put_object(Bucket=prefixes.RAW, Key=there, **kept)

    assert _verify(readback, world).get('status') == 'ready'


def test_a_walk_an_earlier_stopped_run_read_to_its_end_is_read_again(readback, world):
    """The hold lost in the memory-imports walk, after the raw and silver walks were read to their ends: the next
    run reads those again (each run's answer is its own read)."""
    reads = _one_copy_a_page(readback, world)

    def until_the_imports() -> bool:
        return not any('/memory-imports/' in key for key in reads)

    assert _verify(readback, world, until_the_imports).get('reason') == 'lock_lost'
    first = list(reads)

    assert _verify(readback, world).get('status') == 'ready'
    again = reads[len(first):]
    assert [key for key in again if '/raw/' in key or '/silver/' in key] == [
        key for key in first if '/raw/' in key or '/silver/' in key]   # read again, whole


def test_a_store_with_no_object_read_wired_refuses_by_name(readback, world):
    unwired = next(field.default for field in dataclasses.fields(readback.m2.Store)
                   if field.name == 'read_back_object')
    world.store = dataclasses.replace(world.store, read_back_object=unwired)

    assert answered(lambda: _verify(readback, world), readback.objects.ObjectRefused, 'an unwired object read') == {
        'status': 'refused', 'reason': 'object_read_not_wired', 'family': 'raw'}

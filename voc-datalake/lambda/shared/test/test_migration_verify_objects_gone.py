"""(7.603.00) M3's verify of delta-gone's object half (scripts/workspaces/migration_verify.py ``verify_objects_gone``):
every deployed bucket's prefix walk is judged in this pass, and a copy whose source is gone that still stands (a
refused walk whose reset then stopped leaves it so) refuses by family and key; a processed copy due for the expiry
runner is a note. Against moto's buckets through the real delta-gone step."""
from __future__ import annotations

import dataclasses
from datetime import timedelta
from types import ModuleType
from typing import Any

import pytest

from shared.gone_labels import NO_TOMBSTONE
from shared.test import migration_verify_test_support as support
from shared.test import test_migrate_copy_s3_prefixes as prefixes
from shared.test.migrate_scripts import answered, run_copy_step, written
from shared.test.test_migration_objects_gone import HOLDER, RAW_ONE, gone_world, labels_throttled, reset_faulting

verify = support.verify_objects_gone   # the verify's fixture, borrowed


@pytest.fixture
def world(verify):
    yield from gone_world(verify.m2)


def _verify(verify: ModuleType, world: Any, renew: Any = lambda: True) -> dict[str, Any]:
    return verify.verify_objects_gone(world.store, world.ws, renew)


def test_after_a_clean_object_half_the_verify_passes(verify, world):
    assert run_copy_step(verify.m2, 'delta-gone', world.store, HOLDER).get('outcome') == 'checked'

    assert _verify(verify, world) == {'status': 'ready', 'summary': {}}


def test_a_processed_copy_due_for_the_expiry_runner_is_a_note(verify, world):
    for version in world.s3.list_object_versions(Bucket=prefixes.IMPORT, Prefix=prefixes.PROCESSED)['Versions']:
        world.s3.delete_object(Bucket=prefixes.IMPORT, Key=prefixes.PROCESSED, VersionId=version['VersionId'])
    later = verify.m2.m1.utc_now() + timedelta(days=95)
    assert run_copy_step(verify.m2, 'delta-gone', world.store, HOLDER, now=lambda: later).get('outcome') == 'checked'

    assert _verify(verify, world) == {'status': 'ready', 'summary': {'objects_expired': {'processed': 1}}}


def test_a_walk_not_judged_in_this_pass_refuses_by_family(verify, world):
    assert _verify(verify, world) == {'status': 'refused', 'reason': 'delta_not_done', 'step': 'delta-gone',
                                      'family': 'raw'}


def _left_standing(verify: ModuleType, world: Any) -> None:
    """The walk's record put back naming ``RAW_ONE`` gone, as a refused walk whose reset then stopped leaves it."""
    key = verify.m2.objects_gone_key(world.ws, 'raw', world.store.delta)
    row = written(world.store.checkpoint(key), key)   # the object half judged the walk
    world.store.put_checkpoint({**row, 'gone': 1, 'pages': 1}, verify.m2.objects_gone_records(key, 1, [RAW_ONE]))


def test_a_gone_source_a_stopped_reset_left_standing_refuses_by_family_and_key(verify, world):
    assert run_copy_step(verify.m2, 'delta-gone', world.store, HOLDER).get('outcome') == 'checked'
    _left_standing(verify, world)

    assert _verify(verify, world) == {'status': 'refused', 'reason': 'objects_gone', 'objects_gone': {'raw': 1},
                                      'objects_gone_named': [{'family': 'raw', 'key': RAW_ONE, 'kind': NO_TOMBSTONE}]}


def test_a_verify_whose_label_read_fails_names_every_key_gone_no_tombstone_and_says_so(verify, world):
    from botocore.exceptions import ClientError

    assert run_copy_step(verify.m2, 'delta-gone', world.store, HOLDER).get('outcome') == 'checked'
    _left_standing(verify, world)
    world.store = labels_throttled(world.store)

    assert answered(lambda: _verify(verify, world), ClientError, 'a label read that fails') == {
        'status': 'refused', 'reason': 'objects_gone', 'objects_gone': {'raw': 1}, 'objects_gone_labels': 'unread',
        'objects_gone_labels_fault': 'aws:ThrottlingException',
        'objects_gone_named': [{'family': 'raw', 'key': RAW_ONE, 'kind': NO_TOMBSTONE}]}


def test_a_refused_walk_whose_reset_faults_keeps_its_names_in_the_report_and_the_verify_refuses(verify, world):
    for version in world.s3.list_object_versions(Bucket=prefixes.RAW, Prefix=RAW_ONE)['Versions']:
        world.s3.delete_object(Bucket=prefixes.RAW, Key=RAW_ONE, VersionId=version['VersionId'])

    report = run_copy_step(verify.m2, 'delta-gone', reset_faulting(world.store), HOLDER)

    assert (report.get('status'), report.get('judged')) == ('error', 'delta_source_gone')
    assert report.get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': NO_TOMBSTONE}]
    assert _verify(verify, world).get('objects_gone_named') == [{'family': 'raw', 'key': RAW_ONE, 'kind': NO_TOMBSTONE}]


@pytest.mark.parametrize('reader', ['raw_bucket_name', 'import_bucket_name'])
def test_a_stack_without_its_raw_or_import_bucket_refuses_by_name_never_skips(verify, world, reader):
    def missing() -> str:
        raise verify.m2.m1.SetupError('no such bucket in the stacks')

    store = dataclasses.replace(world.store, **{reader: missing})
    family = 'raw' if reader == 'raw_bucket_name' else 'processed'

    step = run_copy_step(verify.m2, 'delta-gone', store, HOLDER)
    assert (step.get('status'), step.get('reason'), step.get('family')) == ('refused', 'objects_bucket_missing', family)
    assert verify.verify_objects_gone(store, world.ws, lambda: True) == {
        'status': 'refused', 'reason': 'objects_bucket_missing', 'family': family}


def test_outside_a_delta_pass_and_with_the_hold_lost_nothing_is_judged(verify, world):
    m2_only = dataclasses.replace(world.store, delta='')
    assert verify.verify_objects_gone(m2_only, world.ws, lambda: True) == {'status': 'refused',
                                                                          'reason': 'delta_only'}
    reads: list[str] = []
    watched = dataclasses.replace(world.store, checkpoint=lambda key: reads.append(key['sk']))
    assert verify.verify_objects_gone(watched, world.ws, lambda: False) == {'status': 'refused',
                                                                           'reason': 'lock_lost'}
    assert reads == []

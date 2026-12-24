"""3h-M3-3b part 2, the cut-over's delta for objects (docs/multi-workspace.md, the cut-over's step 2). In M3's delta
pass (``Store.delta``, the freeze's id) the object walk keys on its own checkpoint, so each freeze lists every prefix
again and copies what was written since; every prefix it walks is append-only (``raw/``, ``silver/``, the engineering
objects: lib/stacks/core-buckets.ts), so a copy unlike its source still stops it. The objects that change in place,
a row's (P2, P4: an avatar, a project's file, a library item's file), are put again over the migration's own copy
with ``If-Match`` on the ETag of the copy compared (migration_objects.py ``copy_object``'s ``recopy``); a copy changed
between the compare and the put stops, never overwritten. Against moto (S3, DynamoDB and KMS)."""
from __future__ import annotations

import dataclasses
import hashlib
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import (
    RAW_BUCKET,
    copy_deployment,
    migrate_copy_script,
    multipart_past_1_kib,
    rows_by_key,
    run_copy_step,
)

HOLDER: Final = 'migration-m3-abc123'
FREEZE: Final = '2026-12-07T22:00:00+00:00'
RAW: Final = 'raw/web/2026/01/01/f1/0123456789abcdef.json'
SILVER: Final = 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'
SILVER_LATER: Final = 'silver/web/f1/20260102T000000000000Z-0e0f1011.json'
AVATAR: Final = 'avatars/per_a/0123456789abcdef01234567.jpeg'


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """M2's object walk done over one ``raw/`` and one ``silver/`` object, and a persona's avatar copied (a row's
    object), then the avatar regenerated in the deployment at its key (M2 kept serving while it ran)."""
    for found in copy_deployment(script, (), raw_bucket=True):
        s3 = found.s3
        s3.put_object(Bucket=RAW_BUCKET, Key=RAW, Body=b'{"review": "late"}', ContentType='application/json')
        s3.put_object(Bucket=RAW_BUCKET, Key=SILVER, Body=b'{"category": "old"}', ContentType='application/json')
        assert run_copy_step(script, 'objects', found.store, HOLDER)['outcome'] == 'copied'
        s3.put_object(Bucket=RAW_BUCKET, Key=AVATAR, Body=b'first face', ContentType='image/jpeg')
        found.move = script.row_objects.Move(AVATAR, f'ws/{found.ws}/{AVATAR}')
        found.key = found.store.migration_key(found.ws, True)
        assert _row_copy(script, found, s3)[0] == 'copied'
        s3.put_object(Bucket=RAW_BUCKET, Key=AVATAR, Body=b'a new face', ContentType='image/jpeg')
        yield found


def _delta(store: Any, freeze: str = FREEZE) -> Any:
    return dataclasses.replace(store, delta=freeze)


def _copy(deployment, key: str) -> str:
    return f'ws/{deployment.ws}/{key}'


def _body(deployment, key: str) -> bytes:
    return deployment.s3.get_object(Bucket=RAW_BUCKET, Key=key)['Body'].read()


def _row_copy(script, deployment, s3: Any, *, recopy: bool = False) -> tuple[str, str]:
    return script.row_objects.copy_row_object(s3, RAW_BUCKET, deployment.ws, deployment.move, deployment.key,
                                              lambda: None, recopy=recopy)


def _recopied(script, deployment) -> tuple[str, Any]:
    """The delta's put again of the row object's changed copy: (the copy's ETag before it, the puts recorded)."""
    there = deployment.s3.head_object(Bucket=RAW_BUCKET, Key=deployment.move.target)['ETag']
    s3 = _Puts(deployment.s3)
    assert _row_copy(script, deployment, s3, recopy=True)[0] == 'recopied'
    return there, s3


class _Puts:
    """An S3 client recording each put (its arguments but the body) and each multipart completion."""

    def __init__(self, s3: Any) -> None:
        self._s3, self.puts, self.completions = s3, [], []

    def __getattr__(self, name: str) -> Any:
        return getattr(self._s3, name)

    def put_object(self, **request: Any) -> Any:
        self.puts.append({name: value for name, value in request.items() if name != 'Body'})
        return self._s3.put_object(**request)

    def complete_multipart_upload(self, **request: Any) -> Any:
        self.completions.append(request)
        return self._s3.complete_multipart_upload(**request)


# ── the object walks: keyed on the pass, append-only ─────────────────────────

def test_the_delta_walk_copies_an_object_written_since_m2_under_its_own_checkpoint(script, deployment):
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=SILVER_LATER, Body=b'{"category": "late"}')
    m2 = rows_by_key(deployment.workspaces)[f'WS#{deployment.ws}', 'MIGRATION#raw-bucket#objects']

    report = run_copy_step(script, 'objects', _delta(deployment.store), HOLDER)

    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert report['families']['silver'] == {'read': 2, 'copied': 1, 'already': 1, 'changed': 0, 'recopied': 0}
    assert _body(deployment, _copy(deployment, SILVER_LATER)) == b'{"category": "late"}'
    rows = rows_by_key(deployment.workspaces)
    assert rows[f'WS#{deployment.ws}', 'MIGRATION#raw-bucket#objects'] == m2
    assert rows[f'WS#{deployment.ws}', f'MIGRATION#raw-bucket#objects#delta#{FREEZE}']['done'] is True


def test_a_later_freezes_delta_walks_the_objects_again(script, deployment):
    run_copy_step(script, 'objects', _delta(deployment.store), HOLDER)
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=SILVER_LATER, Body=b'{"category": "late"}')
    report = run_copy_step(script, 'objects', _delta(deployment.store, 'frz-2'), HOLDER)
    assert report['families']['silver']['copied'] == 1


@pytest.mark.parametrize('key', [RAW, SILVER])
def test_an_append_only_copy_unlike_its_source_stops_the_delta_and_is_kept(script, deployment, key):
    """``raw/`` and ``silver/`` never change in place (D1; the buckets refuse a put without ``If-None-Match``): a copy
    there unlike its source is no change to carry, it is a stop."""
    there = _copy(deployment, key)
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=there, Body=b'other', ContentType='application/json')
    report = run_copy_step(script, 'objects', _delta(deployment.store), HOLDER)
    assert (report['status'], report.get('reason')) == ('refused', 'object_differs')
    assert _body(deployment, there) == b'other'


def test_a_delta_pass_keeps_the_row_objects_put_again_across_a_resume(script):
    """``objects_recopied`` is in a delta pass's checkpoint and comes back with it, so a walk stopped after a page
    that put row objects again still counts them; M2's rows never show it."""
    copier = script.copier
    counts = copier.Counts(objects=True, delta=True, objects_recopied=2)
    assert counts.as_row()['objects_recopied'] == 2
    back = copier.resumed({'families': {'projects': counts.as_row()}}, ('projects',),
                          objects=frozenset({'projects'}), delta=True)
    assert back.families['projects'].objects_recopied == 2
    assert 'objects_recopied' not in copier.Counts(objects=True, objects_recopied=2).as_row()


# ── a row's object: put again with If-Match ──────────────────────────────────

def test_a_changed_row_object_is_put_again_in_the_delta_and_left_in_m2(script, deployment):
    assert _row_copy(script, deployment, deployment.s3)[0] == 'changed'  # M2: counted, its copy kept
    assert _body(deployment, deployment.move.target) == b'first face'

    there, s3 = _recopied(script, deployment)

    assert _body(deployment, deployment.move.target) == b'a new face'
    assert [put.get('IfMatch') for put in s3.puts] == [there]  # the one put names the copy compared
    assert deployment.s3.head_object(Bucket=RAW_BUCKET, Key=deployment.move.target)['ContentType'] == 'image/jpeg'


def test_an_unchanged_row_object_is_left_as_it_is_in_the_delta(script, deployment):
    _row_copy(script, deployment, deployment.s3, recopy=True)
    s3 = _Puts(deployment.s3)
    assert _row_copy(script, deployment, s3, recopy=True)[0] == 'already'
    assert s3.puts == []


def test_the_stores_row_copy_for_the_delta_puts_a_changed_copy_again(deployment):
    """As main wires it (``recopy_row_object``)."""
    store = deployment.store
    assert store.recopy_row_object(deployment.ws, deployment.move, deployment.key, lambda: None)[0] == 'recopied'
    assert _body(deployment, deployment.move.target) == b'a new face'


class _WrittenBetween(_Puts):
    """On the first conditional put again (``If-Match``), another object is written at its key first."""

    def put_object(self, **request: Any) -> Any:
        if 'IfMatch' in request and not self.puts:
            self._s3.put_object(Bucket=request['Bucket'], Key=request['Key'], Body=b'written between')
        return super().put_object(**request)


def test_a_copy_changed_between_the_compare_and_the_put_stops_and_stays(script, deployment):
    there = deployment.s3.head_object(Bucket=RAW_BUCKET, Key=deployment.move.target)['ETag']
    s3 = _WrittenBetween(deployment.s3)
    with pytest.raises(script.objects.ObjectDiffers):
        _row_copy(script, deployment, s3, recopy=True)
    assert _body(deployment, deployment.move.target) == b'written between'
    assert [put.get('IfMatch') for put in s3.puts] == [there]


class _AppearsBeforeThePut(_Puts):
    """The copy is absent at the HEAD, and another object lands at its key just before the new copy's put."""

    def put_object(self, **request: Any) -> Any:
        if request.get('IfNoneMatch') == '*' and not self.puts:
            self._s3.put_object(Bucket=request['Bucket'], Key=request['Key'], Body=b'landed first')
        return super().put_object(**request)


def test_a_copy_that_appears_before_the_new_puts_is_a_stop_in_the_delta(script, deployment):
    """In M2 a row object's copy found by the 412 is ``changed``; in the delta a row is never put naming it."""
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=deployment.move.target)
    with pytest.raises(script.objects.ObjectDiffers):
        _row_copy(script, deployment, _AppearsBeforeThePut(deployment.s3), recopy=True)
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=deployment.move.target)
    assert _row_copy(script, deployment, _AppearsBeforeThePut(deployment.s3))[0] == 'changed'


def test_a_large_changed_row_object_goes_again_as_a_multipart_upload_on_the_copy(script, deployment, monkeypatch):
    multipart_past_1_kib(monkeypatch, script.objects)
    large = b'0123456789' * (1024 * 1024 + 1)  # just over 10 MiB: three parts
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=AVATAR, Body=large, ContentType='image/jpeg')

    there, s3 = _recopied(script, deployment)

    assert hashlib.sha256(_body(deployment, deployment.move.target)).digest() == hashlib.sha256(large).digest()
    assert [(done.get('IfMatch'), 'IfNoneMatch' in done) for done in s3.completions] == [(there, False)]


def test_a_rewritten_object_is_put_again_as_its_rewrite(script, deployment):
    """The engine's rewrite (a caller's own bytes): the bytes put again are the source's rewrite."""
    objects = script.objects
    listed = objects.listed_object(deployment.s3, RAW_BUCKET, AVATAR)
    target = deployment.move.target
    done = objects.copy_object(deployment.s3, RAW_BUCKET, deployment.ws, 'projects', listed, target=target,
                               rewrite=lambda body: body + b' (moved)', recopy=True)
    assert done.outcome == 'recopied'
    assert _body(deployment, target) == b'a new face (moved)'


def test_a_copy_put_again_is_read_back_and_one_unlike_its_source_stops(script, deployment):
    """As a new copy is: the copy put again is read back (its size, kept headers and tags) before it counts."""
    s3, target = deployment.s3, deployment.move.target

    class ShortReadBack(_Puts):
        def head_object(self, **request: Any) -> Any:
            found = s3.head_object(**request)
            if any('IfMatch' in put for put in self.puts) and request['Key'] == target:
                return {**found, 'ContentLength': found['ContentLength'] - 1}
            return found

    with pytest.raises(script.objects.ObjectDiffers):
        _row_copy(script, deployment, ShortReadBack(s3), recopy=True)

"""``scripts/workspaces/migrate_copy.py objects``: 3h-M2g2, the raw data bucket's ``raw/`` and ``silver/`` objects
copied into default's ``ws/{d}/raw/`` and ``ws/{d}/silver/`` at the same keys, as they were (docs/multi-workspace.md,
"What moves: the S3 prefixes"): only current versions, a GET then a PUT with ``If-None-Match: *`` (a multipart upload
with the same condition past its size), checked by digest, the lock per page, resumable. Against moto (S3, DynamoDB
and KMS)."""
from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Iterator
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Final

import pytest

from shared.retention import migration_copy_key
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    copy_deployment,
    loaded_script,
    run_copy_step,
    unpacked,
)
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
HOLDER: Final = 'migration-m2-abc123'
BUCKET: Final = 'raw-bucket'
RAW: Final = 'raw/web/2026/01/01/f1/0123456789abcdef.json'
RAW_TWO: Final = 'raw/csv_upload/2026/01/01/upload.csv'
SILVER: Final = 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'
NOT_COPIED: Final = ('projects/p1/product_docs/raw/d1.md', 'scratch/run/1.json', 'avatars/a.png')


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', _SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_copy', 'migration_objects'))


class Recording:
    """An S3 client that records every call it is asked to make, by method, and passes it on."""

    def __init__(self, s3: Any) -> None:
        self._s3, self.calls = s3, []

    def __getattr__(self, name: str) -> Any:
        method = getattr(self._s3, name)

        def recorded(*args: Any, **kwargs: Any) -> Any:
            self.calls.append((name, kwargs))
            return method(*args, **kwargs)
        return recorded

    def named(self, name: str) -> list[dict[str, Any]]:
        return [kwargs for called, kwargs in self.calls if called == name]


@pytest.fixture
def deployment(script) -> Iterator[SimpleNamespace]:
    """The migration's default and the raw data bucket (versioned, as the stack makes it) holding ``raw/`` and
    ``silver/`` objects and others the step never copies; the store's object reads and copies on a recording client."""
    import boto3

    for found in copy_deployment(script, ()):
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        s3.put_bucket_versioning(Bucket=BUCKET, VersioningConfiguration={'Status': 'Enabled'})
        kms = boto3.client('kms', region_name='us-east-1')
        key = kms.create_key()['KeyMetadata']['Arn']
        s3.put_object(Bucket=BUCKET, Key=RAW, Body=b'{"old": true}')  # a noncurrent version: never copied
        s3.put_object(Bucket=BUCKET, Key=RAW, Body=b'{"review": "late again"}', ContentType='application/json',
                      CacheControl='no-cache', ContentEncoding='identity', ContentDisposition='inline',
                      ContentLanguage='en', Metadata={'connector': 'web', 'connector-version': '1.2.0'},
                      ServerSideEncryption='aws:kms', SSEKMSKeyId=key, Tagging='kind=item&source=web')
        s3.put_object(Bucket=BUCKET, Key=RAW_TWO, Body=b'id,text\n1,slow\n', ContentType='text/csv')
        s3.put_object(Bucket=BUCKET, Key=SILVER, Body=b'{"item": {"category": "delivery"}}')
        for other in NOT_COPIED:
            s3.put_object(Bucket=BUCKET, Key=other, Body=b'x')
        recording = Recording(s3)
        store = replace(found.store,
                        object_page=lambda prefix, after, _s3=recording: script.objects.listing_page(
                            _s3, BUCKET, prefix, after),
                        copy_object=lambda ws, family, listed, renew, _s3=recording: script.objects.copy_object(
                            _s3, BUCKET, ws, family, listed, renew))
        yield SimpleNamespace(**{**vars(found), 'store': store}, s3=s3, recording=recording, kms_key=key)


def _keys(s3: Any, prefix: str = '') -> dict[str, list[dict[str, Any]]]:
    """Every key's versions holding data, newest first."""
    found: dict[str, list[dict[str, Any]]] = {}
    for page in s3.get_paginator('list_object_versions').paginate(Bucket=BUCKET, Prefix=prefix):
        for entry in page.get('Versions', []):
            found.setdefault(entry['Key'], []).append(entry)
    return found


def _body(s3: Any, key: str) -> bytes:
    return s3.get_object(Bucket=BUCKET, Key=key)['Body'].read()


def _copy(deployment: SimpleNamespace, key: str) -> str:
    return f'ws/{deployment.ws}/{key}'


def test_a_dry_run_counts_each_prefix_and_reads_no_object(script, deployment):
    report = run_copy_step(script, 'objects', deployment.store, HOLDER, apply=False)
    assert (report['status'], report.get('outcome')) == ('ready', 'would_copy')
    sizes = {key: len(_body(deployment.s3, key)) for key in (RAW, RAW_TWO, SILVER)}
    assert report['families'] == {'raw': {'objects': 2, 'bytes': sizes[RAW] + sizes[RAW_TWO], 'left_behind': 0},
                                  'silver': {'objects': 1, 'bytes': sizes[SILVER], 'left_behind': 0}}
    assert deployment.recording.named('get_object') == []
    assert not _keys(deployment.s3, f'ws/{deployment.ws}/')


def test_each_current_object_is_copied_at_the_same_key_below_default_as_it_was(script, deployment):
    report = run_copy_step(script, 'objects', deployment.store, HOLDER)

    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert report['families'] == {'raw': {'read': 2, 'copied': 2, 'already': 0, 'changed': 0},
                                  'silver': {'read': 1, 'copied': 1, 'already': 0, 'changed': 0}}
    copies = _keys(deployment.s3, f'ws/{deployment.ws}/')
    assert set(copies) == {_copy(deployment, key) for key in (RAW, RAW_TWO, SILVER)}
    assert all(len(versions) == 1 for versions in copies.values())  # the current version only
    s3 = deployment.s3
    for key in (RAW, RAW_TWO, SILVER):
        assert _body(s3, _copy(deployment, key)) == _body(s3, key)
    source, copy = s3.head_object(Bucket=BUCKET, Key=RAW), s3.head_object(Bucket=BUCKET, Key=_copy(deployment, RAW))
    for header in ('ContentType', 'CacheControl', 'ContentEncoding', 'ContentDisposition', 'ContentLanguage',
                   'Metadata', 'ServerSideEncryption', 'SSEKMSKeyId'):
        assert copy.get(header) == source.get(header), header
    assert copy['SSEKMSKeyId'] == deployment.kms_key
    assert s3.get_object_tagging(Bucket=BUCKET, Key=_copy(deployment, RAW))['TagSet'] == (
        s3.get_object_tagging(Bucket=BUCKET, Key=RAW)['TagSet'])


def test_no_other_prefix_and_no_noncurrent_version_is_copied(script, deployment):
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    copies = _keys(deployment.s3, f'ws/{deployment.ws}/')
    assert not any(key.removeprefix(f'ws/{deployment.ws}/') in NOT_COPIED for key in copies)
    assert _body(deployment.s3, _copy(deployment, RAW)) == b'{"review": "late again"}'


def test_every_write_is_conditional_and_none_is_a_copy_object(script, deployment):
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    puts = deployment.recording.named('put_object')
    assert len(puts) == 3
    assert all(put.get('IfNoneMatch') == '*' for put in puts)
    assert deployment.recording.named('copy_object') == []
    assert all(get.get('IfMatch') for get in deployment.recording.named('get_object'))


def test_the_copy_keys_are_the_ones_an_erasure_deletes(script, deployment):
    """Lockstep with 7.386.00's reach (shared/retention.py ``migration_copy_key``)."""
    for key in (RAW, RAW_TWO, SILVER, 'raw/', 'silver/a/b/'):
        assert script.objects.copy_key(deployment.ws, key) == migration_copy_key(key, WorkspaceScope(deployment.ws))


def test_a_rerun_writes_nothing_and_finds_every_copy_already_there(script, deployment):
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#raw-bucket#objects'})
    before = _keys(deployment.s3, f'ws/{deployment.ws}/')

    report = run_copy_step(script, 'objects', deployment.store, HOLDER)

    assert report['families']['raw'] == {'read': 2, 'copied': 0, 'already': 2, 'changed': 0}
    assert report['families']['silver']['already'] == 1
    assert _keys(deployment.s3, f'ws/{deployment.ws}/') == before  # no new version anywhere


def test_a_done_walk_is_not_walked_again(script, deployment):
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    calls = len(deployment.recording.calls)
    report = run_copy_step(script, 'objects', deployment.store, HOLDER)
    assert (report.get('outcome'), len(deployment.recording.calls)) == ('copied', calls)


@pytest.mark.parametrize('change', ['bytes', 'headers', 'tags'])
def test_a_different_object_at_defaults_key_stops_the_step_and_is_kept(script, deployment, change):
    there = _copy(deployment, SILVER)
    body = _body(deployment.s3, SILVER)
    extra = {'bytes': {'Body': b'{"someone": "else"}'}, 'headers': {'Body': body, 'ContentType': 'text/plain'},
             'tags': {'Body': body, 'Tagging': 'kept=no'}}[change]
    deployment.s3.put_object(Bucket=BUCKET, Key=there, **extra)
    kept = _keys(deployment.s3, there)

    report = run_copy_step(script, 'objects', deployment.store, HOLDER)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'object_differs', 'silver')
    assert _keys(deployment.s3, there) == kept


def test_a_large_object_goes_as_a_conditional_multipart_upload(script, deployment, monkeypatch):
    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', 1024)
    monkeypatch.setattr(script.objects, 'PART_SIZE', 5 * 1024 * 1024)
    large = b'0123456789' * (1024 * 1024 + 1)  # just over 10 MiB: three parts
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/big/export.jsonl', Body=large, ContentType='application/x-ndjson')

    report = run_copy_step(script, 'objects', deployment.store, HOLDER)

    assert report.get('outcome') == 'copied'
    copied = deployment.s3.get_object(Bucket=BUCKET, Key=_copy(deployment, 'raw/big/export.jsonl'))
    assert hashlib.sha256(copied['Body'].read()).hexdigest() == hashlib.sha256(large).hexdigest()
    assert copied['ContentType'] == 'application/x-ndjson'
    completions = deployment.recording.named('complete_multipart_upload')
    assert completions
    assert all(done.get('IfNoneMatch') == '*' for done in completions)
    assert len(deployment.recording.named('upload_part')) == 3


def test_a_multipart_upload_onto_a_key_taken_after_the_head_is_aborted_and_compared(script, deployment, monkeypatch):
    """A copy put between the HEAD and the completion (the race the condition exists for): S3's 412 on the
    completion, the upload aborted, the copy there compared."""
    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', 1024)
    monkeypatch.setattr(script.objects, 'PART_SIZE', 5 * 1024 * 1024)
    large = b'z' * (6 * 1024 * 1024)
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/big/a.jsonl', Body=large)
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#raw-bucket#objects'})
    from botocore.exceptions import ClientError

    class Raced(Recording):
        """A HEAD that does not see the copy yet, once per key."""

        def __init__(self, s3: Any) -> None:
            super().__init__(s3)
            self.unseen: set[str] = set()

        def head_object(self, **kwargs: Any) -> Any:
            if kwargs['Key'] not in self.unseen:
                self.unseen.add(kwargs['Key'])
                raise ClientError({'Error': {'Code': '404'}}, 'HeadObject')
            return self._s3.head_object(**kwargs)

    raced = Raced(deployment.s3)
    store = replace(deployment.store, copy_object=lambda ws, family, listed, renew: script.objects.copy_object(
        raced, BUCKET, ws, family, listed, renew))

    report = run_copy_step(script, 'objects', store, HOLDER)

    assert report['families']['raw']['already'] == 3
    assert deployment.s3.list_multipart_uploads(Bucket=BUCKET).get('Uploads', []) == []
    assert raced.named('abort_multipart_upload')


def test_each_page_is_held_checkpointed_and_resumed(script, deployment):
    store = replace(deployment.store, object_page=lambda prefix, after: script.objects.listing_page(
        deployment.recording, BUCKET, prefix, after, limit=1))
    first = run_copy_step(script, 'objects', store, HOLDER, max_pages=2)
    assert (first.get('outcome'), first.get('pages')) == ('more_pages', 2)
    assert len(_keys(deployment.s3, f'ws/{deployment.ws}/')) == 2

    done = run_copy_step(script, 'objects', store, HOLDER)

    assert done.get('outcome') == 'copied'
    assert done['families']['raw']['copied'] + done['families']['silver']['copied'] == 3
    assert len(_keys(deployment.s3, f'ws/{deployment.ws}/')) == 3
    records = deployment.workspaces.query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :sk)',
        ExpressionAttributeValues={':pk': f'WS#{deployment.ws}', ':sk': 'MIGRATION#raw-bucket#objects#digests#'})
    assert sum(len(unpacked(record)) for record in records['Items']) == 3


def test_an_erasure_waiting_is_yielded_to_before_any_page(script, deployment):
    store = replace(deployment.store, erasure_waiting=lambda: True)
    report = run_copy_step(script, 'objects', store, HOLDER)
    assert (report['status'], report.get('reason')) == ('refused', 'erasure_waiting')
    assert not _keys(deployment.s3, f'ws/{deployment.ws}/')


def test_an_object_replaced_after_its_listing_stops_the_step(script, deployment):
    def replaced(prefix: str, after: str | None):
        found, last = script.objects.listing_page(deployment.s3, BUCKET, prefix, after)
        if prefix == 'silver/':
            deployment.s3.put_object(Bucket=BUCKET, Key=SILVER, Body=b'{"new": "version"}')
        return found, last

    report = run_copy_step(script, 'objects', replace(deployment.store, object_page=replaced), HOLDER)

    assert (report.get('reason'), report.get('family')) == ('object_changed', 'silver')
    assert _copy(deployment, SILVER) not in _keys(deployment.s3, f'ws/{deployment.ws}/')


def test_a_key_the_copy_cannot_place_stops_the_step(script, deployment):
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/a/../b.json', Body=b'x')
    report = run_copy_step(script, 'objects', deployment.store, HOLDER)
    assert (report.get('reason'), report.get('family')) == ('object_refused', 'raw')


def test_the_digests_are_keyed_and_the_report_names_no_object(script, deployment):
    report = run_copy_step(script, 'objects', deployment.store, HOLDER)
    text = repr(report)
    assert not any(key in text for key in (RAW, RAW_TWO, SILVER, 'late again'))
    records = deployment.workspaces.query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :sk)',
        ExpressionAttributeValues={':pk': f'WS#{deployment.ws}', ':sk': 'MIGRATION#raw-bucket#objects#digests#'})
    digests = [digest for record in records['Items'] for digest in unpacked(record)]
    plain = hashlib.sha256(b'{"review": "late again"}').hexdigest()
    assert len(digests) == 3
    assert plain not in digests


def test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers(script, deployment):
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    objects, s3 = script.objects, deployment.s3
    key = deployment.store.migration_key(deployment.ws, False)
    expected = set()
    for listed in (RAW, RAW_TWO, SILVER):
        source = s3.get_object(Bucket=BUCKET, Key=listed)
        tags = {tag['Key']: tag['Value'] for tag in s3.get_object_tagging(Bucket=BUCKET, Key=listed)['TagSet']}
        record = json.dumps({'headers': objects.headers_digest(objects._headers(source), tags), 'key': listed,
                             'sha256': hashlib.sha256(source['Body'].read()).hexdigest()}, separators=(',', ':'))
        expected.add(script.copier.keyed_digest(key, record))
    records = deployment.workspaces.query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :sk)',
        ExpressionAttributeValues={':pk': f'WS#{deployment.ws}', ':sk': 'MIGRATION#raw-bucket#objects#digests#'})
    assert {digest for record in records['Items'] for digest in unpacked(record)} == expected


def test_a_dry_run_past_its_page_cap_refuses_rather_than_count_part(script, deployment):
    store = replace(deployment.store, object_page=lambda prefix, after: script.objects.listing_page(
        deployment.s3, BUCKET, prefix, after, limit=1))
    report = run_copy_step(script, 'objects', store, HOLDER, apply=False, max_pages=2)
    assert (report['status'], report.get('reason')) == ('refused', 'page_cap')


def test_a_checkpoint_another_run_moved_stops_the_step_writing_nothing(script, deployment):
    """The lock is released between pages: a second run of the step may have copied pages meanwhile."""
    reads = []

    def checkpoint(key):
        reads.append(key)
        return None if len(reads) == 1 else {'pages': 4, 'cursor': {'family': 'silver'}, 'done': False}

    report = run_copy_step(script, 'objects', replace(deployment.store, checkpoint=checkpoint), HOLDER)

    assert (report['status'], report.get('reason')) == ('refused', 'checkpoint_moved')
    assert not _keys(deployment.s3, f'ws/{deployment.ws}/')


def _checkpoint(deployment: SimpleNamespace) -> dict[str, Any] | None:
    return deployment.workspaces.get_item(
        Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#raw-bucket#objects'}).get('Item')


def _digests(deployment: SimpleNamespace) -> list[str]:
    records = deployment.workspaces.query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :sk)',
        ExpressionAttributeValues={':pk': f'WS#{deployment.ws}', ':sk': 'MIGRATION#raw-bucket#objects#digests#'})
    return sorted(digest for record in records['Items'] for digest in unpacked(record))


def test_a_hold_lost_mid_page_stops_it_before_another_put_and_its_checkpoint(script, deployment):
    """A page renews its hold right before each write (the member pass's rule): a hold found lost (taken over after a
    stall past the hour) stops the page there."""
    answers = iter([True])  # the first object's renewal before its put holds; the second object's finds it lost
    store = replace(deployment.store, renew_lock=lambda _holder: next(answers, False))

    report = run_copy_step(script, 'objects', store, HOLDER)

    assert (report['status'], report.get('reason')) == ('refused', 'migration_lock')
    assert len(_keys(deployment.s3, f'ws/{deployment.ws}/')) == 1
    assert _checkpoint(deployment) is None


def test_a_hold_lost_before_the_first_put_writes_nothing(script, deployment):
    store = replace(deployment.store, renew_lock=lambda _holder: False)
    report = run_copy_step(script, 'objects', store, HOLDER)
    assert report.get('reason') == 'migration_lock'
    assert not _keys(deployment.s3, f'ws/{deployment.ws}/')
    assert deployment.recording.named('put_object') == []


def test_a_hold_lost_with_nothing_listed_writes_no_checkpoint(script, deployment):
    store = replace(deployment.store, object_page=lambda _prefix, _after: ([], None), renew_lock=lambda _holder: False)
    report = run_copy_step(script, 'objects', store, HOLDER)
    assert report.get('reason') == 'migration_lock'
    assert _checkpoint(deployment) is None


def test_a_multipart_upload_renews_the_hold_before_each_part_and_aborts_when_it_is_lost(script, deployment,
                                                                                     monkeypatch):
    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', 1024)
    monkeypatch.setattr(script.objects, 'PART_SIZE', 5 * 1024 * 1024)
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/aaa/big.jsonl', Body=b'y' * (11 * 1024 * 1024))
    renewals = iter([True, True])  # the first two parts' renewals hold, the third's finds the hold lost
    store = replace(deployment.store, renew_lock=lambda _holder: next(renewals, False))

    report = run_copy_step(script, 'objects', store, HOLDER)

    assert report.get('reason') == 'migration_lock'
    assert len(deployment.recording.named('upload_part')) == 2
    assert deployment.recording.named('complete_multipart_upload') == []
    assert deployment.s3.list_multipart_uploads(Bucket=BUCKET).get('Uploads', []) == []
    assert _copy(deployment, 'raw/aaa/big.jsonl') not in _keys(deployment.s3, f'ws/{deployment.ws}/')


def test_a_hold_lost_before_the_completion_aborts_the_upload(script, deployment, monkeypatch):
    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', 1024)
    monkeypatch.setattr(script.objects, 'PART_SIZE', 5 * 1024 * 1024)
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/aaa/big.jsonl', Body=b'y' * (6 * 1024 * 1024))
    renewals = iter([True, True])  # both parts' renewals hold; the one before the completion finds the hold lost
    store = replace(deployment.store, renew_lock=lambda _holder: next(renewals, False))

    report = run_copy_step(script, 'objects', store, HOLDER)

    assert report.get('reason') == 'migration_lock'
    assert len(deployment.recording.named('upload_part')) == 2
    assert deployment.recording.named('complete_multipart_upload') == []
    assert deployment.recording.named('abort_multipart_upload')


def test_an_object_removed_after_its_listing_stops_the_step(script, deployment):
    def removed(prefix: str, after: str | None):
        found, last = script.objects.listing_page(deployment.s3, BUCKET, prefix, after)
        if prefix == 'silver/':
            deployment.s3.delete_object(Bucket=BUCKET, Key=SILVER)
        return found, last

    report = run_copy_step(script, 'objects', replace(deployment.store, object_page=removed), HOLDER)

    assert (report.get('reason'), report.get('family')) == ('object_changed', 'silver')


def test_each_put_carries_the_bytes_sha256_for_s3_to_check(script, deployment):
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    for put in deployment.recording.named('put_object'):
        source = put['Key'].removeprefix(f'ws/{deployment.ws}/')
        expected = base64.b64encode(hashlib.sha256(_body(deployment.s3, source)).digest()).decode()
        assert (put['ChecksumAlgorithm'], put['ChecksumSHA256']) == ('SHA256', expected)


def test_a_copy_stored_unlike_its_source_stops_the_step(script, deployment):
    """The new copy's headers are read back: a put that lost one (here a writer that drops the content type)."""
    class Dropping(Recording):
        def put_object(self, **kwargs: Any) -> Any:
            kwargs.pop('ContentType', None)
            return self._s3.put_object(**kwargs)

    dropping = Dropping(deployment.s3)
    store = replace(deployment.store, copy_object=lambda ws, family, listed, renew: script.objects.copy_object(
        dropping, BUCKET, ws, family, listed, renew))

    report = run_copy_step(script, 'objects', store, HOLDER)

    assert (report.get('reason'), report.get('family')) == ('object_differs', 'raw')


def test_each_multipart_part_carries_its_sha256(script, deployment, monkeypatch):
    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', 1024)
    monkeypatch.setattr(script.objects, 'PART_SIZE', 5 * 1024 * 1024)
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/big/p.jsonl', Body=b'p' * (6 * 1024 * 1024))
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    parts = deployment.recording.named('upload_part')
    assert len(parts) == 2
    for part in parts:
        expected = base64.b64encode(hashlib.sha256(part['Body']).digest()).decode()
        assert (part['ChecksumAlgorithm'], part['ChecksumSHA256']) == ('SHA256', expected)


def test_a_copy_read_back_at_another_size_stops_the_step(script, deployment):
    class Shorter(Recording):
        def head_object(self, **kwargs: Any) -> Any:
            answer = self._s3.head_object(**kwargs)
            return {**answer, 'ContentLength': answer['ContentLength'] + 1} if kwargs['Key'].startswith('ws/') else answer

    shorter = Shorter(deployment.s3)
    store = replace(deployment.store, copy_object=lambda ws, family, listed, renew: script.objects.copy_object(
        shorter, BUCKET, ws, family, listed, renew))
    report = run_copy_step(script, 'objects', store, HOLDER)
    assert report.get('reason') == 'object_differs'


def test_a_head_that_fails_otherwise_than_not_found_is_never_read_as_no_copy(script, deployment):
    """A refused or throttled HEAD raises: never an upload on a guess."""
    from botocore.exceptions import ClientError

    class Refusing(Recording):
        def head_object(self, **_kwargs: Any) -> Any:
            raise ClientError({'Error': {'Code': '403'}}, 'HeadObject')

    refusing = Refusing(deployment.s3)
    listed = script.objects.Listed(SILVER, 1, deployment.s3.head_object(Bucket=BUCKET, Key=SILVER)['ETag'])
    with pytest.raises(ClientError, match='403'):
        script.objects.copy_object(refusing, BUCKET, deployment.ws, 'silver', listed)
    assert refusing.named('put_object') == []


def test_a_copy_already_there_is_compared_and_never_uploaded_again(script, deployment):
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    first = _digests(deployment)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#raw-bucket#objects'})
    deployment.recording.calls.clear()

    run_copy_step(script, 'objects', deployment.store, HOLDER)

    assert deployment.recording.named('put_object') == []
    assert deployment.recording.named('create_multipart_upload') == []
    assert _digests(deployment) == first  # an object found already there gets the same digest as its first copy


def test_the_encryptions_bucket_key_setting_is_kept(script, deployment):
    s3 = deployment.s3
    s3.put_object(Bucket=BUCKET, Key='raw/bk/1.json', Body=b'{}', ServerSideEncryption='aws:kms',
                  SSEKMSKeyId=deployment.kms_key, BucketKeyEnabled=True)
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    source, copy = s3.head_object(Bucket=BUCKET, Key='raw/bk/1.json'), s3.head_object(
        Bucket=BUCKET, Key=_copy(deployment, 'raw/bk/1.json'))
    assert copy.get('BucketKeyEnabled') == source.get('BucketKeyEnabled')
    assert copy.get('SSEKMSKeyId') == deployment.kms_key


def test_a_dry_run_counts_across_pages(script, deployment):
    store = replace(deployment.store, object_page=lambda prefix, after: script.objects.listing_page(
        deployment.s3, BUCKET, prefix, after, limit=1))
    report = run_copy_step(script, 'objects', store, HOLDER, apply=False)
    assert {family: counts['objects'] for family, counts in report['families'].items()} == {'raw': 2, 'silver': 1}


def test_a_dry_run_refuses_a_key_the_copy_cannot_place(script, deployment):
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/a/../b.json', Body=b'x')
    report = run_copy_step(script, 'objects', deployment.store, HOLDER, apply=False)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'object_refused', 'raw')


def test_an_abort_that_fails_hides_nothing(script):
    """The completion's own error is the one raised, whatever the abort answers."""
    from unittest.mock import MagicMock

    from botocore.exceptions import ClientError

    s3 = MagicMock()
    s3.create_multipart_upload.return_value = {'UploadId': 'u1'}
    s3.upload_part.return_value = {'ETag': '"e1"'}
    taken = ClientError({'Error': {'Code': 'PreconditionFailed'}}, 'CompleteMultipartUpload')
    s3.complete_multipart_upload.side_effect = taken
    s3.abort_multipart_upload.side_effect = ClientError({'Error': {'Code': 'NoSuchUpload'}}, 'AbortMultipartUpload')
    with pytest.raises(ClientError) as raised:
        script.objects._multipart(s3, BUCKET, 'ws/x/raw/a', iter([b'a']), hashlib.sha256(), {}, lambda: None)
    assert raised.value is taken
    s3.abort_multipart_upload.assert_called_once()


def test_a_huge_object_gets_parts_large_enough_for_s3s_part_limit(script):
    objects = script.objects
    mib = 1024 * 1024
    assert objects.part_size(100 * mib) == objects.PART_SIZE
    assert objects.part_size(objects.MAX_PARTS * objects.PART_SIZE) == objects.PART_SIZE  # exactly at the limit
    edge = objects.MAX_PARTS * 20 * mib + 1  # one byte past 10,000 parts of 20 MiB
    assert objects.part_size(edge) == 21 * mib
    for huge in (edge, 300 * 1024 ** 3):
        size = objects.part_size(huge)
        assert -(-huge // size) <= objects.MAX_PARTS
        assert size % mib == 0


def test_the_s3_import_originals_are_left_with_the_deployments_keys_and_counted(script, deployment):
    """No erasure could delete their copy (the worker's Deny under ws/{d}/raw/s3_import/): the owner decides first."""
    original = 'raw/s3_import/2026/01/01/batch__feedback/0123456789abcdef.csv'
    deployment.s3.put_object(Bucket=BUCKET, Key=original, Body=b'id,text\n1,slow\n')

    dry = run_copy_step(script, 'objects', deployment.store, HOLDER, apply=False)
    done = run_copy_step(script, 'objects', deployment.store, HOLDER)

    assert (dry['families']['raw']['objects'], dry['families']['raw']['left_behind']) == (2, 1)
    assert done['families']['raw']['read'] == 2
    assert done['left_behind'] == {'raw': 1, 'silver': 0}  # the apply's report says how many stayed
    records = deployment.aggregates.query(KeyConditionExpression='pk = :pk',
                                          ExpressionAttributeValues={':pk': 'MIGRATION#runs'})['Items']
    assert records[-1]['left_behind'] == {'raw': 1, 'silver': 0}  # and so does the run's record in the deployment
    assert not _keys(deployment.s3, f'ws/{deployment.ws}/raw/s3_import/')
    assert all(not get['Key'].startswith('raw/s3_import/') for get in deployment.recording.named('get_object'))


def test_the_originals_left_behind_are_counted_across_a_resumed_walk(script, deployment):
    """The count is kept in the checkpoint: a walk stopped and resumed reports every original it left, each once,
    and a page that stopped adds none of its own."""
    for name in ('a', 'b'):
        deployment.s3.put_object(Bucket=BUCKET, Key=f'raw/s3_import/2026/01/01/{name}.csv', Body=b'x')
    store = replace(deployment.store, object_page=lambda prefix, after: script.objects.listing_page(
        deployment.recording, BUCKET, prefix, after, limit=2))
    first = run_copy_step(script, 'objects', store, HOLDER, max_pages=1)
    assert first.get('outcome') == 'more_pages'

    done = run_copy_step(script, 'objects', store, HOLDER)

    assert done.get('outcome') == 'copied'
    assert done['left_behind'] == {'raw': 2, 'silver': 0}


def test_a_stopped_page_adds_nothing_to_the_left_behind_count(script, deployment):
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/s3_import/2026/01/01/a.csv', Body=b'x')
    answers = iter([True])  # the page's first write holds; the next renewal finds the hold lost
    stopped = run_copy_step(script, 'objects', replace(deployment.store, renew_lock=lambda _h: next(answers, False)),
                            HOLDER)
    assert (stopped.get('reason'), stopped['left_behind']) == ('migration_lock', {'raw': 0, 'silver': 0})
    done = run_copy_step(script, 'objects', deployment.store, HOLDER)
    assert done['left_behind'] == {'raw': 1, 'silver': 0}


def test_a_done_walk_still_reports_what_it_left_behind(script, deployment):
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/s3_import/2026/01/01/a.csv', Body=b'x')
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    again = run_copy_step(script, 'objects', deployment.store, HOLDER)
    assert (again.get('outcome'), again['left_behind']) == ('copied', {'raw': 1, 'silver': 0})


def test_an_upload_uses_the_part_size_its_object_needs(script, deployment, monkeypatch):
    """Past MAX_PARTS parts of PART_SIZE the parts grow (part_size), never more parts than S3 takes."""
    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', 1024)
    monkeypatch.setattr(script.objects, 'PART_SIZE', 5 * 1024 * 1024)
    monkeypatch.setattr(script.objects, 'MAX_PARTS', 2)
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/big/m.jsonl', Body=b'm' * (11 * 1024 * 1024))
    report = run_copy_step(script, 'objects', deployment.store, HOLDER)
    assert report.get('outcome') == 'copied'
    assert len(deployment.recording.named('upload_part')) == 2


def test_a_412_before_the_whole_body_is_never_read_as_a_copy_there(script, monkeypatch):
    """Only the single put or the completion answers 412 after the whole body: a 412 on a part is raised as it is,
    never compared against a digest of part of the object."""
    from unittest.mock import MagicMock

    from botocore.exceptions import ClientError

    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', 1024)
    s3 = MagicMock()
    size = 11 * 1024 * 1024
    s3.get_object.return_value = {'Body': MagicMock(read=MagicMock(side_effect=[b'a' * 5 * 1024 * 1024, b''])),
                                  'ContentLength': size}
    s3.get_object_tagging.return_value = {'TagSet': []}
    s3.head_object.side_effect = ClientError({'Error': {'Code': '404'}}, 'HeadObject')
    s3.create_multipart_upload.return_value = {'UploadId': 'u1'}
    s3.upload_part.side_effect = ClientError({'Error': {'Code': 'PreconditionFailed'}}, 'UploadPart')
    listed = script.objects.Listed('raw/big/x.jsonl', size, '"e1"')
    with pytest.raises(ClientError, match='PreconditionFailed'):
        script.objects.copy_object(s3, BUCKET, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', 'raw', listed)
    s3.abort_multipart_upload.assert_called_once()


def test_a_page_ends_once_it_has_copied_its_bytes(script, deployment, monkeypatch):
    """An erasure that waits takes the lock about one page later: a page stops at PAGE_BYTES, the rest after it."""
    monkeypatch.setattr(script.objects, 'PAGE_BYTES', 1)
    first = run_copy_step(script, 'objects', deployment.store, HOLDER, max_pages=1)
    assert (first.get('outcome'), len(_keys(deployment.s3, f'ws/{deployment.ws}/'))) == ('more_pages', 1)
    done = run_copy_step(script, 'objects', deployment.store, HOLDER)
    assert done.get('outcome') == 'copied'
    assert len(_keys(deployment.s3, f'ws/{deployment.ws}/')) == 3


def test_a_multipart_upload_names_its_checksum_algorithm_and_each_parts(script, deployment, monkeypatch):
    """What real S3 asks of an upload with SHA-256 checksums (moto is looser): the algorithm at its creation, each
    part's checksum on the completion."""
    monkeypatch.setattr(script.objects, 'SINGLE_PUT_MAX', 1024)
    monkeypatch.setattr(script.objects, 'PART_SIZE', 5 * 1024 * 1024)
    deployment.s3.put_object(Bucket=BUCKET, Key='raw/big/c.jsonl', Body=b'c' * (6 * 1024 * 1024))
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    [created] = deployment.recording.named('create_multipart_upload')
    [completed] = deployment.recording.named('complete_multipart_upload')
    sent = [part['ChecksumSHA256'] for part in deployment.recording.named('upload_part')]
    assert created['ChecksumAlgorithm'] == 'SHA256'
    assert [part['ChecksumSHA256'] for part in completed['MultipartUpload']['Parts']] == sent


@pytest.mark.parametrize('key', ['projects/p1/a.md', 'ws/other/raw/a.json', 'raw/a//b.json', 'raw/./a.json'])
def test_a_key_outside_the_copied_prefixes_or_with_a_bad_segment_has_no_copy(script, key):
    with pytest.raises(ValueError, match='copied'):
        script.objects.copy_key('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', key)


def test_the_walk_goes_raw_then_silver_then_ends(script):
    objects = script.objects
    assert objects.cursor_family(None) == ('raw', None)
    assert objects.next_cursor('raw', 'raw/k') == {'family': 'raw', 'after': 'raw/k'}
    assert objects.next_cursor('raw', None) == {'family': 'silver'}
    assert objects.cursor_family({'family': 'silver'}) == ('silver', None)
    assert objects.next_cursor('silver', None) is None
    with pytest.raises(ValueError, match='names no copied prefix'):
        objects.cursor_family({'family': 'projects'})


def test_the_store_reads_the_raw_bucket_from_the_stacks(script):
    """main's wiring: the raw data bucket M1 finds in the stacks (migrate_default.py ``bucket_names``)."""
    import boto3
    from moto import mock_aws

    with mock_aws():
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='the-raw-bucket')
        s3.put_object(Bucket='the-raw-bucket', Key=SILVER, Body=b'{}')
        deployment = script.m1.Deployment(
            resources=[{'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucket1A2B3C4D',
                        'PhysicalResourceId': 'the-raw-bucket'},
                       {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'S3ImportBucket1A2B3C4D',
                        'PhysicalResourceId': 'the-import-bucket'}],
            tables={'workspaces': 'voc-workspaces'},
            family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
        aws = SimpleNamespace(resource=lambda _name: boto3.resource('dynamodb', region_name='us-east-1'),
                              client=lambda name: s3 if name == 's3' else None)
        store = script.store_for(aws, deployment)
        found, last = store.object_page('silver/', None)
        # The wiring passes the step's renewal through: a hold lost before the put stops the copy, nothing written.
        lost = RuntimeError('hold lost')

        def renew() -> None:
            raise lost

        with pytest.raises(RuntimeError, match='hold lost'):
            store.copy_object('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', 'silver', found[0], renew)
        written = s3.list_objects_v2(Bucket='the-raw-bucket', Prefix='ws/').get('KeyCount', 0)
    assert ([entry.key for entry in found], last) == ([SILVER], None)
    assert written == 0

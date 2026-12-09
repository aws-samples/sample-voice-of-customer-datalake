"""Option C part 2's logic (scripts/workspaces/migration_processed_expiry.py): default's processed copies judged by
their stamp (``due``, ``waiting``, ``unstamped``, ``malformed``) and a due one deleted as the bucket's rule deletes (a
delete marker, every version kept noncurrent), only while the version read is current, its record written before and
confirmed after, removed when the delete fails. Against moto's S3; the runner is expire_processed.py's."""
from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root

WS: Final = 'ws_01M98602E47SBH5HYT2TQGZP8M'
BUCKET: Final = 'import-bucket-exp'
NOW: Final = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
STAMP: Final = 'voc-source-uploaded'
OLD: Final = '2026-09-01T10:30:00+00:00'


@pytest.fixture(scope='module')
def expiry():
    """The module as its runner loads it (expire_processed.py, by path: it puts scripts/workspaces/ on the path)."""
    for command in loaded_script('expire_processed', repo_root() / 'scripts' / 'workspaces' / 'expire_processed.py',
                                 (*LOADED_BY_MIGRATE_COPY, 'migrate_copy', 'migration_copy', 'migration_objects',
                                  'migration_processed_expiry')):
        yield command.expiry


@pytest.fixture
def s3() -> Iterator[Any]:
    import boto3
    from moto import mock_aws

    with mock_aws():
        yield _versioned_import_bucket(boto3.client('s3', region_name='us-east-1'))


def _versioned_import_bucket(client: Any) -> Any:
    """The import bucket as the stack makes it: versioned (lib/stacks/ingestion-stack.ts), so a delete leaves a marker."""
    client.create_bucket(Bucket=BUCKET)
    client.put_bucket_versioning(Bucket=BUCKET, VersioningConfiguration={'Status': 'Enabled'})
    return client


def _put(s3, name: str, stamp: str | None, body: bytes = b'x') -> str:
    key = f'ws/{WS}/processed/reviews_a/{name}'
    s3.put_object(Bucket=BUCKET, Key=key, Body=body, Metadata={STAMP: stamp} if stamp else {})
    return key


def _judged(expiry, s3, key: str) -> Any:
    return expiry.judge(key, s3.head_object(Bucket=BUCKET, Key=key), NOW)


def _versions(s3, key: str) -> tuple[list[bytes], int]:
    """Every version's body (newest first) and the delete markers' count."""
    listing = s3.list_object_versions(Bucket=BUCKET, Prefix=key)
    bodies = [s3.get_object(Bucket=BUCKET, Key=key, VersionId=version['VersionId'])['Body'].read()
              for version in listing.get('Versions', [])]
    return bodies, len(listing.get('DeleteMarkers', []))


def _current(s3, key: str) -> bytes | None:
    try:
        return s3.get_object(Bucket=BUCKET, Key=key)['Body'].read()
    except s3.exceptions.NoSuchKey:
        return None


# ── the date ─────────────────────────────────────────────────────────────────

def test_the_rules_days_are_the_buckets_own(expiry):
    stack = (repo_root() / 'lib' / 'stacks' / 'ingestion-stack.ts').read_text()
    days = re.search(r'IMPORT_STAGED_EXPIRATION_DAYS = (\d+);', stack)
    assert days is not None
    assert int(days.group(1)) == expiry.EXPIRY_DAYS


@pytest.mark.parametrize(('stamp', 'due'), [
    (OLD, '2026-12-01T00:00:00+00:00'),  # +90 days at 10:30, then the next day's midnight UTC
    ('2026-09-01T00:00:00+00:00', '2026-12-01T00:00:00+00:00'),  # an exact midnight too: the next day's, as S3
    ('2026-09-01T01:00:00+02:00', '2026-11-30T00:00:00+00:00'),  # 23:00 UTC the day before, +90, the next midnight
])
def test_a_copy_is_due_at_its_sources_own_expiry_as_s3_rounds_it(expiry, stamp, due):
    assert expiry.due_at(stamp) == datetime.fromisoformat(due)


@pytest.mark.parametrize(('metadata', 'verdict'), [
    ({STAMP: OLD}, 'due'),
    ({STAMP: '2026-09-09T10:30:00+00:00'}, 'waiting'),
    ({}, 'unstamped'),
    ({'connector': 'reviews_a'}, 'unstamped'),
    ({STAMP: 'not a date'}, 'malformed'),
    ({STAMP: '2026-09-01T10:30:00'}, 'malformed'),
], ids=['due', 'waiting', 'unstamped', 'other-metadata', 'not-a-date', 'no-offset'])
def test_each_copy_is_judged_by_its_stamp(expiry, metadata, verdict):
    judged = expiry.judge('k', {'VersionId': 'v1', 'Metadata': metadata}, NOW)
    assert (judged.verdict, judged.version_id) == (verdict, 'v1')
    assert judged.stamp == (metadata.get(STAMP) if verdict in ('due', 'waiting') else None)


def test_a_copy_due_exactly_now_is_due_and_a_moment_before_it_waits(expiry):
    midnight = datetime(2026, 12, 8, tzinfo=UTC)
    head = {'VersionId': 'v1', 'Metadata': {STAMP: '2026-09-08T12:00:00+00:00'}}  # +90: 12-07 12:00, so 12-08 00:00
    assert expiry.judge('k', head, midnight).verdict == 'due'
    assert expiry.judge('k', head, midnight - timedelta(seconds=1)).verdict == 'waiting'


# ── a page ───────────────────────────────────────────────────────────────────

def test_a_page_judges_default_copies_only_and_counts_without_keys(expiry, s3):
    due = _put(s3, 'old.csv', OLD)
    _put(s3, 'new.csv', '2026-11-30T10:30:00+00:00')
    _put(s3, 'mine.csv', None)
    _put(s3, 'odd.csv', 'x')
    s3.put_object(Bucket=BUCKET, Key='processed/reviews_a/old.csv', Body=b'x')  # the deployment's: not default's
    s3.put_object(Bucket=BUCKET, Key='ws/other/processed/reviews_a/old.csv', Body=b'x')  # another workspace's

    judged, last = expiry.judged_page(s3, BUCKET, WS, None, NOW)

    assert ({copy.key: copy.verdict for copy in judged}, last) == (
        {due: 'due', f'ws/{WS}/processed/reviews_a/new.csv': 'waiting',
         f'ws/{WS}/processed/reviews_a/mine.csv': 'unstamped', f'ws/{WS}/processed/reviews_a/odd.csv': 'malformed'},
        None)
    counts = expiry.counted(judged)
    assert counts == {'due': 1, 'waiting': 1, 'unstamped': 1, 'malformed': 1, 'next_due': '2027-03-01T00:00:00+00:00'}
    assert 'reviews_a' not in str(counts)


def test_a_copy_gone_between_the_listing_and_its_head_is_left_out(expiry, s3):
    gone = _put(s3, 'gone.csv', OLD)
    kept = _put(s3, 'kept.csv', None)
    real = s3.head_object

    def head(**request: Any) -> Any:
        if request['Key'] == gone:
            raise s3.exceptions.ClientError({'Error': {'Code': '404', 'Message': 'Not Found'}}, 'HeadObject')
        return real(**request)

    s3.head_object = head
    judged, _last = expiry.judged_page(s3, BUCKET, WS, None, NOW)

    assert [copy.key for copy in judged] == [kept]


def test_the_earliest_waiting_date_is_the_next_due(expiry, s3):
    _put(s3, 'later.csv', '2026-11-30T10:30:00+00:00')
    _put(s3, 'sooner.csv', '2026-10-01T10:30:00+00:00')

    judged, _last = expiry.judged_page(s3, BUCKET, WS, None, NOW)

    assert expiry.counted(judged)['next_due'] == '2026-12-31T00:00:00+00:00'


def test_a_page_pages_on(expiry, s3):
    first = _put(s3, 'a.csv', None)
    _put(s3, 'b.csv', None)

    judged, last = expiry.judged_page(s3, BUCKET, WS, None, NOW, limit=1)

    assert ([copy.key for copy in judged], last) == ([first], first)


# ── the delete ───────────────────────────────────────────────────────────────

def test_a_due_copy_goes_under_a_delete_marker_its_record_before_and_after(expiry, s3):
    """As the bucket's rule: the version stays noncurrent (its 7 days to recover), the key reads as gone."""
    key = _put(s3, 'old.csv', OLD)
    copy = _judged(expiry, s3, key)
    seen: list[tuple[str, bytes | None]] = []

    outcome = expiry.expire(s3, BUCKET, WS, copy, lambda _copy, state: seen.append((state, _current(s3, key))))

    assert (outcome, seen) == ('deleted', [('pending', b'x'), ('deleted', None)])
    assert _versions(s3, key) == ([b'x'], 1)


def test_no_older_version_comes_back_after_the_delete(expiry, s3):
    """A copy put again (M3's delta) leaves an older version under it: the marker covers both."""
    key = _put(s3, 'old.csv', OLD, b'first')
    _put(s3, 'old.csv', OLD, b'again')

    expiry.expire(s3, BUCKET, WS, _judged(expiry, s3, key), lambda _copy, _state: None)

    assert (_current(s3, key), _versions(s3, key)) == (None, ([b'again', b'first'], 1))


def _expire_recording(expiry, s3, copy) -> tuple[str, list[str]]:
    """``expire`` of ``copy`` with a callback that keeps each record's state: (its outcome, the states)."""
    records: list[str] = []
    outcome = expiry.expire(s3, BUCKET, WS, copy, lambda _copy, state: records.append(state))
    return outcome, records


def test_a_version_written_since_the_head_is_left_with_no_record(expiry, s3):
    key = _put(s3, 'old.csv', OLD)
    copy = _judged(expiry, s3, key)
    s3.put_object(Bucket=BUCKET, Key=key, Body=b'written since')

    outcome, records = _expire_recording(expiry, s3, copy)

    assert (outcome, records, _current(s3, key)) == ('changed', [], b'written since')


def test_a_copy_gone_since_its_head_is_changed_with_no_record(expiry, s3):
    key = _put(s3, 'old.csv', OLD)
    copy = _judged(expiry, s3, key)
    s3.delete_object(Bucket=BUCKET, Key=key)

    outcome, records = _expire_recording(expiry, s3, copy)
    assert (outcome, records) == ('changed', [])


@pytest.mark.parametrize('after', [False, True], ids=['before-s3', 'after-s3'])
def test_a_delete_that_raises_leaves_its_record_pending(expiry, s3, after):
    """It may have gone through (a timeout once S3 wrote the marker): never dropped blind, the runner settles it."""
    key = _put(s3, 'old.csv', OLD)
    copy = _judged(expiry, s3, key)
    records: list[str] = []
    real = s3.delete_object

    def fails(**request: Any) -> None:
        if after:
            real(**request)
        raise s3.exceptions.ClientError({'Error': {'Code': 'RequestTimeout', 'Message': 'x'}}, 'DeleteObject')

    s3.delete_object = fails
    with pytest.raises(s3.exceptions.ClientError):
        expiry.expire(s3, BUCKET, WS, copy, lambda _copy, state: records.append(state))

    assert (records, _current(s3, key)) == (['pending'], None if after else b'x')


def test_an_upload_landing_with_the_delete_is_never_hidden(expiry, s3):
    """Between the second HEAD and the delete an upload lands: the marker would hide it, so it is taken off again."""
    key = _put(s3, 'old.csv', OLD)
    copy = _judged(expiry, s3, key)
    records: list[str] = []
    real = s3.delete_object

    def lands_first(**request: Any) -> Any:
        if 'VersionId' not in request:
            s3.put_object(Bucket=BUCKET, Key=key, Body=b'landed')
        return real(**request)

    s3.delete_object = lands_first
    outcome = expiry.expire(s3, BUCKET, WS, copy, lambda _copy, state: records.append(state))

    assert (outcome, records, _current(s3, key)) == ('changed', ['pending', 'changed'], b'landed')
    assert _versions(s3, key) == ([b'landed', b'x'], 0)


@pytest.mark.parametrize('verdict', ['waiting', 'unstamped', 'malformed'])
def test_only_a_due_copy_is_ever_deleted(expiry, s3, verdict):
    key = _put(s3, 'old.csv', None)
    copy = expiry.Judged(key, s3.head_object(Bucket=BUCKET, Key=key)['VersionId'], verdict)
    records: list[str] = []

    with pytest.raises(ValueError, match='only a due copy'):
        expiry.expire(s3, BUCKET, WS, copy, lambda _copy, state: records.append(state))

    assert (records, _current(s3, key)) == ([], b'x')


@pytest.mark.parametrize(('key', 'version', 'reason'), [
    (f'ws/{WS}/processed/reviews_a/old.csv', '', 'copy_unversioned'),
    (f'ws/{WS}/processed/reviews_a/old.csv', 'null', 'copy_unversioned'),
    ('processed/reviews_a/old.csv', 'v1', 'outside_the_copies'),
    (f'ws/{WS}/raw/old.csv', 'v1', 'outside_the_copies'),
], ids=['no-version', 'null-version', 'the-deployments', 'another-prefix'])
def test_a_copy_without_a_version_or_outside_the_copies_is_never_deleted(expiry, s3, key, version, reason):
    s3.put_object(Bucket=BUCKET, Key=key, Body=b'x', Metadata={STAMP: OLD})
    copy = expiry.Judged(key, version, 'due', datetime(2026, 12, 1, tzinfo=UTC), OLD)
    records: list[str] = []

    with pytest.raises(expiry.objects.ObjectRefused) as refused:
        expiry.expire(s3, BUCKET, WS, copy, lambda _copy, state: records.append(state))

    assert (refused.value.reason, records, _current(s3, key)) == (reason, [], b'x')


def test_the_prefix_is_defaults_processed_copies(expiry):
    assert expiry.copies_prefix(WS) == f'ws/{WS}/processed/'

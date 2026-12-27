"""Option C part 1 (the owner, 12-08 ~14:25; docs/multi-workspace.md, the import-processed paragraph): each copy of an
archived import file (``processed/``) carries its source's upload date, the source's ``LastModified``, as the user
metadata ``voc-source-uploaded``, so the cleanup can delete the copy on the source's own 90-day date instead of the
copy's. The copy's kept headers are the source's plus exactly that stamp: a copy already there without it, or with
another date, is not the migration's and stops the family, never overwritten. No other family is stamped. Against
moto's buckets through the script's own copy."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC
from types import SimpleNamespace
from typing import Any, Final

import pytest

from shared.test import test_migrate_copy_s3_prefixes as prefixes
from shared.test.migrate_scripts import copy_deployment, loaded_script, run_copy_step
from shared.test.migration_verify_test_support import versioned_s3

STAMP: Final = 'voc-source-uploaded'
#: The lifecycle marker each processed copy is put with (lib/stacks/ingestion-stack.ts ``IMPORT_ARCHIVED_TAG``).
ARCHIVED: Final = 'voc-import-archived'


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', prefixes._SCRIPT, prefixes.MODULES)


@pytest.fixture
def deployment(script) -> Iterator[SimpleNamespace]:
    """The migration's default, the import bucket holding one processed file and the raw bucket one import page."""
    for found in copy_deployment(script, ()):
        s3 = versioned_s3(prefixes.RAW, prefixes.IMPORT)
        s3.put_object(Bucket=prefixes.IMPORT, Key=prefixes.PROCESSED, Body=b'id,text\n1,good\n', ContentType='text/csv')
        s3.put_object(Bucket=prefixes.RAW, Key=prefixes.PAGE, Body=b'{"import_id": "imp_0123abcd"}',
                      ContentType='application/json')
        yield SimpleNamespace(**{**vars(found), 'store': prefixes._wired(script, found.store, s3)}, s3=s3)


def _copy(world, key: str) -> str:
    return f'ws/{world.ws}/{key}'


def _head(world, bucket: str, key: str) -> dict[str, Any]:
    return world.s3.head_object(Bucket=bucket, Key=key)


def _uploaded(world) -> str:
    """The source's upload date, as the stamp holds it."""
    return _head(world, prefixes.IMPORT, prefixes.PROCESSED)['LastModified'].astimezone(UTC).isoformat()


def test_a_processed_files_copy_carries_its_sources_upload_date(script, deployment):
    report = run_copy_step(script, 'import-processed', deployment.store, prefixes.HOLDER)

    assert (report['status'], report['families']['processed']['copied']) == ('ready', 1)
    copied = _head(deployment, prefixes.IMPORT, _copy(deployment, prefixes.PROCESSED))
    assert (copied['Metadata'], copied['ContentType']) == ({STAMP: _uploaded(deployment)}, 'text/csv')


def test_a_sources_own_metadata_is_kept_beside_the_stamp(script, deployment):
    deployment.s3.put_object(Bucket=prefixes.IMPORT, Key=prefixes.PROCESSED, Body=b'id,text\n1,good\n',
                             ContentType='text/csv', Metadata={'connector': 'reviews_a'})

    run_copy_step(script, 'import-processed', deployment.store, prefixes.HOLDER)

    copied = _head(deployment, prefixes.IMPORT, _copy(deployment, prefixes.PROCESSED))
    assert copied['Metadata'] == {'connector': 'reviews_a', STAMP: _uploaded(deployment)}


def test_a_copy_there_with_the_sources_date_is_already_the_migrations(script, deployment):
    """A step cut short after its put (the page not yet checkpointed) finds its own stamped copy: ``already``."""
    deployment.s3.put_object(Bucket=prefixes.IMPORT, Key=_copy(deployment, prefixes.PROCESSED),
                             Body=b'id,text\n1,good\n', ContentType='text/csv', Metadata={STAMP: _uploaded(deployment)})

    report = run_copy_step(script, 'import-processed', deployment.store, prefixes.HOLDER)

    assert report['families']['processed'] == {'read': 1, 'copied': 0, 'already': 1, 'changed': 0}


def _stops_and_is_kept(script, deployment, body: bytes, metadata: dict[str, str], reason: str) -> None:
    """A copy already there that is not the migration's copy of this source: the family stops by ``reason``, the copy
    kept as it is."""
    target = _copy(deployment, prefixes.PROCESSED)
    deployment.s3.put_object(Bucket=prefixes.IMPORT, Key=target, Body=body, ContentType='text/csv', Metadata=metadata)

    report = run_copy_step(script, 'import-processed', deployment.store, prefixes.HOLDER)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'processed')
    assert _head(deployment, prefixes.IMPORT, target)['Metadata'] == metadata


def test_a_copy_made_before_the_stamp_stops_the_family_by_its_own_name_and_is_kept(script, deployment):
    """The source's bytes and headers without the stamp: an earlier M2's copy, ``copy_unstamped``."""
    _stops_and_is_kept(script, deployment, b'id,text\n1,good\n', {}, 'copy_unstamped')


def test_a_copy_stamped_with_another_date_is_never_taken_for_the_migrations(script, deployment):
    """The source's bytes stamped with another date: another object, ``object_differs``."""
    _stops_and_is_kept(script, deployment, b'id,text\n1,good\n', {STAMP: '2020-01-01T00:00:00+00:00'},
                       'object_differs')


def test_a_copy_of_other_bytes_without_a_stamp_is_never_taken_for_an_earlier_copy(script, deployment):
    """Other bytes without a stamp: not an earlier copy of this source but another object, ``object_differs``."""
    _stops_and_is_kept(script, deployment, b'id,text\n2,other\n', {}, 'object_differs')


def test_no_other_familys_copy_is_stamped(script, deployment):
    run_copy_step(script, 'memory-imports', deployment.store, prefixes.HOLDER)

    copied = _head(deployment, prefixes.RAW, _copy(deployment, prefixes.PAGE))
    assert copied['Metadata'] == {}
    assert deployment.s3.get_object_tagging(Bucket=prefixes.RAW, Key=_copy(deployment, prefixes.PAGE))['TagSet'] == []


def _tag_set(world, key: str) -> dict[str, str]:
    tags = world.s3.get_object_tagging(Bucket=prefixes.IMPORT, Key=key)['TagSet']
    return {tag['Key']: tag['Value'] for tag in tags}


def test_a_processed_copy_carries_the_archive_tag_the_glacier_rule_reads_beside_its_sources_tags(script, deployment):
    """G223: the bucket's Glacier rule cannot name ``ws/{ws}/processed/`` by prefix, so the copy carries the tag
    (lib/stacks/ingestion-stack.ts ``IMPORT_ARCHIVED_TAG``) beside the source's own tags."""
    deployment.s3.put_object(Bucket=prefixes.IMPORT, Key=prefixes.PROCESSED, Body=b'id,text\n1,good\n',
                             ContentType='text/csv', Tagging='kind=reviews')

    report = run_copy_step(script, 'import-processed', deployment.store, prefixes.HOLDER)

    assert report['families']['processed']['copied'] == 1
    assert _tag_set(deployment, _copy(deployment, prefixes.PROCESSED)) == {'kind': 'reviews', ARCHIVED: 'true'}


def test_the_archive_tag_is_the_one_the_stacks_rule_reads(script):
    """A copy made before 8.00.00 (stamped, no tag) stays ``already``
    (``test_a_copy_there_with_the_sources_date_is_already_the_migrations``): the tag is left out of every compare."""
    assert script.objects.ARCHIVED_TAG == ARCHIVED


def test_the_stamp_is_the_sources_date_as_the_copy_reads_it(script):
    """The rule alone: the GET's ``LastModified`` in UTC for ``processed``, nothing for any other family."""
    from datetime import datetime, timedelta, timezone

    when = datetime(2026, 11, 30, 9, 15, tzinfo=timezone(timedelta(hours=2)))
    assert script.objects.source_stamp('processed', {'LastModified': when}) == {STAMP: '2026-11-30T07:15:00+00:00'}
    assert script.objects.source_stamp('memory-imports', {'LastModified': when}) == {}
    with pytest.raises(script.objects.ObjectRefused) as refused:  # never copied without its date
        script.objects.source_stamp('processed', {})
    assert refused.value.reason == 'source_undated'


def test_a_source_refused_for_its_date_has_its_read_closed(script, deployment):
    """The refusal comes before the body is read: the GET's stream is closed, never left open."""
    objects = script.objects
    closed: list[bool] = []
    real = objects._listed_version

    def undated(s3: Any, bucket: str, family: str, listed: Any) -> dict[str, Any]:
        source = real(s3, bucket, family, listed)
        body = source['Body']

        def close() -> None:
            closed.append(True)
            body.close()

        return {**{name: value for name, value in source.items() if name != 'LastModified'},
                'Body': SimpleNamespace(close=close, read=body.read)}

    listed = objects.Listed(prefixes.PROCESSED, 15, _head(deployment, prefixes.IMPORT, prefixes.PROCESSED)['ETag'])
    try:
        objects._listed_version = undated
        with pytest.raises(objects.ObjectRefused):
            objects.copy_object(deployment.s3, prefixes.IMPORT, deployment.ws, 'processed', listed,
                                target=_copy(deployment, prefixes.PROCESSED), placed=objects.placed_by_caller)
    finally:
        objects._listed_version = real
    assert closed == [True]


def test_a_stamped_copy_matches_its_source_as_the_copy_checks_it(script, deployment):
    """``copy_matches`` (a copy already there checked against its source) digests the stamp as the copy puts it."""
    objects, target = script.objects, _copy(deployment, prefixes.PROCESSED)
    run_copy_step(script, 'import-processed', deployment.store, prefixes.HOLDER)

    assert objects.copy_matches(deployment.s3, prefixes.IMPORT, 'processed', prefixes.PROCESSED, target) is None
    deployment.s3.put_object(Bucket=prefixes.IMPORT, Key=target, Body=b'id,text\n1,good\n', ContentType='text/csv')
    with pytest.raises(objects.ObjectDiffers):  # the same bytes unstamped are not the copy it checks for
        objects.copy_matches(deployment.s3, prefixes.IMPORT, 'processed', prefixes.PROCESSED, target)

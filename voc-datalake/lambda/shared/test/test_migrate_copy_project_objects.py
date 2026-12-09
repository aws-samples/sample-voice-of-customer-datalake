"""``scripts/workspaces/migrate_copy.py projects``, P2 of the voc-projects wave: the objects a project's rows name (a
persona's avatar, a product document's two files, a prototype's page) copied under default's ``ws/{d}/`` before the
rows, the rows rewritten to name the copies (docs/multi-workspace.md, "What moves" and its S3 table), against moto
(DynamoDB, KMS, S3).

Each copy is the ``objects`` step's engine's: a HEAD, a GET of that version, then a PUT or a multipart upload with
``If-None-Match: *``, keeping the object's headers, user metadata, tags and KMS key; an earlier copy is compared (equal: ``already``; the migration's own of a source changed since: ``changed``, left as it
is); a source gone is counted missing; each copy's keyed digest goes in the page's digest part records. The script is
loaded by path."""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import replace
from typing import Any

import pytest

from shared import prototype_pins
from shared.test.migrate_scripts import (
    RAW_BUCKET,
    copies_of,
    migrate_copy_script,
    one_row_a_page,
    projects_deployment,
    rows_by_key,
    run_copy_step,
    unpacked,
)

HOLDER = 'migration-m2-obj123'
CREATED = '2025-01-02T09:00:00+00:00'
AVATAR = 'avatars/per_1/0123456789abcdef01234567.jpeg'
RAW = 'projects/proj_1/product_docs/raw/doc_1.md'
EXTRACTED = 'projects/proj_1/product_docs/extracted/doc_1.txt'
PAGE = 'prototypes/proj_1/doc_2.html'
DRAFT = 'prototypes/proj_1/drafts/job_1.html'
ROWS = [
    {'pk': 'PROJECT_IDS', 'sk': 'proj_1', 'created_at': CREATED},
    {'pk': 'PROJECT#proj_1', 'sk': 'META', 'name': 'Atlas', 'gsi1pk': 'TYPE#PROJECT', 'gsi1sk': CREATED},
    {'pk': 'PROJECT#proj_1', 'sk': 'PERSONA#per_1', 'name': 'Pat', 'gsi1pk': 'PROJECT#proj_1#PERSONAS',
     'avatar_url': f's3://{RAW_BUCKET}/{AVATAR}', 'avatar_prompt': 'a friendly face'},
    {'pk': 'PROJECT#proj_1', 'sk': 'PRODUCT_DOC#doc_1', 'status': 'ready', 'content_type': 'text/markdown',
     's3_raw_key': RAW, 's3_extracted_key': EXTRACTED},
    {'pk': 'PROJECT#proj_1', 'sk': 'PROTOTYPE#doc_2', 'document_id': 'doc_2', 'document_type': 'prototype',
     'title': 'Landing page', 'prototype_etag': '"abc"', 'prototype_version_id': 'v1',
     'prototype_url': 'https://cdn.example.com/prototypes/proj_1/doc_2.html'},
]
#: Each object: its bytes, its headers (a PUT's names) and its tags.
OBJECTS: dict[str, tuple[bytes, dict[str, Any], dict[str, str]]] = {
    AVATAR: (b'\xff\xd8 an image', {'ContentType': 'image/jpeg', 'CacheControl': 'public, max-age=31536000, immutable',
                                    'Metadata': {'project-id': 'proj_1'}}, {'kind': 'avatar'}),
    RAW: (b'# Notes\nwhat we heard', {'ContentType': 'text/markdown', 'ContentDisposition': 'attachment'}, {}),
    EXTRACTED: (b'what we heard', {'ContentType': 'text/plain; charset=utf-8', 'ContentLanguage': 'en',
                                   'ContentEncoding': 'identity'}, {}),
    PAGE: (b'<html>a page</html>', {'ContentType': 'text/html; charset=utf-8',
                                    'Metadata': {'pin-submit-url': 'https://api.example.com/pins/pf_x'}}, {}),
}
#: The step's object counts once every object of ``OBJECTS`` is copied.
COPIED_OBJECTS = {'objects_copied': len(OBJECTS), 'objects_already': 0, 'objects_changed': 0, 'objects_missing': 0,
                  'objects_removed': 0}


@pytest.fixture
def deployment(script, monkeypatch):
    """The deployment of ``ROWS``, each of ``OBJECTS`` and a prototype draft's page in its raw bucket."""
    for dep in projects_deployment(script, monkeypatch, {'voc-projects': ROWS}):
        for key, (body, headers, tags) in {**OBJECTS, DRAFT: (b'<html>a draft</html>', {}, {})}.items():
            dep.s3.put_object(Bucket=RAW_BUCKET, Key=key, Body=body, ServerSideEncryption='aws:kms',
                              SSEKMSKeyId=dep.cmk, Tagging='&'.join(f'{k}={v}' for k, v in tags.items()), **headers)
        yield dep


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'projects', store, HOLDER, apply=apply)


def _object(dep, key: str) -> tuple[bytes, dict[str, Any], dict[str, str]] | None:
    """An object's bytes, the headers a copy keeps and its tags; None when it is not there."""
    try:
        got = dep.s3.get_object(Bucket=RAW_BUCKET, Key=key)
    except dep.s3.exceptions.NoSuchKey:
        return None
    kept = {name: got[name] for name in ('ContentType', 'CacheControl', 'ContentEncoding', 'ContentDisposition',
                                         'ContentLanguage', 'Metadata', 'SSEKMSKeyId', 'ServerSideEncryption')
            if got.get(name)}
    tags = {tag['Key']: tag['Value'] for tag in dep.s3.get_object_tagging(Bucket=RAW_BUCKET, Key=key)['TagSet']}
    return got['Body'].read(), kept, tags


def _keys(dep) -> set[str]:
    return {item['Key'] for item in dep.s3.list_objects_v2(Bucket=RAW_BUCKET).get('Contents', [])}


def test_each_object_is_copied_under_defaults_prefix_as_it_was(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert {name: report['families']['projects'][name] for name in COPIED_OBJECTS} == COPIED_OBJECTS
    for key in OBJECTS:
        source, copy = _object(deployment, key), _object(deployment, f'ws/{deployment.ws}/{key}')
        assert source is not None
        assert copy == source  # the bytes, every kept header, the owner stamp, the pin address, the tags, the key
        assert source[1]['SSEKMSKeyId'].endswith(deployment.cmk)  # under the same KMS key


def test_the_rows_name_the_copies_and_the_deployments_stay_as_they_are(script, deployment):
    _run(script, deployment.store)
    ws = deployment.ws
    copies = copies_of(deployment, deployment.projects)
    persona = copies[f'WS#{ws}#PROJECT#proj_1', 'PERSONA#per_1']
    document = copies[f'WS#{ws}#PROJECT#proj_1', 'PRODUCT_DOC#doc_1']
    prototype = copies[f'WS#{ws}#PROJECT#proj_1', 'PROTOTYPE#doc_2']
    assert persona['avatar_url'] == f's3://{RAW_BUCKET}/ws/{ws}/{AVATAR}'
    assert (document['s3_raw_key'], document['s3_extracted_key']) == (f'ws/{ws}/{RAW}', f'ws/{ws}/{EXTRACTED}')
    assert not {'prototype_etag', 'prototype_version_id', 'prototype_url'} & set(prototype)
    assert (prototype['document_id'], prototype['title']) == ('doc_2', 'Landing page')
    sources = rows_by_key(deployment.projects)
    assert all(sources[row['pk'], row['sk']] == row for row in ROWS)  # nothing of the deployment rewritten
    assert all((_object(deployment, key) or (b'',))[0] == body for key, (body, _h, _t) in OBJECTS.items())


def test_every_copy_is_under_defaults_prefix_and_a_draft_is_not_copied(script, deployment):
    """Default's hard delete sweeps ``ws/{d}/`` whole: every copy is there, reached with or without its row. A draft's
    page is named only by voc-jobs' job rows, never copied."""
    before = _keys(deployment)
    _run(script, deployment.store)
    made = _keys(deployment) - before
    assert made == {f'ws/{deployment.ws}/{key}' for key in OBJECTS}
    assert DRAFT in _keys(deployment)


def test_each_object_is_copied_before_the_row_that_names_it(script, deployment):
    order: list[str] = []
    real_object, real_put = deployment.store.copy_row_object, deployment.store.put_copy

    def copy_row_object(ws: str, move: Any, key: bytes, renew: Any) -> tuple[str, str]:
        order.append(f'object {move.source}')
        return real_object(ws, move, key, renew)

    def put_copy(table: str, item: dict[str, Any]) -> bool:
        order.append(f"row {item['sk']}")
        return real_put(table, item)

    _run(script, replace(deployment.store, copy_row_object=copy_row_object, put_copy=put_copy))
    assert order.index(f'object {AVATAR}') < order.index('row PERSONA#per_1')
    assert max(order.index(f'object {RAW}'), order.index(f'object {EXTRACTED}')) < order.index('row PRODUCT_DOC#doc_1')
    assert order.index(f'object {PAGE}') < order.index('row PROTOTYPE#doc_2')


def test_a_rerun_finds_each_copy_equal_and_writes_none_again(script, deployment):
    _run(script, deployment.store)
    versions = deployment.s3.list_object_versions(Bucket=RAW_BUCKET, Prefix='ws/')['Versions']
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    report = _run(script, deployment.store)
    counts = report['families']['projects']
    assert (counts['objects_copied'], counts['objects_already'], counts['copied']) == (0, 4, 0)
    assert deployment.s3.list_object_versions(Bucket=RAW_BUCKET, Prefix='ws/')['Versions'] == versions  # no new PUT


def test_a_source_gone_is_counted_missing_by_its_keyed_name_and_its_row_still_copied(script, deployment):
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=EXTRACTED)
    report = _run(script, deployment.store)
    counts = report['families']['projects']
    assert (counts['objects_copied'], counts['objects_missing']) == (3, 1)
    document = copies_of(deployment, deployment.projects)[f'WS#{deployment.ws}#PROJECT#proj_1', 'PRODUCT_DOC#doc_1']
    assert document['s3_extracted_key'] == f'ws/{deployment.ws}/{EXTRACTED}'  # missing in default, as now
    assert _object(deployment, f'ws/{deployment.ws}/{EXTRACTED}') is None
    record = _record(deployment)
    move = script.row_objects.Move(EXTRACTED, f'ws/{deployment.ws}/{EXTRACTED}')
    assert record['missing_count'] == 1
    assert _parts(deployment, 'missing') == [_hmac(deployment, {'missing': move.target})]


def test_a_dry_run_checks_each_object_and_writes_nothing(script, deployment):
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=PAGE)
    before = _keys(deployment), rows_by_key(deployment.projects)
    report = _run(script, deployment.store, apply=False)
    assert (report['outcome'], report['objects']) == ('would_copy', {'would_copy': 3, 'missing': 1})
    assert (_keys(deployment), rows_by_key(deployment.projects)) == before


@pytest.mark.parametrize('target', [
    'ws/ws_other/projects/x', 'projects/proj_1/x', 'ws/{ws}/projects/a//b', 'ws/{ws}/projects/a/../b', 'ws/{ws}/',
    'ws/{ws}//projects/x', 'ws/{ws}/projects/a/', 'ws/{ws}/projects/./b', 'ws/{ws}/raw/s3_import/x',
    'ws/{ws}/silver/x', 'ws/{ws}/other/x'],
    ids=['another-workspace', 'outside-every-prefix', 'an-empty-segment', 'a-dotdot-segment', 'none',
         'an-empty-first-segment', 'a-trailing-slash', 'a-dot-segment', 'the-import-originals', 'silver',
         'not-a-row-prefix'])
def test_a_row_objects_copy_is_only_ever_under_defaults_own_prefix(script, deployment, target):
    """The engine copies a row object to the move's own target only under default's prefix, its segments plain
    (migration_objects.py ``row_target``): ObjectRefused otherwise, nothing written."""
    listed = script.objects.listed_object(deployment.s3, RAW_BUCKET, RAW)
    assert listed is not None
    with pytest.raises(script.objects.ObjectRefused):
        script.objects.copy_object(deployment.s3, RAW_BUCKET, deployment.ws, 'projects', listed,
                                   target=target.format(ws=deployment.ws))
    assert {key for key in _keys(deployment) if key.startswith('ws/')} == set()


def _data_key(dep) -> bytes:
    return dep.store.migration_key(dep.ws, False)


def _hmac(dep, value: dict[str, Any]) -> str:
    """HMAC-SHA-256 under the migration's data key of ``value``'s compact, sorted JSON: the expected digest, worked
    out here, never by the code under test."""
    text = json.dumps(value, sort_keys=True, separators=(',', ':'), default=str)
    return hmac.new(_data_key(dep), text.encode('utf-8'), hashlib.sha256).hexdigest()


def _record(dep, page: int = 1) -> dict[str, Any]:
    return rows_by_key(dep.workspaces)[f'WS#{dep.ws}', f'MIGRATION#voc-projects#projects#digests#{page:06}#projects']


def _parts(dep, kind: str, page: int = 1) -> list[str]:
    """A page's object (or missing object) digests, read from the part records its page record counts, in order."""
    record = _record(dep, page)
    count = int(record['object_parts' if kind == 'objects' else 'missing_parts'])
    rows = rows_by_key(dep.workspaces)
    return [digest for index in range(count)
            for digest in unpacked(rows[f'WS#{dep.ws}', f"{record['sk']}#{kind}#{index:03}"])]


def _expected_digest(dep, target: str) -> str:
    """The keyed digest of the copy at ``target`` as the engine records an object (``object_record``: its key, its
    bytes' SHA-256 and its kept headers' digest), the bytes' digest worked out here."""
    script = dep.script
    got = dep.s3.get_object(Bucket=RAW_BUCKET, Key=target)
    body = got['Body'].read()
    tags = {tag['Key']: tag['Value'] for tag in dep.s3.get_object_tagging(Bucket=RAW_BUCKET, Key=target)['TagSet']}
    headers = script.objects.headers_digest(script.objects._headers(got), tags)
    return _hmac(dep, {'key': target, 'sha256': hashlib.sha256(body).hexdigest(), 'headers': headers})


def test_each_copys_digest_is_keyed_over_its_key_bytes_and_headers(script, deployment):
    deployment.script = script
    _run(script, deployment.store)
    record = _record(deployment)
    digests = _parts(deployment, 'objects')
    expected = [_expected_digest(deployment, f'ws/{deployment.ws}/{key}') for key in OBJECTS]
    assert (record['object_count'], sorted(digests)) == (4, sorted(expected))
    plain = {hashlib.sha256(body).hexdigest() for body, _h, _t in OBJECTS.values()}
    assert not plain & set(digests)  # never a plain hash of the bytes


def test_an_object_named_twice_on_a_page_is_copied_once(script, deployment):
    # The same page named again: a legacy PROTOTYPE# row and a typed row of one document.
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_2', 'document_type': 'prototype',
                                       'document_id': 'doc_2'})
    report = _run(script, deployment.store)
    counts = report['families']['projects']
    assert (counts['objects_copied'], counts['objects_already']) == (4, 0)
    assert _record(deployment)['object_count'] == 4


def test_each_page_records_its_own_objects_and_a_resume_carries_the_counts(script, deployment):
    """One row a page: each page's record holds that page's objects only, and the counts carry across runs."""
    store = replace(deployment.store, scan_page=one_row_a_page(deployment.store.scan_page))
    first = run_copy_step(script, 'projects', store, HOLDER, max_pages=3)
    assert first['outcome'] == 'more_pages'
    rest = run_copy_step(script, 'projects', store, HOLDER, max_pages=10)
    assert rest['outcome'] == 'copied'
    assert {name: rest['families']['projects'][name] for name in COPIED_OBJECTS} == COPIED_OBJECTS
    pages = rest['pages']
    counts = [int(_record(deployment, page)['object_count']) for page in range(1, pages + 1)]
    assert (sum(counts), max(counts)) == (4, 2)  # the product document's two on its page, one elsewhere


def test_a_prototype_series_bookkeeping_and_an_inline_prototype_name_no_object(script, deployment):
    """Only an S3-backed prototype of a project's partition has a page: a series' counter and allocations in its
    versions partition carry the same type, and the oldest prototypes keep their HTML inline (``content``)."""
    for row in ({'pk': 'DOCUMENT_VERSIONS#PROJECT#proj_1', 'sk': 'SERIES#prototype', 'document_type': 'prototype',
                 'next_version': 3},
                {'pk': 'DOCUMENT_VERSIONS#PROJECT#proj_1', 'sk': 'ALLOCATION#PROTOTYPE#a1', 'document_type': 'prototype',
                 'document_id': 'doc_7'},
                {'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_8', 'document_type': 'prototype', 'document_id': 'doc_8',
                 'content': '<html>inline</html>', 'prototype_url': 'https://cdn.example.com/x'}):
        deployment.projects.put_item(Item=row)
    report = _run(script, deployment.store)
    counts = report['families']['projects']
    assert (report['outcome'], counts['objects_copied'], counts['objects_missing']) == ('copied', 4, 0)
    inline = copies_of(deployment, deployment.projects)[f'WS#{deployment.ws}#PROJECT#proj_1', 'DOC#doc_8']
    assert (inline['content'], 'prototype_url' in inline) == ('<html>inline</html>', False)


def test_a_moved_prototype_version_names_the_pin_form_its_copy_keeps(script, deployment):
    """A version made before 3h-S7's store names no pin form (the deployment read it by its formula, ``form_id_of``);
    in default a version without one is refused its testers' card (project_validation_routes.py
    ``save_validation_form``, 7.373.00). The copy names the id the forms step copies its form under, the formula's, so
    the moved version's card saves in default; a version already naming its form keeps it."""
    # (a valid id that is not the formula's, so keeping it and overwriting it with the formula's tell apart)
    own_form = 'pf_00000000000000a3'
    assert own_form != prototype_pins.pin_form_id('doc_3')
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'PROTOTYPE#doc_3', 'document_id': 'doc_3',
                                       'document_type': 'prototype', 'title': 'Named form',
                                       prototype_pins.PIN_FORM_FIELD: own_form})
    # A version holding a value that is no pin form id gets the formula's; one without a document id gets none.
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'PROTOTYPE#doc_4', 'document_id': 'doc_4',
                                       'document_type': 'prototype', 'title': 'Bad form id',
                                       prototype_pins.PIN_FORM_FIELD: 'pf_bad'})
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'PROTOTYPE#doc_5', 'document_type': 'prototype',
                                       'title': 'No document id'})
    # An older document row of the prototype type (``DOC#``, never a version the Validate step reads): no stamp.
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_8', 'document_type': 'prototype',
                                       'document_id': 'doc_8', 'content': '<html>inline</html>'})
    _run(script, deployment.store)
    copies = copies_of(deployment, deployment.projects)
    assert prototype_pins.PIN_FORM_FIELD not in copies[f'WS#{deployment.ws}#PROJECT#proj_1', 'DOC#doc_8']
    moved = copies[f'WS#{deployment.ws}#PROJECT#proj_1', 'PROTOTYPE#doc_2']
    assert moved.get(prototype_pins.PIN_FORM_FIELD) == prototype_pins.pin_form_id('doc_2')
    assert prototype_pins.is_pin_form_id(moved[prototype_pins.PIN_FORM_FIELD])
    named = copies[f'WS#{deployment.ws}#PROJECT#proj_1', 'PROTOTYPE#doc_3']
    assert named[prototype_pins.PIN_FORM_FIELD] == own_form
    bad = copies[f'WS#{deployment.ws}#PROJECT#proj_1', 'PROTOTYPE#doc_4']
    assert bad[prototype_pins.PIN_FORM_FIELD] == prototype_pins.pin_form_id('doc_4')
    assert prototype_pins.PIN_FORM_FIELD not in copies[f'WS#{deployment.ws}#PROJECT#proj_1', 'PROTOTYPE#doc_5']
    assert prototype_pins.PIN_FORM_FIELD not in rows_by_key(deployment.projects)['PROJECT#proj_1', 'PROTOTYPE#doc_2']


def test_a_page_backed_prototype_dropping_its_url_keeps_its_html_format(script, deployment):
    """The generator reads a revision's base from its page when the row says ``prototype_format: 'html'`` or holds a
    ``prototype_url`` (jobs/document_generator/handler.py ``_prior_prototype_html``), else from ``content``: a row
    whose only sign was the URL the copy drops gets the format instead, so a revision in default still builds from
    its page, never from an empty ``content`` (the page is HTML, whatever format the row says). An inline row, and a
    page-backed one without a URL, are copied as they are: the generator's decision there does not change."""
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_8', 'document_type': 'prototype',
                                       'document_id': 'doc_8', 'content': '<html>inline</html>',
                                       'prototype_url': 'https://cdn.example.com/x'})
    _run(script, deployment.store)
    copies = copies_of(deployment, deployment.projects)
    page = copies[f'WS#{deployment.ws}#PROJECT#proj_1', 'PROTOTYPE#doc_2']
    inline = copies[f'WS#{deployment.ws}#PROJECT#proj_1', 'DOC#doc_8']
    assert (page.get('prototype_format'), 'prototype_url' in page) == ('html', False)
    assert ('prototype_format' in inline, 'prototype_url' in inline) == (False, False)
    row = {'pk': f'WS#{deployment.ws}#PROJECT#proj_1', 'sk': 'PROTOTYPE#doc_9', 'document_type': 'prototype',
           'document_id': 'doc_9', script.copier.MIGRATED_FROM: {'pk': 'PROJECT#proj_1', 'sk': 'PROTOTYPE#doc_9'}}
    url = {'prototype_url': 'https://cdn.example.com/y'}
    assert script.row_objects.rewritten({**row, **url, 'prototype_format': 'json'})['prototype_format'] == 'html'
    assert script.row_objects.rewritten({**row, **url, 'prototype_format': 'html'})['prototype_format'] == 'html'
    assert 'prototype_format' not in script.row_objects.rewritten(row)  # no URL: read from content before and after


def test_a_legacy_flat_avatar_goes_into_its_personas_folder(script, deployment):
    """A workspace's persona and project deletes list a persona's avatars in its folder: a flat legacy key is copied
    there (shared/avatar.py ``avatar_object_keys`` reads no flat key in a workspace)."""
    flat = 'avatars/per_2.png'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=flat, Body=b'png', ContentType='image/png')
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'PERSONA#per_2', 'name': 'Lee',
                                       'avatar_url': f's3://{RAW_BUCKET}/{flat}'})
    _run(script, deployment.store)
    ws = deployment.ws
    persona = copies_of(deployment, deployment.projects)[f'WS#{ws}#PROJECT#proj_1', 'PERSONA#per_2']
    assert persona['avatar_url'] == f's3://{RAW_BUCKET}/ws/{ws}/avatars/per_2/per_2.png'
    assert _object(deployment, f'ws/{ws}/avatars/per_2/per_2.png') == _object(deployment, flat)


@pytest.mark.parametrize(('sk', 'named'), [
    ('PERSONA#per_5', {'avatar_url': f's3://{RAW_BUCKET}/avatars/per_5/../other.jpeg'}),
    ('PERSONA#per_5', {'avatar_url': f's3://{RAW_BUCKET}/avatars/per_5//x.jpeg'}),
    ('PERSONA#per_5', {'avatar_url': f's3://{RAW_BUCKET}/avatars/per_5/x%2F.jpeg'}),
    ('PERSONA#per_5', {'s3_raw_key': 'projects/proj_1/product_docs/raw/../../../proj_2/x.md'}),
    ('PERSONA#per_2', {'avatar_url': f's3://{RAW_BUCKET}/avatars/per_3.png'}),  # another persona's flat key
    ('PERSONA#per_2', {'avatar_url': f's3://{RAW_BUCKET}/avatars/.png'}),
    ('PERSONA#per_2', {'avatar_url': f's3://{RAW_BUCKET}/avatars/...png'}),
    ('PERSONA#per_2', {'avatar_url': f's3://{RAW_BUCKET}/{AVATAR}'}),  # another persona's folder: one key for two
    ('META', {'avatar_url': f's3://{RAW_BUCKET}/avatars/META.png'}),  # a row that is no persona
    ('PERSONA#per.6', {'avatar_url': f's3://{RAW_BUCKET}/avatars/per.6/x.jpeg'}),  # an id not shaped like one
], ids=['dot-dot', 'doubled-slash', 'percent', 'a-document-key-climbing-out', 'another-personas-flat-key',
        'a-flat-key-with-no-name', 'a-flat-key-of-dots', 'another-personas-folder', 'a-row-that-is-no-persona',
        'a-persona-id-not-shaped-like-one'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_reference_the_copy_cannot_follow_refuses_before_any_read(script, deployment, sk, named, apply):
    """A key that is not plain names another place than it reads, and an avatar copy lands in its own persona's folder
    only (where that persona's delete lists it, and no two personas' copies share a key): anything else is refused."""
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': sk, **named})
    before = _keys(deployment)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report['reason']) == ('refused', 'object_elsewhere')
    assert _keys(deployment) == before


class _Answering:
    """An S3 client answering one call by ``answer`` (given the real client and the request), or with a ClientError
    of ``code``; every other call the real client's."""

    def __init__(self, s3: Any, call: str, code: str = '', answer: Any = None) -> None:
        self._s3, self._call, self._code, self._answer = s3, call, code, answer

    def __getattr__(self, name: str) -> Any:
        if name != self._call:
            return getattr(self._s3, name)
        if self._answer is not None:
            return lambda **request: self._answer(self._s3, **request)
        from botocore.exceptions import ClientError

        def refuse(**_request: Any) -> None:
            raise ClientError({'Error': {'Code': self._code, 'Message': 'no'}}, name)
        return refuse


@pytest.mark.parametrize(('call', 'code'), [('put_object', 'AccessDenied'), ('get_object', 'AccessDenied'),
                                            ('get_object', 'SlowDown'), ('put_object', 'ConditionalRequestConflict')],
                         ids=['a-refused-put', 'a-refused-get', 'a-throttled-get', 'a-write-in-flight'])
def test_a_failure_other_than_an_absent_key_is_raised_never_read_as_a_copy(script, deployment, call, code):
    """Only a not-there means missing: any other error goes up (the step's error), never counted, never a copy."""
    from botocore.exceptions import ClientError

    move = script.row_objects.Move(RAW, f'ws/{deployment.ws}/{RAW}')
    with pytest.raises(ClientError):
        script.row_objects.copy_row_object(_Answering(deployment.s3, call, code), RAW_BUCKET, deployment.ws, move,
                                           b'k' * 32, lambda: None)
    assert _object(deployment, move.target) is None


def test_a_head_error_other_than_absent_is_raised_by_the_dry_runs_check(script, deployment):
    from botocore.exceptions import ClientError

    with pytest.raises(ClientError):
        script.objects.listed_object(_Answering(deployment.s3, 'head_object', '403'), RAW_BUCKET, RAW)
    assert script.objects.listed_object(deployment.s3, RAW_BUCKET, 'projects/proj_1/product_docs/none') is None


def test_a_legacy_prototype_known_by_its_sort_key_has_its_page_copied(script, deployment):
    """Legacy rows carry no ``document_type``: the app reads a ``PROTOTYPE#`` row as a prototype
    (shared/document_versions.py ``managed_document_type``), so its page is copied too."""
    page = 'prototypes/proj_1/doc_9.html'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=page, Body=b'<html>legacy</html>', ContentType='text/html')
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'PROTOTYPE#doc_9', 'document_id': 'doc_9',
                                       'prototype_etag': '"e"'})
    report = _run(script, deployment.store)
    assert report['families']['projects']['objects_copied'] == 5
    assert _object(deployment, f'ws/{deployment.ws}/{page}') == _object(deployment, page)
    legacy = copies_of(deployment, deployment.projects)[f'WS#{deployment.ws}#PROJECT#proj_1', 'PROTOTYPE#doc_9']
    assert 'prototype_etag' not in legacy


def test_a_prototype_row_without_its_id_names_no_page_and_is_copied(script, deployment):
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_10', 'document_type': 'prototype',
                                       'title': 'no id'})
    report = _run(script, deployment.store)
    counts = report['families']['projects']
    assert (report['outcome'], counts['objects_copied'], counts['objects_missing']) == ('copied', 4, 0)
    assert (f'WS#{deployment.ws}#PROJECT#proj_1', 'DOC#doc_10') in copies_of(deployment, deployment.projects)


def test_a_typed_avatar_url_names_no_object_and_is_copied_as_it_is(script, deployment):
    """The readers answer any non-``s3://`` avatar as none (api/projects.py): such a value names no object of the
    bucket's, so the row is copied with it as it was."""
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_1', 'sk': 'PERSONA#per_4', 'name': 'Kim',
                                       'avatar_url': 'https://cdn.example.com/a.png'})
    report = _run(script, deployment.store)
    assert report['families']['projects']['objects_copied'] == 4
    persona = copies_of(deployment, deployment.projects)[f'WS#{deployment.ws}#PROJECT#proj_1', 'PERSONA#per_4']
    assert persona['avatar_url'] == 'https://cdn.example.com/a.png'


@pytest.mark.parametrize('keys', [
    {'s3_raw_key': 'projects/proj_1/product_docs/raw/doc_2.md'},  # another document's
    {'s3_raw_key': 'projects/proj_1/product_docs/notes/doc_1.md'},  # not its raw or source folder
    {'s3_extracted_key': 'projects/proj_1/product_docs/extracted/doc_1.md'},  # not its extracted key
    {'s3_raw_key': 'projects/proj_1/product_docs/raw/doc_1'},  # no extension of its own
    {'s3_raw_key': 'projects/proj_1/product_docs/raw/doc_1.m-d'},  # an extension no writer gives
    {'sk': 'doc_1'},  # the keys on a row that is no product document's
], ids=['another-documents', 'another-folder', 'another-extracted-key', 'no-extension', 'an-odd-extension',
        'a-row-that-is-no-product-document'])
def test_a_product_documents_key_not_its_own_refuses(script, deployment, keys):
    """The readers build a document's keys from its ids (shared/product_sources.py): a stored key naming any other
    object is one they never ask for, refused rather than copied."""
    deployment.projects.put_item(Item={**ROWS[3], **keys})
    report = _run(script, deployment.store)
    assert (report['status'], report['reason']) == ('refused', 'object_elsewhere')


def test_a_documents_source_file_is_its_own_key_too(script, deployment):
    source = 'projects/proj_1/product_docs/source/doc_1.pdf'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=source, Body=b'%PDF', ContentType='application/pdf')
    deployment.projects.put_item(Item={**ROWS[3], 's3_raw_key': source})
    report = _run(script, deployment.store)
    assert (report['outcome'], report['families']['projects']['objects_copied']) == ('copied', 4)
    assert _object(deployment, f'ws/{deployment.ws}/{source}') == _object(deployment, source)


def test_a_pages_object_digests_are_kept_in_parts_its_record_counts(script, deployment, monkeypatch):
    """One page's rows may name more objects than there are rows: their digests go in part records of their own, so
    each stays under DynamoDB's item size; the page record counts the parts."""
    monkeypatch.setattr(script.copier, 'OBJECT_PART', 3)
    _run(script, deployment.store)
    record = _record(deployment)
    assert (record['object_count'], record['object_parts'], record['missing_parts']) == (4, 2, 0)
    assert 'object_digests' not in record
    assert len(_parts(deployment, 'objects')) == 4


def _renewals(answers: list[bool]) -> tuple[list[str], Any]:
    """A ``renew_lock`` answering ``answers`` in turn (True after them), and the holders it was asked for."""
    asked: list[str] = []

    def renew(holder: str) -> bool:
        asked.append(holder)
        return answers[len(asked) - 1] if len(asked) <= len(answers) else True
    return asked, renew


def test_a_hold_lost_before_an_objects_write_stops_the_page_before_its_rows(script, deployment):
    """The hold is renewed before each object's write (the engine's ``renew``): a hold lost stops the page there,
    nothing more written, its rows unwritten (every copy so far under default's prefix, which the hard delete
    sweeps)."""
    # the page's before its first item write (7.521.00), before the first object's write, after the first object,
    # before the second object's write
    asked, renew = _renewals([True, True, True, False])
    report = _run(script, replace(deployment.store, renew_lock=renew))
    assert (report['status'], report['reason'], asked) == ('refused', 'migration_lock', [HOLDER] * 4)
    assert not any(sk.startswith(('PERSONA#', 'PRODUCT_DOC#', 'PROTOTYPE#'))
                   for _pk, sk in copies_of(deployment, deployment.projects))
    made = {key for key in _keys(deployment) if key.startswith('ws/')}
    assert len(made) == 1  # the first object's write, then the renewal that found the hold lost
    assert made <= {f'ws/{deployment.ws}/{key}' for key in OBJECTS}


def test_a_held_hold_is_renewed_before_each_write_and_after_each_object(script, deployment):
    """A first run renews the hold before the page's first write and before its checkpoint, whatever the page holds
    (7.521.00), before each object's write (the engine's ``renew``) and after each object, written or found
    ``already`` (``_move_objects``), so a renewal comes before the page's rows too."""
    asked, renew = _renewals([])
    report = _run(script, replace(deployment.store, renew_lock=renew))
    assert (report['outcome'], report['families']['projects']['objects_copied']) == ('copied', 4)
    # one before the page's writes, one before each of the four object writes, one after each object (the last
    # before the rows), one before the checkpoint
    assert asked == [HOLDER] * 10


def test_a_rerun_renews_the_hold_after_each_object_it_finds_already(script, deployment):
    """A rerun writes no object (each ``already``), yet compares each source with its copy, both read whole: the hold
    is renewed after each object all the same, so a page of many large objects never lets it go stale, and before
    the page's writes and its checkpoint as every page (7.521.00)."""
    _run(script, deployment.store)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    asked, renew = _renewals([])
    report = _run(script, replace(deployment.store, renew_lock=renew))
    assert (report['outcome'], report['families']['projects']['objects_already']) == ('copied', 4)
    assert asked == [HOLDER] * 6  # the page's two, one after each object, none before an object write (none made)


def test_a_hold_lost_on_a_rerun_stops_the_page_before_any_object_is_compared(script, deployment):
    """A rerun writes no object: its first renewal, before the page's writes (7.521.00), finding the hold lost stops
    the page there, no object compared and no row written again."""
    _run(script, deployment.store)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    before = copies_of(deployment, deployment.projects)
    asked, renew = _renewals([False])
    compared: list[Any] = []
    real_object = deployment.store.copy_row_object

    def copy_row_object(ws: str, move: Any, key: bytes, renew_hold: Any) -> tuple[str, str]:
        compared.append(move)
        return real_object(ws, move, key, renew_hold)

    report = _run(script, replace(deployment.store, renew_lock=renew, copy_row_object=copy_row_object))
    assert (report['status'], report['reason'], asked) == ('refused', 'migration_lock', [HOLDER])
    assert compared == []  # of the page's 4 objects: the lost hold stops it before the first
    assert copies_of(deployment, deployment.projects) == before


def test_a_hold_lost_after_the_first_object_a_rerun_finds_already_stops_the_page_there(script, deployment):
    """A rerun writes no object: its renewal after the first object it finds ``already`` finding the hold lost stops
    the page there, nothing more compared and no row written again."""
    _run(script, deployment.store)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    before = copies_of(deployment, deployment.projects)
    asked, renew = _renewals([True, False])  # the page's own, then after the first object
    compared: list[Any] = []
    real_object = deployment.store.copy_row_object

    def copy_row_object(ws: str, move: Any, key: bytes, renew_hold: Any) -> tuple[str, str]:
        compared.append(move)
        return real_object(ws, move, key, renew_hold)

    report = _run(script, replace(deployment.store, renew_lock=renew, copy_row_object=copy_row_object))
    assert (report['status'], report['reason'], asked) == ('refused', 'migration_lock', [HOLDER] * 2)
    assert len(compared) == 1  # of the page's 4 objects: the lost hold stops it after the first
    assert copies_of(deployment, deployment.projects) == before


def test_a_source_deleted_since_its_copy_leaves_the_copy_for_the_delta(script, deployment):
    """A source the owner deleted after an earlier run copied it: the copy stays (never read as missing), counted
    ``objects_removed``, and its key's digest recorded of its own kind (``removed``), for M3's delta to drop it as the
    design says and its verify to tell it from an object never copied."""
    _run(script, deployment.store)
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=EXTRACTED)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    report = _run(script, deployment.store)
    counts = report['families']['projects']
    assert (counts['objects_removed'], counts['objects_changed'], counts['objects_missing'],
            counts['objects_already']) == (1, 0, 0, 3)
    assert _object(deployment, f'ws/{deployment.ws}/{EXTRACTED}') is not None
    assert _parts(deployment, 'missing') == [_hmac(deployment, {'removed': f'ws/{deployment.ws}/{EXTRACTED}'})]


def test_a_changed_copys_digest_is_of_the_copy_default_holds_and_its_part_counted(script, deployment):
    """The page records what default holds, as the engine digests a changed row's (``copy_page``): M3's verify reading
    default back finds it equal, the delta finds the source's differing. Each part record counts its own digests."""
    deployment.script = script
    target = f'ws/{deployment.ws}/{RAW}'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=target, Body=b'an older upload', ContentType='text/markdown')
    _run(script, deployment.store)
    assert _object(deployment, target) is not None  # the earlier copy left as it is, never overwritten
    assert _expected_digest(deployment, target) in _parts(deployment, 'objects')  # under the run's own data key
    part = rows_by_key(deployment.workspaces)[f'WS#{deployment.ws}', f"{_record(deployment)['sk']}#objects#000"]
    assert (part['count'], part['kind']) == (4, 'objects')


@pytest.mark.parametrize('changed', [
    {'Body': b'something else'},
    {'Body': OBJECTS[RAW][0], 'ContentType': 'text/plain'},  # same bytes, another header
], ids=['other-bytes', 'other-headers'])
def test_an_earlier_copy_of_a_source_changed_since_is_counted_and_never_overwritten(script, deployment, changed):
    """Nothing but the migration writes under a migrating default's prefix: a copy there that is not the source's
    now is the migration's own earlier one of a source changed since (a page redone after a stop, a prototype's page
    republished at its key). It is counted ``objects_changed`` and left as it is for M3's delta, as a row's
    ``changed``; the step goes on (the engine's ``changed_ok``)."""
    target = f'ws/{deployment.ws}/{RAW}'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=target, ServerSideEncryption='aws:kms', SSEKMSKeyId=deployment.cmk,
                             **{'ContentType': OBJECTS[RAW][1]['ContentType'],
                                'ContentDisposition': 'attachment', **changed})
    there = _object(deployment, target)
    report = _run(script, deployment.store)
    counts = report['families']['projects']
    assert (report['outcome'], counts['objects_changed'], counts['objects_copied']) == ('copied', 1, 3)
    assert _object(deployment, target) == there  # never overwritten
    assert (f'WS#{deployment.ws}#PROJECT#proj_1', 'PRODUCT_DOC#doc_1') in copies_of(deployment, deployment.projects)


@pytest.mark.parametrize('between', ['replaced', 'removed'])
def test_a_source_replaced_between_its_head_and_its_get_stops_the_page_and_a_rerun_copies_it(script, deployment,
                                                                                            between):
    """The engine reads the version its HEAD saw (``IfMatch``): a source replaced or removed in between stops the step
    by name (``object_changed``), the page's rows unwritten and its checkpoint not moved; a rerun copies it."""
    real = deployment.s3

    class Between:
        def __getattr__(self, name: str) -> Any:
            return getattr(real, name)

        def get_object(self, **request: Any) -> Any:
            if request.get('Key') == RAW and 'IfMatch' in request:
                if between == 'replaced':
                    real.put_object(Bucket=RAW_BUCKET, Key=RAW, Body=b'republished', ContentType='text/plain')
                else:
                    real.delete_object(Bucket=RAW_BUCKET, Key=RAW)
            return real.get_object(**request)

    store = replace(deployment.store, copy_row_object=lambda ws, move, key, renew: script.row_objects.copy_row_object(
        Between(), RAW_BUCKET, ws, move, key, renew))
    report = _run(script, store)
    assert (report['status'], report.get('reason')) == ('refused', 'object_changed')
    assert not any(sk.startswith(('PERSONA#', 'PRODUCT_DOC#')) for _pk, sk in copies_of(deployment, deployment.projects))
    assert rows_by_key(deployment.workspaces).get((f'WS#{deployment.ws}', 'MIGRATION#voc-projects#projects')) is None
    again = _run(script, deployment.store)
    assert again['outcome'] == 'copied'


def test_a_read_shorter_than_its_object_is_never_put(script, deployment):
    """A GET whose bytes end before the object's length stops before any write (the engine's ObjectChanged): never a
    part copied, which a rerun would count ``changed``."""
    def shorter(s3: Any, **request: Any) -> dict[str, Any]:
        got = s3.get_object(**request)
        return {**got, 'ContentLength': int(got['ContentLength']) + 1}

    move = script.row_objects.Move(RAW, f'ws/{deployment.ws}/{RAW}')
    with pytest.raises(script.objects.ObjectChanged):
        script.row_objects.copy_row_object(_Answering(deployment.s3, 'get_object', answer=shorter), RAW_BUCKET,
                                           deployment.ws, move, b'k' * 32, lambda: None)
    assert _object(deployment, move.target) is None

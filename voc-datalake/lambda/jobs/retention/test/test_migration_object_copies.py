"""voc-retention reaches the migration's copies of the deployment's objects (3h-M2g1; TENETS.md D5).

While the migration copies into ``default`` (``migrating``: shared/platform_workspaces.py ``migrating_default``), M2's
object copy holds the deployment's ``raw/`` and ``silver/`` objects at the same keys below ``ws/{d}/``, and no item in
default points at them yet. An erasure finds raw objects only through an item, under its own scope's root, so every
run that deletes a deployment item's objects deletes their copies too; a whole-source erasure sweeps the copies of
its folders; a whole file or a folder listed for review is listed with its copy (docs/multi-workspace.md, M2g1).
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final, cast
from unittest.mock import MagicMock

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import boards, copies, handler, members
from jobs.retention.test.conftest import BUCKET, DeploymentJobs, days_ago, put_feedback
from jobs.retention.test.test_every_copy import _board_rows
from jobs.retention.test.test_radar_workspace_erasure import _present, _store
from jobs.retention.test.test_whole_file_review import _put, _uri
from jobs.retention.test.test_workspace_erasure import WS, WS_TWO
from shared import retention
from shared.platform_workspaces import create_default
from shared.test.source_profile_fixtures import put_moved_windows
from shared.ws_repo import WorkspaceScope

JOB_ID: Final = 'er_00000000c0de'
BASIS: Final = 'GDPR art. 17 request #456'
JANE: Final = 'jane@example.com'
DAY: Final = '2026/01/01'
DIGEST: Final = '0123456789abcdef'
UPLOAD_JOB: Final = '0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60'


def _default(aws: dict[str, Any]) -> str:
    """The migration's default, ``migrating`` (M2b's create_default)."""
    return create_default(aws['workspaces'], '2025-01-01T00:00:00+00:00')


def _activate(aws: dict[str, Any], ws: str) -> None:
    aws['workspaces'].update_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                  ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})


def _item_objects(aws: dict[str, Any], feedback_id: str, source: str = 'web') -> list[str]:
    """A deployment item's own objects: its legacy archive, a version in its folder, a kept Silver version."""
    return [_put(aws, f'raw/{source}/{DAY}/{feedback_id}.json'),
            _put(aws, f'raw/{source}/{DAY}/{feedback_id}/{DIGEST}.json'),
            _put(aws, f'silver/{source}/{feedback_id}/20260101T000000000000Z-0a0b0c0d.json')]


def _copies(aws: dict[str, Any], ws: str, keys: list[str]) -> list[str]:
    """M2's object copy of ``keys`` in ``ws``: the same keys below ``ws/{d}/``."""
    return [_put(aws, f'ws/{ws}/{key}') for key in keys]


def _item(aws: dict[str, Any], feedback_id: str, source: str = 'web', **extra: Any) -> list[str]:
    """A deployment item by Jane, archived in the versioned layout, with its objects."""
    objects = _item_objects(aws, feedback_id, source)
    put_feedback(aws, feedback_id, source, author='Jane', metadata={'email': JANE},
                 s3_raw_uri=_uri(objects[1]), **extra)
    return objects


def _keys(aws: dict[str, Any]) -> set[str]:
    """Every key with a version holding data, every page."""
    found: set[str] = set()
    for page in aws['s3'].get_paginator('list_object_versions').paginate(Bucket=BUCKET):
        found.update(entry['Key'] for entry in page.get('Versions', []))
    return found


_job = DeploymentJobs(JOB_ID, BASIS)


def _copy_deleter(aws: dict[str, Any], **fields: Any) -> tuple[dict[str, Any], copies.ItemDeleter]:
    """An erasure run (``fields``, nothing deleted or listed yet) and its item deleter, with default's copies (``COPY``)."""
    run = {'mode': 'erase', **fields, 'deleted_items': 0, 'deleted_objects': 0, 'review_files': []}
    return run, copies.ItemDeleter(run, aws['s3'], BUCKET, {'feedback': aws['feedback']}, COPY)


def _pasted_with_its_copy(aws: dict[str, Any], **extra: Any) -> tuple[str, str]:
    """A pasted file with its copy in the migrating default, and one item from it (``extra`` its fields): both keys."""
    default = _default(aws)
    paste = _put(aws, f'raw/manual_import/{DAY}/{UPLOAD_JOB}.json')
    [copy] = _copies(aws, default, [paste])
    put_feedback(aws, 'p0', 'manual_import', **extra, source_id=f'manual-{UPLOAD_JOB}-0', s3_raw_uri=_uri(paste))
    return paste, copy


def _review(aws: dict[str, Any]) -> list[str]:
    row = aws['aggregates'].get_item(Key={'pk': 'JOB#erasure', 'sk': JOB_ID})['Item']
    return list(row.get('files_needing_review', {}).get('keys', []))


def _whole_source(aws: dict[str, Any], worker_context: Any, source: str) -> dict[str, Any]:
    """A whole-source erasure of ``source``, run: its result."""
    return handler.handle_event(_job(aws, 'source', source, source=source), worker_context)


def _gone_none_listed(aws: dict[str, Any], *keys: str) -> bool:
    """Every one of ``keys`` deleted, and no file listed for review."""
    return not set(keys) & _keys(aws) and _review(aws) == []


@pytest.mark.parametrize(('field', 'value'), [('author', 'Jane'), ('email', JANE), ('source_id', 'f1')])
def test_an_erasure_of_a_deployment_item_deletes_its_objects_copies_in_the_migrating_default(
        aws, worker_context, field, value):
    default = _default(aws)
    jane = _item(aws, 'f1')
    copied = _copies(aws, default, jane)
    other = _item_objects(aws, 'f2')
    others_copies = _copies(aws, default, other)
    put_feedback(aws, 'f2', author='John', s3_raw_uri=_uri(other[1]))

    result = handler.handle_event(_job(aws, field, value), worker_context)

    assert (result['status'], result['deleted_items']) == ('completed', 1)
    assert _keys(aws) == {*other, *others_copies}
    assert not set(copied) & _keys(aws)
    assert result['deleted_objects'] == len(jane) + len(copied)


def test_the_legacy_archives_copy_is_its_exact_key(aws, worker_context):
    """A key the legacy one prefixes is another object, never the item's: kept, as the deployment's own rule keeps it."""
    default = _default(aws)
    _copies(aws, default, _item(aws, 'f1'))
    neighbour = _put(aws, f'ws/{default}/raw/web/{DAY}/f1.json.gz')

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert _keys(aws) == {neighbour}


def test_a_retention_window_deletes_the_copies_of_an_expired_items_objects(aws, worker_context):
    put_moved_windows(aws['aggregates'], [{'id': 'web', 'retention_days': 30, 'retention_legal_basis': BASIS}])
    default = _default(aws)
    old = _item_objects(aws, 'old')
    copied = _copies(aws, default, old)
    put_feedback(aws, 'old', date=days_ago(400), s3_raw_uri=_uri(old[0]))

    handler.handle_event({'mode': 'retention'}, worker_context)

    assert _keys(aws) == set()
    assert copied  # every copy was there before the run


def test_a_default_no_longer_migrating_keeps_the_copies(aws, worker_context):
    """M2's window, default ``migrating``: M3 extends the reach past the mark before it writes ``active``."""
    default = _default(aws)
    copied = _copies(aws, default, _item(aws, 'f1'))
    _activate(aws, default)

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert _keys(aws) == set(copied)


def test_with_no_default_only_the_deployments_objects_go(aws, worker_context):
    _item(aws, 'f1')
    kept = _put(aws, f'ws/{WS}/raw/web/{DAY}/f1.json')  # a workspace's object at the same key: never the copy

    result = handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert (_keys(aws), result['deleted_objects']) == ({kept}, 3)


def test_a_workspace_items_delete_never_reaches_the_copies(aws, worker_context):
    """An erasure by email reaches a workspace's item with its own objects: never default's copies of the
    deployment's, even at the same relative keys."""
    default = _default(aws)
    copied = _copies(aws, default, _item_objects(aws, 'w1'))
    own = _put(aws, f'ws/{WS}/raw/web/{DAY}/w1/{DIGEST}.json')
    aws['feedback'].put_item(Item={
        'pk': f'WS#{WS}#SOURCE#web', 'sk': 'FEEDBACK#w1', 'feedback_id': 'w1', 'source_id': 'w1',
        'source_platform': 'web', 'date': days_ago(1), 'metadata': {'email': JANE}, 's3_raw_uri': _uri(own),
        'gsi1pk': f'WS#{WS}#DATE#{days_ago(1)}'})

    handler.handle_event(_job(aws, 'email', JANE), worker_context)

    assert own not in _keys(aws)
    assert set(copied) <= _keys(aws)


def test_a_job_that_names_a_workspace_never_reads_the_migrating_default():
    listing = MagicMock()
    walk = MagicMock(run={'workspace_id': WS}, tables={'workspace_members': listing})
    assert handler._migration_copy(walk) is None
    listing.get_item.assert_not_called()


def test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only(aws, worker_context):
    default = _default(aws)
    orphans = [f'raw/web/{DAY}/gone.json', 'silver/web/gone/20260101T000000000000Z-0a0b0c0d.json']
    copied = _copies(aws, default, [*_item(aws, 'f1'), *orphans])
    other_source = _copies(aws, default, [f'raw/web_shop/{DAY}/s1.json', 'silver/web_shop/s1/v.json'])

    result = handler.handle_event(_job(aws, 'source', 'web', source='web'), worker_context)

    assert result['status'] == 'completed'
    assert _keys(aws) == set(other_source)
    assert copied


def test_a_whole_source_erasure_deletes_the_copy_of_the_csv_upload_it_deletes(aws, worker_context):
    default = _default(aws)
    upload = _put(aws, f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    [copy] = _copies(aws, default, [upload])
    neighbour = _put(aws, f'{copy}.bak')
    put_feedback(aws, 'c1', 'tickets', s3_raw_uri=_uri(upload))
    put_feedback(aws, 'c2', 'tickets', s3_raw_uri=_uri(upload))

    result = _whole_source(aws, worker_context, 'tickets')

    assert _gone_none_listed(aws, upload, copy)
    assert neighbour in _keys(aws)
    assert result['deleted_objects'] == 2  # each once, though two items came from the file


def test_the_copy_of_an_upload_is_deleted_once_for_all_its_items(aws):
    """Every item of an upload names its file: the copy is deleted (and listed) once a run, as the file is."""
    upload = f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv'
    deleter = _copy_deleter(aws, field='source', source='tickets')[1]
    with pytest.MonkeyPatch.context() as patched:
        deleted = MagicMock(return_value=1)
        patched.setattr(retention, 'delete_whole_upload_copy', deleted)
        for n in range(3):
            item = {'pk': 'SOURCE#tickets', 'sk': f'FEEDBACK#c{n}', 'feedback_id': f'c{n}', 'source_id': f'c{n}',
                    'source_platform': 'tickets', 's3_raw_uri': _uri(upload)}
            deleter._whole_upload(item)
    deleted.assert_called_once_with(aws['s3'], BUCKET, upload, COPY)


def test_a_workspace_items_link_to_a_deployment_file_never_names_its_copy(aws, worker_context):
    """A workspace item's ``s3_raw_uri`` under ``raw/`` is an unknown copy, listed as it is: the migration's copy of
    that key is the deployment's, reached through the deployment's own items only."""
    default = _default(aws)
    upload = _put(aws, f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    [copy] = _copies(aws, default, [upload])
    aws['feedback'].put_item(Item={
        'pk': f'WS#{WS}#SOURCE#web', 'sk': 'FEEDBACK#w1', 'feedback_id': 'w1', 'source_id': 'w1',
        'source_platform': 'web', 'date': days_ago(1), 'metadata': {'email': JANE}, 's3_raw_uri': _uri(upload),
        'gsi1pk': f'WS#{WS}#DATE#{days_ago(1)}'})

    handler.handle_event(_job(aws, 'email', JANE), worker_context)

    assert _review(aws) == [upload]
    assert copy in _keys(aws)


def test_a_kept_whole_file_is_listed_with_its_copy(aws, worker_context):
    default = _default(aws)
    upload = _put(aws, f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    [copy] = _copies(aws, default, [upload])
    put_feedback(aws, 'c1', 'tickets', author='Jane', s3_raw_uri=_uri(upload))

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert {upload, copy} <= _keys(aws)
    assert _review(aws) == [upload, copy]


def test_a_paste_files_copy_is_listed_by_an_erasure_that_is_not_its_sources(aws, worker_context):
    paste, copy = _pasted_with_its_copy(aws, author='Jane')

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert {paste, copy} <= _keys(aws)
    assert _review(aws) == [paste, copy]


def test_a_whole_source_erasure_lists_the_copy_of_a_file_outside_its_folder(aws, worker_context):
    """A form import's original the item came from is neither a CSV / JSON upload nor under ``raw/{source}/``: the
    file and its copy are listed, never deleted."""
    default = _default(aws)
    original = _put(aws, f'raw/feedback_form/import/frm_0000000000aa/{UPLOAD_JOB}.csv')
    [copy] = _copies(aws, default, [original])
    put_feedback(aws, 't1', 'tickets', s3_raw_uri=_uri(original))

    handler.handle_event(_job(aws, 'source', 'tickets', source='tickets'), worker_context)

    assert {original, copy} <= _keys(aws)
    assert _review(aws) == [original, copy]


def test_an_s3_import_items_originals_copy_not_made_yet_is_not_listed(aws, worker_context):
    _default(aws)
    _put(aws, 'raw/s3_import/2026/01/01/batch.csv')
    put_feedback(aws, 's1', 'S3 - Exports', author='Jane')

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert _review(aws) == ['raw/s3_import/']


def _upload_reviewed_with(aws: dict[str, Any], worker_context, beside: str = '') -> tuple[str, list[str]]:
    """Jane's upload linked from one item while default migrates (``beside``, a suffix: another object at the
    copy's key plus it), erased: the upload and what is listed for review."""
    default = _default(aws)
    upload = _put(aws, f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    if beside:
        _put(aws, f'ws/{default}/{upload}{beside}')
    put_feedback(aws, 'c1', 'tickets', author='Jane', s3_raw_uri=_uri(upload))
    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)
    return upload, _review(aws)


def test_a_copy_not_made_yet_is_not_listed(aws, worker_context):
    upload, reviewed = _upload_reviewed_with(aws, worker_context)
    assert reviewed == [upload]


def test_a_paste_file_under_the_erased_source_is_left_to_the_sweep_of_its_copy(aws, worker_context):
    paste, copy = _pasted_with_its_copy(aws)

    _whole_source(aws, worker_context, 'manual_import')

    assert _gone_none_listed(aws, paste, copy)


def test_an_s3_imports_originals_folder_is_listed_with_its_copy(aws, worker_context):
    default = _default(aws)
    _put(aws, 'raw/s3_import/2026/01/01/batch.csv')
    _copies(aws, default, ['raw/s3_import/2026/01/01/batch.csv'])
    put_feedback(aws, 's1', 'S3 - Exports', author='Jane')

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert _review(aws) == ['raw/s3_import/', f'ws/{default}/raw/s3_import/']


def test_a_whole_source_erasure_of_s3_import_lists_the_originals_copy_and_never_deletes_it(aws, worker_context):
    """Default's ``raw/s3_import/`` is under the worker's Deny (lib/stacks/retention-worker.ts
    ``DenyWorkspaceImportOriginalDeletes``: one original holds many people's rows), so its copy is listed, as a
    workspace's originals are; the deployment's own originals and the Silver copies are swept."""
    default = _default(aws)
    original = _put(aws, f'raw/s3_import/{DAY}/batch__feedback/{DIGEST}.csv')
    [kept] = _copies(aws, default, [original])
    [silver] = _copies(aws, default, ['silver/s3_import/i1/20260101T000000000000Z-0a0b0c0d.json'])

    result = handler.handle_event(_job(aws, 'source', 's3_import', source='s3_import'), worker_context)

    assert result['status'] == 'completed'
    assert _keys(aws) == {kept}
    assert silver not in _keys(aws)
    assert _review(aws) == [f'ws/{default}/raw/s3_import/']


def test_an_items_own_archive_copy_under_the_import_originals_is_listed_not_deleted(aws, worker_context):
    default = _default(aws)
    own = _put(aws, f'raw/s3_import/{DAY}/i1.json')
    [copy] = _copies(aws, default, [own])
    put_feedback(aws, 'i1', 's3_import', author='Jane', s3_raw_uri=_uri(own))

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert _keys(aws) == {copy}
    assert _review(aws) == [copy]


def test_an_items_versioned_folder_copy_under_the_import_originals_is_listed_not_deleted(aws, worker_context):
    """The folder's copy is listed as a folder; the legacy key's copy, never made, is not listed, though a longer key
    beside it is there."""
    default = _default(aws)
    own = _put(aws, f'raw/s3_import/{DAY}/i2/{DIGEST}.json')
    [copy] = _copies(aws, default, [own])
    neighbour = _put(aws, f'ws/{default}/raw/s3_import/{DAY}/i2.json.bak')
    put_feedback(aws, 'i2', 's3_import', author='Jane', s3_raw_uri=_uri(own))

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert _keys(aws) == {copy, neighbour}
    assert _review(aws) == [f'ws/{default}/raw/s3_import/{DAY}/i2/']


def test_no_prefix_the_sweep_deletes_is_under_the_workers_deny():
    """The contract with lib/stacks/retention-worker.ts: the copies a run deletes are under ``ws/{d}/raw/`` or
    ``ws/{d}/silver/`` (``DELETE_PREFIXES``) and never under ``ws/{d}/raw/s3_import/`` (the Deny)."""
    for source in ('s3_import', 'web', 'feedback_form', 'manual_import'):
        for prefix in (retention.raw_source_prefix(source), retention.silver_source_prefix(source)):
            assert prefix is not None
            copied = retention.migration_copy_key(prefix, COPY)
            assert copied is not None
            assert copied.startswith((f'ws/{WS_TWO}/raw/', f'ws/{WS_TWO}/silver/'))
            assert retention.copy_kept_by_iam(copied, COPY) == copied.startswith(f'ws/{WS_TWO}/raw/s3_import/')


def test_the_workers_only_object_deny_is_the_import_originals_rule():
    """Lockstep with lib/stacks/retention-worker.ts: its one Deny of object deletes is a workspace's S3 import
    originals, which ``copy_kept_by_iam`` keeps from every delete; a Deny widened or added there fails here."""
    stack = (Path(__file__).resolve().parents[4] / 'lib/stacks/retention-worker.ts').read_text(encoding='utf-8')
    assert stack.count('effect: iam.Effect.DENY') == 1
    start = stack.index("sid: 'DenyWorkspaceImportOriginalDeletes'")
    statement = stack[start:stack.index('}));', start)]
    assert "actions: ['s3:DeleteObject', 's3:DeleteObjectVersion']" in statement
    assert 'resources: [rawDataBucket.arnForObjects(`${WORKSPACE_RAW_LAYER_PREFIX}s3_import/*`)]' in statement
    assert retention.copy_kept_by_iam(f'ws/{WS_TWO}/raw/s3_import/x', COPY)
    assert not retention.copy_kept_by_iam(f'ws/{WS_TWO}/raw/s3_importer/x', COPY)


def test_an_empty_originals_copy_is_not_listed(aws, worker_context):
    _default(aws)
    _put(aws, f'raw/s3_import/{DAY}/batch__feedback/{DIGEST}.csv')

    handler.handle_event(_job(aws, 'source', 's3_import', source='s3_import'), worker_context)

    assert _review(aws) == []


def test_without_voc_workspaces_nothing_is_read():
    walk = MagicMock(run={}, tables={})
    assert handler._migration_copy(walk) is None


def test_an_item_in_more_files_than_it_records_lists_the_upload_folders_copies(aws, worker_context):
    default = _default(aws)
    _copies(aws, default, [f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv'])
    put_feedback(aws, 'c1', 'tickets', author='Jane', linked_files_more=True)

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert f'ws/{default}/raw/csv_upload/' in _review(aws)


def test_a_kept_files_copy_is_its_exact_key(aws, worker_context):
    """A longer key beside the copy is not it: nothing listed for a copy that was never made."""
    upload, reviewed = _upload_reviewed_with(aws, worker_context, beside='.bak')
    assert reviewed == [upload]


def test_a_kept_files_copy_is_looked_at_once_for_all_its_items(aws):
    """One LIST a run for an upload's copy, however many of its items the run deletes."""
    upload = f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv'
    run, deleter = _copy_deleter(aws, field='author')
    with pytest.MonkeyPatch.context() as patched:
        looked = MagicMock(return_value=True)
        patched.setattr(retention, 'holds_key', looked)
        for n in range(4):
            deleter._whole_upload({'pk': 'SOURCE#tickets', 'sk': f'FEEDBACK#c{n}', 'feedback_id': f'c{n}',
                                   'source_id': f'c{n}', 'source_platform': 'tickets', 's3_raw_uri': _uri(upload)})
    looked.assert_called_once_with(aws['s3'], BUCKET, f'ws/{WS_TWO}/{upload}')
    assert run['review_files'] == [upload, f'ws/{WS_TWO}/{upload}']


def test_a_board_rows_copy_is_its_own_folder_and_goes_first():
    s3 = MagicMock()
    s3.list_object_versions.side_effect = RuntimeError('throttled')
    eraser = boards.BoardEraser({'deleted_objects': 0}, {'feature_requests': MagicMock(), 'aggregates': MagicMock()},
                                s3, BUCKET, 'jane@example.com', COPY)
    row = {'pk': 'FR#fr_000000000001', 'sk': 'META', 'request_id': 'fr_000000000001',
           'created_at': '2026-03-04T10:00:00+00:00'}
    with pytest.raises(RuntimeError):
        eraser._sweep(row)
    assert s3.list_object_versions.call_args.kwargs['Prefix'] == (
        f'ws/{WS_TWO}/raw/feature_requests/2026/03/04/fr_000000000001/')


def test_a_deployment_radar_reviews_copy_goes_with_it(aws, worker_context):
    default = _default(aws)
    stored = _store(aws, None)
    raw = retention.uri_key(stored['s3_raw_uri'], BUCKET)
    assert raw is not None
    [copy] = _copies(aws, default, [raw])

    handler.handle_event(_job(aws, 'author', 'Jane Doe'), worker_context)

    assert not _present(aws, stored)
    assert {raw, copy} & _keys(aws) == set()


def test_an_erasure_by_email_sweeps_the_copies_of_a_board_rows_raw_folder(aws, worker_context):
    default = _default(aws)
    keys = _board_rows(aws)
    copies = {item_id: _copies(aws, default, [key])[0] for item_id, key in keys.items()}

    result = handler.handle_event(_job(aws, 'email', 'Account.Manager@Example.com'), worker_context)

    assert result['board_items_deidentified'] == 2
    assert _keys(aws) == {keys['sup_0000000000bb'], copies['sup_0000000000bb']}
    assert result['deleted_objects'] == 4


def test_the_migrating_default_is_read_once_a_phase(aws, worker_context):
    default = _default(aws)
    for n in range(5):
        _copies(aws, default, _item(aws, f'f{n}'))
    reads = MagicMock(wraps=handler.migrating_default)
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(handler, 'migrating_default', reads)
        handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)
    assert _keys(aws) == set()
    # once for each store phase (feedback, Radar and, since 8.00.00 G65 an erasure by name's, the boards), never once
    # an item
    assert reads.call_count == 3
    assert {call.args[0].name for call in reads.call_args_list} == {aws['workspaces'].name}


# ── The keys and the listings (shared/retention.py) ──────────────────────────

COPY: Final = WorkspaceScope(WS_TWO)


@pytest.mark.parametrize(('key', 'copied'), [
    ('raw/web/2026/01/01/f1.json', f'ws/{WS_TWO}/raw/web/2026/01/01/f1.json'),
    ('silver/web/f1/', f'ws/{WS_TWO}/silver/web/f1/'),
    ('raw/', f'ws/{WS_TWO}/raw/'),
    ('projects/p1/product_docs/raw/a.md', None),
    (f'ws/{WS}/raw/web/f1.json', None),
    ('rawx/f1.json', None),
    ('raw/web/../f1.json', None),
])
def test_the_copy_of_a_key(key, copied):
    assert retention.migration_copy_key(key, COPY) == copied


def test_a_whole_upload_copy_is_only_a_csv_or_json_uploads():
    with pytest.raises(ValueError, match='whole-file upload'):
        retention.delete_whole_upload_copy(MagicMock(), BUCKET, f'raw/manual_import/{DAY}/{UPLOAD_JOB}.json', COPY)


def test_an_own_object_outside_the_deployments_roots_is_refused():
    """A deployment item's own archive is always under ``raw/`` (``item_raw_objects``): any other key is a bug, never
    a delete under some other prefix."""
    with pytest.raises(ValueError, match="raw and Silver roots"):
        retention._copy_of('projects/p1/a.json', COPY)


def test_holds_key_is_the_exact_key_with_data(aws):
    s3 = aws['s3']
    _put(aws, 'raw/a.json.bak')
    assert not retention.holds_key(s3, BUCKET, 'raw/a.json')  # a longer key is not it
    _put(aws, 'raw/a.json')
    assert retention.holds_key(s3, BUCKET, 'raw/a.json')
    s3.delete_object(Bucket=BUCKET, Key='raw/a.json')  # a delete marker over it
    versions = s3.list_object_versions(Bucket=BUCKET, Prefix='raw/a.json')['Versions']
    for entry in versions:
        if entry['Key'] == 'raw/a.json':
            s3.delete_object(Bucket=BUCKET, Key='raw/a.json', VersionId=entry['VersionId'])
    assert not retention.holds_key(s3, BUCKET, 'raw/a.json')  # a marker alone is no file


def test_holds_key_stops_at_the_first_page_naming_another_key():
    s3 = MagicMock()
    pages = [{'Versions': [{'Key': 'raw/a.json.bak', 'VersionId': 'v1'}]},
             {'Versions': [{'Key': 'raw/a.json', 'VersionId': 'v2'}]}]
    s3.get_paginator.return_value.paginate.return_value = iter(pages)
    assert not retention.holds_key(s3, BUCKET, 'raw/a.json')


def test_holds_key_reads_past_a_page_of_its_own_delete_markers():
    s3 = MagicMock()
    pages = [{'DeleteMarkers': [{'Key': 'raw/a.json', 'VersionId': 'm1'}]},
             {'Versions': [{'Key': 'raw/a.json', 'VersionId': 'v2'}]}]
    s3.get_paginator.return_value.paginate.return_value = iter(pages)
    assert retention.holds_key(s3, BUCKET, 'raw/a.json')


@pytest.mark.parametrize('store', ['feedback', 'radar'])
def test_the_copies_go_before_the_deployments_own(store):
    """A failure part-way leaves the item and its own objects, so the retry finds the copies again."""
    item = {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1', 'source_id': 'f1', 'radar_brand': 'rival',
            'source_platform': 'web', 's3_raw_uri': _uri(f'raw/web/{DAY}/f1/{DIGEST}.json')}
    s3 = MagicMock()
    s3.get_paginator.return_value.paginate.side_effect = RuntimeError('throttled')
    tables = {'feedback': MagicMock(), 'radar': MagicMock(), 'aggregates': MagicMock()}
    run = {'mode': 'erase', 'deleted_items': 0, 'deleted_radar_items': 0, 'deleted_objects': 0, 'review_files': []}
    with pytest.raises(RuntimeError):
        copies.ItemDeleter(run, s3, BUCKET, tables, COPY).delete(item, store)
    prefix = s3.get_paginator.return_value.paginate.call_args.kwargs['Prefix']
    expected = 'silver/web/f1/' if store == 'feedback' else f'raw/web/{DAY}/f1.json'
    assert prefix == f'ws/{WS_TWO}/{expected}'
    tables[store].delete_item.assert_not_called()


def test_a_radar_review_takes_no_silver_copy():
    s3 = MagicMock()
    item = {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1', 'source_id': 'f1', 'source_platform': 'web'}
    assert retention.delete_copied_objects(s3, BUCKET, item, COPY, silver=False) == (0, [])
    s3.get_paginator.assert_not_called()


def test_the_audit_names_no_copy_it_did_not_list(aws, worker_context):
    """The run's rows carry keys only, and only the ones it listed."""
    _default(aws)
    _item(aws, 'f1')
    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)
    [audit] = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#retention'))['Items']
    assert 'files_needing_review' not in audit


class _Listing:
    """voc-workspaces as the migrating-default read meets it: the slug guard names a default, then its ``META``
    read fails with ``code`` (the guard's own read failing raises the same way)."""

    def __init__(self, code: str):
        self.code = code
        self.read: list[str] = []

    def get_item(self, **request: Any) -> dict[str, Any]:
        self.read.append(request['Key']['pk'])
        if request['Key']['pk'].startswith('SLUG#'):
            return {'Item': {'pk': request['Key']['pk'], 'sk': request['Key']['sk'], 'workspace_id': WS}}
        raise ClientError({'Error': {'Code': self.code}}, 'GetItem')


def _walk(listing: Any, **run: Any) -> handler.Walk:
    """A stand-in for the run's Walk: the two attributes `_migration_copy` reads."""
    return cast(handler.Walk, SimpleNamespace(tables={members.STORE_MEMBERS: listing}, run=run))


@pytest.mark.parametrize('code', ['ResourceNotFoundException', 'AccessDeniedException',
                                  'ProvisionedThroughputExceededException'])
def test_a_failed_read_of_the_migrating_default_raises(code):
    """Never read as no default, a table that is not there (being restored, say) included: the run fails and its
    retry reads it again, so no erasure ends completed with default's copies left."""
    listing = _Listing(code)
    with pytest.raises(ClientError):
        handler._migration_copy(_walk(listing))
    assert listing.read == ['SLUG#default', f'WS#{WS}']  # the guard found a default; its META read failed


def test_the_copys_scope_is_built_in_the_layer(aws):
    """The migrating default's scope comes from the workspace layer (shared/ws_repo.py), as every scope does."""
    default = _default(aws)
    scope = handler._migration_copy(_walk(aws['workspaces']))
    assert scope is not None
    assert (scope.ws, scope.prefix) == (default, f'WS#{default}#')
    assert handler._migration_copy(_walk(aws['workspaces'], workspace_id=WS)) is None

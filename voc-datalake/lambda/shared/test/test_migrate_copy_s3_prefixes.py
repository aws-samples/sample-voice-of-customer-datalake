"""``scripts/workspaces/migrate_copy.py memory-imports`` and ``import-processed``: 3h-M2's two S3 prefixes with no
step until 7.436.00 (docs/multi-workspace.md, "What moves: the S3 prefixes"): the raw data bucket's ``memory-imports/``
into ``ws/{d}/memory-imports/`` and the S3 import bucket's ``processed/`` into ``ws/{d}/processed/``, each at the same
key below default's prefix, by the objects step's walk (only current versions, a GET then a PUT with
``If-None-Match: *``, checked, the lock per page, resumable). An archived ``processed/`` object (GLACIER, its GET
refused) stops the step, named, before its page writes anything. Against moto (S3, DynamoDB and KMS)."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Final

import pytest

from shared.memory_store import import_object_key
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    copy_deployment,
    loaded_script,
    rows_by_key,
    run_copy_step,
)
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope, s3_prefix

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
HOLDER: Final = 'migration-m2-abc123'
WS_ID: Final = 'ws_01M98602E47SBH5HYT2TQGZP8M'
RAW: Final = 'raw-bucket-s3p'
IMPORT: Final = 'import-bucket-s3p'
PAGE: Final = 'memory-imports/imp_0123abcd.json'
PAGE_TWO: Final = 'memory-imports/imp_4567cdef.json'
PROCESSED: Final = 'processed/reviews_a/2026-11-30.csv'
#: In the raw bucket: other prefixes, the objects step's and others', never this step's.
RAW_OTHERS: Final = ('raw/web/2026/01/01/f1/0.json', 'company-context/design/logo_0123456789ab.png')
#: In the import bucket: a source folder's waiting file (kept where it is) and a workspace's own.
IMPORT_OTHERS: Final = ('reviews_a/2026-12-01.csv', 'ws/other/processed/reviews_a/1.csv')


#: The modules the script loads beside migrate_copy.py: the copier and the object rules.
MODULES: Final = (*LOADED_BY_MIGRATE_COPY, 'migration_copy', 'migration_objects')


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', _SCRIPT, MODULES)


@pytest.fixture
def deployment(script) -> Iterator[SimpleNamespace]:
    """The migration's default, the raw data bucket holding two import pages and objects of other prefixes, and the
    import bucket holding a processed file, a source folder's waiting file and a workspace's own (both versioned)."""
    import boto3

    for found in copy_deployment(script, ()):
        s3 = boto3.client('s3', region_name='us-east-1')
        for bucket in (RAW, IMPORT):
            s3.create_bucket(Bucket=bucket)
            s3.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={'Status': 'Enabled'})
        s3.put_object(Bucket=RAW, Key=PAGE, Body=b'{"old": true}')  # a noncurrent version: never copied
        s3.put_object(Bucket=RAW, Key=PAGE, Body=b'{"import_id": "imp_0123abcd", "content": "a page"}',
                      ContentType='application/json')
        s3.put_object(Bucket=RAW, Key=PAGE_TWO, Body=b'{"import_id": "imp_4567cdef"}', ContentType='application/json')
        s3.put_object(Bucket=IMPORT, Key=PROCESSED, Body=b'id,text\n1,late\n', ContentType='text/csv')
        for key in RAW_OTHERS:
            s3.put_object(Bucket=RAW, Key=key, Body=b'x')
        for key in IMPORT_OTHERS:
            s3.put_object(Bucket=IMPORT, Key=key, Body=b'x')
        yield SimpleNamespace(**{**vars(found), 'store': _wired(script, found.store, s3)}, s3=s3)


def _wired(script, store, s3):
    """The store on moto's two buckets: the named-bucket page and copy both new steps use (as migrate_copy.py wires
    them), and the raw bucket's own for the ``objects`` step."""
    objects = script.objects

    def page(bucket: str, prefix: str, after: str | None):
        return objects.listing_page(s3, bucket, prefix, after)

    def copy(bucket: str, ws: str, family: str, entry: Any, renew: Any, target: str, rewrite: Any):
        return objects.copy_object(s3, bucket, ws, family, entry, renew, target=target,
                                   placed=objects.placed_by_caller, rewrite=rewrite)

    return replace(store, raw_bucket_name=lambda: RAW, import_bucket_name=lambda: IMPORT, bucket_page=page,
                   bucket_copy=copy, object_page=lambda prefix, after: page(RAW, prefix, after),
                   copy_object=lambda ws, family, listed, renew: objects.copy_object(s3, RAW, ws, family, listed, renew))


def _keys(s3: Any, bucket: str, prefix: str = '') -> dict[str, int]:
    """Every key holding data, with its count of versions."""
    found: dict[str, int] = {}
    for page in s3.get_paginator('list_object_versions').paginate(Bucket=bucket, Prefix=prefix):
        for entry in page.get('Versions', []):
            found[entry['Key']] = found.get(entry['Key'], 0) + 1
    return found


def _body(s3: Any, bucket: str, key: str) -> bytes:
    return s3.get_object(Bucket=bucket, Key=key)['Body'].read()


# ── memory-imports/ ──────────────────────────────────────────────────────────

def test_a_dry_run_counts_the_import_pages_and_writes_nothing(script, deployment):
    report = run_copy_step(script, 'memory-imports', deployment.store, HOLDER, apply=False)
    assert (report['status'], report.get('outcome')) == ('ready', 'would_copy')
    sizes = sum(len(_body(deployment.s3, RAW, key)) for key in (PAGE, PAGE_TWO))
    assert report['families'] == {'memory-imports': {'objects': 2, 'bytes': sizes}}
    assert not _keys(deployment.s3, RAW, f'ws/{deployment.ws}/')


def test_each_import_page_is_copied_where_defaults_reader_looks_for_it(script, deployment):
    report = run_copy_step(script, 'memory-imports', deployment.store, HOLDER)

    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert report['families'] == {'memory-imports': {'read': 2, 'copied': 2, 'already': 0, 'changed': 0}}
    scope = WorkspaceScope(deployment.ws)
    for key, name in ((PAGE, 'imp_0123abcd'), (PAGE_TWO, 'imp_4567cdef')):
        target = import_object_key(name, workspace=scope)  # the key default's import reader builds from the id
        assert _body(deployment.s3, RAW, target) == _body(deployment.s3, RAW, key)
        assert _keys(deployment.s3, RAW, target) == {target: 1}  # the current version only
    copied = set(_keys(deployment.s3, RAW, f'ws/{deployment.ws}/'))
    assert copied == {f'ws/{deployment.ws}/{PAGE}', f'ws/{deployment.ws}/{PAGE_TWO}'}  # no other prefix


def test_a_rerun_of_memory_imports_writes_nothing_new(script, deployment):
    run_copy_step(script, 'memory-imports', deployment.store, HOLDER)
    deployment.workspaces.delete_item(
        Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#raw-bucket#memory-imports'})
    before = _keys(deployment.s3, RAW, f'ws/{deployment.ws}/')

    report = run_copy_step(script, 'memory-imports', deployment.store, HOLDER)

    assert report['families']['memory-imports'] == {'read': 2, 'copied': 0, 'already': 2, 'changed': 0}
    assert _keys(deployment.s3, RAW, f'ws/{deployment.ws}/') == before


def test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step(script, deployment):
    """A done ``objects`` walk is never walked again, so the new prefix has a step (and a checkpoint) of its own."""
    run_copy_step(script, 'objects', deployment.store, HOLDER)
    assert not _keys(deployment.s3, RAW, f'ws/{deployment.ws}/memory-imports/')
    run_copy_step(script, 'memory-imports', deployment.store, HOLDER)
    assert set(_keys(deployment.s3, RAW, f'ws/{deployment.ws}/memory-imports/')) == {
        f'ws/{deployment.ws}/{PAGE}', f'ws/{deployment.ws}/{PAGE_TWO}'}


# ── the import bucket's processed/ ───────────────────────────────────────────

def test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it(script, deployment):
    report = run_copy_step(script, 'import-processed', deployment.store, HOLDER)

    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert report['families'] == {'processed': {'read': 1, 'copied': 1, 'already': 0, 'changed': 0}}
    target = f'{s3_prefix(WorkspaceScope(deployment.ws))}{PROCESSED}'  # s3_import_handler.py ``_bucket_key``
    assert _body(deployment.s3, IMPORT, target) == _body(deployment.s3, IMPORT, PROCESSED)
    assert set(_keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/')) == {target}  # no source folder's file
    assert not _keys(deployment.s3, RAW, f'ws/{deployment.ws}/')  # nothing in the raw bucket


def test_an_archived_processed_file_stops_the_step_before_its_page_writes(script, deployment):
    """Past 30 days the bucket's rule moves processed/ to GLACIER, whose GET is refused: the step names it and copies
    nothing, for the operator to restore the files (or decide to leave them) first."""
    deployment.s3.put_object(Bucket=IMPORT, Key='processed/reviews_a/2026-10-01.csv', Body=b'old',
                             StorageClass='GLACIER')

    deployment.s3.put_object(Bucket=IMPORT, Key='processed/reviews_b/2026-10-02.csv', Body=b'old', StorageClass='GLACIER')

    for apply in (False, True):
        report = run_copy_step(script, 'import-processed', deployment.store, HOLDER, apply=apply)
        assert report.get('reason') == 'object_archived', report
        assert (report.get('family'), report.get('processed_archived')) == ('processed', 2)  # counted, no key named
        assert 'reviews' not in str(report)
    assert not _keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/')  # nothing of the page written


def test_an_archived_file_listed_after_a_readable_one_still_stops_the_page_before_any_write(script, deployment):
    """An archived object anywhere on the page stops it before its first copy, not when the walk reaches it."""
    deployment.s3.put_object(Bucket=IMPORT, Key='processed/reviews_z/2026-10-01.csv', Body=b'old', StorageClass='GLACIER')
    report = run_copy_step(script, 'import-processed', deployment.store, HOLDER)
    assert (report.get('reason'), report.get('processed_archived')) == ('object_archived', 1)
    assert not _keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/')


def test_the_dry_run_counts_every_page_and_apply_its_own(script, deployment):
    """One key a page: the dry run counts both archived files over the listing; ``--apply`` stops on the first page
    holding one, counting that page's (the docs: run the dry run first)."""
    for name in ('reviews_y', 'reviews_z'):
        deployment.s3.put_object(Bucket=IMPORT, Key=f'processed/{name}/old.csv', Body=b'old', StorageClass='GLACIER')
    objects = script.objects
    store = replace(deployment.store, bucket_page=lambda bucket, prefix, after: objects.listing_page(
        deployment.s3, bucket, prefix, after, limit=1))

    dry = run_copy_step(script, 'import-processed', store, HOLDER, apply=False)
    applied = run_copy_step(script, 'import-processed', store, HOLDER)

    assert (dry.get('reason'), dry.get('processed_archived')) == ('object_archived', 2)
    assert (applied.get('reason'), applied.get('processed_archived')) == ('object_archived', 1)


class _Archive:
    """A listing of four GLACIER objects and each one's HEAD: still restoring, never restored, gone since the listing
    (expired), restored."""

    HEADS: Final = {'processed/a.csv': {'Restore': 'ongoing-request="true"'}, 'processed/b.csv': {},
                    'processed/d.csv': {'Restore': 'ongoing-request="false", expiry-date="Fri, 11 Dec 2026"'}}

    def list_objects_v2(self, **_request: Any) -> dict[str, Any]:
        return {'IsTruncated': True, 'Contents': [{'Key': f'processed/{n}.csv', 'Size': 1, 'ETag': '"e"',
                                                   'StorageClass': 'GLACIER'} for n in 'abcd']}

    def head_object(self, **request: str) -> dict[str, Any]:
        from botocore.exceptions import ClientError

        key = request['Key']
        if key not in self.HEADS:
            raise ClientError({'Error': {'Code': '404'}}, 'HeadObject')
        return self.HEADS[key]


def test_only_a_finished_restore_makes_an_archived_object_readable(script):
    listed, last = script.objects.listing_page(_Archive(), IMPORT, 'processed/', None)
    assert {entry.key: script.objects.archived(entry) for entry in listed} == {
        'processed/a.csv': True, 'processed/b.csv': True, 'processed/d.csv': False}  # c expired: left out
    assert last == 'processed/d.csv'  # the next page starts after the listing's own last key


def test_once_the_archived_files_are_restored_a_rerun_copies_them(script, deployment):
    old = 'processed/reviews_a/2026-10-01.csv'
    deployment.s3.put_object(Bucket=IMPORT, Key=old, Body=b'old', StorageClass='GLACIER')
    assert run_copy_step(script, 'import-processed', deployment.store, HOLDER).get('reason') == 'object_archived'
    # Restored as an operator restores it: still GLACIER in the listing, readable while the restore lasts (the class
    # alone would hold it archived for ever).
    deployment.s3.restore_object(Bucket=IMPORT, Key=old, RestoreRequest={'Days': 7})

    report = run_copy_step(script, 'import-processed', deployment.store, HOLDER)

    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert set(_keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/')) == {
        f'ws/{deployment.ws}/{old}', f'ws/{deployment.ws}/{PROCESSED}'}


class _Expired:
    """The S3 client, refusing PROCESSED's GET as ``InvalidObjectState`` (its restore expired) while ``expired``."""

    def __init__(self, s3: Any) -> None:
        self._s3, self.expired = s3, True

    def __getattr__(self, name: str) -> Any:
        return getattr(self._s3, name)

    def get_object(self, **request: Any) -> Any:
        from botocore.exceptions import ClientError

        if request['Key'] == PROCESSED and self.expired:
            raise ClientError({'Error': {'Code': 'InvalidObjectState'}}, 'GetObject')
        return self._s3.get_object(**request)


def test_a_restore_that_expired_before_the_get_stops_the_step_by_name(script, deployment):
    """The listing's HEAD saw the restore; it expired before the copy's GET, which S3 refuses as ``InvalidObjectState``:
    the step stops ``object_archived``, counted, no key named, nothing written."""
    s3 = deployment.s3
    report = run_copy_step(script, 'import-processed', _wired(script, deployment.store, _Expired(s3)), HOLDER)

    assert (report.get('reason'), report.get('processed_archived')) == ('object_archived', 1), report
    assert 'reviews' not in str(report)
    assert not _keys(s3, IMPORT, f'ws/{deployment.ws}/')


def test_an_expired_restore_later_on_a_page_stops_there_and_the_rerun_finds_the_first_already(script, deployment):
    """The page's objects before the refused one are copied (a rerun finds them already); the page's checkpoint is not
    written, so the rerun redoes the page."""
    s3, early = deployment.s3, 'processed/reviews_0/2026-11-01.csv'
    s3.put_object(Bucket=IMPORT, Key=early, Body=b'id,text\n1,early\n', ContentType='text/csv')
    client = _Expired(s3)
    store = _wired(script, deployment.store, client)
    report = run_copy_step(script, 'import-processed', store, HOLDER)
    assert (report.get('reason'), report.get('processed_archived')) == ('object_archived', 1)
    assert set(_keys(s3, IMPORT, f'ws/{deployment.ws}/')) == {f'ws/{deployment.ws}/{early}'}

    client.expired = False  # restored again by the operator
    again = run_copy_step(script, 'import-processed', store, HOLDER)
    assert again['families'] == {'processed': {'read': 2, 'copied': 1, 'already': 1, 'changed': 0}}


def test_a_copy_steps_page_names_an_archived_object_as_the_object_walks_do(script):
    """A row's or a feedback item's object refused as archived (the copy steps' own stop): counted, never a key."""
    assert script._stopped_fields(script.objects.ObjectArchived('projects', 1)) == {
        'reason': 'object_archived', 'family': 'projects', 'projects_archived': 1}


def test_import_processed_refuses_once_default_is_no_longer_the_migrations(script, deployment):
    """Each copy into the import bucket fires the ingestor, which imports for an active workspace: M2 never runs on
    one (the step's opening check), so no copy of a processed file is imported again."""
    deployment.workspaces.update_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'META'},
                                      UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                      ExpressionAttributeValues={':s': 'active'})
    report = run_copy_step(script, 'import-processed', deployment.store, HOLDER)
    assert report['status'] == 'refused'
    assert not _keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/')


# ── M3's delta pass ──────────────────────────────────────────────────────────

FREEZE: Final = 'frz-1'
PAGE_THREE: Final = 'memory-imports/imp_89abef01.json'


def _delta(store: Any, freeze: str = FREEZE) -> Any:
    return replace(store, delta=freeze)


def test_the_delta_copies_an_import_page_written_since_m2_on_its_own_checkpoint(script, deployment):
    """M2's done walk is never walked again: the delta lists the prefix anew and copies what was written since."""
    run_copy_step(script, 'memory-imports', deployment.store, HOLDER)
    deployment.s3.put_object(Bucket=RAW, Key=PAGE_THREE, Body=b'{"import_id": "imp_89abef01"}',
                             ContentType='application/json')

    report = run_copy_step(script, 'memory-imports', _delta(deployment.store), HOLDER)

    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert report['families'] == {'memory-imports': {'read': 3, 'copied': 1, 'already': 2, 'changed': 0, 'recopied': 0}}
    target = import_object_key('imp_89abef01', workspace=WorkspaceScope(deployment.ws))
    assert _body(deployment.s3, RAW, target) == _body(deployment.s3, RAW, PAGE_THREE)


def test_the_deltas_memory_imports_dry_run_counts_the_whole_listing_and_writes_nothing(script, deployment):
    run_copy_step(script, 'memory-imports', deployment.store, HOLDER)
    deployment.s3.put_object(Bucket=RAW, Key=PAGE_THREE, Body=b'{}', ContentType='application/json')
    before = _keys(deployment.s3, RAW, f'ws/{deployment.ws}/')

    report = run_copy_step(script, 'memory-imports', _delta(deployment.store), HOLDER, apply=False)

    assert (report['status'], report.get('outcome')) == ('ready', 'would_copy')
    assert report['families']['memory-imports']['objects'] == 3  # the whole listing: what is there is compared
    assert _keys(deployment.s3, RAW, f'ws/{deployment.ws}/') == before


def test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations(script, deployment):
    deployment.workspaces.update_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'META'},
                                      UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                      ExpressionAttributeValues={':s': 'active'})

    report = run_copy_step(script, 'memory-imports', _delta(deployment.store), HOLDER)

    assert (report['status'], report.get('reason')) == ('refused', 'default_taken')  # the opening check's own
    assert not _keys(deployment.s3, RAW, f'ws/{deployment.ws}/')


LATER: Final = 'processed/reviews_a/2026-12-07.csv'


def test_the_delta_copies_a_file_archived_since_m2_on_its_own_checkpoint(script, deployment):
    """7.522.00: the ingestor never imports a ``processed/`` file a trigger names, so the
    copy's event, handled whenever, imports nothing again, and the delta copies the import bucket's archive as the
    other prefixes: M2's done walk is never walked again, the pass's own lists the prefix anew."""
    run_copy_step(script, 'import-processed', deployment.store, HOLDER)
    deployment.s3.put_object(Bucket=IMPORT, Key=LATER, Body=b'id,text\n2,later\n', ContentType='text/csv')

    report = run_copy_step(script, 'import-processed', _delta(deployment.store), HOLDER)

    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    counts = report['families']['processed']
    assert (counts['copied'], counts['already']) == (1, 1)
    assert _body(deployment.s3, IMPORT, f'ws/{deployment.ws}/{LATER}') == _body(deployment.s3, IMPORT, LATER)


def _stops_archived(script, deployment) -> None:
    """The import-processed delta, run now, stops by name on an archived file."""
    report = run_copy_step(script, 'import-processed', _delta(deployment.store), HOLDER)
    assert (report['status'], report.get('reason')) == ('refused', 'object_archived')


def test_the_delta_stops_by_name_on_a_file_archived_to_glacier_since_m2_writing_nothing(script, deployment):
    """Until the archive's digest check lands, an archived source stops the pass by name, as in M2, before its page
    writes: the operator restores it and the delta runs again."""
    run_copy_step(script, 'import-processed', deployment.store, HOLDER)
    deployment.s3.put_object(Bucket=IMPORT, Key=LATER, Body=b'id,text\n2,later\n', StorageClass='GLACIER')
    before = (_keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/'), rows_by_key(deployment.workspaces))

    _stops_archived(script, deployment)

    assert (_keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/'), rows_by_key(deployment.workspaces)) == before


def test_the_delta_stops_too_on_a_file_m2_copied_once_it_has_turned_glacier(script, deployment):
    """The bucket's lifecycle moves ``processed/`` to GLACIER after 30 days, and the delta lists the whole prefix
    again: a file M2 copied, the same bytes now archived, stops it by name as a new one does, its copy kept. So before
    each freeze the operator restores every archived file there (docs/multi-workspace.md), until the archive's digest
    check (a follow-up) compares such a file with its copy instead."""
    run_copy_step(script, 'import-processed', deployment.store, HOLDER)
    copied = _body(deployment.s3, IMPORT, f'ws/{deployment.ws}/{PROCESSED}')
    deployment.s3.put_object(Bucket=IMPORT, Key=PROCESSED, Body=_body(deployment.s3, IMPORT, PROCESSED),
                             StorageClass='GLACIER')

    _stops_archived(script, deployment)

    assert _body(deployment.s3, IMPORT, f'ws/{deployment.ws}/{PROCESSED}') == copied


def test_the_delta_stops_by_name_on_a_file_archived_again_under_its_name(script, deployment):
    """``processed/`` is append-only but for this: an operator archiving another file under a name already copied.
    The copy unlike its source stops the delta (``object_differs``), the copy kept, never put again."""
    run_copy_step(script, 'import-processed', deployment.store, HOLDER)
    copied = _body(deployment.s3, IMPORT, f'ws/{deployment.ws}/{PROCESSED}')
    deployment.s3.put_object(Bucket=IMPORT, Key=PROCESSED, Body=b'id,text\n9,archived again\n',
                             ContentType='text/csv')

    report = run_copy_step(script, 'import-processed', _delta(deployment.store), HOLDER)

    assert (report['status'], report.get('reason')) == ('refused', 'object_differs')
    assert _body(deployment.s3, IMPORT, f'ws/{deployment.ws}/{PROCESSED}') == copied


def test_the_deltas_import_processed_dry_run_counts_the_whole_listing_and_writes_nothing(script, deployment):
    """The delta's dry run lists the whole prefix (a file copied by M2 is compared by ``--apply``) and writes no copy,
    checkpoint or digest record."""
    run_copy_step(script, 'import-processed', deployment.store, HOLDER)
    deployment.s3.put_object(Bucket=IMPORT, Key=LATER, Body=b'id,text\n2,later\n', ContentType='text/csv')
    before = (_keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/'), rows_by_key(deployment.workspaces))

    report = run_copy_step(script, 'import-processed', _delta(deployment.store), HOLDER, apply=False)

    assert (report['status'], report.get('outcome')) == ('ready', 'would_copy')
    assert report['families']['processed']['objects'] == 2  # the whole listing: what is there is compared
    assert (_keys(deployment.s3, IMPORT, f'ws/{deployment.ws}/'), rows_by_key(deployment.workspaces)) == before


def _import_row(script, ws: str, s3_key: object) -> dict[str, Any]:
    """An import's record as the memory step's key rewrite leaves it (default's partition), before ``memory_item``."""
    return {'pk': f'WS#{ws}#MEMIMPORT', 'sk': 'imp_0123abcd', 'import_id': 'imp_0123abcd', 's3_key': s3_key,
            script.copier.MIGRATED_FROM: {'pk': 'MEMIMPORT', 'sk': 'imp_0123abcd'}}


def test_the_memory_step_names_the_import_pages_copy_on_defaults_import_row(script):
    """The import's record named its page's deployment key: default's copy names the key the page is copied to, so no
    row of default names a key default does not hold (both readers rebuild it from the id: they find the same)."""
    ws = WS_ID
    copied = script.memory_item(_import_row(script, ws, PAGE))
    assert copied['s3_key'] == import_object_key('imp_0123abcd', workspace=WorkspaceScope(ws))
    assert copied['s3_key'] == f'ws/{ws}/{PAGE}'


@pytest.mark.parametrize('s3_key', ['raw/x.json', 'memory-imports/../x.json', 7,
                                    'memory-imports/imp_4567cdef.json'])  # another import's page
def test_an_import_row_naming_any_other_key_is_refused(script, s3_key):
    with pytest.raises(script.copier.ItemRefused) as refused:
        script.memory_item(_import_row(script, WS_ID, s3_key))
    assert 'unknown_import_key' in str(refused.value)


# ── M1's list ────────────────────────────────────────────────────────────────

def test_m1_no_longer_holds_on_either_prefix_now_they_have_a_step(script):
    quiet = script.m1.quiet
    assert {'memory-imports/', 'import:processed/'} <= quiet.STEPPED_PREFIXES
    counts = {'memory-imports/': quiet.PrefixCount(quiet.MOVES, 2), 'import:processed/': quiet.PrefixCount(quiet.MOVES, 1)}
    assert quiet.prefixes_verdict(counts)[0] is True


def test_any_other_error_of_the_get_goes_up_as_it_is(script):
    """Only S3's archived refusal is ``object_archived``: a denied GET, as any other error, is never taken for one; it
    goes up as the very error S3 raised."""
    from botocore.exceptions import ClientError

    denied = ClientError({'Error': {'Code': 'AccessDenied'}}, 'GetObject')

    class Denied:
        def get_object(self, **_request: Any) -> Any:
            raise denied

    listed = script.objects.Listed(PROCESSED, 1, '"e"')
    # Any exception is caught, then its type is the assertion: a denied GET taken for an archived object raises
    # ObjectArchived, which this names as what it got (not a crash past ``pytest.raises(ClientError)``).
    with pytest.raises(Exception) as raised:  # noqa: PT011 (the type is the assertion below)
        script.objects.read_listed(Denied(), IMPORT, 'processed', listed)
    assert type(raised.value) is ClientError, f'the denied GET came up as {type(raised.value).__name__}'
    assert raised.value is denied, 'the denied GET came up as another ClientError, not as it is'

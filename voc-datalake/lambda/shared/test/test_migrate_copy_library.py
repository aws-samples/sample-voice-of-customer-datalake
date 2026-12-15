"""``scripts/workspaces/migrate_copy.py library``, P4 of the voc-projects wave: the deployment's documents library
copied into default (docs/multi-workspace.md, the row families' "Documents Library"), against moto (DynamoDB, KMS,
S3).

Default's hard delete reaches an item's passages only through its ``ITEM#`` row, so each passage's item row is put in
default before it; each item's ``original`` and ``extracted`` are copied under ``ws/{d}/library/{item}/`` before the
rows, and the item row's ``s3_key`` names its copy. An item still in flight, passages of an item the library does not
hold, an id not shaped like one, an unknown row of the library's partition or a listing index refuses the step. The
script is loaded by path."""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from boto3.dynamodb.types import Binary

from shared.library_keys import listed_chunk_partitions
from shared.test.migrate_scripts import (
    RAW_BUCKET,
    copies_of,
    migrate_copy_script,
    one_row_a_page,
    projects_deployment,
    rows_by_key,
    run_copy_step,
)
from shared.ws_repo import WorkspaceScope

HOLDER = 'migration-m2-lib123'
ITEM = 'lib_20250102090000_0a1b2c3d'
LONG_AGO = '2025-01-02T09:00:00+00:00'
ORIGINAL = f'library/{ITEM}/original'
EXTRACTED = f'library/{ITEM}/extracted'
ITEM_ROW = {'pk': 'LIBRARY', 'sk': f'ITEM#{ITEM}', 'item_id': ITEM, 'title': 'Interview notes', 'slug': 'notes',
            'status': 'ready', 's3_key': ORIGINAL, 'filename': 'notes.pdf', 'content_type': 'application/pdf',
            'chunks': 2, 'created_at': LONG_AGO, 'created_by': {'sub': 'sub-ada', 'name': 'Pat'}, 'version': 1}
ROWS = [
    {'pk': 'LIBRARY', 'sk': 'META', 'items': 1},
    {'pk': 'LIBRARY', 'sk': 'SLUG#notes', 'item_id': ITEM},
    ITEM_ROW,
    {'pk': f'LIBRARY_CHUNKS#{ITEM}', 'sk': 'C#00001', 'text': 'first passage', 'chars': 13,
     'embedding': Binary(b'\x78\x9c vector one')},
    {'pk': f'LIBRARY_CHUNKS#{ITEM}', 'sk': 'C#00002', 'text': 'second passage', 'chars': 14, 'page': 2,
     'embedding': Binary(b'\x78\x9c vector two')},
]
OBJECTS = {ORIGINAL: (b'%PDF the file', 'application/pdf'), EXTRACTED: (b'the text', 'text/plain; charset=utf-8')}


@pytest.fixture
def deployment(script, monkeypatch):
    """The deployment's library of one ready item, its slug guard, count, two passages and two objects."""
    for dep in projects_deployment(script, monkeypatch, {'voc-projects': ROWS}):
        for key, (body, content_type) in OBJECTS.items():
            dep.s3.put_object(Bucket=RAW_BUCKET, Key=key, Body=body, ContentType=content_type,
                              ServerSideEncryption='aws:kms', SSEKMSKeyId=dep.cmk)
        yield dep


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    """One run of the library step on ``store`` (``--apply`` unless said otherwise)."""
    return run_copy_step(script, 'library', store, HOLDER, apply=apply)


@pytest.fixture(scope='module')
def script():
    """migrate_copy.py loaded once for this module."""
    yield from migrate_copy_script()


def _keys(dep) -> set[str]:
    return {item['Key'] for item in dep.s3.list_objects_v2(Bucket=RAW_BUCKET).get('Contents', [])}


def _body(dep, key: str) -> bytes | None:
    try:
        return dep.s3.get_object(Bucket=RAW_BUCKET, Key=key)['Body'].read()
    except dep.s3.exceptions.NoSuchKey:
        return None


def test_a_dry_run_counts_the_library_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.projects), _keys(deployment)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'would_copy'), report
    assert (report['families'], report['objects']) == ({'library': 5}, {'would_copy': 2, 'missing': 0})
    assert (rows_by_key(deployment.projects), _keys(deployment)) == before


def test_every_row_and_object_moves_under_defaults_keys(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    counts = report['families']['library']
    assert (counts['read'], counts['copied'] + counts['already'], counts['objects_copied']) == (5, 5, 2)
    ws = deployment.ws
    copies = copies_of(deployment, deployment.projects)
    assert set(copies) == {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in ROWS}
    item = copies[f'WS#{ws}#LIBRARY', f'ITEM#{ITEM}']
    assert item['s3_key'] == f'ws/{ws}/{ORIGINAL}'
    assert (item['title'], item['created_by'], item['status']) == ('Interview notes', ITEM_ROW['created_by'], 'ready')
    passage = copies[f'WS#{ws}#LIBRARY_CHUNKS#{ITEM}', 'C#00002']
    assert (passage['text'], passage['page'], bytes(passage['embedding'].value)) == (
        'second passage', 2, b'\x78\x9c vector two')  # the embedding as it was: no re-embedding
    assert copies[f'WS#{ws}#LIBRARY', 'META']['items'] == 1
    for key, (body, _type) in OBJECTS.items():
        assert _body(deployment, f'ws/{ws}/{key}') == body
    assert all(rows_by_key(deployment.projects)[row['pk'], row['sk']] == row for row in ROWS)


def test_default_s_hard_delete_reaches_every_passage_through_its_item_row(script, deployment):
    _run(script, deployment.store)
    scope = WorkspaceScope(deployment.ws)
    copies = copies_of(deployment, deployment.projects)
    library = [{'pk': pk, 'sk': sk} for pk, sk in copies if pk == f'WS#{deployment.ws}#LIBRARY']
    reached = {partition for row in library for partition in listed_chunk_partitions(row, workspace=scope)}
    passages = {pk for pk, _sk in copies if pk.startswith(f'WS#{deployment.ws}#LIBRARY_CHUNKS#')}
    assert passages
    assert passages <= reached
    assert {key for key in _keys(deployment) if key.startswith('ws/')} <= {
        f'ws/{deployment.ws}/{key}' for key in OBJECTS}  # every object under default's prefix, its sweep's


def _passages_first(scan_page: Any) -> Any:
    """``scan_page`` answering one row a page, the table's rows backwards: the passages (``LIBRARY_CHUNKS#``) met before
    their item row (``LIBRARY``), which moto's sorted Scan never does."""
    return one_row_a_page(lambda table, _cursor: (list(reversed(scan_page(table, None)[0])), None))


def _recorded(store: Any) -> tuple[Any, list[str]]:
    """``store`` recording, in order, each row it puts (``row {sk}``) and each object it copies (``object {key}``)."""
    order: list[str] = []
    real_put, real_object = store.put_copy, store.copy_row_object

    def put_copy(table: str, item: dict[str, Any]) -> bool:
        order.append(f"row {item['sk']}")
        return real_put(table, item)

    def copy_row_object(ws: str, move: Any, key: bytes, renew: Any) -> tuple[str, str]:
        order.append(f'object {move.source}')
        return real_object(ws, move, key, renew)

    return replace(store, put_copy=put_copy, copy_row_object=copy_row_object), order


def test_each_item_row_and_its_objects_go_in_before_its_passages(script, deployment):
    """The passages met first, one a page: the item row is put with the first of them and its two objects before it,
    each object once in the run though the item's rows span four pages."""
    store, order = _recorded(replace(deployment.store, scan_page=_passages_first(deployment.store.scan_page)))
    report = _run(script, store)
    assert order[:3] == [f'object {ORIGINAL}', f'object {EXTRACTED}', f'row ITEM#{ITEM}']
    assert order[3].startswith('row C#')
    assert [entry for entry in order if entry.startswith('object ')] == [f'object {ORIGINAL}', f'object {EXTRACTED}']
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    counts = report['families']['library']
    assert (counts['listed'], counts['objects_copied'], counts['objects_already']) == (1, 2, 0)


def test_a_dry_run_over_many_pages_counts_each_object_once(script, deployment):
    store = replace(deployment.store, scan_page=one_row_a_page(deployment.store.scan_page))
    report = _run(script, store, apply=False)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'would_copy'), report
    assert report['objects'] == {'would_copy': 2, 'missing': 0}


def test_the_library_is_read_only_for_a_page_that_holds_some_of_it(script, deployment):
    """A page reads only the items it names, one consistent get each, never the library's whole partition: a page of
    another family's rows (a project's) or of the count or a slug guard reads nothing."""
    deployment.projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': 'proj_1', 'created_at': LONG_AGO})
    reads: list[str] = []
    real_query, real_source = deployment.store.query_partition, deployment.store.read_source

    def query_partition(table: str, pk: str) -> Any:
        reads.append(f'whole {pk}')
        return real_query(table, pk)

    def read_source(table: str, key: Any) -> Any:
        reads.append(f"{key['pk']} {key['sk']}")
        return real_source(table, key)

    store = replace(deployment.store, query_partition=query_partition, read_source=read_source,
                    scan_page=one_row_a_page(deployment.store.scan_page))
    _run(script, store)
    assert reads == [f'LIBRARY ITEM#{ITEM}'] * 3  # the item's row and its two passages, each its own page


def test_a_rerun_finds_every_row_and_object_and_writes_none_again(script, deployment):
    _run(script, deployment.store)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#library'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    counts = report['families']['library']
    assert (counts['copied'], counts['already'], counts['objects_copied'], counts['objects_already']) == (0, 5, 0, 2)
    # the item row its passages register before them is found equal, never put again (register_rows' already)
    assert (counts['listed'], counts['listed_already']) == (0, 1)


def _recent() -> str:
    return (datetime.now(UTC) - timedelta(minutes=2)).isoformat()


@pytest.mark.parametrize('changed', [
    {'status': 'pending', 'created_at': 'now'},  # its upload's link still open
    {'status': 'extracting', 'extract_started_at': 'now', 'extract_token': 't1'},  # its worker may be running
], ids=['uploading', 'extracting'])
@pytest.mark.parametrize('apply', [True, False])
def test_an_item_in_flight_refuses_the_step(script, deployment, changed, apply):
    row = {**ITEM_ROW, **{name: (_recent() if value == 'now' else value) for name, value in changed.items()}}
    deployment.projects.put_item(Item=row)
    before = rows_by_key(deployment.projects), _keys(deployment)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == (
        'refused', 'library_item_in_flight', 'library'), report
    assert (rows_by_key(deployment.projects), _keys(deployment)) == before


@pytest.mark.parametrize('changed', [
    {'status': 'extracting', 'extract_started_at': 'not a time'},
    {'status': 'pending', 'created_at': None},
], ids=['an-unreadable-start', 'no-start'])
@pytest.mark.parametrize('apply', [True, False])
def test_an_item_whose_window_cannot_be_read_refuses_by_its_own_name(script, deployment, changed, apply):
    """The app's own window checks never read such an item as over (it stays pending or extracting): named apart, for
    the operator to delete or re-upload it in the deployment first."""
    row = {key: value for key, value in {**ITEM_ROW, **changed}.items() if value is not None}
    deployment.projects.put_item(Item=row)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'library_item_window_unknown')


STARTED = datetime(2025, 3, 1, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize(('status', 'field', 'minutes', 'refused'), [
    ('pending', 'created_at', 15, True),
    ('pending', 'created_at', 16, False),  # its upload's link closed
    ('extracting', 'extract_started_at', 16, True),  # the app reads it stale; its worker's event may still run
    ('extracting', 'extract_started_at', 75, True),
    ('extracting', 'extract_started_at', 76, False),  # an hour's wait and the worker's 15 minutes past
    ('ready', 'extracted_at', 15, True),  # a duplicate delivery begun before it turned ready may still write
    ('ready', 'extracted_at', 16, True),  # 15:59: still within the worker's 15 minutes and the clocks' one
    ('ready', 'extracted_at', 17, False),  # past them
    ('failed', 'updated_at', 16, True),  # the failing run keeps its token: a duplicate may still write
    ('failed', 'updated_at', 17, False),
], ids=['uploading-15', 'uploading-16', 'extracting-16', 'extracting-75', 'extracting-76', 'just-ready-15',
        'just-ready-1559', 'ready-17', 'just-failed-1559', 'failed-17'])
@pytest.mark.parametrize('naive', [False, True], ids=['zoned', 'naive'])
def test_an_items_window_ends_at_its_writers_reach(script, deployment, status, field, minutes, refused, naive):
    """Judged at the run's clock; a start without a zone is read as UTC (shared/timestamps.py ``parse_iso``)."""
    started = (STARTED.replace(tzinfo=None) if naive else STARTED).isoformat()
    deployment.projects.put_item(Item={**ITEM_ROW, 'status': status, field: started})
    at = STARTED + timedelta(minutes=minutes) - timedelta(seconds=1 if refused else 0)
    report = run_copy_step(script, 'library', deployment.store, HOLDER, now=lambda: at)
    assert (report['status'], report.get('reason')) == (('refused', 'library_item_in_flight') if refused
                                                        else ('ready', None))


def test_an_item_naming_another_object_refuses(script, deployment):
    """Its copy's ``s3_key`` would name its own original's copy and lose the object it named."""
    deployment.projects.put_item(Item={**ITEM_ROW, 's3_key': 'library/lib_20250102090000_ffffffff/original'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason')) == ('refused', 'library_object_elsewhere'), report


def test_an_item_without_an_object_key_is_copied_without_one(script, deployment):
    deployment.projects.put_item(Item={key: value for key, value in ITEM_ROW.items() if key != 's3_key'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    assert 's3_key' not in copies_of(deployment, deployment.projects)[f'WS#{deployment.ws}#LIBRARY', f'ITEM#{ITEM}']


def test_an_item_row_gone_since_its_page_was_read_refuses_by_its_own_name(script):
    with pytest.raises(script.library_rules.Refused, match='library_item_gone'):
        script.library_rules.check_row(ITEM_ROW, {}, STARTED)


def test_the_windows_and_the_copys_prefix_hold_to_the_app(script):
    """The upload window is the app's own; an item's files are copied under a row prefix the engine allows (the
    engine streams any size, multipart past a single put: no cap); every row-object step's objects come from its guard
    (``_guard_moves``: the projects', the library's and the persona library's)."""
    from shared.library_store import STALE_UPLOAD_SECONDS

    rules = script.library_rules
    assert rules.UPLOAD_WINDOW_SECONDS == STALE_UPLOAD_SECONDS
    assert rules.EXTRACTION_WINDOW_SECONDS == (60 + 15 + 1) * 60  # maxEventAge, the worker's timeout, the clocks
    assert rules.READY_OVERLAP_SECONDS == (15 + 1) * 60  # a duplicate delivery's timeout, the clocks
    assert 'library/' in script.objects.ROW_PREFIXES
    assert set(script.ROW_OBJECT_STEPS) <= (script.REGISTERED_STEPS | script.LIBRARY_STEPS
                                            | script.PERSONA_LIBRARY_STEPS)


def test_a_stale_item_is_copied_as_it_is_and_its_missing_text_counted(script, deployment):
    """Past its window an item reads ``stale`` in both scopes alike: copied as it is, its text never made counted
    missing."""
    deployment.projects.put_item(Item={**ITEM_ROW, 'status': 'extracting', 'extract_started_at': LONG_AGO,
                                       'extract_token': 't1'})
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=EXTRACTED)
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    counts = report['families']['library']
    assert (counts['objects_copied'], counts['objects_missing']) == (1, 1)
    item = copies_of(deployment, deployment.projects)[f'WS#{deployment.ws}#LIBRARY', f'ITEM#{ITEM}']
    assert (item['status'], item['extract_token']) == ('extracting', 't1')


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'LIBRARY_CHUNKS#lib_20250102090000_ffffffff', 'sk': 'C#00001', 'text': 'x'}, 'orphan_library_chunks'),
    ({'pk': 'LIBRARY', 'sk': 'ITEM#lib_not_an_id'}, 'malformed_id'),
    ({'pk': 'LIBRARY_CHUNKS#not_an_id', 'sk': 'C#00001'}, 'malformed_id'),
    ({'pk': 'LIBRARY', 'sk': 'DRAFT#1'}, 'unknown_library_row'),
    ({'pk': f'LIBRARY_CHUNKS#{ITEM}', 'sk': 'NOTE#1'}, 'unknown_library_row'),
    ({**ITEM_ROW, 'gsi1pk': 'TYPE#PROJECT'}, 'unknown_listing_index'),
], ids=['passages-of-an-item-the-library-does-not-hold', 'an-item-id-not-shaped-like-one',
        'a-passage-partition-not-shaped-like-one', 'an-unknown-library-row', 'a-passage-partition-row-no-passage',
        'a-listing-index'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_row_default_s_delete_could_not_reach_refuses_the_step(script, deployment, row, reason, apply):
    deployment.projects.put_item(Item=row)
    before = rows_by_key(deployment.projects), _keys(deployment)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'library')
    assert (rows_by_key(deployment.projects), _keys(deployment)) == before


def test_an_item_row_another_wrote_at_defaults_key_refuses_and_is_never_overwritten(script, deployment):
    there = {'pk': f'WS#{deployment.ws}#LIBRARY', 'sk': f'ITEM#{ITEM}', 'title': 'someone else'}
    deployment.projects.put_item(Item=there)
    report = _run(script, deployment.store, apply=True)
    # The page holds the item's passages, so their registration meets the taken key before the Scan's copy does.
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'registry_differs', 'library')
    assert rows_by_key(deployment.projects)[there['pk'], there['sk']] == there


@pytest.mark.parametrize('apply', [True, False])
def test_the_library_step_without_its_guard_fails_closed_and_writes_nothing(script, deployment, monkeypatch, apply):
    """The registration keys on the step, never the guard's type: a library step whose guard read no items (another
    guard put in its place) refuses by name before any write, in the dry run too: no passage copied without its item
    row, no object copied."""
    monkeypatch.setattr(script, 'page_guard', lambda _store, _step, _ws, **_options: script._no_guard)
    before = rows_by_key(deployment.projects), _keys(deployment)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'registries_unread')
    assert (rows_by_key(deployment.projects), _keys(deployment)) == before


def test_a_walk_resumed_mid_way_finds_its_objects_already(script, deployment):
    """The once-a-run set is the run's own: a run that stops after an item's first page (``--max-pages``) and a rerun
    that resumes from the checkpoint copy each object once, the rerun finding them ``already``."""
    store = replace(deployment.store, scan_page=one_row_a_page(deployment.store.scan_page))
    first = run_copy_step(script, 'library', store, HOLDER, max_pages=3)
    assert (first['status'], first.get('reason'), first.get('outcome')) == ('ready', None, 'more_pages'), first
    second = run_copy_step(script, 'library', store, HOLDER)
    assert (second['status'], second.get('reason'), second.get('outcome')) == ('ready', None, 'copied'), second
    counts = second['families']['library']
    # The checkpoint carries the first run's counts: its two copies, then the rerun's two found already.
    assert (counts['objects_copied'], counts['objects_already']) == (2, 2)
    assert {key for key in _keys(deployment) if key.startswith('ws/')} == {
        f'ws/{deployment.ws}/{key}' for key in OBJECTS}


def test_an_item_changed_during_the_run_has_its_new_text_copied(script, deployment):
    """The once-a-run set keys an item by its state (migration_library.py ``state_of``): an item failed on its first
    page and ready by a later one has its objects moved again, its text copied then, never skipped."""
    deployment.projects.put_item(Item={**ITEM_ROW, 'status': 'failed', 'updated_at': LONG_AGO})
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=EXTRACTED)
    pages = one_row_a_page(deployment.store.scan_page)
    seen: list[int] = []

    def scan_page(table: str, cursor: Any) -> Any:
        seen.append(1)
        if len(seen) == 4:  # after the item's own page: the retry ended, the item ready, its text written
            deployment.projects.put_item(Item={**ITEM_ROW, 'extracted_at': LONG_AGO, 'version': 2})
            body, content_type = OBJECTS[EXTRACTED]
            deployment.s3.put_object(Bucket=RAW_BUCKET, Key=EXTRACTED, Body=body, ContentType=content_type,
                                     ServerSideEncryption='aws:kms', SSEKMSKeyId=deployment.cmk)
        return pages(table, cursor)

    _run(script, replace(deployment.store, scan_page=scan_page))
    assert _body(deployment, f'ws/{deployment.ws}/{EXTRACTED}') == OBJECTS[EXTRACTED][0]


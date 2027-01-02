"""M3's delta-gone step for ``library`` (7.524.00): an item deleted in the deployment since
M2 has its copies deleted, its row last, as only its row lets default's hard delete reach its passages: first its
passages' copies, each with its tombstone; then its two objects' copies under ``ws/{d}/library/{item}/``, each with
every version and marker, as the deployment's own delete removes its objects, recorded contentless
(``MIGRATION#object_deleted#``); then its ``ITEM#`` and ``SLUG#`` rows' copies. A source's object is never touched. A
gone item whose passages still stand in the deployment stops M3 by name (``delta_gone_chunks_kept``), nothing deleted;
an object whose source still has a version is never deleted (``source_still_there``).
Against moto (DynamoDB, KMS and a versioned S3 bucket), through the store's real wiring."""
from __future__ import annotations

import dataclasses
import json
from typing import Any, Final

import pytest
from botocore.exceptions import ClientError

from shared.test.delta_world import delta_tables
from shared.test.doc_draft_fixtures import S3Passthrough
from shared.test.migrate_scripts import RAW_BUCKET, READY_DRY_RUN, copy_deployment, migrate_copy_script, rows_by_key

HOLDER: Final = 'migration-m3-lib123'
FREEZE: Final = '2026-12-09T18:30:00+00:00'
AT: Final = '2026-12-01T10:00:00+00:00'
ITEM: Final = 'lib_20261201100000_0a1b2c3d'
ITEM_ROW: Final = {'pk': 'LIBRARY', 'sk': f'ITEM#{ITEM}'}
SLUG_ROW: Final = {'pk': 'LIBRARY', 'sk': 'SLUG#a-guide'}
CHUNKS: Final = tuple({'pk': f'LIBRARY_CHUNKS#{ITEM}', 'sk': f'C#{n:05d}'} for n in (1, 2))
OBJECTS: Final = (f'library/{ITEM}/original', f'library/{ITEM}/extracted')


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """Default, every table the step walks (empty) and the raw data bucket, versioned as the stack makes it."""
    yield from copy_deployment(script, (), tables=delta_tables(script), raw_bucket=True)


def _projects(deployment: Any) -> Any:
    return deployment.tables['voc-projects']


def _with_copy(deployment: Any, key: dict[str, str]) -> tuple[str, str]:
    """``key``'s source in voc-projects and the migration's copy of it in default; the copy's key."""
    _projects(deployment).put_item(Item={**key, 'text': 'source'})
    copy = (f"WS#{deployment.ws}#{key['pk']}", key['sk'])
    _projects(deployment).put_item(Item={'pk': copy[0], 'sk': copy[1], 'text': 'source', 'migrated_from': dict(key),
                                         'migrated_at': AT})
    return copy


def _with_objects(deployment: Any) -> list[str]:
    """The item's two objects in the deployment and their copies in default; the copies' keys."""
    copies = []
    for key in OBJECTS:
        deployment.s3.put_object(Bucket=RAW_BUCKET, Key=key, Body=b'the guide')
        copies.append(f'ws/{deployment.ws}/{key}')
        deployment.s3.put_object(Bucket=RAW_BUCKET, Key=copies[-1], Body=b'the guide')
    return copies


def _item(deployment: Any) -> tuple[list[tuple[str, str]], list[str]]:
    """A whole item copied by M2: its row, its slug guard, two passages and its two objects."""
    rows = [_with_copy(deployment, key) for key in (ITEM_ROW, SLUG_ROW, *CHUNKS)]
    return rows, _with_objects(deployment)


def _gone(deployment: Any, *keys: dict[str, str]) -> None:
    for key in keys:
        _projects(deployment).delete_item(Key=key)


def _deleted(deployment: Any) -> None:
    """The deployment's own delete of the item: its objects (every version), then its rows."""
    for key in OBJECTS:
        for version, _marker in _versions(deployment, key):
            deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=key, VersionId=version)
    _gone(deployment, ITEM_ROW, SLUG_ROW, *CHUNKS)


def _run(script, store: Any) -> dict[str, Any]:
    """M3's delta-gone step, applied in this freeze's pass."""
    frozen = dataclasses.replace(store, delta=FREEZE)
    return script.STEP_RUNS['delta-gone'](frozen, lambda: READY_DRY_RUN, now=script.m1.utc_now, holder=HOLDER,
                                          apply=True)


def _versions(deployment: Any, key: str) -> list[tuple[str, bool]]:
    """``key``'s versions and markers, newest first: (version, is a marker)."""
    page = deployment.s3.list_object_versions(Bucket=RAW_BUCKET, Prefix=key)
    entries = [(e, False) for e in page.get('Versions', []) if e['Key'] == key]
    entries += [(e, True) for e in page.get('DeleteMarkers', []) if e['Key'] == key]
    entries.sort(key=lambda pair: (bool(pair[0]['IsLatest']), pair[0]['LastModified']), reverse=True)  # same second
    return [(str(e['VersionId']), marker) for e, marker in entries]


def _records(deployment: Any) -> list[dict[str, Any]]:
    return [row for (pk, sk), row in rows_by_key(deployment.workspaces).items()
            if pk == f'WS#{deployment.ws}' and str(sk).startswith('MIGRATION#object_deleted#library#')]


def _copies(deployment: Any) -> set[tuple[str, str]]:
    return {key for key in rows_by_key(_projects(deployment)) if key[0].startswith(f'WS#{deployment.ws}#')}


def test_a_deleted_item_goes_whole_its_objects_with_every_version_each_recorded(script, deployment):
    """The deployment's delete: its passages, its objects and its rows gone. Every copy goes, each object copy with
    every version (no marker left either), with one contentless record naming no key."""
    rows, copies = _item(deployment)
    _deleted(deployment)

    report = _run(script, deployment.store)

    assert (report['status'], report.get('outcome'), report['deleted'], report['objects_deleted']) == (
        'ready', 'applied', {'library': 4}, {'library': 2})
    assert not set(rows) & _copies(deployment)
    assert all(_versions(deployment, key) == [] for key in copies)  # every version and marker gone
    records = _records(deployment)
    assert sorted(row['state'] for row in records) == ['deleted', 'deleted']
    assert all(set(row) == {'pk', 'sk', 'family', 'holder', 'release', 'at', 'reason', 'state'}
               for row in records)
    assert ITEM not in json.dumps(records)


def test_a_gone_item_whose_passages_stand_in_the_deployment_stops_m3_and_deletes_nothing(script, deployment):
    """An item row gone with its passages left (the copy step's own ``orphan_library_chunks``): its copy is the only
    way default's hard delete reaches theirs, so M3 stops by name, every copy and object kept."""
    rows, copies = _item(deployment)
    _gone(deployment, ITEM_ROW)

    report = _run(script, deployment.store)

    assert (report['status'], report.get('reason'), report.get('gone')) == (
        'refused', 'delta_gone_chunks_kept', {'library#chunks_kept': 1})
    assert set(rows) <= _copies(deployment)
    assert all(len(_versions(deployment, key)) == 1 for key in copies)  # no marker either
    assert not _records(deployment)


def test_a_renamed_slug_takes_only_its_old_guards_copy(script, deployment):
    rows, copies = _item(deployment)
    _gone(deployment, SLUG_ROW)

    report = _run(script, deployment.store)

    assert (report['status'], report['deleted']) == ('ready', {'library': 1})
    assert 'objects_deleted' not in report
    assert _copies(deployment) == set(rows) - {(f'WS#{deployment.ws}#LIBRARY', 'SLUG#a-guide')}
    assert all(len(_versions(deployment, key)) == 1 for key in copies)


def test_a_run_stopped_after_an_objects_delete_is_finished_and_settled_by_the_next(script, deployment):
    """The item's row goes last, so a stop after its first object's delete went through, before its record said so,
    leaves the row and a ``pending`` record: the next run finds no version of that copy and settles its record
    ``deleted``, deletes the second, then the row."""
    rows, copies = _item(deployment)
    _deleted(deployment)
    store = deployment.store

    def stopped_after_the_first(ws: str, move: Any, record: Any) -> str:
        kept: list[str] = []  # the first delete's ``deleted`` never recorded
        store.delete_row_copy(ws, move, lambda state: kept.append(state) if state == 'deleted' else record(state))
        raise ClientError({'Error': {'Code': 'ThrottlingException'}}, 'DeleteObjects')

    first = _run(script, dataclasses.replace(store, delete_row_copy=stopped_after_the_first))
    assert first['status'] == 'error'
    assert (f'WS#{deployment.ws}#LIBRARY', f'ITEM#{ITEM}') in _copies(deployment)
    assert not {(f'WS#{deployment.ws}#{c["pk"]}', c['sk']) for c in CHUNKS} & _copies(deployment)  # first
    assert [row['state'] for row in _records(deployment)] == ['pending']

    again = _run(script, store)

    assert again['status'] == 'ready'
    assert not set(rows) & _copies(deployment)
    assert all(_versions(deployment, key) == [] for key in copies)
    assert sorted(row['state'] for row in _records(deployment)) == ['deleted', 'deleted']
    assert again['objects_deleted'] == {'library': 2}  # the settled one and the second


@pytest.mark.parametrize(('ws', 'source', 'target'), [
    ('{ws}', '{object}', '{object}'),  # the source's own key
    ('{ws}', '{object}', 'ws/ws_01JD2Q8ZK6V7W9X2Y4A5B6C7D9/{object}'),  # another workspace's copy of it
    ('{ws}', '{object}', 'ws/{ws}/raw/{object}'),  # under default's prefix, not the source's own key there
    ('{ws}', 'library/../{object}', 'ws/{ws}/library/../{object}'),  # a dot segment, the key its own copy's
    ('{ws}', 'library/%2e%2e/{object}', 'ws/{ws}/library/%2e%2e/{object}'),  # an escape a reader may decode
    ('default', '{object}', 'ws/default/{object}'),  # a ``ws`` that is no workspace's id
], ids=['source', 'other-workspace', 'elsewhere-in-default', 'dot-segment', 'escape', 'not-a-workspace'])
def test_the_object_delete_takes_only_the_sources_own_key_under_defaults_prefix(script, deployment, ws, source,
                                                                                 target):
    """The delete cannot be undone, so it takes exactly ``ws/{ws}/{source}``, plain segments under a workspace's
    id, and nothing else: each condition alone refuses, nothing listed or deleted."""
    names = {'object': OBJECTS[0], 'ws': deployment.ws}
    key = target.format(**names)
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=key, Body=b'the guide')
    move = script.row_objects.Move(source.format(**names), key, 'library')
    recorded: list[str] = []

    with pytest.raises(script.objects.ObjectRefused) as refused:
        script.row_objects.delete_row_copy(deployment.s3, RAW_BUCKET, ws.format(**names), move, recorded.append)
    assert (refused.value.reason, recorded, len(_versions(deployment, key))) == ('outside_default', [], 1)


def test_an_object_whose_source_still_has_a_version_is_never_deleted(script, deployment):
    """Its row gone is no proof its object is: a version of the source standing refuses before any write."""
    target = f'ws/{deployment.ws}/{OBJECTS[0]}'
    for key in (OBJECTS[0], target):
        deployment.s3.put_object(Bucket=RAW_BUCKET, Key=key, Body=b'the guide')
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=OBJECTS[0])  # a marker: the source's bytes still kept
    recorded: list[str] = []
    move = script.row_objects.Move(OBJECTS[0], target, 'library')

    with pytest.raises(script.objects.ObjectRefused) as refused:
        script.row_objects.delete_row_copy(deployment.s3, RAW_BUCKET, deployment.ws, move, recorded.append)
    assert (refused.value.reason, recorded, len(_versions(deployment, target))) == ('source_still_there', [], 1)


class _Refusing(S3Passthrough):
    """The bucket's client, S3 refusing every version's delete (a missing ``s3:DeleteObjectVersion``)."""

    def delete_objects(self, **request: Any) -> dict[str, Any]:
        return {'Errors': [{'Key': o['Key'], 'Code': 'AccessDenied'} for o in request['Delete']['Objects']]}


class _PutBack(_Refusing):
    """The bucket's client, a version of the key written again just after its delete."""

    def delete_objects(self, **request: Any) -> dict[str, Any]:
        answer = self._s3.delete_objects(**request)
        self._s3.put_object(Bucket=request['Bucket'], Key=request['Delete']['Objects'][0]['Key'], Body=b'new')
        return answer


@pytest.mark.parametrize(('client', 'stopped'), [
    (_Refusing, ('refused', 'copy_delete_refused', 'library')),
    (_PutBack, ('refused', 'object_changed', 'library')),
], ids=['refused', 'put-back'])
def test_an_object_delete_refused_or_found_changed_stops_the_step_by_name_pending(script, deployment, client, stopped):
    """S3 refusing a version's delete, or a version there again after it: the apply stops by the object delete's
    own name, the item's row kept and the record ``pending`` for the next run."""
    _item(deployment)
    _deleted(deployment)
    s3 = client(deployment.s3)

    def delete(ws: str, move: Any, record: Any) -> str:
        return script.row_objects.delete_row_copy(s3, RAW_BUCKET, ws, move, record)

    report = _run(script, dataclasses.replace(deployment.store, delete_row_copy=delete))

    assert (report['status'], report.get('reason'), report.get('family')) == stopped
    assert (f'WS#{deployment.ws}#LIBRARY', f'ITEM#{ITEM}') in _copies(deployment)
    assert [row['state'] for row in _records(deployment)] == ['pending']


def _written_between(deployment: Any, store: Any) -> dict[str, Any]:
    """A passage with no copy yet written in the deployment between the judging walk's read of the item's passages
    and the apply's (the judge's checkpoint is kept across runs)."""
    written_before = iter((False, True))  # the judge's read, then the apply's

    def partition_empty(table: str, pk: str) -> bool:
        if pk == f'LIBRARY_CHUNKS#{ITEM}' and next(written_before, False):
            _projects(deployment).put_item(Item={'pk': f'LIBRARY_CHUNKS#{ITEM}', 'sk': 'C#00003', 'text': 'new'})
        return store.partition_empty(table, pk)
    return {'partition_empty': partition_empty}


def test_passages_standing_by_the_apply_stop_it_before_anything_is_deleted(script, deployment):
    """The apply reads the judge's own rule again before any delete: a passage written in the deployment between
    the judging walk and the apply, one with no copy yet, stops it by name, every copy and object kept."""
    _rows, copies = _item(deployment)
    _deleted(deployment)
    store = deployment.store

    report = _run(script, dataclasses.replace(store, **_written_between(deployment, store)))

    assert (report.get('reason'), report['status']) == ('delta_gone_chunks_kept', 'refused')
    assert {(f'WS#{deployment.ws}#LIBRARY', f'ITEM#{ITEM}')} | {
        (f'WS#{deployment.ws}#{c["pk"]}', c['sk']) for c in CHUNKS} <= _copies(deployment)
    assert all(len(_versions(deployment, key)) == 1 for key in copies)
    assert not _records(deployment)


@pytest.mark.parametrize('now', [
    lambda there: {**there, 'migrated_at': 'another time'},  # copied again
    lambda there: {**there, 'migrated_from': {'pk': 'LIBRARY', 'sk': 'ITEM#lib_20261201100000_ffffffff'}},
    lambda _there: None,  # gone meanwhile
], ids=['migrated-at', 'migrated-from', 'gone'])
def test_an_item_copy_no_longer_the_migrations_stops_the_family_before_any_delete(script, deployment, now):
    """The item's copy read again before its objects go: one rewritten or gone since the walk read it is no longer
    the migration's copy, so the family stops (``family_differs``) with every object and passage kept."""
    _rows, copies = _item(deployment)
    _deleted(deployment)
    store = deployment.store

    def read_copy(table: str, item: Any) -> Any:
        there = store.read_copy(table, item)
        return now(there) if there and str(item['sk']).startswith('ITEM#') else there

    report = _run(script, dataclasses.replace(store, read_copy=read_copy))

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs', 'library')
    assert all(len(_versions(deployment, key)) == 1 for key in copies)
    assert {(f'WS#{deployment.ws}#{c["pk"]}', c['sk']) for c in CHUNKS} <= _copies(deployment)


def test_passages_the_walk_reaches_before_their_item_go_as_gone_copies_and_the_item_is_still_checked(script,
                                                                                                     deployment):
    """The walk is a scan in the table's order, so a passage's copy can come before its item's: it goes as any gone
    copy, its source gone, and the item's own checks still come before its objects and its row (here a passage
    written in the deployment meanwhile stops it, the row and both objects' copies kept)."""
    _rows, copies = _item(deployment)
    _deleted(deployment)
    store = deployment.store

    def passages_first(table: str, ws: str, cursor: Any) -> Any:
        items, after = store.scan_default(table, ws, cursor)
        return sorted(items, key=lambda row: not str(row['pk']).endswith(f'LIBRARY_CHUNKS#{ITEM}')), after

    report = _run(script, dataclasses.replace(store, scan_default=passages_first,
                                              **_written_between(deployment, store)))

    assert (report['status'], report.get('reason')) == ('refused', 'delta_gone_chunks_kept')
    assert not {(f'WS#{deployment.ws}#{c["pk"]}', c['sk']) for c in CHUNKS} & _copies(deployment)
    assert (f'WS#{deployment.ws}#LIBRARY', f'ITEM#{ITEM}') in _copies(deployment)
    assert all(len(_versions(deployment, key)) == 1 for key in copies)
    assert not _records(deployment)


def test_a_row_in_the_items_passages_that_is_no_migration_copy_stops_it_before_any_delete(script, deployment):
    """8.00.00 review (workspace-07): every row of default's passage partition is checked to be the migration's copy of
    a deployment passage before the first delete (as a comment series' threads are): one written there otherwise
    stops the family, every passage, the row and both objects kept, never a half-swept item."""
    _rows, copies = _item(deployment)
    _deleted(deployment)
    stray = {'pk': f'WS#{deployment.ws}#LIBRARY_CHUNKS#{ITEM}', 'sk': 'C#00009', 'text': 'written in default'}
    _projects(deployment).put_item(Item=stray)
    store = deployment.store

    def unseen_by_the_walk(table: str, ws: str, cursor: Any) -> Any:
        # the walk never reaches the stray row itself (its own refusal would come first, by scan order): only the
        # item's read of its passage partition meets it
        items, after = store.scan_default(table, ws, cursor)
        return [row for row in items if (row.get('pk'), row.get('sk')) != (stray['pk'], stray['sk'])], after

    report = _run(script, dataclasses.replace(store, scan_default=unseen_by_the_walk))

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs', 'library')
    assert {(f'WS#{deployment.ws}#{c["pk"]}', c['sk']) for c in CHUNKS} <= _copies(deployment)
    assert (stray['pk'], stray['sk']) in _copies(deployment)
    assert all(len(_versions(deployment, key)) == 1 for key in copies)


def test_an_item_row_whose_id_has_no_items_shape_is_refused_not_deleted(script, deployment):
    """An ``ITEM#`` row whose id is no item's: its objects cannot be named, so its row is never deleted."""
    odd = {'pk': 'LIBRARY', 'sk': 'ITEM#not-an-item'}
    copy = _with_copy(deployment, odd)
    _gone(deployment, odd)

    report = _run(script, deployment.store)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'malformed_id', 'library')
    assert copy in _copies(deployment)


def _unwired(script, _store: Any) -> dict[str, Any]:
    """The store's own default for the object delete, as a store built without it has."""
    return {'delete_row_copy': next(f.default for f in dataclasses.fields(script.Store)
                                    if f.name == 'delete_row_copy')}


def _past_the_cap(script, store: Any) -> dict[str, Any]:
    """The item's passages in default past the step's page cap."""
    def query_partition(table: str, pk: str) -> Any:
        if pk.endswith(f'#LIBRARY_CHUNKS#{ITEM}'):
            raise script.m1.PageCapReached('more than the cap')
        return store.query_partition(table, pk)
    return {'query_partition': query_partition}


@pytest.mark.parametrize(('change', 'reason'), [(_unwired, 'object_delete_not_wired'), (_past_the_cap, 'page_cap')],
                         ids=['unwired', 'page-cap'])
def test_a_store_that_cannot_finish_an_item_stops_before_its_row(script, deployment, change, reason):
    """A store with no object delete wired refuses rather than call a copy absent; an item's passages past the page
    cap stop by name: either way the item's row is kept."""
    _item(deployment)
    _deleted(deployment)
    store = deployment.store

    report = _run(script, dataclasses.replace(store, **change(script, store)))

    assert (report['status'], report.get('reason')) == ('refused', reason)
    assert (f'WS#{deployment.ws}#LIBRARY', f'ITEM#{ITEM}') in _copies(deployment)


def test_the_delete_removes_every_version_and_marker_of_the_copy_and_records_around_it(script, deployment):
    """Every version and marker of the one key goes (a longer key beside it untouched), ``pending`` recorded before
    and ``deleted`` after."""
    target = f'ws/{deployment.ws}/{OBJECTS[0]}'
    for body in (b'one', b'two'):
        deployment.s3.put_object(Bucket=RAW_BUCKET, Key=target, Body=body)
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=target)  # a marker over both
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=f'{target}-other', Body=b'kept')
    recorded: list[str] = []
    move = script.row_objects.Move(OBJECTS[0], target, 'library')

    outcome = script.row_objects.delete_row_copy(deployment.s3, RAW_BUCKET, deployment.ws, move, recorded.append)

    assert (outcome, recorded) == ('deleted', ['pending', 'deleted'])
    assert _versions(deployment, target) == []
    assert len(_versions(deployment, f'{target}-other')) == 1


def test_a_copy_never_made_is_absent_and_nothing_is_recorded(script, deployment):
    move = script.row_objects.Move(OBJECTS[0], f'ws/{deployment.ws}/{OBJECTS[0]}', 'library')
    recorded: list[Any] = []

    outcome = script.row_objects.delete_row_copy(deployment.s3, RAW_BUCKET, deployment.ws, move, recorded.append)

    assert (outcome, recorded) == ('absent', [])


def test_the_library_is_applied_and_its_stop_is_named(script):
    assert 'library' in script.GONE_APPLIED
    assert script.gone_verdict({'library#chunks_kept': 1}) == {
        'reason': 'delta_gone_chunks_kept', 'gone': {'library#chunks_kept': 1}}
    assert script.gone_verdict({'library#chunks_kept': 1, 'company_personas': 1})['reason'] == (
        'delta_gone_chunks_kept')
    assert script.gone_verdict({'library#chunks_kept': 1, 'feedback': 1})['reason'] == 'delta_source_gone'
    assert script.gone_verdict({'library#chunks_kept': 1, 'feedback_forms#pins_kept': 1})['reason'] == (
        'delta_gone_pins_kept')

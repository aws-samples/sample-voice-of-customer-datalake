"""``scripts/workspaces/migrate_copy.py feedback``: 3h-M2h2, the deployment's feedback items copied into default
(docs/multi-workspace.md, the row families' "Feedback items and their indexes"): ``pk`` and the five index partitions
under default's prefix, each object link rewritten to the copy M2g2 made, default's earliest-date watermark lowered
before each page. Against moto (DynamoDB, KMS and S3)."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Final

import pytest

from shared.earliest_date import earliest_date_key
from shared.retention import erase_matches, item_raw_objects, migration_copy_key
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    copies_of,
    copy_deployment,
    loaded_script,
    run_copy_step,
    wired_store,
)
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
HOLDER: Final = 'migration-m2-abc123'
BUCKET: Final = 'raw-bucket'
ARCHIVE: Final = 'raw/web/2026/01/02/f1/0123456789abcdef.json'
UPLOAD: Final = 'raw/csv_upload/2026/01/01/0b6f6c1e.csv'
EARLIER: Final = 'raw/csv_upload/2025/12/01/a1b2c3d4.csv'


def _uri(key: str) -> str:
    return f's3://{BUCKET}/{key}'


def _feedback(feedback_id: str, day: str, **extra: Any) -> dict[str, Any]:
    """A deployment item as the processor stores it (shared/feedback_partitions.py's partitions)."""
    return {'pk': 'SOURCE#web', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id, 'source_id': feedback_id,
            'source_platform': 'web', 'date': day, 'author': 'Jane', 'text': 'Late again',
            'gsi1pk': f'DATE#{day}', 'gsi1sk': f'{day}T10:00:00Z', 'gsi2pk': 'CATEGORY#delivery',
            'gsi3pk': 'URGENCY#high', 'gsi4pk': f'FEEDBACK#{feedback_id}', 'gsi5pk': 'CHANNEL#web', **extra}


ITEMS: Final = [
    _feedback('f1', '2026-01-02', s3_raw_uri=_uri(ARCHIVE)),
    _feedback('f2', '2026-01-01', s3_raw_uri=_uri(UPLOAD), also_in_files=[_uri(EARLIER)]),
    _feedback('f3', '2025-12-15'),  # no object link (a summary-only source keeps no raw copy)
]
LEFT_ALONE: Final = [
    {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE#web', 'sk': 'FEEDBACK#w1', 'feedback_id': 'w1'},  # a workspace's
    {'pk': 'AUDIT#feedback', 'sk': '2026-01-01#x', 'actor': 'someone'},  # an audit row: kept, another family
]


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', _SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_copy', 'migration_objects'))


@pytest.fixture
def deployment(script) -> Iterator[SimpleNamespace]:
    """The deployment holding its feedback items, the raw data bucket with M2g2's copies of their objects, and the
    store's object reads on it."""
    yield from _deployment(script, ITEMS)


def _deployment(script, items: list[dict[str, Any]], copies: tuple[str, ...] = (ARCHIVE, UPLOAD, EARLIER),
                originals: tuple[str, ...] = (ARCHIVE, UPLOAD, EARLIER), objects_done: bool = True
                ) -> Iterator[SimpleNamespace]:
    """``copies``: the keys M2g2 already copied into default; ``originals``: the deployment's own objects;
    ``objects_done``: whether M2g2's walk ended (its checkpoint in default), as the operator's order leaves it."""
    import boto3

    for found in copy_deployment(script, (), tables={'voc-feedback': [*items, *LEFT_ALONE]}):
        if objects_done:
            found.workspaces.put_item(Item={'pk': f'WS#{found.ws}', 'sk': 'MIGRATION#raw-bucket#objects',
                                            'done': True, 'pages': 1, 'families': {}})
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        for key in originals:
            s3.put_object(Bucket=BUCKET, Key=key, Body=b'{"review": "late"}')
        for key in copies:
            s3.copy_object(Bucket=BUCKET, Key=f'ws/{found.ws}/{key}', CopySource={'Bucket': BUCKET, 'Key': key})
        heads: list[str] = []

        def copied(key: str, _s3: Any = s3, _heads: list[str] = heads) -> bool:
            _heads.append(key)
            return script.objects.object_exists(_s3, BUCKET, key)

        store = replace(found.store, raw_bucket_name=lambda: BUCKET, object_copied=copied,
                        object_listed=lambda key, _s3=s3: script.objects.listed_object(_s3, BUCKET, key),
                        copy_matches=lambda family, key, copied, _s3=s3: script.objects.copy_matches(
                            _s3, BUCKET, family, key, copied),
                        copy_object=lambda ws, family, listed, renew, _s3=s3: script.objects.copy_object(
                            _s3, BUCKET, ws, family, listed, renew))
        yield SimpleNamespace(**{**vars(found), 'store': store}, s3=s3, heads=heads)


def _keys(s3: Any, prefix: str) -> set[str]:
    return {entry['Key'] for entry in s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix).get('Contents', [])}


def _copies(deployment: SimpleNamespace) -> dict[tuple[str, str], dict[str, Any]]:
    return copies_of(deployment, deployment.tables['voc-feedback'])


def _watermark(deployment: SimpleNamespace) -> str | None:
    row = deployment.aggregates.get_item(Key=earliest_date_key(WorkspaceScope(deployment.ws))).get('Item')
    return None if row is None else str(row['date'])


def test_the_step_walks_voc_feedback_for_its_items(script):
    assert script.COPY_STEPS['feedback'] == ('voc-feedback', ('feedback',))


def test_a_dry_run_counts_the_items_and_writes_nothing(script, deployment):
    report = run_copy_step(script, 'feedback', deployment.store, HOLDER, apply=False)
    assert (report['status'], report.get('outcome'), report.get('families')) == (
        'ready', 'would_copy', {'feedback': len(ITEMS)})
    assert _copies(deployment) == {}
    assert _watermark(deployment) is None


def test_each_item_is_copied_with_its_partitions_under_defaults_prefix(script, deployment):
    report = run_copy_step(script, 'feedback', deployment.store, HOLDER)

    assert (report.get('outcome'), report['families']['feedback']['copied']) == ('copied', len(ITEMS))
    ws = deployment.ws
    copy = _copies(deployment)[(f'WS#{ws}#SOURCE#web', 'FEEDBACK#f1')]
    assert {name: copy[name] for name in ('gsi1pk', 'gsi2pk', 'gsi3pk', 'gsi4pk', 'gsi5pk')} == {
        'gsi1pk': f'WS#{ws}#DATE#2026-01-02', 'gsi2pk': f'WS#{ws}#CATEGORY#delivery', 'gsi3pk': f'WS#{ws}#URGENCY#high',
        'gsi4pk': f'WS#{ws}#FEEDBACK#f1', 'gsi5pk': f'WS#{ws}#CHANNEL#web'}
    assert (copy['gsi1sk'], copy['text'], copy['author']) == ('2026-01-02T10:00:00Z', 'Late again', 'Jane')


def test_an_item_the_review_date_backfill_had_not_reached_is_keyed_on_its_review_day(script, deployment):
    """(8.00.00) An item stored before the review-date index carries no ``gsi6pk``: its copy is keyed as the processor
    keys one in a workspace (shared/review_date_index.py), here on its processing day (it has no source date)."""
    run_copy_step(script, 'feedback', deployment.store, HOLDER)
    ws = deployment.ws
    copy = _copies(deployment)[(f'WS#{ws}#SOURCE#web', 'FEEDBACK#f1')]
    assert (copy['gsi6pk'], copy['gsi6sk']) == (f'WS#{ws}#RDATE#2026-01-02', '2026-01-02#f1')


def test_a_backfilled_review_day_is_kept_under_defaults_prefix(script):
    """An item the backfill keyed (``RDATE#…``, which the keys' rewrite prefixes) is not keyed again; one with none is."""
    scope = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
    keyed = {**_feedback('f9', '2026-01-02'), 'gsi4pk': scope.key('FEEDBACK', 'f9'),
             'gsi5pk': scope.key('CHANNEL', 'web'), 'gsi6pk': scope.key('RDATE', '2025-11-30'),
             'gsi6sk': '2025-11-30T08:00:00Z#f9', 'source_created_at': '2025-11-30T08:00:00Z'}
    assert script._filled_indexes(keyed, scope) == {}
    unkeyed = {key: value for key, value in keyed.items() if key not in ('gsi6pk', 'gsi6sk')}
    assert script._filled_indexes(unkeyed, scope) == {
        'gsi6pk': scope.key('RDATE', '2025-11-30'), 'gsi6sk': '2025-11-30T08:00:00Z#f9'}


def test_each_object_link_names_its_copy(script, deployment):
    run_copy_step(script, 'feedback', deployment.store, HOLDER)
    ws = deployment.ws
    copies = _copies(deployment)
    assert copies[(f'WS#{ws}#SOURCE#web', 'FEEDBACK#f1')]['s3_raw_uri'] == _uri(f'ws/{ws}/{ARCHIVE}')
    f2 = copies[(f'WS#{ws}#SOURCE#web', 'FEEDBACK#f2')]
    assert (f2['s3_raw_uri'], f2['also_in_files']) == (_uri(f'ws/{ws}/{UPLOAD}'), [_uri(f'ws/{ws}/{EARLIER}')])
    assert 's3_raw_uri' not in copies[(f'WS#{ws}#SOURCE#web', 'FEEDBACK#f3')]


def test_a_copy_is_what_the_erasures_reach_finds(script, deployment):
    """Lockstep with 7.386.00 and 7.388.00: a copied item is one an erasure that stays the deployment's reaches while
    default migrates, and its own objects are their copies at the keys that reach deletes."""
    run_copy_step(script, 'feedback', deployment.store, HOLDER)
    scope = WorkspaceScope(deployment.ws)
    copy = _copies(deployment)[(f'WS#{scope.ws}#SOURCE#web', 'FEEDBACK#f1')]
    assert erase_matches(copy, 'author', 'Jane', None, None, scope)
    own = item_raw_objects(copy, BUCKET)
    assert own is not None
    assert own.folder == migration_copy_key('raw/web/2026/01/02/f1/', scope)


def test_defaults_earliest_date_is_lowered_to_its_earliest_item(script, deployment):
    """Default's hard delete walks its days from this watermark (jobs/workspace_delete/sweeps.py ``_first_day``): every
    copied item's day must be on that walk."""
    run_copy_step(script, 'feedback', deployment.store, HOLDER)
    assert _watermark(deployment) == '2025-12-15'


def test_a_watermark_already_earlier_is_kept(script, deployment):
    key = earliest_date_key(WorkspaceScope(deployment.ws))
    deployment.aggregates.put_item(Item={**key, 'date': '2025-06-01'})
    run_copy_step(script, 'feedback', deployment.store, HOLDER)
    assert _watermark(deployment) == '2025-06-01'


def test_a_rerun_writes_nothing_and_finds_every_copy_already_there(script, deployment):
    run_copy_step(script, 'feedback', deployment.store, HOLDER)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-feedback#feedback'})
    report = run_copy_step(script, 'feedback', deployment.store, HOLDER)
    assert report['families']['feedback'] == {'read': 3, 'copied': 0, 'already': 3, 'changed': 0}


@pytest.mark.parametrize(('item', 'reason'), [
    (_feedback('x1', '2026-01-01', gsi1pk=None), 'index_attribute_missing'),
    (_feedback('x1', '2026-01-01', gsi1pk='DATE#2025-12-31'), 'index_attribute_missing'),  # not the item's own day
    ({**_feedback('x1', '2026-01-01', gsi4pk=None), 'feedback_id': None}, 'index_attribute_missing'),
    (_feedback('x1', 'yesterday'), 'item_day_unknown'),
    (_feedback('x1', '2026-01-01', s3_raw_uri=''), 'object_outside_bucket'),
    (_feedback('x1', '2024-01-01'), 'before_first_walk_day'),  # default's first walk day is 2025-02-28
    (_feedback('x1', '2026-01-01', s3_raw_uri='s3://another-bucket/raw/web/x.json'), 'object_outside_bucket'),
    (_feedback('x1', '2026-01-01', s3_raw_uri=_uri('raw/web/')), 'object_outside_bucket'),  # a folder
    (_feedback('x1', '2026-01-01', s3_raw_uri=_uri('projects/p1/a.md')), 'object_unplaced'),
    (_feedback('x1', '2026-01-01', s3_raw_uri=_uri('raw/s3_import/2026/01/01/batch.csv')), 'object_left_behind'),
    (_feedback('x1', '2026-01-01', s3_raw_uri=_uri('raw/web/2026/01/01/x1.json')), 'object_missing'),
    (_feedback('x1', '2026-01-01', also_in_files=[_uri('raw/csv_upload/2026/01/01/gone.csv')]), 'object_missing'),
    ({'pk': 'SOURCE#web', 'sk': 'STATE#cursor', 'date': '2026-01-01'}, 'not_a_feedback_item'),
])
def test_an_item_the_copy_cannot_place_refuses_the_dry_run_and_the_step(script, item, reason):
    for found in _deployment(script, [*ITEMS, item]):
        dry = run_copy_step(script, 'feedback', found.store, HOLDER, apply=False)
        done = run_copy_step(script, 'feedback', found.store, HOLDER)
        assert (dry['status'], dry.get('reason'), dry.get('family')) == ('refused', reason, 'feedback')
        assert (done['status'], done.get('reason')) == ('refused', reason)
        assert copies_of(found, found.tables['voc-feedback']) == {}  # the page stops before any write
        assert found.aggregates.get_item(Key=earliest_date_key(WorkspaceScope(found.ws))).get('Item') is None


@pytest.mark.parametrize(('day', 'copied'), [('2025-02-28', True), ('2025-02-27', False)])
def test_the_first_walk_day_is_the_day_before_defaults_creation(script, day, copied):
    """Default's created_at is 2025-03-01: its walks start the day before, so an item of that day is on them."""
    for found in _deployment(script, [_feedback('b1', day)]):
        report = run_copy_step(script, 'feedback', found.store, HOLDER)
        assert (report['status'] == 'ready') is copied
        assert (report.get('reason') == 'before_first_walk_day') is (not copied)


def test_a_default_without_a_creation_day_refuses(script, deployment):
    deployment.workspaces.update_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'META'},
                                      UpdateExpression='REMOVE created_at')
    report = run_copy_step(script, 'feedback', deployment.store, HOLDER)
    assert (report.get('reason'), report.get('family')) == ('first_day_unknown', 'feedback')


def test_a_set_of_linked_files_stays_a_set(script):
    linked = _feedback('s1', '2026-01-01', also_in_files={_uri(UPLOAD), _uri(EARLIER)})
    for found in _deployment(script, [linked]):
        run_copy_step(script, 'feedback', found.store, HOLDER)
        copy = copies_of(found, found.tables['voc-feedback'])[(f'WS#{found.ws}#SOURCE#web', 'FEEDBACK#s1')]
        assert copy['also_in_files'] == {_uri(f'ws/{found.ws}/{UPLOAD}'), _uri(f'ws/{found.ws}/{EARLIER}')}


def test_no_workspaces_item_and_no_other_family_is_copied(script, deployment):
    run_copy_step(script, 'feedback', deployment.store, HOLDER)
    assert {key[1] for key in _copies(deployment)} == {'FEEDBACK#f1', 'FEEDBACK#f2', 'FEEDBACK#f3'}


def test_each_object_link_is_looked_at_once_a_page(script):
    """Many rows of one upload name the same file: its copy is looked at once, never once a row or twice a page."""
    shared = [_feedback(f'u{n}', '2026-01-01', s3_raw_uri=_uri(UPLOAD)) for n in range(4)]
    for found in _deployment(script, shared):
        run_copy_step(script, 'feedback', found.store, HOLDER)
        assert found.heads == [f'ws/{found.ws}/{UPLOAD}']


def test_an_item_written_after_the_object_walk_has_its_object_copied_now(script):
    """The deployment keeps serving while M2 runs: an item may link an object the object copy's walk passed before it
    was written. Its copy is made under the page's hold, by the object copy's own rule, before the item is copied;
    a dry run only checks the deployment's object is there."""
    late = _feedback('l1', '2026-01-03', s3_raw_uri=_uri('raw/web/2026/01/03/l1/0123456789abcdef.json'))
    for found in _deployment(script, [late], copies=(), originals=('raw/web/2026/01/03/l1/0123456789abcdef.json',)):
        copy = f'ws/{found.ws}/raw/web/2026/01/03/l1/0123456789abcdef.json'
        dry = run_copy_step(script, 'feedback', found.store, HOLDER, apply=False)
        assert (dry['status'], copy in _keys(found.s3, 'ws/')) == ('ready', False)
        renewals: list[str] = []
        store = replace(found.store, renew_lock=lambda holder, _seen=renewals: _seen.append(holder) or True)
        done = run_copy_step(script, 'feedback', store, HOLDER)
        assert done.get('outcome') == 'copied'
        assert copy in _keys(found.s3, 'ws/')
        assert renewals  # the object's write renewed the page's hold first
        item = copies_of(found, found.tables['voc-feedback'])[(f'WS#{found.ws}#SOURCE#web', 'FEEDBACK#l1')]
        assert item['s3_raw_uri'] == _uri(copy)


def test_a_hold_lost_before_an_objects_copy_writes_nothing(script):
    late = _feedback('l1', '2026-01-03', s3_raw_uri=_uri('raw/web/2026/01/03/l1/0123456789abcdef.json'))
    for found in _deployment(script, [late], copies=(), originals=('raw/web/2026/01/03/l1/0123456789abcdef.json',)):
        report = run_copy_step(script, 'feedback', replace(found.store, renew_lock=lambda _h: False), HOLDER)
        assert report.get('reason') == 'migration_lock'
        assert _keys(found.s3, 'ws/') == set()
        assert copies_of(found, found.tables['voc-feedback']) == {}


def test_an_item_stored_before_the_reindex_gets_the_processors_partitions(script):
    """gsi4 and gsi5 were re-keyed in 7.00.00, and the backfill skipped an empty channel: the copy writes the
    partitions as the processor does, a missing channel as ``unknown``."""
    old = _feedback('o1', '2026-01-01', gsi4pk=None, gsi5pk=None, source_channel='')
    for found in _deployment(script, [old]):
        run_copy_step(script, 'feedback', found.store, HOLDER)
        copy = copies_of(found, found.tables['voc-feedback'])[(f'WS#{found.ws}#SOURCE#web', 'FEEDBACK#o1')]
        assert (copy['gsi4pk'], copy['gsi5pk']) == (f'WS#{found.ws}#FEEDBACK#o1', f'WS#{found.ws}#CHANNEL#unknown')


def test_an_empty_index_partition_is_filled_too(script):
    old = _feedback('o2', '2026-01-01', gsi4pk='', gsi5pk='', source_channel='email')
    for found in _deployment(script, [old]):
        run_copy_step(script, 'feedback', found.store, HOLDER)
        copy = copies_of(found, found.tables['voc-feedback'])[(f'WS#{found.ws}#SOURCE#web', 'FEEDBACK#o2')]
        assert (copy['gsi4pk'], copy['gsi5pk']) == (f'WS#{found.ws}#FEEDBACK#o2', f'WS#{found.ws}#CHANNEL#email')


def _stops_on_the_copy_there(script, feedback_id: str, store_of, apply: bool = True, **put: Any) -> None:
    """A late item linking ARCHIVE whose copy is already there (``put``: its body and headers): the step stops by
    the object copy's own reason and no item is copied (``store_of``: the store the step runs on)."""
    late = _feedback(feedback_id, '2026-01-03', s3_raw_uri=_uri(ARCHIVE))
    for found in _deployment(script, [late], copies=()):
        found.s3.put_object(Bucket=BUCKET, Key=f'ws/{found.ws}/{ARCHIVE}', **put)
        report = run_copy_step(script, 'feedback', store_of(found.store), HOLDER, apply=apply)
        assert (report.get('reason'), report.get('family')) == ('object_differs', 'raw')
        assert copies_of(found, found.tables['voc-feedback']) == {}


def test_an_object_copied_now_onto_a_different_copy_stops_the_step_named(script):
    """The HEAD missed (a copy written meanwhile, say): the object copy's own compare finds another object at the key
    and stops the step by its own reason, never overwriting it."""
    _stops_on_the_copy_there(script, 'l2', lambda store: replace(store, object_copied=lambda _key: False),
                             Body=b'{"someone": "else"}')


@pytest.mark.parametrize('apply', [False, True])
def test_a_copy_already_there_unlike_its_source_is_never_linked(script, apply):
    """A copy an earlier run wrote and then stopped on (its read-back found other headers), or anyone's: a rerun checks
    it against its source before any item links it, the dry run too."""
    _stops_on_the_copy_there(script, 'l3', lambda store: store, apply, Body=b'{"review": "late"}',
                             ContentType='text/plain')


@pytest.mark.parametrize('apply', [False, True])
def test_the_step_refuses_until_the_object_walk_has_ended(script, apply):
    """The items' objects are the object copy's: this step copies only those written since its walk, so a page never
    holds the lock while it copies a whole bucket."""
    for found in _deployment(script, ITEMS, objects_done=False):
        report = run_copy_step(script, 'feedback', found.store, HOLDER, apply=apply)
        assert (report['status'], report.get('reason')) == ('refused', 'objects_not_done')
        assert copies_of(found, found.tables['voc-feedback']) == {}


@pytest.mark.parametrize('differs', ['size', 'tags'])
def test_a_copy_already_there_of_another_size_or_tags_is_never_linked(script, differs):
    late = _feedback('l7', '2026-01-03', s3_raw_uri=_uri(ARCHIVE))
    for found in _deployment(script, [late], copies=()):
        if differs == 'size':
            found.s3.put_object(Bucket=BUCKET, Key=f'ws/{found.ws}/{ARCHIVE}', Body=b'{"review": "late!"}')
        else:
            found.s3.put_object_tagging(Bucket=BUCKET, Key=ARCHIVE, Tagging={'TagSet': [{'Key': 'kind', 'Value': 'item'}]})
            found.s3.copy_object(Bucket=BUCKET, Key=f'ws/{found.ws}/{ARCHIVE}', CopySource={'Bucket': BUCKET, 'Key': ARCHIVE},
                                 TaggingDirective='REPLACE', Tagging='')
        report = run_copy_step(script, 'feedback', found.store, HOLDER)
        assert (report.get('reason'), report.get('family')) == ('object_differs', 'raw')


def test_another_steps_report_names_no_objects_copied(script):
    for found in _deployment(script, ITEMS):
        assert 'objects_copied' not in run_copy_step(script, 'runs', found.store, HOLDER)


def test_an_object_found_equal_at_its_key_is_not_counted_as_copied(script):
    """The HEAD missed, the object copy found an equal copy there (a 412): no copy of this run's."""
    for found in _deployment(script, [ITEMS[0]]):
        report = run_copy_step(script, 'feedback', replace(found.store, object_copied=lambda _key: False), HOLDER)
        assert (report.get('outcome'), report['objects_copied']) == ('copied', 0)


def test_a_stop_after_an_object_copied_now_still_counts_it(script):
    late = _feedback('l8', '2026-01-03', s3_raw_uri=_uri('raw/web/2026/01/03/l8/0123456789abcdef.json'))
    gone = _feedback('l9', '2026-01-04', s3_raw_uri=_uri('raw/web/2026/01/04/l9/0123456789abcdef.json'))
    for found in _deployment(script, [late, gone], copies=(),
                             originals=('raw/web/2026/01/03/l8/0123456789abcdef.json',)):
        report = run_copy_step(script, 'feedback', found.store, HOLDER)
        assert (report.get('reason'), report['objects_copied']) == ('object_missing', 1)


def test_a_silver_links_stop_names_its_prefix(script):
    version = 'silver/web/s9/20260101T000000000000Z-0a0b0c0d.json'
    item = _feedback('s9', '2026-01-01', also_in_files=[_uri(version)])
    for found in _deployment(script, [item], copies=(), originals=(version,)):
        found.s3.put_object(Bucket=BUCKET, Key=f'ws/{found.ws}/{version}', Body=b'{}', ContentType='text/plain')
        report = run_copy_step(script, 'feedback', found.store, HOLDER)
        assert (report.get('reason'), report.get('family')) == ('object_differs', 'silver')


def test_a_copy_whose_source_is_gone_stops_the_step_named(script):
    """A copy there but no deployment object to check it against: never linked unchecked."""
    item = _feedback('g1', '2026-01-01', s3_raw_uri=_uri(ARCHIVE))
    for found in _deployment(script, [item], copies=(), originals=()):
        found.s3.put_object(Bucket=BUCKET, Key=f'ws/{found.ws}/{ARCHIVE}', Body=b'{}')
        report = run_copy_step(script, 'feedback', found.store, HOLDER)
        assert (report.get('reason'), report.get('family')) == ('object_changed', 'raw')


def test_a_dry_run_refuses_a_link_the_object_copy_cannot_place(script):
    odd = _feedback('d1', '2026-01-01', s3_raw_uri=_uri('raw/web/./d1.json'))
    for found in _deployment(script, [odd], originals=(ARCHIVE, UPLOAD, EARLIER, 'raw/web/./d1.json')):
        dry = run_copy_step(script, 'feedback', found.store, HOLDER, apply=False)
        assert (dry.get('reason'), dry.get('family')) == ('object_refused', 'raw')


def test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record(script):
    late = _feedback('l4', '2026-01-03', s3_raw_uri=_uri('raw/web/2026/01/03/l4/0123456789abcdef.json'))
    for found in _deployment(script, [late], copies=(), originals=('raw/web/2026/01/03/l4/0123456789abcdef.json',)):
        report = run_copy_step(script, 'feedback', found.store, HOLDER)
        records = found.aggregates.query(KeyConditionExpression='pk = :pk',
                                         ExpressionAttributeValues={':pk': 'MIGRATION#runs'})['Items']
        assert (report['objects_copied'], records[-1]['objects_copied']) == (1, 1)


def test_an_object_replaced_after_its_head_stops_the_step_named(script):
    late = _feedback('l5', '2026-01-03', s3_raw_uri=_uri('raw/web/2026/01/03/l5/0123456789abcdef.json'))
    key = 'raw/web/2026/01/03/l5/0123456789abcdef.json'
    for found in _deployment(script, [late], copies=(), originals=(key,)):
        stale = replace(found.store, object_listed=lambda k: script.objects.Listed(k, 1, '"not-its-etag"'))
        report = run_copy_step(script, 'feedback', stale, HOLDER)
        assert (report.get('reason'), report.get('family')) == ('object_changed', 'raw')


@pytest.mark.parametrize(('held', 'items_written'), [(1, False), (2, True)])
def test_a_hold_lost_after_objects_copied_now_writes_nothing_more(script, held, items_written):
    """After objects copied now, the hold is renewed before the page's items (``held`` 1: lost there, no item written)
    and again before its checkpoint (``held`` 2: the items written, no checkpoint): a rerun redoes the page."""
    key = 'raw/web/2026/01/03/l6/0123456789abcdef.json'
    late = _feedback('l6', '2026-01-03', s3_raw_uri=_uri(key))
    for found in _deployment(script, [late], copies=(), originals=(key,)):
        answers = iter([True] * held)
        lost = replace(found.store, renew_lock=lambda _h, _answers=answers: next(_answers, False))
        report = run_copy_step(script, 'feedback', lost, HOLDER)
        assert (report.get('reason'), report['objects_copied']) == ('migration_lock', 1)
        checkpoint = found.workspaces.get_item(
            Key={'pk': f'WS#{found.ws}', 'sk': 'MIGRATION#voc-feedback#feedback'}).get('Item')
        assert checkpoint is None
        assert bool(copies_of(found, found.tables['voc-feedback'])) is items_written


def test_a_watermark_write_that_fails_otherwise_raises(script):
    from unittest.mock import MagicMock

    from botocore.exceptions import ClientError

    aggregates = MagicMock()
    aggregates.update_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}},
                                                     'UpdateItem')
    with pytest.raises(ClientError):
        script.lower_earliest_date(aggregates, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', '2025-01-01', '2026-01-01T00:00:00')


def test_the_watermark_is_lowered_before_each_pages_items(script):
    """Page by page, each page's earliest day before any of its items: a second page holding an older day lowers it
    again, before its own copy."""
    later, earlier = _feedback('p1', '2026-01-05'), _feedback('p2', '2025-12-20')
    for found in _deployment(script, [later, earlier]):
        calls: list[tuple[str, str]] = []
        pages = iter([([later], {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#p1'}), ([earlier], None)])

        def put(table: str, item: dict[str, Any], _calls: list = calls, _real: Any = found.store.put_copy) -> bool:
            _calls.append(('put', str(item.get('sk'))))
            return _real(table, item)

        def lower(ws: str, day: str, _calls: list = calls, _real: Any = found.store.lower_earliest_date) -> None:
            _calls.append(('lower', day))
            _real(ws, day)

        store = replace(found.store, put_copy=put, lower_earliest_date=lower,
                        scan_page=lambda _table, _cursor, _pages=pages: next(_pages))
        run_copy_step(script, 'feedback', store, HOLDER)
        assert calls == [('lower', '2026-01-05'), ('put', 'FEEDBACK#p1'), ('lower', '2025-12-20'), ('put', 'FEEDBACK#p2')]
        assert found.aggregates.get_item(Key=earliest_date_key(WorkspaceScope(found.ws)))['Item']['date'] == '2025-12-20'


def test_the_store_wires_the_raw_bucket_and_defaults_watermark(script):
    """main's wiring: the object check reads the raw data bucket M1 finds in the stacks, and the watermark goes to
    default's own meta partition in voc-aggregates."""
    import boto3
    from moto import mock_aws

    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='the-raw-bucket')
        s3.put_object(Bucket='the-raw-bucket', Key='ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/raw/a.json', Body=b'{}')
        aggregates = create_pk_sk_table('voc-aggregates')
        store = wired_store(script, s3)
        ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
        found = (store.raw_bucket_name(), store.object_copied(f'ws/{ws}/raw/a.json'),
                 store.object_copied(f'ws/{ws}/raw/b.json'))
        listed = (store.object_listed(f'ws/{ws}/raw/a.json'), store.object_listed('raw/nothing.json'))
        s3.put_object(Bucket='the-raw-bucket', Key='raw/a.json', Body=b'{}', ContentType='application/json')
        with pytest.raises(script.objects.ObjectDiffers):  # the copy at ws/... has other headers than raw/a.json
            store.copy_matches('raw', 'raw/a.json', f'ws/{ws}/raw/a.json')
        store.lower_earliest_date(ws, '2025-01-02')
        store.lower_earliest_date(ws, '2025-03-04')  # later: refused by the condition, kept as it was
        watermark = (aggregates.get_item(Key=earliest_date_key(WorkspaceScope(ws))).get('Item') or {})['date']
    assert found == ('the-raw-bucket', True, False)
    assert watermark == '2025-01-02'
    assert (listed[0].key, listed[0].size, listed[1]) == (f'ws/{ws}/raw/a.json', 2, None)
    assert listed[0].etag.strip('"')  # the version a copy then reads (GetObject's IfMatch)


def test_a_rekeyed_deployment_copies_the_copy_and_its_moved_original_into_default(script):
    """(8.00.00, G22/G23) A deployment re-keyed before its move: the copy at its source's key (its index keys on it)
    and the moved original at its brand's key (none) are both copied into default, each link between them under
    default's prefix; the original, on no day partition, is not refused."""
    copy = _feedback('r1', '2026-01-02', s3_raw_uri=_uri(ARCHIVE),
                     rekey_of={'pk': 'SOURCE#Example Air', 'sk': 'FEEDBACK#r1'})
    original = {**{name: value for name, value in copy.items() if not name.startswith('gsi') and name != 'rekey_of'},
                'pk': 'SOURCE#Example Air', 'rekeyed_to': {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#r1'}}
    for deployment in _deployment(script, [copy, original]):
        report = run_copy_step(script, 'feedback', deployment.store, HOLDER)
        assert (report.get('outcome'), report['families']['feedback']['copied']) == ('copied', 2)
        ws = deployment.ws
        copies = _copies(deployment)
        copied_copy = copies[(f'WS#{ws}#SOURCE#web', 'FEEDBACK#r1')]
        copied_original = copies[(f'WS#{ws}#SOURCE#Example Air', 'FEEDBACK#r1')]
        assert copied_copy['rekey_of'] == {'pk': f'WS#{ws}#SOURCE#Example Air', 'sk': 'FEEDBACK#r1'}
        assert copied_original['rekeyed_to'] == {'pk': f'WS#{ws}#SOURCE#web', 'sk': 'FEEDBACK#r1'}
        assert not any(name.startswith('gsi') for name in copied_original)
        assert copied_original['s3_raw_uri'] == copied_copy['s3_raw_uri'] == _uri(f'ws/{ws}/{ARCHIVE}')

"""``scripts/workspaces/migrate_copy.py radar-reviews``: M2's copy of the deployment's Radar reviews into default
(docs/multi-workspace.md, the row families' "Radar"; scripts/workspaces/migration_radar_reviews.py), against moto
(DynamoDB, KMS and S3).

The family ``radar_reviews`` in voc-radar: each review (``RADAR#{brand}#ITEMS#{month}`` / ``{day}#{feedback id}``),
its daily counters (``RADAR#{brand}#{metric}`` / ``{day}``) and its dedupe marker (``RADARID#{brand}`` /
``{feedback id}``, naming its review). Each moves under default's prefix, each partition listed first in default's
owner list (``WS#{d}#RADAR_OWNED``), a marker naming default's review, a review naming its objects' copies. The script
is loaded by path."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime
from functools import partial
from types import SimpleNamespace
from typing import Any, Final

import pytest

from shared.radar_keys import radar_owned_pk
from shared.test.migrate_scripts import (
    copy_deployment,
    migrate_copy_script,
    redone_families,
    rows_by_key,
    run_copy_step,
)
from shared.ws_repo import WorkspaceScope

HOLDER: Final = 'migration-m2-rr1'
TABLE: Final = 'voc-radar'
STEP: Final = 'radar-reviews'
FAMILY: Final = 'radar_reviews'
BUCKET: Final = 'raw-bucket'
NOW: Final = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
ARCHIVE: Final = 'raw/radar_acme/2026/11/30/r1/0123456789abcdef.json'
REVIEW: Final = {'pk': 'RADAR#acme#ITEMS#2026-11', 'sk': '2026-11-30#r1', 'feedback_id': 'r1', 'text': 'Late again',
                 'radar_brand': 'acme', 'radar_day': '2026-11-30', 'sentiment_label': 'negative',
                 's3_raw_uri': f's3://{BUCKET}/{ARCHIVE}',
                 # written before the writer dropped them: the feedback item's own index keys, the deployment's
                 'gsi4pk': 'FEEDBACK#r1', 'gsi5pk': 'CHANNEL#web'}
MARKER: Final = {'pk': 'RADARID#acme', 'sk': 'r1', 'item_pk': REVIEW['pk'], 'item_sk': REVIEW['sk']}
COUNTERS: Final = [
    {'pk': 'RADAR#acme#daily_total', 'sk': '2026-11-30', 'count': 1, 'sentiment_sum': -1},
    {'pk': 'RADAR#acme#daily_sentiment#negative', 'sk': '2026-11-30', 'count': 1},
    {'pk': 'RADAR#acme#daily_category#delivery', 'sk': '2026-11-30', 'count': 1},
    {'pk': 'RADAR#acme#category_sentiment#delivery#negative', 'sk': '2026-11-30', 'count': 1},
]
ROWS: Final = [REVIEW, MARKER, *COUNTERS]
#: Not this step's: the ``radar`` step's release row.
OTHER: Final = {'pk': 'RELEASE#acme', 'sk': '2026-11-30#rel_1', 'feature': 'Offline mode'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _world(script, rows: list[dict[str, Any]], *, objects_done: bool = True) -> Iterator[SimpleNamespace]:
    """voc-radar holding ``rows``, the raw bucket with the review's object and M2g2's copy of it, and (unless not
    ``objects_done``) M2g2's walk ended in default, as the operator's order leaves it."""
    for found in copy_deployment(script, (), tables={TABLE: rows}):
        if objects_done:
            _end_the_objects_walk(found)
        s3 = _bucket_with_the_archive_and_its_copy(found.ws)
        engine = script.objects
        store = replace(found.store, raw_bucket_name=lambda: BUCKET,
                        object_copied=partial(engine.object_exists, s3, BUCKET),
                        object_listed=partial(engine.listed_object, s3, BUCKET),
                        copy_matches=partial(engine.copy_matches, s3, BUCKET))
        yield SimpleNamespace(**{**vars(found), 'store': store, 'radar': found.tables[TABLE]})


def _end_the_objects_walk(found: SimpleNamespace) -> None:
    """M2g2's checkpoint in default saying its walk ended (migrate_copy.py ``_objects_walk_done``)."""
    done = {'done': True, 'pages': 1, 'families': {}}
    found.workspaces.put_item(Item={'pk': f'WS#{found.ws}', 'sk': 'MIGRATION#raw-bucket#objects', **done})


def _bucket_with_the_archive_and_its_copy(ws: str) -> Any:
    """The raw bucket holding the review's archive and, under default's prefix, M2g2's copy of it."""
    import boto3

    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=BUCKET)
    s3.put_object(Bucket=BUCKET, Key=ARCHIVE, Body=b'{"review": "late"}')
    s3.copy_object(Bucket=BUCKET, Key=f'ws/{ws}/{ARCHIVE}', CopySource={'Bucket': BUCKET, 'Key': ARCHIVE})
    return s3


@pytest.fixture
def deployment(script):
    yield from _world(script, [*ROWS, OTHER])


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, STEP, store, HOLDER, apply=apply, now=lambda: NOW)


def _copies(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows_by_key(dep.radar).items() if key[0].startswith(f'WS#{dep.ws}#')}


def _data(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows_by_key(dep.radar).items() if not key[0].startswith('MIGRATION#')}


def test_the_step_walks_voc_radar_for_the_family_and_m1_places_it_moves_and_stepped(script):
    assert script.COPY_STEPS[STEP] == (TABLE, (FAMILY,))
    for pk, sk in ((REVIEW['pk'], REVIEW['sk']), (MARKER['pk'], MARKER['sk']), (COUNTERS[0]['pk'], '2026-11-30')):
        form = script.m1.families.classify(TABLE, pk, sk)
        assert (form.family, form.kind, form.personal) == (FAMILY, 'moves', True)
    assert (TABLE, FAMILY) in script.m1.families.STEPPED


def test_a_dry_run_counts_the_family_and_writes_nothing_and_a_rerun_writes_nothing_twice(script, deployment):
    before = _data(deployment)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('families')) == ('ready', {FAMILY: len(ROWS)})
    assert _data(deployment) == before
    families = redone_families(script, deployment, TABLE, STEP, HOLDER)
    assert (families[FAMILY]['copied'], families[FAMILY]['already']) == (0, len(ROWS))


def test_every_row_moves_under_defaults_prefix_a_marker_naming_defaults_review(script, deployment):
    outcome = _run(script, deployment.store)
    assert outcome.get('outcome') == 'copied', outcome
    copies, ws = _copies(deployment), deployment.ws
    assert set(copies) >= {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in ROWS}
    assert (f'WS#{ws}#{OTHER["pk"]}', OTHER['sk']) not in copies  # the radar step's
    marker = copies[f'WS#{ws}#RADARID#acme', 'r1']
    assert (marker['item_pk'], marker['item_sk']) == (f'WS#{ws}#{REVIEW["pk"]}', REVIEW['sk'])
    assert (marker['item_pk'], marker['item_sk']) in copies  # the marker points at default's own review
    counter = copies[f'WS#{ws}#RADAR#acme#daily_total', '2026-11-30']
    assert (counter['count'], counter['sentiment_sum']) == (1, -1)
    assert all((row['pk'], row['sk']) in rows_by_key(deployment.radar) for row in ROWS)  # the deployment's left


def test_a_review_names_defaults_copy_of_its_object(script, deployment):
    _run(script, deployment.store)
    review = _copies(deployment)[f'WS#{deployment.ws}#{REVIEW["pk"]}', REVIEW['sk']]
    assert review['s3_raw_uri'] == f's3://{BUCKET}/ws/{deployment.ws}/{ARCHIVE}'
    assert not {'gsi4pk', 'gsi5pk'} & set(review)  # no deployment index key carried into default


@pytest.mark.parametrize('kind', [list, set], ids=['list', 'set'])
def test_a_reviews_other_files_name_defaults_copies(script, kind):
    """A review's ``also_in_files`` (the feedback item's other archives) names default's copy of each, as a list or as
    the string set DynamoDB keeps it in, so an erasure of default's review lists default's files, never the
    deployment's."""
    review = {**REVIEW, 'also_in_files': kind([f's3://{BUCKET}/{ARCHIVE}'])}
    for dep in _world(script, [review, MARKER, *COUNTERS]):
        report = _run(script, dep.store)
        assert (report['status'], report.get('outcome')) == ('ready', 'copied'), report
        copied = _copies(dep)[f'WS#{dep.ws}#{REVIEW["pk"]}', REVIEW['sk']]['also_in_files']
        assert (type(copied), list(copied)) == (kind, [f's3://{BUCKET}/ws/{dep.ws}/{ARCHIVE}'])


def test_each_partition_is_listed_in_defaults_owner_list_before_its_rows(script, deployment):
    order: list[str] = []
    real = deployment.store.put_copy

    def put_copy(table: str, item: dict[str, Any]) -> bool:
        order.append(str(item['pk']))
        return real(table, item)

    _run(script, replace(deployment.store, put_copy=put_copy))
    ws = WorkspaceScope(deployment.ws)
    owned = radar_owned_pk(ws)
    listed = {str(row['sk']) for (pk, _sk), row in rows_by_key(deployment.radar).items() if pk == owned}
    partitions = {f'{ws.prefix}{row["pk"]}' for row in ROWS}
    assert listed >= partitions
    for partition in partitions:
        assert order.index(owned) < order.index(partition)


def test_the_step_refuses_before_the_objects_walk_ends(script):
    for dep in _world(script, list(ROWS), objects_done=False):
        report = _run(script, dep.store)
        assert (report['status'], report.get('reason')) == ('refused', 'objects_not_done'), report
        assert _copies(dep) == {}


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'RADAR#Acme Inc#ITEMS#2026-11', 'sk': '2026-11-30#r9'}, 'radar_brand_malformed'),
    ({'pk': 'RADAR#acme#ITEMS#2026-13x', 'sk': '2026-11-30#r9'}, 'unknown_radar_review_row'),
    ({'pk': 'RADAR#acme#ITEMS#2026-11', 'sk': 'r9'}, 'unknown_radar_review_row'),
    ({'pk': 'RADAR#acme#ITEMS#2026-12', 'sk': '2026-11-30#r9'}, 'unknown_radar_review_row'),
    ({'pk': 'RADAR#acme#weekly_total', 'sk': '2026-11-30'}, 'unknown_radar_review_row'),
    ({'pk': 'RADAR#acme#daily_total', 'sk': 'yesterday'}, 'unknown_radar_review_row'),
    ({'pk': 'RADARID#acme', 'sk': 'r9', 'item_pk': 'RADAR#other#ITEMS#2026-11', 'item_sk': '2026-11-30#r9'},
     'radar_marker_malformed'),
    ({'pk': 'RADARID#acme', 'sk': 'r9', 'item_pk': 'RADAR#acme#ITEMS#2026-11', 'item_sk': '2026-11-30#r1'},
     'radar_marker_malformed'),
    ({'pk': 'RADARID#acme', 'sk': 'r9', 'item_pk': 'RADAR#acme#ITEMS#2026-11', 'item_sk': '2026-11-30#r9'},
     'radar_marker_orphan'),
    ({**REVIEW, 'sk': '2026-11-30#r9', 's3_raw_uri': f's3://another-bucket/{ARCHIVE}'}, 'object_outside_bucket'),
], ids=['brand', 'month', 'review-sk', 'month-not-the-days', 'metric', 'counter-day', 'marker-elsewhere',
        'marker-another-review', 'marker-orphan', 'object'])
def test_a_row_the_family_does_not_have_refuses_before_any_write(script, row, reason):
    for dep in _world(script, [*ROWS, row]):
        before = _data(dep)
        for apply in (False, True):
            report = _run(script, dep.store, apply=apply)
            assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, FAMILY), report
        assert _data(dep) == before


def test_the_rows_the_writer_stores_are_copied_whatever_their_brand_label_and_category(script):
    """The writer's own rows (shared/radar_store.py ``radar_item`` and ``store_item``: the review, its marker and its
    counters in one transaction), for a brand keyed from a name in another script, a label the model wrote in its own
    words and a category whose name holds ``#``: every one is a form the family has, copied, never refused."""
    from decimal import Decimal

    from shared import radar_store
    from shared.radar_brands import brand_key

    brand = brand_key('Nestlé Café')
    item = {'feedback_id': 'r7', 'date': '2026-11-30', 'source_created_at': '2026-11-29T08:00:00Z', 'text': 'Cold',
            'sentiment_label': 'Very negative', 'category': 'delivery#late', 'sentiment_score': Decimal('-0.8'),
            'gsi1pk': 'DATE#2026-11-30', 'gsi4pk': 'FEEDBACK#r7'}
    for dep in _world(script, []):
        stored = radar_store.radar_item(item, brand, 'Nestlé Café', workspace=None)
        assert radar_store.store_item(dep.radar, brand, stored, workspace=None)
        written = rows_by_key(dep.radar)
        report = _run(script, dep.store)
        assert (report['status'], report.get('outcome')) == ('ready', 'copied'), report
        assert report['families'][FAMILY]['copied'] == len(written)
        copies = _copies(dep)
        review = copies[f'WS#{dep.ws}#{stored["pk"]}', stored['sk']]
        assert not {'gsi1pk', 'gsi4pk'} & set(review)  # the feedback item's index keys are not the review's


def test_a_brand_key_cut_at_the_cap_moves_with_its_reviews(script):
    """A long legacy label whose lower case grows ('İ' is 'i' and a combining dot) is keyed by ``brand_key`` cut at 64
    characters right after a separator, a key that is not its own ``brand_key``: the radar step moves its scan state
    (7.434.00), so its review, marker and counters, written by the writer, are copied too, never refused."""
    from shared import radar_store
    from shared.radar_brands import brand_key

    label = 'a' * 62 + 'İ' + 'b' * 5
    brand = brand_key(label)
    assert (len(brand), brand.endswith('-'), brand_key(brand) == brand) == (64, True, False)
    item = {'feedback_id': 'r8', 'date': '2026-11-30', 'source_created_at': '2026-11-29T08:00:00Z', 'text': 'Late',
            'sentiment_label': 'negative', 'category': 'delivery'}
    for dep in _world(script, []):
        stored = radar_store.radar_item(item, brand, label, workspace=None)
        written = radar_store.store_item(dep.radar, brand, stored, workspace=None) and rows_by_key(dep.radar)
        assert written, 'the writer stored the review, its marker and counters'
        report = _run(script, dep.store)
        shown = (report['status'], report.get('outcome'), report.get('families', {}).get(FAMILY, {}).get('copied'))
        assert shown == ('ready', 'copied', len(written)), report
        assert (f'WS#{dep.ws}#{stored["pk"]}', stored['sk']) in _copies(dep)


def test_a_running_scan_refuses_the_step(script):
    lock = {'pk': 'RADARSCAN', 'sk': 'LOCK', 'expires_at': int(NOW.timestamp()) + 600}
    for dep in _world(script, [*ROWS, lock]):
        report = _run(script, dep.store)
        assert (report['status'], report.get('reason')) == ('refused', 'radar_scan_running'), report
        assert _copies(dep) == {}

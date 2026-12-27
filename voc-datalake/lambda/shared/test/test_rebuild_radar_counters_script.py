"""`scripts/retention/rebuild_radar_counters.py`: Radar's counters rebuilt from its reviews (TENETS.md D2, 8.00.00).

The central property: the rebuild writes the SAME counters the store (`shared/radar_store.py` `store_item`) writes
for the reviews that are stored, so these tests store reviews with the real store, damage the counters the way an
erasure does (a review deleted, its counters left), rebuild, and compare with the counters a fresh store of the
surviving reviews produces. The script is loaded by path because `scripts/` is not a package.
"""
from __future__ import annotations

import sys
from decimal import Decimal
from typing import Any

import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from shared.data_version import radar_version_key
from shared.radar_keys import radar_owned_pk
from shared.radar_store import marker_key, radar_item, store_item
from shared.scoped_keys import scoped_pk
from shared.test.radar_fixtures import radar_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'rebuild_radar_counters.py'
A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


@pytest.fixture(scope='module')
def rebuild():
    module = load_module_from_path('rebuild_radar_counters', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


def _review(n: int, day: str, sentiment: str = 'positive', category: str = 'billing',
            score: str = '0.5') -> dict[str, Any]:
    return {'feedback_id': f'f{n}', 'date': day, 'sentiment_label': sentiment, 'category': category,
            'original_text': f'review {n}', 'sentiment_score': Decimal(score)}


REVIEWS = [
    _review(1, '2026-04-01'),
    _review(2, '2026-04-01', 'negative', 'delivery', '-0.75'),
    _review(3, '2026-04-02', 'neutral', 'billing', '0'),
    _review(4, '2026-05-03', 'mixed', 'app', '0.25'),
]


def _store(table, review: dict[str, Any], workspace: WorkspaceScope | None = None, brand: str = 'acme') -> None:
    store_item(table, brand, radar_item(review, brand, brand.title(), workspace=workspace), workspace=workspace)


def _erase(table, review: dict[str, Any], workspace: WorkspaceScope | None = None, brand: str = 'acme') -> None:
    """What voc-retention's radar phase does: the review and its marker deleted, its counters left."""
    key = marker_key(brand, review['feedback_id'])
    marker = {**key, 'pk': scoped_pk(workspace, key['pk'])}
    stored = table.get_item(Key=marker)['Item']
    table.delete_item(Key={'pk': stored['item_pk'], 'sk': stored['item_sk']})
    table.delete_item(Key=marker)


def _counters(table, workspace: WorkspaceScope | None = None) -> dict[tuple[str, str], dict[str, Decimal]]:
    """Every counter row of the scope with a non-zero count: ``{(pk, day): {count[, sentiment_sum]}}``."""
    prefix = workspace.prefix if workspace is not None else ''
    rows = table.scan()['Items']
    found = {}
    for row in rows:
        pk = str(row['pk'])
        if not pk.startswith(f'{prefix}RADAR#') or '#ITEMS#' in pk or int(row.get('count', 0)) == 0:
            continue
        found[(pk, str(row['sk']))] = {name: Decimal(str(row[name])) for name in ('count', 'sentiment_sum')
                                       if name in row}
    return found


def _fresh(reviews: list[dict[str, Any]], workspace: WorkspaceScope | None = None) -> dict:
    """The counters the store writes for ``reviews`` alone, in a table of their own."""
    table = radar_pk_sk_table('radar-fresh')
    try:
        for review in reviews:
            _store(table, review, workspace)
        return _counters(table, workspace)
    finally:
        table.delete()


@pytest.fixture
def table():
    with mock_aws():
        table = radar_pk_sk_table('radar')
        for review in REVIEWS:
            _store(table, review)
        yield table


def test_counters_the_store_kept_right_are_left_as_they_are(rebuild, table):
    plan = rebuild.run(table, True, scope=None)

    assert sum(plan.written.values()) == 0
    assert plan.reviews == len(REVIEWS)
    assert not plan.version_bumped


def test_a_second_stored_copy_of_a_review_is_counted_once_as_the_store_did(rebuild, table):
    """G227 x G130 (8.00.00): the store keeps a file imported twice as two reviews and counts the second copy
    nowhere, marking its row; the rebuild skips that row, so it writes nothing and the counters stay one copy's."""
    copy = {**REVIEWS[0], 'feedback_id': 'f1-again'}
    _store(table, copy)
    rows = [row for row in table.scan()['Items'] if '#ITEMS#' in str(row['pk'])]
    assert [row['feedback_id'] for row in rows if row.get(rebuild.NOT_COUNTED_FIELD) is True] == ['f1-again']

    plan = rebuild.run(table, True, scope=None)

    assert (plan.reviews, plan.copies, sum(plan.written.values())) == (len(REVIEWS) + 1, 1, 0)
    assert _counters(table) == _fresh(REVIEWS)


def test_an_erased_review_no_longer_counts(rebuild, table):
    _erase(table, REVIEWS[1])
    assert _counters(table) != _fresh([REVIEWS[0], REVIEWS[2], REVIEWS[3]])  # the erasure left its counts

    plan = rebuild.run(table, True, scope=None)

    assert _counters(table) == _fresh([REVIEWS[0], REVIEWS[2], REVIEWS[3]])
    total = table.get_item(Key={'pk': 'RADAR#acme#daily_total', 'sk': '2026-04-01'})['Item']
    assert (total['count'], total['sentiment_sum']) == (1, Decimal('0.5'))
    assert plan.conflicted == []
    assert plan.version_bumped
    assert 'Item' in table.get_item(Key=radar_version_key(None))


def test_a_day_whose_every_review_was_erased_is_zeroed_not_deleted(rebuild, table):
    _erase(table, REVIEWS[3])

    rebuild.run(table, True, scope=None)

    total = table.get_item(Key={'pk': 'RADAR#acme#daily_total', 'sk': '2026-05-03'})['Item']
    category = table.get_item(Key={'pk': 'RADAR#acme#daily_category#app', 'sk': '2026-05-03'})['Item']
    assert (total['count'], total['sentiment_sum'], category['count']) == (0, 0, 0)


def test_a_dry_run_writes_nothing(rebuild, table):
    _erase(table, REVIEWS[1])
    before = table.scan()['Items']

    plan = rebuild.run(table, False, scope=None)

    assert sum(plan.written.values()) > 0
    assert sorted(table.scan()['Items'], key=lambda row: (row['pk'], row['sk'])) == sorted(
        before, key=lambda row: (row['pk'], row['sk']))


def test_a_row_a_review_moved_meanwhile_is_reported_not_overwritten(rebuild, table):
    _erase(table, REVIEWS[1])
    plan = rebuild.RadarPlan()
    rebuild.recompute(table, plan)
    rebuild.zero_targets(plan)
    _store(table, _review(9, '2026-04-01', 'negative', 'delivery', '-0.5'))  # lands after the Scan

    rebuild.write_rows(table, plan, True)

    total = table.get_item(Key={'pk': 'RADAR#acme#daily_total', 'sk': '2026-04-01'})['Item']
    assert total['count'] == 3  # the store's ADD stands on the row as read (2, one of them erased) plus the new one
    assert ('RADAR#acme#daily_total', '2026-04-01') in plan.conflicted


def test_one_brand_only_with_brand(rebuild, table):
    other = _review(5, '2026-04-01')
    _store(table, other, brand='globex')
    _erase(table, other, brand='globex')
    _erase(table, REVIEWS[0])

    rebuild.run(table, True, scope=None, brand='globex')

    assert table.get_item(Key={'pk': 'RADAR#globex#daily_total', 'sk': '2026-04-01'})['Item']['count'] == 0
    assert table.get_item(Key={'pk': 'RADAR#acme#daily_total', 'sk': '2026-04-01'})['Item']['count'] == 2


def test_a_workspace_run_rebuilds_its_own_counters_only(rebuild, table):
    for review in REVIEWS[:2]:
        _store(table, review, A)
    _erase(table, REVIEWS[0], A)
    _erase(table, REVIEWS[2])  # the deployment's: not this run's

    plan = rebuild.run(table, True, scope=A)

    assert _counters(table, A) == _fresh([REVIEWS[1]], A)
    assert table.get_item(Key={'pk': 'RADAR#acme#daily_total', 'sk': '2026-04-02'})['Item']['count'] == 1
    assert plan.version_bumped
    assert 'Item' in table.get_item(Key=radar_version_key(A))
    named = table.query(KeyConditionExpression=Key('pk').eq(radar_owned_pk(A)))['Items']
    assert {f'WS#{A.ws}#RADAR#acme#daily_total'} <= {row['sk'] for row in named}


def test_the_deployments_run_leaves_a_workspaces_counters_alone(rebuild, table):
    _store(table, REVIEWS[0], A)
    _erase(table, REVIEWS[0], A)

    rebuild.run(table, True, scope=None)

    total = table.get_item(Key={'pk': f'WS#{A.ws}#RADAR#acme#daily_total', 'sk': '2026-04-01'})['Item']
    assert total['count'] == 1


def test_the_put_condition_names_only_what_it_uses(rebuild):
    """DynamoDB refuses an unused expression attribute value, and an empty value map."""
    assert rebuild.unchanged_condition(None) == {'ConditionExpression': 'attribute_not_exists(pk)'}
    assert rebuild.unchanged_condition({'count': 2}) == {
        'ConditionExpression': '#c = :count AND attribute_not_exists(#s)',
        'ExpressionAttributeNames': {'#c': 'count', '#s': 'sentiment_sum'},
        'ExpressionAttributeValues': {':count': 2}}
    assert 'ExpressionAttributeValues' not in rebuild.unchanged_condition({})

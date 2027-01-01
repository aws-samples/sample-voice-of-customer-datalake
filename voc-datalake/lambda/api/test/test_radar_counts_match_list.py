"""Radar counts agree with the review list behind them (wave-4 live finding).

Six reviews imported twice (under a second feedback id each) made the page header say 12
while "Read all reviews" listed 6, and a theme say "2 reviews" that opened 1. Every count
now comes from the list's own walk (`shared.radar_counts`), so a second stored copy is one
review everywhere.
"""
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest
from test_radar_handler import ADMIN, _call, radar_tables

from shared import retention
from shared.radar_store import content_key, counter_pk, is_stored, radar_item, store_item

TEXTS = ('Slow sync', 'Great editor', 'Crashes on save')


def _review(feedback_id: str, text: str, label: str) -> dict:
    return {'feedback_id': feedback_id, 'date': datetime.now(UTC).date().isoformat(),
            'original_text': text, 'category': 'delivery', 'subcategory': None,
            'sentiment_label': label, 'sentiment_score': Decimal('-0.5'),
            'direct_customer_quote': text, 'source_platform': 'rival_reviews'}


@pytest.fixture
def imported_twice():
    with radar_tables() as (radar, aggregates):
        for copy in ('a', 'b'):
            for n, text in enumerate(TEXTS):
                store_item(radar, 'acme', radar_item(_review(f'{copy}{n}', text, 'negative'), 'acme', workspace=None), workspace=None)
        yield radar, aggregates


def _listed(tables, lambda_context, **query) -> int:
    _, body, _ = _call(tables, lambda_context, 'GET', '/radar/brands/acme/reviews', claims=ADMIN,
                       query={'limit': '50', **query})
    return len(body['reviews'])


def test_the_brand_total_is_the_number_of_reviews_listed(imported_twice, lambda_context):
    _, detail, _ = _call(imported_twice, lambda_context, 'GET', '/radar/brands/acme', claims=ADMIN)
    assert detail['total'] == _listed(imported_twice, lambda_context) == len(TEXTS)


def test_the_overview_total_matches_the_list_too(imported_twice, lambda_context):
    _, overview, _ = _call(imported_twice, lambda_context, 'GET', '/radar', claims=ADMIN)
    assert overview['brands'][0]['total'] == len(TEXTS)


def test_the_trend_counts_each_review_once(imported_twice, lambda_context):
    _, detail, _ = _call(imported_twice, lambda_context, 'GET', '/radar/brands/acme', claims=ADMIN)
    assert sum(point['count'] for point in detail['trend']) == len(TEXTS)


def test_a_theme_count_opens_that_many_reviews(imported_twice, lambda_context):
    _, detail, _ = _call(imported_twice, lambda_context, 'GET', '/radar/brands/acme', claims=ADMIN)
    theme = detail['hate'][0]
    opened = _listed(imported_twice, lambda_context, category=theme['category'], sentiment='negative')
    assert theme['count'] == opened == len(TEXTS)


def test_the_compare_volume_counts_each_review_once(imported_twice, lambda_context):
    # Wave-9 finding: compare read the per-copy counters, so 2 reviews showed as "4".
    _, body, _ = _call(imported_twice, lambda_context, 'GET', '/radar/brands/acme/compare', claims=ADMIN)
    row = next(row for row in body['categories'] if row['category'] == 'delivery')
    assert row['theirs'] == {'volume': len(TEXTS), 'positive_share': 0.0, 'negative_share': 1.0}
    assert row['theirs']['volume'] == _listed(imported_twice, lambda_context, category='delivery')


def _counted(radar, metric: str) -> int:
    rows = radar.query(KeyConditionExpression='pk = :pk',
                       ExpressionAttributeValues={':pk': counter_pk('acme', metric)})['Items']
    return sum(int(row['count']) for row in rows)


def test_the_daily_counters_count_each_review_once_too(imported_twice):
    """G227: past 2,000 stored reviews a window falls back to the daily counters; a second stored copy (same written
    day and text) fails its content marker and moves no counter, so the fallback counts each review once as well."""
    radar, _ = imported_twice
    assert (_counted(radar, 'daily_total'), _counted(radar, 'daily_sentiment#negative'),
            _counted(radar, 'category_sentiment#delivery#negative')) == (len(TEXTS),) * 3


def test_every_stored_copy_is_kept_and_its_id_is_still_stored(imported_twice):
    radar, _ = imported_twice
    assert all(is_stored(radar, 'acme', f'{copy}{n}', workspace=None) for copy in 'ab' for n in range(len(TEXTS)))
    assert all(radar.get_item(Key=content_key('acme', radar_item(_review(f'a{n}', text, 'negative'), 'acme',
                                                                      workspace=None), workspace=None)).get('Item')
               for n, text in enumerate(TEXTS))


def test_a_review_with_no_text_is_counted_each_time():
    """A rating-only review has no content marker: two of them on one day are two reviews."""
    with radar_tables() as (radar, _):
        for feedback_id in ('r1', 'r2'):
            store_item(radar, 'acme', radar_item(_review(feedback_id, '', 'positive'), 'acme', workspace=None),
                       workspace=None)
        assert _counted(radar, 'daily_total') == 2


def test_an_erasure_takes_the_reviews_content_marker_with_it():
    """The content marker is a hash of the review's text, so the erasure of the review deletes it too (D5)."""
    with radar_tables() as (radar, _):
        stored = radar_item(_review('e1', 'Slow sync', 'negative'), 'acme', workspace=None)
        store_item(radar, 'acme', stored, workspace=None)
        key = content_key('acme', stored, workspace=None)
        assert key is not None
        assert radar.get_item(Key=key).get('Item') is not None
        retention.delete_radar_item(radar, MagicMock(), 'raw-bucket', stored)
        assert radar.get_item(Key=key).get('Item') is None


def test_erasing_a_not_counted_copy_keeps_the_counted_originals_content_marker():
    """A second copy of the same text is stored not counted; its erasure leaves the original's content marker (the
    original's own), so the original's text stays guarded and a next import of it is not counted again."""
    with radar_tables() as (radar, _):
        original = radar_item(_review('o1', 'Slow sync', 'negative'), 'acme', workspace=None)
        copy = radar_item(_review('c1', 'Slow sync', 'negative'), 'acme', workspace=None)
        for stored in (original, copy):
            store_item(radar, 'acme', stored, workspace=None)
        key = content_key('acme', original, workspace=None)
        assert key is not None

        retention.delete_radar_item(radar, MagicMock(), 'raw-bucket', copy)
        assert radar.get_item(Key=key).get('Item', {}).get('feedback_id') == 'o1'
        retention.delete_radar_item(radar, MagicMock(), 'raw-bucket', original)
        assert radar.get_item(Key=key).get('Item') is None

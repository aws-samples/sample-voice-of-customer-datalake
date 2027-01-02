"""The Radar comparison's "us" side for a caller whose source rule hides one of our sources (8.00.00, G226;
shared/radar_ours.py, shared/radar_views.py ``compare``): summed over the per-source counters of the sources it may see,
where it used to get no "us" side at all (moto-backed, the aggregates table with its ``metric_type`` index)."""
from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from datetime import date
from decimal import Decimal
from typing import Any, Final

import pytest
from moto import mock_aws

from shared.category_access import CategoryScope
from shared.indexes import AGGREGATES_BY_METRIC_TYPE_INDEX
from shared.metric_keys import (
    PROFILE_SENTIMENT_PREFIX,
    metric_partition,
    metric_type_partition,
    source_category_sentiment_pk,
)
from shared.radar_ours import own_sources, visible_own_sources
from shared.radar_store import radar_item, store_item
from shared.radar_views import MIN_COMPARE_REVIEWS, compare, ours_visible
from shared.test.moto_tables import create_pk_sk_table, gsi
from shared.test.radar_fixtures import radar_pk_sk_table
from shared.ws_repo import WorkspaceScope

DAY: Final = date(2026, 10, 1)
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: A caller granted the webscraper source only (an explicit list: the plain counters would show the form's too).
WEBSCRAPER_ONLY: Final = CategoryScope(all=True, source_allow=frozenset({'webscraper'}))


def _add(aggregates: Any, pk: str, day: date, count: int, metric_type: str | None) -> None:
    if metric_type is None:
        aggregates.update_item(Key={'pk': pk, 'sk': day.isoformat()}, UpdateExpression='ADD #c :n',
                               ExpressionAttributeNames={'#c': 'count'}, ExpressionAttributeValues={':n': count})
        return
    aggregates.update_item(Key={'pk': pk, 'sk': day.isoformat()}, UpdateExpression='ADD #c :n SET #mt = :mt',
                           ExpressionAttributeNames={'#c': 'count', '#mt': 'metric_type'},
                           ExpressionAttributeValues={':n': count, ':mt': metric_type})


def _own(aggregates: Any, source: str, category: str, label: str, count: int, *,
         workspace: WorkspaceScope | None = None, day: date = DAY) -> None:
    """One day of our counters for one item kind, as the aggregator writes them: the source row (on the
    ``metric_type`` index), the plain pair, the per-source pair and the source's sentiment row."""
    _add(aggregates, metric_partition(workspace, f'METRIC#daily_source#{source}'), day, count,
         metric_type_partition(workspace, 'source'))
    _add(aggregates, metric_partition(workspace, f'METRIC#category_sentiment#{category}#{label}'), day, count, None)
    _add(aggregates, metric_partition(workspace, source_category_sentiment_pk(source, category, label)), day, count,
         None)
    _add(aggregates, metric_partition(workspace, f'{PROFILE_SENTIMENT_PREFIX}{source}#{label}'), day, count, None)


@pytest.fixture
def tables() -> Iterator[tuple[Any, Any]]:
    with mock_aws():
        radar = radar_pk_sk_table('radar')
        aggregates = create_pk_sk_table('aggregates', index=gsi(AGGREGATES_BY_METRIC_TYPE_INDEX, 'metric_type', 'pk'),
                                        index_attributes=('metric_type',))
        for n in range(MIN_COMPARE_REVIEWS):
            review = {'feedback_id': f'r{n}', 'date': DAY.isoformat(), 'category': 'delivery', 'subcategory': None,
                      'sentiment_label': 'positive', 'sentiment_score': Decimal('0.5'),
                      'source_platform': 'globex_reviews'}
            store_item(radar, 'globex', radar_item(review, 'globex', workspace=None), workspace=None)
        _own(aggregates, 'webscraper', 'delivery', 'positive', 3)
        _own(aggregates, 'webscraper', 'delivery', 'negative', 1)
        _own(aggregates, 'feedback_form', 'delivery', 'negative', 6)
        yield radar, aggregates


def _compare(tables: tuple[Any, Any], scope: CategoryScope, sources: tuple[str, ...] | None) -> dict[str, Any]:
    radar, aggregates = tables
    return compare(radar, aggregates, 'globex', ['delivery'], DAY, DAY, scope, ours_available=True, workspace=None,
                   ours_sources=sources)


def test_our_sources_are_the_ones_with_a_source_row_in_the_window(tables):
    _, aggregates = tables
    _own(aggregates, 'old_source', 'delivery', 'positive', 1, day=date(2026, 1, 1))
    assert own_sources(aggregates, DAY, DAY, workspace=None) == ['feedback_form', 'webscraper']


def test_a_caller_granted_one_source_sees_only_it(tables):
    _, aggregates = tables
    assert not ours_visible(WEBSCRAPER_ONLY, ['globex_reviews'])
    assert visible_own_sources(aggregates, WEBSCRAPER_ONLY, ['globex_reviews'], DAY, DAY, workspace=None) == (
        'webscraper',)


def test_a_deny_rule_keeps_every_other_source(tables):
    _, aggregates = tables
    scope = CategoryScope(all=True, source_deny=frozenset({'feedback_form'}))
    assert visible_own_sources(aggregates, scope, [], DAY, DAY, workspace=None) == ('webscraper',)


def test_the_us_side_counts_only_the_visible_sources(tables):
    """The old code gave this caller no "us" side; the plain counters would have counted the form's 6 negatives."""
    result = _compare(tables, WEBSCRAPER_ONLY, ('webscraper',))
    [row] = result['categories']
    assert row['ours'] == {'volume': 4, 'positive_share': 0.75, 'negative_share': 0.25}
    assert result['overall']['ours'] == {'volume': 4, 'positive_share': 0.75, 'negative_share': 0.25}
    assert result['ours_available'] is True


def test_the_overall_us_side_counts_a_category_that_left_the_taxonomy(tables):
    """8.00.00 review (metrics-feedback-06 NIT): an unrestricted caller's overall counts every category (the plain
    sentiment totals); a source-restricted caller's summed only the configured ones, so 2 reviews under a retired
    category went missing from its total."""
    _, aggregates = tables
    _own(aggregates, 'webscraper', 'retired_category', 'negative', 2)
    result = _compare(tables, WEBSCRAPER_ONLY, ('webscraper',))
    assert result['categories'][0]['ours']['volume'] == 4
    assert result['overall']['ours'] == {'volume': 6, 'positive_share': 0.5, 'negative_share': 0.5}


def test_a_category_restricted_callers_overall_keeps_to_its_categories(tables):
    _, aggregates = tables
    _own(aggregates, 'webscraper', 'billing', 'negative', 2)
    scope = CategoryScope(all=False, categories=frozenset({'delivery'}), source_allow=frozenset({'webscraper'}))
    result = _compare(tables, scope, ('webscraper',))
    assert result['overall']['ours'] == {'volume': 4, 'positive_share': 0.75, 'negative_share': 0.25}


def test_without_sources_the_plain_counters_still_count_every_source(tables):
    result = _compare(tables, CategoryScope(all=True), None)
    assert result['categories'][0]['ours']['volume'] == 10


def test_no_visible_source_is_an_empty_side_not_the_plain_counters(tables):
    result = _compare(tables, CategoryScope(all=True, source_allow=frozenset({'nothing'})), ())
    assert result['categories'][0]['ours'] == {'volume': 0, 'positive_share': None, 'negative_share': None}


def test_a_workspace_reads_its_own_rows_only(tables):
    _, aggregates = tables
    scope = WorkspaceScope(WS)
    _own(aggregates, 'webscraper', 'delivery', 'negative', 2, workspace=scope)
    assert own_sources(aggregates, DAY, DAY, workspace=scope) == ['webscraper']
    assert own_sources(aggregates, DAY, DAY, workspace=None) == ['feedback_form', 'webscraper']


def _meeting_counter(part_of: Callable[[str], str]) -> Callable[..., Decimal]:
    """A ``sum_counter`` stand-in counting 1 whose first read of each part (``part_of`` its partition) waits for
    another part's first read: two parts read one after the other break the barrier (5 s)."""
    meet = threading.Barrier(2, timeout=5)
    first_reads: set[str] = set()
    lock = threading.Lock()

    def counter(_table: Any, pk: str, _start: date, _end: date, **_scope: Any) -> Decimal:
        part = part_of(pk)
        with lock:
            first = part not in first_reads
            first_reads.add(part)
        if first:
            meet.wait()
        return Decimal(1)

    return counter


def test_the_categories_of_a_sourced_side_are_read_at_the_same_time(monkeypatch):
    """8.00.00 review (metrics-feedback-06): categories x sources x labels Queries one after another could pass the
    route's 29 s. Two categories' first reads must meet: one after the other, the first waits alone and breaks."""
    from shared import radar_ours

    monkeypatch.setattr(radar_ours, 'sum_counter', _meeting_counter(lambda pk: pk.split('#')[3]))
    sides = radar_ours.sourced_category_sides(None, ['delivery', 'billing'], ['webscraper'], DAY, DAY, workspace=None)
    assert list(sides) == ['delivery', 'billing']
    assert sides['delivery'] == dict.fromkeys(radar_ours.SENTIMENT_LABELS, 1)


def test_the_sources_of_a_whole_side_are_read_at_the_same_time(monkeypatch):
    """REVIEW-3 metrics-feedback-01: ``sourced_whole`` read sources x labels one after another. Two sources' first reads
    must meet: one after the other, the first waits alone and breaks."""
    from shared import radar_ours

    def source_of(pk: str) -> str:
        return pk.removeprefix(radar_ours.PROFILE_SENTIMENT_PREFIX).rsplit('#', 1)[0]

    monkeypatch.setattr(radar_ours, 'sum_counter', _meeting_counter(source_of))
    whole = radar_ours.sourced_whole(None, ['webscraper', 'feedback_form'], DAY, DAY, workspace=None)
    assert whole == radar_ours.side_view(dict.fromkeys(radar_ours.SENTIMENT_LABELS, 2))

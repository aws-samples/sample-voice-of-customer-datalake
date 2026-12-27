"""The subcategory count per source (8.00.00, the owner's decision of 2026-12-27; lambda/shared/metric_keys.py
``SOURCE_SUBCATEGORY_PREFIX``): one row per review with a key-safe subcategory, no sentiment split, written on arrival,
moved by an edit of its source, category or subcategory, taken back by a removal, and a workspace's row is its own (its
delete lists it through the aggregator's own ``counter_dimensions``). The threshold trigger over ``scope.sources``
counts per subcategory from it (agents/heartbeat/sourced_threshold.py)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from aggregator.handler import counter_dimensions, counter_keys
from aggregator.test.aggregator_fixtures import moto_aggregates_with_dedupe
from aggregator.test.test_removal_run import DAYS, _item, _raw, _rows
from aggregator.test.test_workspace_records import _apply, _in_workspace
from shared.metric_keys import SOURCE_SUBCATEGORY_PREFIX, source_subcategory_pk

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
DAY = '2026-10-04'
ITEM = {'source_platform': 'webscraper', 'category': 'shipping', 'subcategory': 'late', 'sentiment_label': 'negative'}
ROW = 'METRIC#daily_source_subcategory#webscraper#shipping#late'


def _source_rows(item: dict) -> set[str]:
    return {pk for pk, _ in counter_dimensions(item) if pk.startswith(SOURCE_SUBCATEGORY_PREFIX)}


class TestTheRow:
    def test_an_item_with_a_subcategory_has_exactly_one_row_with_no_sentiment(self):
        assert _source_rows(dict(ITEM)) == {ROW}
        assert (ROW, 'count') in counter_dimensions(dict(ITEM))
        assert source_subcategory_pk('webscraper', 'shipping', 'late') == ROW

    @pytest.mark.parametrize('subcategory', [None, '', 'two words', 'a#b', 'x' * 65])
    def test_no_row_without_a_key_safe_subcategory(self, subcategory):
        assert _source_rows({**ITEM, 'subcategory': subcategory}) == set()

    def test_the_defaults_name_the_source_and_category(self):
        assert _source_rows({'subcategory': 'late'}) == {'METRIC#daily_source_subcategory#unknown#other#late'}

    def test_the_vocs_own_micro_feedback_counts_no_row(self):
        assert _source_rows({**ITEM, 'tags': ['voc_app']}) == set()

    def test_a_sentiment_change_leaves_the_row_alone(self):
        old, new = counter_keys(dict(ITEM), DAY), counter_keys({**ITEM, 'sentiment_label': 'positive'}, DAY)
        assert not [key for key in old ^ new if key[0].startswith(SOURCE_SUBCATEGORY_PREFIX)]

    @pytest.mark.parametrize(('change', 'moved_to'), [
        ({'source_platform': 'feedback_form'}, 'METRIC#daily_source_subcategory#feedback_form#shipping#late'),
        ({'category': 'billing'}, 'METRIC#daily_source_subcategory#webscraper#billing#late'),
        ({'subcategory': 'damaged'}, 'METRIC#daily_source_subcategory#webscraper#shipping#damaged'),
    ])
    def test_a_source_category_or_subcategory_change_moves_the_row(self, change, moved_to):
        """A MODIFY applies the symmetric difference of the two images' counters."""
        old, new = counter_keys(dict(ITEM), DAY), counter_keys({**ITEM, **change}, DAY)
        assert {key for key in old - new if key[0].startswith(SOURCE_SUBCATEGORY_PREFIX)} == {(ROW, DAY, 'count')}
        assert {key for key in new - old if key[0].startswith(SOURCE_SUBCATEGORY_PREFIX)} == {(moved_to, DAY, 'count')}

    def test_the_row_never_shares_a_pk_with_another_dimension(self):
        """A transaction may name one item once (see test_the_transaction_names_each_item_once)."""
        pks = [pk for pk, _ in counter_dimensions({**ITEM, 'urgency': 'high'})]
        assert len(pks) == len(set(pks))


@pytest.fixture
def aggregates():
    yield from moto_aggregates_with_dedupe('agg-source-subcategory', 'agg-source-subcategory-dedupe')


def _counts(table) -> dict[str, Decimal]:
    """``{pk: count}`` of the deployment's stored rows of the per-source subcategory family."""
    return {row['pk']: row['count'] for row in _rows(table) if row['pk'].startswith(SOURCE_SUBCATEGORY_PREFIX)}


class TestTheStream:
    STORED = _item(3)   # source src0, category delivery, subcategory late_arrival, DAYS[0]
    PK = 'METRIC#daily_source_subcategory#src0#delivery#late_arrival'

    def test_an_arrival_writes_it_an_edit_moves_it_and_a_removal_takes_it_back(self, aggregates):
        moved = {**self.STORED, 'subcategory': 'missed_connection'}
        _apply(aggregates, [_raw('INSERT', 1, new=self.STORED)], coalesce=False)
        assert _counts(aggregates) == {self.PK: 1}

        _apply(aggregates, [_raw('MODIFY', 2, old=self.STORED, new=moved)], coalesce=False)
        assert _counts(aggregates) == {self.PK: 0, 'METRIC#daily_source_subcategory#src0#delivery#missed_connection': 1}

        _apply(aggregates, [_raw('REMOVE', 3, old=moved)], coalesce=False)
        assert set(_counts(aggregates).values()) == {0}
        assert {row['sk'] for row in _rows(aggregates) if row['pk'] == self.PK} == {DAYS[0]}

    def test_a_coalesced_run_counts_it_once_per_review(self, aggregates):
        second_review = {**self.STORED, 'sk': 'FEEDBACK#second', 'feedback_id': 'second'}
        records = [_raw('INSERT', 1, new=self.STORED), _raw('INSERT', 2, new=second_review)]
        response, _names = _apply(aggregates, records, dedupe='agg-source-subcategory-dedupe')
        assert response == {'batchItemFailures': []}
        assert _counts(aggregates) == {self.PK: 2}

    def test_a_workspaces_row_is_its_own_and_on_its_counters_index(self, aggregates):
        _apply(aggregates, [_raw('INSERT', 1, new=_in_workspace(self.STORED, WS))], coalesce=False)
        rows = [row for row in _rows(aggregates) if row['pk'] == f'WS#{WS}#{self.PK}']
        assert [(row['count'], row.get('ws_counter')) for row in rows] == [(1, f'WS#{WS}#COUNTERS')]
        assert not [row for row in _rows(aggregates) if row['pk'] == self.PK]

"""An item stored before its enrichment (``enrichment: 'pending'``, 8.00.00, G177; shared/enrichment_pending.py)
counts in its day's total and its source only: no category, sentiment, persona, urgency or dimension row, and no score
in the average. Its re-enrichment's MODIFY adds those rows and moves neither of the two it already counted."""
from __future__ import annotations

from decimal import Decimal
from unittest.mock import patch

from aggregator import handler
from aggregator.handler import counter_dimensions, counter_keys, process_modified_feedback

DAY = '2026-11-20'
PENDING = {'pk': 'SOURCE#Acme', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1', 'date': DAY, 'source_platform': 'webscraper',
           'source_channel': 'reviews', 'enrichment': 'pending', 'tags': ['beta'],
           'dimensions': {'region': 'emea'}}
ENRICHED = {**{k: v for k, v in PENDING.items() if k != 'enrichment'}, 'category': 'billing',
            'sentiment_label': 'negative', 'sentiment_score': Decimal('-0.5'), 'urgency': 'high',
            'persona_type': 'existing_customer'}
COUNTED = {('METRIC#daily_total', DAY, 'count'), ('METRIC#daily_source#webscraper', DAY, 'count')}


def test_a_pending_item_counts_in_its_day_s_total_and_its_source_only():
    assert counter_keys(PENDING, DAY) == COUNTED
    pks = [pk for pk, _ in counter_dimensions(PENDING)]
    assert [pk for pk in pks if 'category' in pk or 'sentiment' in pk or 'persona' in pk or 'urgent' in pk] == []


def test_it_adds_no_score_to_the_average():
    assert handler._image_score(PENDING) == Decimal('0')


def test_an_enriched_item_is_counted_as_before():
    pks = {pk for pk, _ in counter_dimensions(ENRICHED)}
    assert {'METRIC#daily_total', 'METRIC#daily_category#billing', 'METRIC#daily_sentiment#negative'} <= pks
    assert counter_keys(ENRICHED, DAY) >= COUNTED


def test_its_enrichment_adds_the_rows_it_lacked_and_moves_neither_it_held():
    with patch.object(handler, 'apply_counter_keys', return_value=(0, {})) as counters, \
            patch.object(handler, '_rebucket_average', return_value=1), \
            patch.object(handler, '_day_has_aggregates', return_value=True):
        process_modified_feedback(PENDING, ENRICHED)
    by_sign = {call.args[1]: set(call.args[0]) for call in counters.call_args_list}
    assert by_sign == {-1: set(), 1: counter_keys(ENRICHED, DAY) - COUNTED}

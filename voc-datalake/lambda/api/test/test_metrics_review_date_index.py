"""The metrics routes' review-date windows read ``gsi6-by-review-date`` once their scope's backfill mark exists, and
walk the import days until then (8.00.00; metrics_handler.py ``_review_index_rows``, shared/review_date_index.py).

The data helpers are called directly, deployment-wide (``deployment_wide_metrics_request``); the index read and the
day walk are stand-ins, so each case says which one ran and with what.
"""
from typing import Final
from unittest.mock import patch

import pytest

import metrics_handler
from shared.category_access import CategoryScope
from shared.feedback import DATE_BASIS_IMPORTED, DATE_BASIS_REVIEW, window_cutoff
from shared.item_filters import NO_ITEM_FILTERS, parse_item_filters
from shared.test.clock import today_utc

pytestmark = pytest.mark.usefixtures('deployment_wide_metrics_request')

def _review_row() -> dict[str, str]:
    """Today's review, read when the test runs (a fixed date leaves the 30-day window as the calendar moves on)."""
    today = today_utc()
    return {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1', 'source_platform': 'web',
            'date': today, 'source_created_at': f'{today}T00:00:00Z'}


#: What the index read answers by default: the one review row, the window complete.
INDEXED: Final = 'indexed'


def _scan(date_basis: str, *, ready: bool, extra=NO_ITEM_FILTERS, read=None, window: object = INDEXED, scope=None):
    answer = ([_review_row()], False) if window == INDEXED else window
    with patch.object(metrics_handler, 'index_ready', return_value=ready) as readiness, \
            patch.object(metrics_handler, 'read_review_window', return_value=answer) as index_read, \
            patch.object(metrics_handler, '_scan_recent_items', return_value=([], False)) as walk:
        result = metrics_handler._scan_window_items(30, date_basis, scope=scope, extra=extra, read=read)
    return result, readiness, index_read, walk


def test_a_marked_scope_reads_its_review_window_from_the_index():
    (items, partial), readiness, index_read, walk = _scan(DATE_BASIS_REVIEW, ready=True,
                                                          read=metrics_handler._aggregate_row_read())
    assert (items, partial, walk.called) == ([_review_row()], False, False)
    readiness.assert_called_once_with(None)
    (table, scope, cutoff), options = index_read.call_args
    assert (table, scope, cutoff) == (metrics_handler.feedback_table, None, window_cutoff(30))
    assert options['fields'] == metrics_handler.METRIC_ROW_FIELDS
    assert options['max_rows'] == metrics_handler.AGGREGATE_READ_ROWS


def test_a_full_row_read_asks_the_index_for_whole_rows():
    _, _, index_read, _ = _scan(DATE_BASIS_REVIEW, ready=True)
    assert (index_read.call_args.kwargs['fields'], index_read.call_args.kwargs['max_rows']) == (
        (), metrics_handler.MAX_FEEDBACK_OFFSET)


def test_before_the_mark_a_review_window_walks_the_import_days():
    (items, _), _, index_read, walk = _scan(DATE_BASIS_REVIEW, ready=False)
    assert (items, index_read.called, walk.called) == ([], False, True)


def test_the_import_basis_never_asks_for_the_mark():
    _, readiness, index_read, walk = _scan(DATE_BASIS_IMPORTED, ready=True)
    assert (readiness.called, index_read.called, walk.called) == (False, False, True)


def test_a_window_the_index_cannot_serve_walks_the_import_days():
    _, _, index_read, walk = _scan(DATE_BASIS_REVIEW, ready=True, window=None)
    assert (index_read.called, walk.called) == (True, True)


def test_the_review_cutoff_still_drops_a_review_written_before_the_window():
    row = _review_row()
    old = {**row, 'feedback_id': 'old', 'source_created_at': '2001-01-01T00:00:00Z'}
    (items, _), _, _, _ = _scan(DATE_BASIS_REVIEW, ready=True, window=([row, old], True))
    assert [item['feedback_id'] for item in items] == ['f1']


@pytest.mark.parametrize('query', [{'usefulness': 'high'}, {'source': 'small'}, {'sentiment': 'negative'},
                                   {'channel': 'email'}, {'urgent': '1'}])
def test_a_filter_dynamodb_can_test_walks_the_import_days(query):
    """8.00.00 review (metrics-feedback-01): the index's keys carry nothing to filter on, so its row cap was spent on
    other sources' rows and a small source's answer came out short; the import walk pushes the filter down."""
    _, _, index_read, walk = _scan(DATE_BASIS_REVIEW, ready=True, extra=parse_item_filters(query),
                                   read=metrics_handler._aggregate_row_read())
    assert (index_read.called, walk.called) == (False, True)


def test_a_caller_restricted_to_some_categories_walks_the_import_days():
    scope = CategoryScope(all=False, categories=frozenset({'delivery'}))
    _, _, index_read, walk = _scan(DATE_BASIS_REVIEW, ready=True, scope=scope)
    assert (index_read.called, walk.called, walk.call_args.kwargs['scope']) == (False, True, scope)


def test_a_caller_who_sees_everything_still_reads_the_index():
    _, _, index_read, walk = _scan(DATE_BASIS_REVIEW, ready=True, scope=CategoryScope(all=True))
    assert (index_read.called, walk.called) == (True, False)

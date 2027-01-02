"""A review-date window's readers use ``gsi6-by-review-date`` once their scope is backfilled, and walk the import days
until then (8.00.00; shared/feedback.py ``_read_review_pool``, lambda/api/metrics_handler.py ``_review_index_rows``).

Each item is reachable one way only (on the day index, on the review-date index, or both), so which read ran is told
by what came back. moto, with gsi1-by-date and a keys-only gsi6-by-review-date as core-stack.ts keys them.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from moto import mock_aws

from shared import review_date_index
from shared.feedback import DATE_BASIS_IMPORTED, DATE_BASIS_REVIEW, query_feedback_by_date
from shared.test.moto_tables import gsi
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
A = WorkspaceScope(WS)


def _day(offset: int) -> str:
    return (datetime.now(UTC) - timedelta(days=offset)).strftime('%Y-%m-%d')


def _item(scope: WorkspaceScope | None, feedback_id: str, *, written: int, processed: int, day_index: bool,
          review_index: bool) -> dict[str, Any]:
    pk = scope.key('SOURCE', 'web') if scope is not None else 'SOURCE#web'
    item: dict[str, Any] = {
        'pk': pk, 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id, 'source_platform': 'web',
        'sentiment_label': 'negative', 'category': 'delivery', 'date': _day(processed),
        'processed_at': f'{_day(processed)}T10:00:00+00:00', 'source_created_at': f'{_day(written)}T08:00:00Z'}
    if day_index:
        date_key = scope.key('DATE', item['date']) if scope is not None else f"DATE#{item['date']}"
        item.update(gsi1pk=date_key, gsi1sk=f"{item['processed_at']}#{feedback_id}")
    if review_index:
        item.update(review_date_index.item_index_keys(item, scope))
    return item


@pytest.fixture
def feedback():
    import boto3

    # (the indexes as moto_tables.gsi builds them, as create_pk_sk_table passes its own)
    indexes: dict[str, Any] = {'GlobalSecondaryIndexes': [
        gsi('gsi1-by-date', 'gsi1pk', 'gsi1sk'),
        gsi('gsi6-by-review-date', 'gsi6pk', 'gsi6sk', projection={'ProjectionType': 'KEYS_ONLY'})]}
    with mock_aws():
        table = boto3.resource('dynamodb', region_name='us-east-1').create_table(
            TableName='voc-feedback-review-readers', BillingMode='PAY_PER_REQUEST',
            KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
            AttributeDefinitions=[{'AttributeName': name, 'AttributeType': 'S'}
                                  for name in ('pk', 'sk', 'gsi1pk', 'gsi1sk', 'gsi6pk', 'gsi6sk')],
            **indexes)
        for item in (
            _item(None, 'both', written=3, processed=2, day_index=True, review_index=True),
            _item(None, 'day-only', written=4, processed=4, day_index=True, review_index=False),
            _item(None, 'review-only', written=5, processed=5, day_index=False, review_index=True),
            # written long before the window, imported in it: a review window never holds it, either way
            _item(None, 'years-old', written=2000, processed=1, day_index=True, review_index=True),
            _item(A, 'ws-review-only', written=5, processed=5, day_index=False, review_index=True),
        ):
            table.put_item(Item=item)
        yield table


def _ids(rows: list[dict]) -> set[str]:
    return {row['feedback_id'] for row in rows}


def _ready(scope: WorkspaceScope | None) -> None:
    review_date_index._ready[scope.ws if scope is not None else ''] = (float('inf'), True)


def test_before_the_backfill_mark_a_review_window_walks_the_import_days(feedback):
    rows = query_feedback_by_date(feedback, days=30, date_basis=DATE_BASIS_REVIEW, workspace=None)
    assert _ids(rows) == {'both', 'day-only'}


def test_once_marked_a_review_window_reads_the_review_date_index(feedback):
    _ready(None)
    rows = query_feedback_by_date(feedback, days=30, date_basis=DATE_BASIS_REVIEW, workspace=None)
    assert _ids(rows) == {'both', 'review-only'}
    assert all(row['source_platform'] == 'web' for row in rows)  # whole items, fetched by key


def test_the_index_serves_review_windows_only(feedback):
    _ready(None)
    rows = query_feedback_by_date(feedback, days=30, date_basis=DATE_BASIS_IMPORTED, workspace=None)
    assert _ids(rows) == {'both', 'day-only', 'years-old'}


def test_the_filters_still_hold_on_the_index_path(feedback):
    _ready(None)
    assert query_feedback_by_date(feedback, days=30, date_basis=DATE_BASIS_REVIEW, sentiments=['positive'],
                                  sources=['web'], workspace=None) == []


def test_a_workspace_reads_its_own_index_partitions_once_its_scope_is_ready(feedback):
    assert query_feedback_by_date(feedback, days=30, date_basis=DATE_BASIS_REVIEW, workspace=A) == []
    _ready(A)
    rows = query_feedback_by_date(feedback, days=30, date_basis=DATE_BASIS_REVIEW, workspace=A)
    assert _ids(rows) == {'ws-review-only'}


def test_a_window_shorter_than_a_review_s_age_leaves_it_out(feedback):
    _ready(None)
    rows = query_feedback_by_date(feedback, days=4, date_basis=DATE_BASIS_REVIEW, workspace=None)
    assert _ids(rows) == {'both'}

"""The review-date index (shared/review_date_index.py, 8.00.00): each review's day and keys, the backfill marks a
reader waits for, and a window read from a keys-only ``gsi6-by-review-date`` on moto (a workspace's partitions only).
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared import review_date_index as index
from shared.test.moto_tables import create_pk_sk_table, gsi, moto_pk_sk_table
from shared.time_budget import WalkBudget
from shared.ws_repo import WorkspaceScope

WS, OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
A, B = WorkspaceScope(WS), WorkspaceScope(OTHER)
TODAY = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
FIELDS = ('feedback_id', 'source_platform', 'date', 'source_created_at')


@pytest.mark.parametrize(('written', 'processed', 'day'), [
    ('2026-12-01T08:00:00Z', '2026-12-19', '2026-12-01'),  # its own day
    ('2026-12-19T23:59:00Z', '2026-12-19', '2026-12-19'),  # the same day
    ('2027-01-05T00:00:00Z', '2026-12-19', '2026-12-19'),  # a source clock ahead: the processing day
    ('unavailable', '2026-12-19', '2026-12-19'),  # not a date: the processing day, as basis_date
    (None, '2026-12-19', '2026-12-19'),
    ('2026-12-01T08:00:00Z', '', ''),  # no processing day: no key at all
    ('2026-12-01T08:00:00Z', None, ''),
])
def test_a_review_sits_on_its_own_day_never_after_its_processing_day(written, processed, day):
    assert index.review_day(written, processed) == day


def test_its_keys_name_the_day_and_the_written_time_on_either_path():
    keys = {scope: index.index_keys(scope, source_created_at='2026-12-01T08:00:00Z', processing_day='2026-12-19',
                                    processed_at='2026-12-19T10:00:00+00:00', feedback_id='f1')
            for scope in (None, A)}
    assert keys == {
        None: {'gsi6pk': 'RDATE#2026-12-01', 'gsi6sk': '2026-12-01T08:00:00Z#f1'},
        A: {'gsi6pk': f'WS#{WS}#RDATE#2026-12-01', 'gsi6sk': '2026-12-01T08:00:00Z#f1'},
    }


def test_a_review_on_its_processing_day_is_sorted_by_its_processing_time():
    assert index.index_keys(None, source_created_at='2027-01-05T00:00:00Z', processing_day='2026-12-19',
                            processed_at='2026-12-19T10:00:00+00:00', feedback_id='f1') == {
        'gsi6pk': 'RDATE#2026-12-19', 'gsi6sk': '2026-12-19T10:00:00+00:00#f1'}


@pytest.mark.parametrize('item', [
    {'source_created_at': '2026-12-01T08:00:00Z', 'feedback_id': 'f1'},  # no processing day
    {'source_created_at': '2026-12-01T08:00:00Z', 'date': '2026-12-19'},  # no id
    {'date': '2026-12-19', 'feedback_id': 7},
])
def test_an_item_without_a_processing_day_or_an_id_gets_no_keys(item):
    assert index.item_index_keys(item, None) == {}


def test_the_marks_are_one_row_per_scope():
    assert [index.mark_key(scope) for scope in (None, A)] == [
        {'pk': 'REVIEW_INDEX', 'sk': 'MARK'}, {'pk': f'WS#{WS}#REVIEW_INDEX', 'sk': 'MARK'}]


@pytest.fixture
def aggregates():
    yield from moto_pk_sk_table('voc-aggregates-review-index')


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_no_mark_is_not_ready_and_is_read_again_after_its_ttl(aggregates):
    clock = Clock()
    assert index.index_ready(None, table=aggregates, clock=clock) is False
    aggregates.put_item(Item={**index.mark_key(None), 'at': 'x', 'all_scopes': False})
    assert index.index_ready(None, table=aggregates, clock=clock) is False  # still the cached answer
    clock.now += index.NOT_READY_TTL_SECONDS
    assert index.index_ready(None, table=aggregates, clock=clock) is True


def test_ready_is_kept_for_the_containers_life(aggregates):
    clock = Clock()
    aggregates.put_item(Item={**index.mark_key(A), 'at': 'x'})
    assert index.index_ready(A, table=aggregates, clock=clock) is True
    aggregates.delete_item(Key=index.mark_key(A))
    clock.now += 10 * index.NOT_READY_TTL_SECONDS
    assert index.index_ready(A, table=aggregates, clock=clock) is True


def test_a_workspace_is_ready_by_its_own_mark_or_the_full_runs_all_scopes(aggregates):
    aggregates.put_item(Item={**index.mark_key(None), 'at': 'x', 'all_scopes': False})
    assert index.index_ready(A, table=aggregates) is False  # the deployment's own run only
    index._ready.clear()
    aggregates.put_item(Item={**index.mark_key(None), 'at': 'x', 'all_scopes': True})
    assert (index.index_ready(A, table=aggregates), index.index_ready(B, table=aggregates)) == (True, True)


def test_one_workspaces_mark_never_readies_another(aggregates):
    aggregates.put_item(Item={**index.mark_key(A), 'at': 'x'})
    assert (index.index_ready(A, table=aggregates), index.index_ready(B, table=aggregates),
            index.index_ready(None, table=aggregates)) == (True, False, False)


def test_a_mark_that_cannot_be_read_is_not_ready():
    with mock_aws():
        missing = boto3.resource('dynamodb', region_name='us-east-1').Table('no-such-table')
        assert index.index_ready(None, table=missing) is False


def test_without_an_aggregates_table_nothing_is_ready():
    assert index.index_ready(None) is False  # lambda/conftest.py: no table in the unit tests


@pytest.mark.parametrize(('cutoff', 'days'), [
    ('2026-12-18', ['2026-12-20', '2026-12-19', '2026-12-18']),
    ('2026-12-20', ['2026-12-20']),
    ('', []),  # all time: the import walk
    ('2026-12-21', []),  # after today
    ('20261218', []),
])
def test_a_window_is_its_days_newest_first(cutoff, days):
    assert index.window_days(cutoff, TODAY) == days


def test_a_window_too_long_for_the_index_is_walked():
    assert index.window_days('2000-01-01', TODAY) == []


def _review(scope: WorkspaceScope | None, feedback_id: str, written: str, processed: str) -> dict[str, Any]:
    pk = scope.key('SOURCE', 'web') if scope is not None else 'SOURCE#web'
    item = {'pk': pk, 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id, 'source_platform': 'web',
            'date': processed, 'source_created_at': written, 'processed_at': f'{processed}T10:00:00+00:00',
            'original_text': 'Late again'}
    return {**item, **index.item_index_keys(item, scope)}


@pytest.fixture
def feedback():
    with mock_aws():
        table = create_pk_sk_table(
            'voc-feedback-review-index', index=gsi('gsi6-by-review-date', 'gsi6pk', 'gsi6sk',
                                                   projection={'ProjectionType': 'KEYS_ONLY'}),
            index_attributes=('gsi6pk', 'gsi6sk'))
        for item in (
            _review(None, 'old-import', '2026-12-19T08:00:00Z', '2026-12-19'),
            # imported today, written years ago: outside a review window, inside the import window
            _review(None, 'years-old', '2019-03-01T08:00:00Z', '2026-12-20'),
            _review(None, 'written-today', '2026-12-20T07:00:00Z', '2026-12-20'),
            _review(A, 'ws-review', '2026-12-19T09:00:00Z', '2026-12-19'),
            _review(B, 'other-ws-review', '2026-12-19T09:00:00Z', '2026-12-19'),
            # stored before 8.00.00 and not backfilled: no keys, not in the index
            {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#unkeyed', 'feedback_id': 'unkeyed', 'date': '2026-12-20',
             'source_created_at': '2026-12-20T01:00:00Z'},
        ):
            table.put_item(Item=item)
        yield table


def _served(*args: Any, **kwargs: Any) -> tuple[list[dict], bool]:
    """``read_review_window`` for a window the index serves (never None here)."""
    served = index.read_review_window(*args, **kwargs)
    assert served is not None
    return served


def _ids(rows: list[dict]) -> list[str]:
    return [row['feedback_id'] for row in rows]


def test_a_window_reads_the_reviews_written_in_it_newest_day_first(feedback):
    rows, capped = _served(feedback, None, '2026-12-18', fields=FIELDS, budget=WalkBudget(),
                           max_rows=100, today=TODAY)
    assert (_ids(rows), capped) == (['written-today', 'old-import'], False)
    assert set(rows[0]) == {'pk', 'sk', *FIELDS}  # the fields asked for, read from the table


def test_empty_fields_read_whole_rows(feedback):
    rows, _ = _served(feedback, None, '2026-12-20', fields=(), budget=WalkBudget(), max_rows=100,
                      today=TODAY)
    assert rows[0]['original_text'] == 'Late again'


def test_a_workspace_reads_its_own_reviews_only(feedback):
    rows, _ = _served(feedback, A, '2026-12-18', fields=FIELDS, budget=WalkBudget(), max_rows=100,
                      today=TODAY)
    assert _ids(rows) == ['ws-review']


def test_the_row_cap_ends_the_read_and_names_the_last_day_read_in_full(feedback):
    budget = WalkBudget()
    rows, capped = _served(feedback, None, '2026-12-18', fields=FIELDS, budget=budget, max_rows=1,
                           today=TODAY)
    assert (_ids(rows), capped, budget.partial_reason, budget.scanned_through) == (
        ['written-today'], True, 'row_cap', '2026-12-20')


def test_a_spent_budget_ends_the_read(feedback):
    budget = WalkBudget(seconds=0)
    _, capped = _served(feedback, None, '2026-12-18', fields=FIELDS, budget=budget, max_rows=100,
                        today=TODAY)
    assert (capped, budget.partial_reason) == (True, 'time_budget')


def test_the_budget_also_stops_the_row_reads_between_days(feedback, monkeypatch):
    """8.00.00 review (metrics-feedback-01): the rows were fetched after every key, one BatchGetItem per 100 keys with
    no budget check, so a large window ran past API Gateway's 29 s. The budget spent after the first day's rows: the
    second day is not read, and the answer names the first day as the last read in full."""
    now = [0.0]
    budget = WalkBudget(seconds=10, clock=lambda: now[0])
    real = index.batch_get_all

    def spends_the_budget(*args: Any, **kwargs: Any) -> Any:
        rows = real(*args, **kwargs)
        now[0] = 60.0
        return rows

    monkeypatch.setattr(index, 'batch_get_all', spends_the_budget)
    rows, capped = _served(feedback, None, '2026-12-18', fields=FIELDS, budget=budget, max_rows=100, today=TODAY)
    assert (_ids(rows), capped, budget.partial_reason, budget.scanned_through) == (
        ['written-today'], True, 'time_budget', '2026-12-20')


def test_an_all_time_window_and_a_missing_index_are_walked():
    with mock_aws():
        table = create_pk_sk_table('voc-feedback-no-gsi6')
        assert index.read_review_window(table, None, '', fields=FIELDS, budget=WalkBudget(), max_rows=10,
                                        today=TODAY) is None
        assert index.read_review_window(table, None, '2026-12-18', fields=FIELDS, budget=WalkBudget(), max_rows=10,
                                        today=TODAY) is None

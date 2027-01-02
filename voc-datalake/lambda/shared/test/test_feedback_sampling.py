"""The LLM-context read samples the WHOLE window evenly (shared/feedback_sampling.py).

Regression (a customer deployment): one CSV import put 25,229 reviews on one day,
and every persona was built from that day alone whatever window the user chose,
because the read walked the days newest first and stopped at ``3 x limit`` rows.
These tests run on moto with the real index shapes: a huge newest day plus older
days, and the sample must cover every day in proportion, with the filters and the
caller's category scope still applied.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock

import boto3
import pytest
from moto import mock_aws

from shared import feedback_sampling
from shared.category_access import CategoryScope, scope_to_config
from shared.channel_index import CHANNEL_INDEX_FIELDS
from shared.feedback import feedback_context_exists, get_feedback_context, query_feedback_by_date
from shared.feedback_sampling import (
    MAX_INPUT_FEEDBACK_IDS,
    SampleFetchFailed,
    fetch_full,
    input_feedback_fields,
    input_feedback_ids,
    read_channel_pool,
    received_input_feedback_ids,
    sample_evenly,
    spread_order,
)
from shared.test.walk_fixtures import day as walk_day
from shared.test.walk_fixtures import unhurried_walks
from shared.time_budget import WalkBudget

BIG_DAY = 1_500     # the bulk import, today
SMALL_DAY = 50      # each of the six older days
OLDER_DAYS = 6
LIMIT = 120
# The walk's wall-clock budget (shared/time_budget.py, 20 s) is not what these tests are about: under coverage
# tracing a moto walk of this table runs about three times slower and stopped after the first day (5.56.00 gate),
# turning a "covers every day" assertion into a budget one. Same reason as `_finish_reads_regardless_of_load`.
@pytest.fixture(autouse=True)
def _walks_finish_regardless_of_load(monkeypatch: pytest.MonkeyPatch) -> None:
    unhurried_walks(monkeypatch)


def _review(n: int, offset: int) -> dict:
    day = walk_day(offset)
    category = 'delivery' if n % 2 else 'billing'
    sentiment = 'negative' if n % 3 == 0 else 'positive'
    return {
        'pk': 'SOURCE#web' if n % 4 else 'SOURCE#app_store', 'sk': f'FEEDBACK#r{offset}-{n:05d}',
        'feedback_id': f'r{offset}-{n:05d}', 'date': day, 'source_created_at': f'{day}T09:00:00Z',
        'source_platform': 'web' if n % 4 else 'app_store', 'source_channel': 'email' if n % 5 == 0 else 'chat',
        'gsi5pk': 'CHANNEL#email' if n % 5 == 0 else 'CHANNEL#chat',
        'category': category, 'sentiment_label': sentiment, 'rating': Decimal(n % 5 + 1),
        'gsi1pk': f'DATE#{day}', 'gsi1sk': f'{day}T09:{n % 60:02d}:00+00:00#r{n}',
        'gsi2pk': f'CATEGORY#{category}', 'gsi2sk': f'-0.5#{day}#{n:05d}',
        'original_text': f'Full review text {offset}-{n}',
    }


_INDEXES = (  # (name, hash key, range key, INCLUDE fields or None for ALL), as in core-stack.ts
    ('gsi1-by-date', 'gsi1pk', 'gsi1sk', None),
    ('gsi2-by-category', 'gsi2pk', 'gsi2sk', None),
    ('gsi5-by-channel', 'gsi5pk', 'gsi1sk', CHANNEL_INDEX_FIELDS),
)


def _key(hash_key: str, range_key: str) -> list:
    return [{'AttributeName': hash_key, 'KeyType': 'HASH'}, {'AttributeName': range_key, 'KeyType': 'RANGE'}]


def _projection(fields) -> dict:
    return {'ProjectionType': 'ALL'} if fields is None else {
        'ProjectionType': 'INCLUDE', 'NonKeyAttributes': list(fields)}


def _feedback_table(table_name: str = 'feedback'):
    keys = sorted({'pk', 'sk', *(k for _, h, r, _ in _INDEXES for k in (h, r))})
    indexes: list[Any] = [
        {'IndexName': name, 'KeySchema': _key(h, r), 'Projection': _projection(fields)}
        for name, h, r, fields in _INDEXES
    ]
    return boto3.resource('dynamodb', region_name='us-east-1').create_table(
        TableName=table_name, BillingMode='PAY_PER_REQUEST', KeySchema=_key('pk', 'sk'),
        AttributeDefinitions=[{'AttributeName': k, 'AttributeType': 'S'} for k in keys],
        GlobalSecondaryIndexes=indexes,
    )


@pytest.fixture(scope='module')
def table():
    with mock_aws():
        feedback = _feedback_table()
        with feedback.batch_writer() as writer:
            for n in range(BIG_DAY):
                writer.put_item(Item=_review(n, 0))
            for offset in range(1, OLDER_DAYS + 1):
                for n in range(SMALL_DAY):
                    writer.put_item(Item=_review(n, offset))
        yield feedback


def _days(items: list[dict]) -> Counter:
    return Counter(item['date'] for item in items)


class TestTheSampleCoversTheWholeWindow:
    def test_every_day_is_sampled_in_proportion(self, table):
        items = query_feedback_by_date(table, days=7, limit=LIMIT, workspace=None)
        total = BIG_DAY + OLDER_DAYS * SMALL_DAY
        assert len(items) == LIMIT
        per_day = _days(items)
        # The old read stopped inside today (3 x limit rows), so it held ONE day.
        assert set(per_day) == {walk_day(offset) for offset in range(OLDER_DAYS + 1)}
        assert abs(per_day[walk_day(0)] - LIMIT * BIG_DAY / total) <= 1
        for offset in range(1, OLDER_DAYS + 1):
            assert abs(per_day[walk_day(offset)] - LIMIT * SMALL_DAY / total) <= 1

    def test_every_prefix_of_the_sample_covers_the_window(self, table):
        """Regression (live, 5.25.00 pre-release): 872 reviews were sampled over 7 days, the model
        read the first 500 and all 500 were from today, because the sample was in date order and the
        token budget trims its tail. Any prefix must be an even sample of the whole window."""
        items = get_feedback_context(table, {'days': 7}, limit=LIMIT, workspace=None)
        # Half the sample still holds every day (each small day expects ~1.7 of the 60).
        assert len(_days(items[:LIMIT // 2])) == OLDER_DAYS + 1

    def test_the_sample_is_full_and_deterministic(self, table):
        items = get_feedback_context(table, {'days': 7}, limit=LIMIT, workspace=None)
        assert all(item['original_text'].startswith('Full review text') for item in items)
        assert len({item['feedback_id'] for item in items}) == LIMIT
        assert items == get_feedback_context(table, {'days': 7}, limit=LIMIT, workspace=None)

    def test_a_shorter_window_samples_only_its_days(self, table):
        assert set(_days(query_feedback_by_date(table, days=2, limit=LIMIT, workspace=None))) == \
            {walk_day(0), walk_day(1)}


class TestFiltersAndScopeStillApply:
    def test_sources_and_sentiments(self, table):
        items = get_feedback_context(
            table, {'days': 7, 'sources': ['app_store'], 'sentiments': ['negative']}, limit=LIMIT, workspace=None)
        assert items
        assert {(i['source_platform'], i['sentiment_label']) for i in items} == {('app_store', 'negative')}
        assert len(_days(items)) == OLDER_DAYS + 1

    def test_a_restricted_category_scope_reads_only_its_categories(self, table):
        scope = scope_to_config(CategoryScope(all=False, categories=frozenset({'delivery'})))
        items = get_feedback_context(table, {'days': 7, 'category_scope': scope}, limit=LIMIT, workspace=None)
        assert len(items) == LIMIT
        assert {i['category'] for i in items} == {'delivery'}
        assert len(_days(items)) == OLDER_DAYS + 1

    def test_a_denied_source_never_reaches_the_sample(self, table):
        scope = scope_to_config(CategoryScope(all=True, source_deny=frozenset({'app_store'})))
        items = get_feedback_context(table, {'days': 7, 'category_scope': scope}, limit=LIMIT, workspace=None)
        assert items
        assert {i['source_platform'] for i in items} == {'web'}

    def test_a_channel_reads_through_its_index_across_the_window(self, table):
        items = get_feedback_context(table, {'days': 7, 'channel': 'email'}, limit=LIMIT, workspace=None)
        assert items
        assert {i['source_channel'] for i in items} == {'email'}
        assert len(_days(items)) == OLDER_DAYS + 1
        assert all('original_text' in i for i in items)

    def test_dims_tag_and_review_basis_filter_in_memory(self, table):
        assert get_feedback_context(table, {'days': 7, 'tag': 'vip'}, limit=LIMIT, workspace=None) == []
        items = get_feedback_context(table, {'days': 3, 'date_basis': 'review'}, limit=LIMIT, workspace=None)
        assert set(_days(items)) == {walk_day(0), walk_day(1), walk_day(2)}


def _finish_reads_regardless_of_load(monkeypatch) -> None:
    """An unfinished probe answers 'may match' (True): lift the wall-clock budget so a slow, loaded
    machine cannot turn a finished-read assertion into a budget assertion (it flaked in the release gate)."""
    monkeypatch.setattr('shared.feedback.PROBE_BUDGET_SECONDS', 600)


class TestTheExistenceProbe:
    def test_it_answers_without_reading_the_whole_window(self, table, monkeypatch):
        _finish_reads_regardless_of_load(monkeypatch)
        assert feedback_context_exists(table, {'days': 7}, workspace=None) is True
        assert feedback_context_exists(table, {'days': 7, 'tag': 'vip'}, workspace=None) is False

    def test_an_emptied_scope_matches_nothing(self, table):
        scope = scope_to_config(CategoryScope(all=False, categories=frozenset({'delivery'})))
        assert feedback_context_exists(table, {'days': 7, 'categories': ['billing'], 'category_scope': scope},
                                       workspace=None) is False


class TestSampleEvenly:
    @pytest.mark.parametrize(('count', 'size', 'expected'), [
        (10, 5, [0, 2, 4, 6, 8]),
        (3, 5, [0, 1, 2]),
        (7, 0, []),
        (5, 5, [0, 1, 2, 3, 4]),
    ])
    def test_strides_across_the_rows(self, count, size, expected):
        picked = sample_evenly([{'n': n} for n in range(count)], size)
        assert sorted(row['n'] for row in picked) == expected

    def test_the_picked_rows_come_in_spread_order(self):
        assert [row['n'] for row in sample_evenly([{'n': n} for n in range(8)], 8)] == [0, 4, 2, 6, 1, 5, 3, 7]

    @pytest.mark.parametrize(('count', 'small', 'large'), [(872, 100, 500), (50_000, 145, 872), (7, 3, 20)])
    def test_a_smaller_sample_is_the_head_of_a_larger_one(self, count, small, large):
        rows = [{'n': n} for n in range(count)]
        assert sample_evenly(rows, small) == sample_evenly(rows, large)[:small]


def _banded(day: str, bands: Sequence[str | None]) -> list[dict]:
    """One day's rows in read order; ``None`` = stored before the band existed."""
    return [{'n': f'{day}-{i}', 'date': day, **({'usefulness': band} if band else {})}
            for i, band in enumerate(bands)]


class TestUsefulnessTiebreak:
    """The band only orders equal candidates (rows of one day); it never filters (docs/data-quality.md)."""

    def test_a_day_gives_its_share_to_its_most_useful_rows(self):
        rows = _banded('d1', ['low', 'low', None, 'medium', 'high', 'low', 'low', 'high'])
        assert [row['usefulness'] for row in sample_evenly(rows, 3)] == ['high', 'high', 'medium']

    def test_low_rows_are_still_picked_when_they_are_all_a_day_has(self):
        rows = _banded('d1', ['high'] * 4) + _banded('d2', ['low'] * 4)
        picked = sample_evenly(rows, 4)
        assert Counter(row['date'] for row in picked) == {'d1': 2, 'd2': 2}
        assert {row['usefulness'] for row in picked if row['date'] == 'd2'} == {'low'}

    def test_every_day_keeps_exactly_its_even_share(self):
        rows = _banded('d1', ['low'] * 6 + ['high'] * 2) + _banded('d2', ['high'] * 8)
        plain = sample_evenly([{'date': row['date']} for row in rows], 6)
        tiebroken = sample_evenly(rows, 6)
        assert Counter(row['date'] for row in tiebroken) == Counter(row['date'] for row in plain)

    def test_unrated_comes_after_every_band_but_is_not_dropped(self):
        rows = _banded('d1', [None, None, 'low', None])
        picked = sample_evenly(rows, 4)
        assert picked[0]['usefulness'] == 'low'
        assert len(picked) == 4

    def test_one_band_throughout_is_the_plain_even_sample(self):
        rows = _banded('d1', ['medium'] * 10)
        assert [row['n'] for row in sample_evenly(rows, 5)] == [row['n'] for row in sample_evenly(
            [{'n': row['n']} for row in rows], 5)]

    @pytest.mark.parametrize(('small', 'large'), [(1, 5), (3, 8), (7, 16)])
    def test_the_tiebroken_sample_stays_nested(self, small, large):
        bands = ['low', 'high', None, 'medium']
        rows = _banded('d1', [bands[i % 4] for i in range(9)]) + _banded('d2', [bands[(i * 3) % 4] for i in range(7)])
        assert sample_evenly(rows, small) == sample_evenly(rows, large)[:small]

    def test_a_full_sample_is_every_row_once(self):
        rows = _banded('d1', ['low', 'high', None]) + _banded('d2', ['medium', 'low'])
        assert sorted(row['n'] for row in sample_evenly(rows, 10)) == sorted(row['n'] for row in rows)


class TestTheChannelPoolCarriesTheBand:
    """G229: ``gsi5-by-channel`` does not project ``usefulness``, so a channel pool reads each row's band from the
    table by its key; a channel-filtered sample then breaks its ties like the day walk's."""

    @staticmethod
    def _emailed(table_name: str, bands: dict[int, str | None]) -> Any:
        """A fresh table holding one email review per ``n`` (a multiple of 5: ``_review``'s email rows), each with
        its band (None: unrated). Its own name: a nested ``mock_aws`` shares the module fixture's backend, which
        holds ``feedback`` already."""
        table = _feedback_table(table_name)
        for n, band in bands.items():
            table.put_item(Item={**_review(n, 0), **({'usefulness': band} if band else {})})
        return table

    def test_each_rows_stored_band_reaches_the_pool_and_an_unrated_one_stays_unrated(self):
        with mock_aws():
            table = self._emailed('channel-bands', {0: 'high', 5: 'low', 10: None})
            pool = read_channel_pool(table, 'email', walk_day(0), admit=lambda _row: True, budget=WalkBudget(),
                                     scope=None)
        assert pool is not None
        assert {row['feedback_id']: row.get('usefulness') for row in pool.rows} == {
            'r0-00000': 'high', 'r0-00005': 'low', 'r0-00010': None}

    def test_a_pool_past_the_band_cap_keeps_no_band_at_all(self, monkeypatch):
        monkeypatch.setattr(feedback_sampling, 'CHANNEL_BAND_MAX_ROWS', 1)
        with mock_aws():
            table = self._emailed('channel-bands-capped', {0: 'high', 5: 'low'})
            pool = read_channel_pool(table, 'email', walk_day(0), admit=lambda _row: True, budget=WalkBudget(),
                                     scope=None)
        assert pool is not None
        assert [row.get('usefulness') for row in pool.rows] == [None, None]


class TestPagesTileOneSample:
    """query_feedback_by_date(offset, limit): pages are disjoint slices of ONE even sample."""

    def test_consecutive_pages_never_overlap_or_skip(self, table):
        pages = [query_feedback_by_date(table, days=7, limit=40, offset=offset, workspace=None)
                 for offset in (0, 40, 80)]
        ids = [[item['feedback_id'] for item in page] for page in pages]
        assert [len(page) for page in ids] == [40, 40, 40]
        assert len({fid for page in ids for fid in page}) == 120
        assert [fid for page in ids for fid in page] == [
            item['feedback_id'] for item in query_feedback_by_date(table, days=7, limit=120, workspace=None)]

    def test_every_page_spans_the_window(self, table):
        for offset in (0, 60):
            assert len(_days(query_feedback_by_date(table, days=7, limit=60, offset=offset,
                                                    workspace=None))) == OLDER_DAYS + 1


class TestSpreadOrder:
    @pytest.mark.parametrize('count', [0, 1, 2, 3, 5, 8, 13, 100, 872])
    def test_is_a_permutation(self, count):
        assert sorted(spread_order(count)) == list(range(count))

    @pytest.mark.parametrize(('count', 'prefix'), [(872, 500), (872, 100), (100, 10), (13, 4)])
    def test_every_prefix_reaches_both_ends_and_every_quarter(self, count, prefix):
        head = spread_order(count)[:prefix]
        quarters = {position * 4 // count for position in head}
        assert quarters == {0, 1, 2, 3}


class TestInputFeedbackIds:
    def test_the_first_used_items_in_prompt_order(self):
        items = [{'feedback_id': 'b'}, {'feedback_id': 'a'}, {'feedback_id': 'c'}]
        assert input_feedback_ids(items, 2) == ['b', 'a']
        assert input_feedback_ids(items) == ['b', 'a', 'c']
        assert input_feedback_ids(items, -1) == []

    def test_items_without_an_id_are_skipped_and_the_list_is_capped(self):
        items = [{}, {'feedback_id': ''}, {'feedback_id': 7}] + [{'feedback_id': f'f{n}'} for n in range(600)]
        ids = input_feedback_ids(items)
        assert len(ids) == MAX_INPUT_FEEDBACK_IDS == 500
        assert ids[0] == 'f0'


class TestFetchFull:
    def test_no_keys_reads_nothing(self):
        stub = MagicMock()
        assert fetch_full(stub, [{'feedback_id': 'x'}]) == []
        stub.meta.client.batch_get_item.assert_not_called()

    def test_vanished_rows_are_dropped_and_order_is_kept(self, table):
        rows = [{'pk': 'SOURCE#web', 'sk': 'FEEDBACK#r1-00002'}, {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#gone'},
                {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#r0-00001'}]
        assert [i['feedback_id'] for i in fetch_full(table, rows)] == ['r1-00002', 'r0-00001']

    def test_keys_left_unprocessed_fail_closed(self, monkeypatch):
        monkeypatch.setattr('shared.batch_get.time.sleep', lambda _seconds: None)
        stub = MagicMock()
        stub.name = 'feedback'
        stub.meta.client.batch_get_item.return_value = {
            'Responses': {}, 'UnprocessedKeys': {'feedback': {'Keys': [{'pk': 'a', 'sk': 'b'}]}}}
        with pytest.raises(SampleFetchFailed):
            fetch_full(stub, [{'pk': 'a', 'sk': 'b'}])


class TestTheProbeIsBounded:
    """`feedback_context_exists` runs on a synchronous REST call: bounded, and 'unfinished' means 'may match'."""

    def test_a_read_it_could_not_finish_lets_the_job_decide(self, table, monkeypatch):
        monkeypatch.setattr('shared.feedback.PROBE_MAX_ROWS', 10)
        # Nothing in the window carries this tag, so only an unfinished read can answer True.
        assert feedback_context_exists(table, {'days': 7, 'tag': 'vip'}, workspace=None) is True

    def test_a_finished_read_with_no_match_is_no(self, table, monkeypatch):
        _finish_reads_regardless_of_load(monkeypatch)
        assert feedback_context_exists(table, {'days': 7, 'tag': 'vip'}, workspace=None) is False


class TestTheSampleIsRecheckedOnTheFullItems:
    def test_a_review_recategorised_between_the_reads_is_dropped(self, table, monkeypatch):
        """Pool rows are admitted on the projected read; the full item must still match."""
        from shared import feedback

        real = feedback.fetch_full

        def moved(tbl, rows):
            items = real(tbl, rows)
            return [{**item, 'category': 'billing'} if i == 0 else item for i, item in enumerate(items)]

        monkeypatch.setattr(feedback, 'fetch_full', moved)
        items = get_feedback_context(table, {'days': 7, 'categories': ['delivery']}, limit=20, workspace=None)
        assert items
        assert {i['category'] for i in items} == {'delivery'}
        assert len(items) == 19


class TestInputFeedbackFields:
    def test_the_field_holds_the_ids_capped(self):
        assert input_feedback_fields(['a', 'b']) == {'input_feedback_ids': ['a', 'b']}
        assert len(input_feedback_fields([f'f{n}' for n in range(600)])['input_feedback_ids']) == 500

    def test_no_ids_is_no_field(self):
        assert input_feedback_fields([]) == {}


class TestReceivedInputFeedbackIds:
    def test_a_list_of_ids_is_kept_capped(self):
        assert received_input_feedback_ids(['b', 'a']) == ['b', 'a']
        assert len(received_input_feedback_ids([f'f{n}' for n in range(600)]) or []) == 500

    @pytest.mark.parametrize('value', [None, 'a', ['a', 3], ['a', ''], {'a': 1}])
    def test_anything_else_reads_as_not_reported(self, value):
        assert received_input_feedback_ids(value) is None

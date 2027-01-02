"""A category reprocess's old/new comparison (8.00.00, G135; shared/reprocess_changes.py, recorded by
jobs/category_reprocess/handler.py ``keep_then_update``): labels kept before and after, a review's words never copied,
bookkeeping left out, bounded, stored beside the job in its own scope, and recorded only once an update landed."""
from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from jobs.category_reprocess import handler
from jobs.category_reprocess.test.test_handler import feedback_item
from shared import reprocess_changes as changes
from shared.test.moto_tables import moto_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BEFORE = {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1', 'source_platform': 'web',
          'category': 'delivery', 'sentiment_score': Decimal('-0.4'), 'normalized_text': 'The parcel came late',
          'direct_customer_quote': 'came late', 'dimensions': {'plan': 'free'}}


@pytest.fixture
def table() -> Iterator[Any]:
    yield from moto_pk_sk_table('aggregates')


def test_labels_are_kept_before_and_after_and_a_reviews_words_are_only_named():
    change = changes.item_change(BEFORE, {
        'category': 'pricing', 'normalized_text': 'The parcel came very late', 'direct_customer_quote': None,
        'dimensions': {'plan': 'pro'}, 'gsi2pk': 'CATEGORY#pricing', 'category_reprocessed_at': 'now',
        'sentiment_score': 0.2, 'llm_metadata': {'model': 'x'}})
    assert change == {'feedback_id': 'f1', 'source_platform': 'web', 'fields': [
        {'field': 'category', 'values_kept': True, 'before': 'delivery', 'after': 'pricing'},
        {'field': 'dimensions', 'values_kept': True, 'before': {'plan': 'free'}, 'after': {'plan': 'pro'}},
        {'field': 'direct_customer_quote', 'values_kept': False},
        {'field': 'normalized_text', 'values_kept': False},
        {'field': 'sentiment_score', 'values_kept': True, 'before': Decimal('-0.4'), 'after': Decimal('0.2')},
    ]}
    assert 'The parcel' not in repr(change)


def test_nothing_changed_is_no_entry():
    assert changes.item_change(BEFORE, {'category': 'delivery', 'gsi2pk': 'CATEGORY#delivery'}) is None


def test_a_kept_value_is_bounded():
    change = changes.item_change(BEFORE, {'category': 'x' * 500, 'dimensions': {f'k{n:02d}': 'v' for n in range(30)}})
    assert change is not None
    fields = {entry['field']: entry for entry in change['fields']}
    assert len(fields['category']['after']) == changes.MAX_VALUE_CHARS
    assert len(fields['dimensions']['after']) == changes.MAX_MAP_ENTRIES


def test_the_log_lists_the_first_items_counts_every_one_and_is_stored_beside_the_job(table):
    log = changes.ChangeLog('rp_000000000001')
    with patch.object(changes, 'MAX_ITEMS', 2):
        for n in range(3):
            log.add({**BEFORE, 'feedback_id': f'f{n}'}, {'category': 'pricing'})
    assert (len(log.entries), log.total) == (2, 3)
    log.flush(table)
    row = table.get_item(Key={'pk': 'JOB#category_reprocess', 'sk': 'CHANGES#rp_000000000001'})['Item']
    assert (row['total'], len(row['entries'])) == (3, 2)
    view = changes.changes_view(table, 'rp_000000000001')
    assert view['truncated'] is True
    assert view['total'] == 3


def _widest(n: int) -> tuple[dict[str, Any], dict[str, Any]]:
    """A review whose every kept label is as long as kept, before and after: one entry of several KB."""
    long = {name: f'{name}-{n}-' + 'x' * changes.MAX_VALUE_CHARS for name in changes.VALUE_FIELDS}
    dims = {f'{"k" * 100}{k:02d}': 'v' * changes.MAX_VALUE_CHARS for k in range(changes.MAX_MAP_ENTRIES)}
    before = {**BEFORE, 'feedback_id': f'f{n}', **long, 'dimensions': dims, 'dimension_sources': dims}
    changed_dims = dict.fromkeys(dims, 'w' * changes.MAX_VALUE_CHARS)
    after = {**{name: f'{value}!' for name, value in long.items()}, 'dimensions': changed_dims,
             'dimension_sources': changed_dims}
    return before, after


def test_the_listing_stops_at_its_size_bound_and_still_counts_every_review(table):
    """8.00.00 review (metrics-feedback-07): 200 entries of long labels and full dimensions maps could pass the 400 KB
    item limit, and the checkpoint's UpdateItem would stop the job. The listing stops at MAX_ENTRIES_BYTES."""
    log = changes.ChangeLog('rp_000000000001')
    for n in range(changes.MAX_ITEMS):
        log.add(*_widest(n))
    assert log.total == changes.MAX_ITEMS
    assert 0 < len(log.entries) < changes.MAX_ITEMS
    assert log.size <= changes.MAX_ENTRIES_BYTES
    log.flush(table)
    view = changes.changes_view(table, 'rp_000000000001')
    assert (view['truncated'], view['total'], len(view['items'])) == (True, changes.MAX_ITEMS, len(log.entries))
    assert changes.load(table, 'rp_000000000001').size == log.size  # a hand-over goes on from the same size


def test_a_flush_with_nothing_new_writes_nothing():
    table = MagicMock()
    log = changes.ChangeLog('rp_000000000001')
    log.flush(table)
    log.add(BEFORE, {'category': 'delivery'})  # unchanged: no entry
    log.flush(table)
    table.update_item.assert_not_called()


def test_a_workspaces_comparison_is_in_its_own_partition_and_names_it(table):
    scope = WorkspaceScope(WS)
    log = changes.ChangeLog('rp_000000000002', scope)
    log.add({**BEFORE, 'pk': f'WS#{WS}#SOURCE#web'}, {'category': 'pricing'})
    log.flush(table)
    row = table.get_item(Key={'pk': f'WS#{WS}#JOB#category_reprocess', 'sk': 'CHANGES#rp_000000000002'})['Item']
    assert row['workspace_id'] == WS
    assert changes.load(table, 'rp_000000000002').entries == []  # the deployment's scope holds none
    resumed = changes.load(table, 'rp_000000000002', scope)
    assert (resumed.total, resumed.entries[0]['feedback_id']) == (1, 'f1')


class TestTheWorkerRecordsOnlyWhatLanded:
    @pytest.mark.usefixtures('converse_mock', 'invoke_mock')
    def test_a_processed_job_keeps_what_it_changed_beside_itself(self, tables, start_job, worker_context):
        tables['feedback'].put_item(Item=feedback_item('a', subcategory='invoice'))
        # Its category stays: only its usefulness band (none stored yet) is written, and listed.
        tables['feedback'].put_item(Item=feedback_item('b', category='shipping', subcategory='late'))
        job = start_job()
        assert handler.run_job({'job_id': job['sk']}, worker_context)['status'] == 'completed'
        view = changes.changes_view(tables['aggregates'], job['sk'])
        assert (view['total'], view['truncated']) == (2, False)
        entries = {entry['feedback_id']: entry for entry in view['items']}
        assert entries['a']['source_platform'] == 'web'
        fields = {field['field']: field for field in entries['a']['fields']}
        assert (fields['category']['before'], fields['category']['after']) == ('billing', 'shipping')
        assert (fields['subcategory']['before'], fields['subcategory']['after']) == ('invoice', 'late')
        assert 'gsi2pk' not in fields
        assert 'original_text' not in fields
        assert [field['field'] for field in entries['b']['fields']] == ['usefulness']

    def _keep_then_update(self, feedback: MagicMock, log: changes.ChangeLog) -> None:
        token = handler._CHANGES.set(log)
        try:
            with patch.object(handler.silver_provenance, 'keep_silver_version'):
                handler.keep_then_update(feedback, BEFORE, {'Key': {}}, {'category': 'pricing'}, {'kind': 'job'})
        finally:
            handler._CHANGES.reset(token)

    def test_a_landed_update_is_recorded(self):
        log = changes.ChangeLog('rp_000000000003')
        self._keep_then_update(MagicMock(), log)
        assert log.total == 1
        assert log.entries[0]['fields'][0]['after'] == 'pricing'

    def test_an_update_a_manual_edit_refused_is_not_recorded(self):
        feedback = MagicMock()
        feedback.update_item.side_effect = ClientError({'Error': {'Code': 'ConditionalCheckFailedException'}},
                                                       'UpdateItem')
        log = changes.ChangeLog('rp_000000000003')
        with pytest.raises(ClientError):
            self._keep_then_update(feedback, log)
        assert log.total == 0

    def test_a_comparison_that_cannot_be_written_never_fails_the_job(self):
        table = MagicMock()
        table.update_item.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'UpdateItem')
        log = changes.ChangeLog('rp_000000000004')
        log.add(BEFORE, {'category': 'pricing'})
        token = handler._CHANGES.set(log)
        try:
            with patch.object(handler.metrics, 'add_metric') as metric:
                handler.flush_changes(table)
        finally:
            handler._CHANGES.reset(token)
        metric.assert_called_once_with(name='ReprocessChangesNotKept', unit='Count', value=1)


def test_a_hand_over_writes_the_comparison_before_the_next_invocation_starts():
    """8.00.00 review (metrics-feedback-02): the next invocation loads the comparison as stored and rewrites it whole,
    so this invocation's entries are flushed before the checkpoint and the hand-over, never after them."""
    order: list[str] = []
    with patch.object(handler, 'flush_changes', lambda _table: order.append('flush')), \
            patch.object(handler.jobs, 'checkpoint', lambda *_args, **_kwargs: order.append('checkpoint') or {}), \
            patch.object(handler, '_hand_over', lambda *_args, **_kwargs: order.append('hand_over')):
        answer = handler._checkpoint_and_hand_over(MagicMock(), MagicMock(), 'rp_1', {'updated': 1}, {'at': 1}, 0, 't')
    assert answer['status'] == 'continued'
    assert order == ['flush', 'checkpoint', 'hand_over']

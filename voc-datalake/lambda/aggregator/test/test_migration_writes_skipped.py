"""The aggregator skips the migration's own writes (shared/migration_writes.py; docs/multi-workspace.md, "Counts,
digests and checkpoints"): counted, no counter moved, on the one-record path and out of a coalesced run; an
application's write next to them is counted as ever."""
from __future__ import annotations

from unittest.mock import patch

import boto3
import pytest

from aggregator import handler
from aggregator.test.aggregator_fixtures import moto_aggregates_with_dedupe
from aggregator.test.test_removal_run import _item, _raw, _rows
from aggregator.test.test_workspace_records import _apply
from shared.test.moto_tables import create_pk_sk_table

MARK = '2026-12-05T00:00:00+00:00'


DEDUPE = 'agg-migration-dedupe'
DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


@pytest.fixture
def aggregates():
    """voc-aggregates, and the dedupe table that lets INSERTs join a coalesced run (production sets it)."""
    yield from moto_aggregates_with_dedupe('agg-migration', DEDUPE)


def _copied(n: int) -> dict:
    return {**_item(n), 'migrated_at': MARK, 'migrated_from': f'SOURCE#src{n % 3}'}


def test_a_copied_insert_moves_no_counter_on_the_one_record_path(aggregates):
    response, names = _apply(aggregates, [_raw('INSERT', 1, new=_copied(1))], coalesce=False)
    assert response == {'results': [{'status': 'skipped', 'reason': "the migration's own write"}]}
    assert _rows(aggregates) == []
    assert names == [handler.MIGRATION_WRITE_METRIC]


def test_copied_inserts_never_join_a_coalesced_run_and_the_applications_still_count(aggregates):
    """With the dedupe table (production's), consecutive INSERTs coalesce into one transaction: copies between and
    around the application's inserts stay out of it, each skipped alone."""
    records = [_raw('INSERT', 1, new=_copied(1)), _raw('INSERT', 2, new=_item(2)), _raw('INSERT', 3, new=_item(3)),
               _raw('INSERT', 4, new=_copied(4))]
    sent: list = []
    response, names = _apply(aggregates, records, dedupe=DEDUPE, sent=sent)
    assert response == {'batchItemFailures': []}
    assert names.count(handler.MIGRATION_WRITE_METRIC) == 2
    assert sent, 'the two application inserts formed a coalesced run'
    claims = {put['Put']['Item']['id'] for items in sent for put in items
              if 'Put' in put and put['Put']['TableName'] == DEDUPE}
    assert claims == {'aggregator#stream#evt-2', 'aggregator#stream#evt-3'}  # no copied record in the joint write
    alone = create_pk_sk_table('agg-alone', boto3.resource('dynamodb', region_name='us-east-1'))
    _apply(alone, [_raw('INSERT', 12, new=_item(2)), _raw('INSERT', 13, new=_item(3))], dedupe=DEDUPE)  # fresh ids
    assert _rows(aggregates) == _rows(alone)  # only the application's items reached the counters


def test_a_copy_under_defaults_keys_is_skipped_before_any_status_read(aggregates):
    """The copy lands under ``WS#{default}#…`` while default is ``migrating``: skipped as the migration's own write,
    never read for its workspace's status nor counted as an inactive workspace's record."""
    copied = {**_copied(7), 'pk': f'WS#{DEFAULT}#SOURCE#src1', 'gsi1pk': f"WS#{DEFAULT}#DATE#{_item(7)['date']}"}
    with patch.object(handler, 'workspace_active', side_effect=AssertionError('the status was read')):
        response, names = _apply(aggregates, [_raw('INSERT', 7, new=copied)], coalesce=False)
        coalesced, run_names = _apply(aggregates, [_raw('INSERT', 8, new=copied), _raw('INSERT', 9, new=copied)],
                                      dedupe=DEDUPE)
    assert response == {'results': [{'status': 'skipped', 'reason': "the migration's own write"}]}
    assert names == [handler.MIGRATION_WRITE_METRIC]
    assert coalesced == {'batchItemFailures': []}
    assert run_names == [handler.MIGRATION_WRITE_METRIC] * 2


def test_the_deltas_rewrite_moves_nothing_and_an_edit_of_a_copy_rebuckets(aggregates):
    rewrite = _raw('MODIFY', 4, new={**_copied(4), 'migrated_at': '2026-12-05T02:00:00+00:00'}, old=_copied(4))
    response, names = _apply(aggregates, [rewrite], coalesce=False)
    assert response['results'] == [{'status': 'skipped', 'reason': "the migration's own write"}]
    assert names == [handler.MIGRATION_WRITE_METRIC]
    edit = _raw('MODIFY', 5, new={**_copied(5), 'category': 'pricing'}, old=_copied(5))
    response, names = _apply(aggregates, [edit], coalesce=False)
    assert response == {'results': [{'status': 'success'}]}  # an edit by anyone else is handled as ever
    assert handler.MIGRATION_WRITE_METRIC not in names


def test_a_removal_of_a_copy_is_never_skipped(aggregates):
    response, names = _apply(aggregates, [_raw('REMOVE', 6, old=_copied(6))], coalesce=False)
    assert response == {'results': [{'status': 'success'}]}
    assert handler.MIGRATION_WRITE_METRIC not in names
    assert handler.REVERSED_METRIC in names

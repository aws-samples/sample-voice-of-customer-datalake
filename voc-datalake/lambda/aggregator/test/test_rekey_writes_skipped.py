"""The aggregator skips the feedback re-key's own writes (8.00.00, G22/G23; shared/feedback_rekey.py, scripts/retention/
rekey_feedback.py): the copy's insert, the original's change and a later removal of the original move no counter, on
the one-record path and out of a coalesced run, so no review is counted twice; the copy's own later edit and removal
are counted as any item's."""
from __future__ import annotations

import pytest

from aggregator import handler
from aggregator.test.aggregator_fixtures import moto_aggregates_with_dedupe
from aggregator.test.test_removal_run import _item, _raw, _rows
from aggregator.test.test_workspace_records import _apply
from shared.feedback_rekey import REKEY_OF, REKEYED_AT, REKEYED_TO

DEDUPE = 'agg-rekey-dedupe'
AT = '2026-12-29T00:00:00+00:00'
SKIPPED = {'status': 'skipped', 'reason': "the feedback re-key's own write"}


@pytest.fixture
def aggregates():
    yield from moto_aggregates_with_dedupe('agg-rekey', DEDUPE)


def _copy(n: int) -> dict:
    item = _item(n)
    return {**item, 'pk': f"SOURCE#{item.get('source_platform', 'src')}#copy",
            REKEY_OF: {'pk': item['pk'], 'sk': item['sk']}, REKEYED_AT: AT}


def _moved(n: int) -> dict:
    item = {name: value for name, value in _item(n).items() if not name.startswith('gsi')}
    return {**item, REKEYED_TO: {'pk': _copy(n)['pk'], 'sk': item['sk']}, REKEYED_AT: AT}


def test_the_copy_scripts_two_writes_move_no_counter(aggregates):
    records = [_raw('INSERT', 1, new=_copy(1)), _raw('MODIFY', 2, new=_moved(1), old=_item(1))]
    response, names = _apply(aggregates, records, coalesce=False)
    assert response == {'results': [SKIPPED, SKIPPED]}
    assert _rows(aggregates) == []
    assert names == [handler.REKEY_WRITE_METRIC] * 2


def test_copies_never_join_a_coalesced_run(aggregates):
    response, names = _apply(aggregates, [_raw('INSERT', 3, new=_copy(3)), _raw('INSERT', 4, new=_copy(4))],
                             dedupe=DEDUPE)
    assert response == {'batchItemFailures': []}
    assert names == [handler.REKEY_WRITE_METRIC] * 2
    assert _rows(aggregates) == []


def test_removing_a_moved_original_moves_nothing_and_removing_its_copy_is_counted(aggregates):
    _apply(aggregates, [_raw('INSERT', 5, new=_item(5))], coalesce=False)  # the original, counted once
    counted = _rows(aggregates)
    response, names = _apply(aggregates, [_raw('REMOVE', 6, old=_moved(5))], coalesce=False)
    assert response == {'results': [SKIPPED]}
    assert _rows(aggregates) == counted
    response, names = _apply(aggregates, [_raw('REMOVE', 7, old=_copy(5))], coalesce=False)
    assert response == {'results': [{'status': 'success'}]}
    assert handler.REVERSED_METRIC in names


def test_an_edit_of_a_copy_rebuckets_as_any_items(aggregates):
    edit = _raw('MODIFY', 8, new={**_copy(8), 'category': 'pricing'}, old=_copy(8))
    response, names = _apply(aggregates, [edit], coalesce=False)
    assert response == {'results': [{'status': 'success'}]}
    assert handler.REKEY_WRITE_METRIC not in names

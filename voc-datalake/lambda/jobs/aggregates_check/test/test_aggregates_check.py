"""voc-aggregates-check, the daily aggregates reconciliation (8.00.00, G134; jobs/aggregates_check/handler.py) on moto:
it recounts yesterday per scope from the day's stored items, writes one result row per scope and the
AggregatesMismatch metric, and never rewrites a counter; a mismatch names its repair; the deployment's scope is left
under the migration's freeze; it hands the rest of a day over before its time runs out, bounded and resumable."""
from __future__ import annotations

import json
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from jobs.aggregates_check import handler
from jobs.aggregates_check.handler import Check, CheckIncomplete, handle_event
from jobs.aggregates_check.test.conftest import ACME, BIRCH, DAY, GONE, NOW, counted, counter_rows, item
from shared import aggregates_check
from shared.migration_freeze import FREEZE_KEY

_RESULT_PARTITIONS = {'AGGREGATES_CHECK', f'WS#{ACME}#AGGREGATES_CHECK', f'WS#{BIRCH}#AGGREGATES_CHECK'}


def _check(world: dict[str, Any], **overrides: Any) -> Check:
    return Check(feedback=world['feedback'], aggregates=world['aggregates'], workspaces=world['workspaces'],
                 now=lambda: NOW, **overrides)


def _results(world: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row['pk']: row for row in world['aggregates'].scan()['Items'] if row['pk'].endswith('AGGREGATES_CHECK')}


def _metric_lines(capsys: pytest.CaptureFixture[str]) -> list[int]:
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith('{"_aws"')]
    return [line['AggregatesMismatch'] for line in lines if 'AggregatesMismatch' in line]


def test_counters_that_hold_their_items_match_in_every_active_scope_and_nothing_else_is_written(world, capsys):
    before = counter_rows(world['aggregates'])
    assert handle_event({'mode': 'scheduled'}, _check(world)) == {
        'day': DAY, 'handed_over': False, 'checked': 3, 'skipped': 0, 'mismatched_rows': 0, 'mismatched_scopes': 0}
    results = _results(world)
    assert set(results) == _RESULT_PARTITIONS  # the deleting workspace is not checked
    assert {row['status'] for row in results.values()} == {'match'}
    assert {row['sk'] for row in results.values()} == {DAY}
    assert results[f'WS#{ACME}#AGGREGATES_CHECK']['items'] == 2
    assert all('ttl' in row and 'mismatches' not in row for row in results.values())
    assert counter_rows(world['aggregates']) == before  # it rewrote no counter
    assert _metric_lines(capsys) == [0]


def test_a_drifted_counter_is_a_mismatch_of_its_own_scope_with_both_numbers_and_the_repair(world, capsys):
    aggregates = world['aggregates']
    aggregates.update_item(Key={'pk': f'WS#{ACME}#METRIC#daily_total', 'sk': DAY},
                           UpdateExpression='SET #c = :c', ExpressionAttributeNames={'#c': 'count'},
                           ExpressionAttributeValues={':c': 5})
    aggregates.delete_item(Key={'pk': f'WS#{ACME}#METRIC#urgent', 'sk': DAY})
    before = counter_rows(aggregates)
    outcome = handle_event({}, _check(world))
    assert (outcome['mismatched_rows'], outcome['mismatched_scopes']) == (2, 1)
    acme = _results(world)[f'WS#{ACME}#AGGREGATES_CHECK']
    assert acme['status'] == 'mismatch'
    assert {(entry['pk'], entry['field'], entry['stored'], entry['expected']) for entry in acme['mismatches']} == {
        ('METRIC#daily_total', 'count', Decimal(5), Decimal(2)), ('METRIC#urgent', 'count', Decimal(0), Decimal(1))}
    assert f'--from {DAY} --to {DAY} --workspace {ACME}' in acme['repair']
    assert 'replay_stream_failures.py' in acme['repair']
    assert _results(world)['AGGREGATES_CHECK']['status'] == 'match'
    assert _results(world)[f'WS#{BIRCH}#AGGREGATES_CHECK']['status'] == 'match'
    assert counter_rows(aggregates) == before  # never rewrites the drifted rows
    assert _metric_lines(capsys) == [2]


def test_a_missing_per_source_subcategory_counter_is_a_mismatch(world):
    """(8.00.00, the owner's decision of 2026-12-27) The recount writes and compares the subcategory per source too:
    a review with a subcategory whose per-source row the aggregator lost is named, with both numbers."""
    aggregates = world['aggregates']
    extra = item(BIRCH, 7, subcategory='late')
    world['feedback'].put_item(Item=extra)
    for pk, sk in [key for key in counter_rows(aggregates) if key[0].startswith(f'WS#{BIRCH}#')]:
        aggregates.delete_item(Key={'pk': pk, 'sk': sk})
    counted(aggregates, [*world['stored'][BIRCH], extra], BIRCH)
    row = {'pk': f'WS#{BIRCH}#METRIC#daily_source_subcategory#web#delivery#late', 'sk': DAY}
    assert aggregates.get_item(Key=row)['Item']['count'] == 1   # the recount (the rebuild's own) writes the family
    aggregates.delete_item(Key=row)
    assert handle_event({}, _check(world))['mismatched_rows'] == 1
    birch = _results(world)[f'WS#{BIRCH}#AGGREGATES_CHECK']
    assert {(entry['pk'], entry['field'], entry['stored'], entry['expected']) for entry in birch['mismatches']} == {
        ('METRIC#daily_source_subcategory#web#delivery#late', 'count', Decimal(0), Decimal(1))}


def test_an_item_processed_within_the_settle_window_leaves_its_scope_unsettled(world):
    recent = item(BIRCH, 6, processed_at='2026-12-10T04:00:00+00:00')
    world['feedback'].put_item(Item=recent)
    handle_event({}, _check(world))
    assert _results(world)[f'WS#{BIRCH}#AGGREGATES_CHECK']['status'] == 'unsettled'
    assert 'mismatches' not in _results(world)[f'WS#{BIRCH}#AGGREGATES_CHECK']


def test_a_day_past_the_bound_is_too_large_and_not_compared(world):
    with patch.object(aggregates_check, 'MAX_DAY_ITEMS', 1):  # the module the handler reads it from (``results``)
        handle_event({}, _check(world))
    assert _results(world)[f'WS#{ACME}#AGGREGATES_CHECK']['status'] == 'too_large'
    assert _results(world)[f'WS#{BIRCH}#AGGREGATES_CHECK']['status'] == 'match'


def test_under_the_freeze_the_deployments_counters_are_not_checked(world):
    world['workspaces'].put_item(Item=dict(FREEZE_KEY))
    handle_event({}, _check(world))
    assert set(_results(world)) == {f'WS#{ACME}#AGGREGATES_CHECK', f'WS#{BIRCH}#AGGREGATES_CHECK'}


def test_out_of_time_it_hands_the_day_over_and_the_next_invocation_skips_what_is_done(world):
    clock = iter([0.0, 0.0, 0.0, 1_000.0, 1_000.0])
    hand_over = MagicMock()
    outcome = handle_event({}, _check(world, remaining=lambda: 300.0, monotonic=lambda: next(clock),
                                      hand_over=hand_over))
    assert outcome['handed_over'] is True
    assert outcome['checked'] == 2
    hand_over.assert_called_once_with({'mode': 'continue', 'day': DAY, 'generation': 1})
    assert set(_results(world)) == {'AGGREGATES_CHECK', f'WS#{ACME}#AGGREGATES_CHECK'}
    resumed = handle_event({'mode': 'continue', 'day': DAY, 'generation': 1}, _check(world))
    assert (resumed['checked'], resumed['skipped']) == (1, 2)
    assert set(_results(world)) == _RESULT_PARTITIONS


def test_past_its_last_hand_over_it_stops_without_another(world):
    hand_over = MagicMock()
    handle_event({'generation': handler.MAX_GENERATIONS}, _check(world, remaining=lambda: 0.0, hand_over=hand_over))
    hand_over.assert_not_called()


def test_a_scope_whose_reads_fail_is_named_once_the_others_are_written(world):
    real = handler.day_items
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'Query')

    def failing(feedback, scope, day, limit):
        if scope is not None and scope.ws == BIRCH:
            raise error
        return real(feedback, scope, day, limit)

    with patch.object(handler, 'day_items', side_effect=failing), pytest.raises(CheckIncomplete) as failed:
        handle_event({}, _check(world))
    assert failed.value.scopes == {BIRCH: 'ProvisionedThroughputExceededException'}
    assert set(_results(world)) == {'AGGREGATES_CHECK', f'WS#{ACME}#AGGREGATES_CHECK'}


@pytest.mark.parametrize(('event', 'day'), [
    ({}, DAY), ({'day': '2026-12-01'}, '2026-12-01'), ({'day': '2026-12-10'}, DAY), ({'day': '2026-12-1'}, DAY),
    ({'day': 20261201}, DAY),
], ids=['yesterday', 'a-past-day', 'today-is-not-over', 'not-iso', 'not-text'])
def test_the_day_is_yesterday_unless_the_event_names_a_past_one(event, day):
    assert handler._day(event, NOW) == day


def test_the_deleting_workspace_is_never_read(world):
    with patch.object(handler, 'day_items', wraps=handler.day_items) as reads:
        handle_event({}, _check(world))
    assert GONE not in {call.args[1].ws for call in reads.call_args_list if call.args[1] is not None}

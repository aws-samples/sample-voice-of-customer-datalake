"""A `sentiment_score` stored as numeric TEXT aggregates as the number it spells (from a user's report and patch).

A processor result answered from the Powertools idempotency store was serialised to JSON, which writes a Decimal as a
string. When that replay creates the feedback row (the same rows imported again into the same source and dataset after
they were erased, within the store's hour), the row holds `sentiment_score` as S. The arrival transaction's average
item then carried that string as `:val` in `SET #sum = if_not_exists(#sum, :zero) + :val`, and DynamoDB refused the
whole TransactWriteItems ("Incorrect operand type for operator or function; operator or function: +, operand type:
S"). Every such record failed, so nothing was counted; the coalesced run's `_summable_score` sent it to `_apply_alone`,
which failed the same way.

The processor no longer stores a replayed result as text (processor/test/test_replayed_result_types.py); this keeps
the rows already stored so counting, and reversing. Against moto: test_reversal_claims.py's aggregates table and
the idempotency table the dedupe claims live in. moto names the left operand's type (N) where DynamoDB names S, so the tests assert outcomes.
"""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
from unittest.mock import patch

import pytest
from aws_lambda_powertools.utilities.batch import process_partial_response
from aws_lambda_powertools.utilities.data_classes.dynamo_db_stream_event import DynamoDBRecord

from aggregator.test import test_reversal_claims as claims
from aggregator.test.test_removal_run import _item, _raw

#: test_reversal_claims.py's fixture: moto's aggregates table and the dedupe claims' idempotency table.
world = claims.world
#: Every placeholder a `+` takes in the arrival transaction.
ARITHMETIC_PLACEHOLDERS = (':inc', ':zero', ':val', ':one')


@contextmanager
def _on(world):
    """test_reversal_claims.py's handler on its tables, with the aggregates table's NAME too (the transaction names it
    by string, the single writes by resource)."""
    with claims._on(world) as handler, patch.object(handler, 'AGGREGATES_TABLE', world[0].name):
        yield handler


def _row(aggregates, pk: str, sk: str) -> dict:
    return aggregates.get_item(Key={'pk': pk, 'sk': sk}).get('Item') or {}


# The shape a replayed processor result stored: the score is the JSON text of a Decimal.
REPLAYED = _item(1, sentiment_score='0.6')
DAY = REPLAYED['date']


def test_the_average_item_adds_a_number_not_the_text():
    """The exact transact item: `:val` of the METRIC#daily_sentiment_avg update is a Decimal, every `+` a number."""
    from aggregator import handler
    sent: list[list[dict]] = []

    def record(_dedupe_key, items):
        sent.append(items)
        return True

    with patch.object(handler, '_claimed_transaction', side_effect=record):
        assert handler.apply_arrival_once(REPLAYED, DAY, 'aggregator#evt-1') is True

    (items,) = sent
    average = [entry['Update'] for entry in items if entry['Update']['Key']['pk'] == handler.SENTIMENT_AVG_PK]
    assert len(average) == 1
    value = average[0]['ExpressionAttributeValues'][':val']
    assert isinstance(value, Decimal)
    assert value == Decimal('0.6')
    for entry in items:
        values = entry['Update']['ExpressionAttributeValues']
        for name in ARITHMETIC_PLACEHOLDERS:
            if name in values:
                where = (entry['Update']['Key'], name, values[name])
                assert isinstance(values[name], (int, Decimal)), where
                assert not isinstance(values[name], bool), where


def _outcome(call):
    """What `call` answers, or the name of what it raised: a refused transaction (moto's ClientError) or a batch
    whose every record failed (BatchProcessingError) becomes a value the test's own assert compares."""
    try:
        return call()
    except Exception as error:  # noqa: BLE001 - the refusal is the value under test
        return type(error).__name__


def test_a_text_score_insert_commits_its_transaction(world):
    """The real TransactWriteItems through `record_handler`: before the fix it was refused."""
    with _on(world) as handler:
        result = _outcome(lambda: handler.record_handler(DynamoDBRecord(_raw('INSERT', 1, new=REPLAYED))))
    assert result == {'status': 'success'}
    aggregates = world[0]
    average = _row(aggregates, 'METRIC#daily_sentiment_avg', DAY)
    assert (average['sum'], average['count']) == (Decimal('0.6'), 1)
    assert _row(aggregates, 'METRIC#daily_total', DAY)['count'] == 1


def test_a_run_of_text_score_inserts_fails_no_record(world):
    """The coalesced batch: before the fix every record failed ("All records failed processing")."""
    records = [_raw('INSERT', n, new=_item(n * 3 + 1, sentiment_score='0.6')) for n in range(3)]
    with _on(world) as handler:
        response = _outcome(lambda: process_partial_response(
            event={'Records': records}, record_handler=handler.record_handler, processor=handler.processor))
    assert response == {'batchItemFailures': []}
    aggregates = world[0]
    assert _row(aggregates, 'METRIC#daily_total', DAY)['count'] == 3
    average = _row(aggregates, 'METRIC#daily_sentiment_avg', DAY)
    assert (average['sum'], average['count']) == (Decimal('1.8'), 3)


def test_a_row_stored_with_a_text_score_reverses_as_it_arrived(world):
    """A row already stored with an S score: its arrival and its removal both count it as the number."""
    with _on(world) as handler:
        arrived = _outcome(lambda: handler.record_handler(DynamoDBRecord(_raw('INSERT', 1, new=REPLAYED))))
        removed = _outcome(lambda: handler.record_handler(DynamoDBRecord(_raw('REMOVE', 2, old=REPLAYED))))
    assert (arrived, removed) == ({'status': 'success'}, {'status': 'success'})
    average = _row(world[0], 'METRIC#daily_sentiment_avg', DAY)
    assert (average['sum'], average['count']) == (Decimal('0'), 0)


def test_a_modify_of_a_row_stored_with_a_text_score_moves_the_average_by_the_numbers(world):
    """A row stored with an S score, then edited to a numeric score: the MODIFY reverses the old score as its number and
    applies the new one, so the day's average holds only the new score."""
    edited = dict(REPLAYED, sentiment_score=Decimal('0.2'))
    with _on(world) as handler:
        arrived = _outcome(lambda: handler.record_handler(DynamoDBRecord(_raw('INSERT', 1, new=REPLAYED))))
        modified = _outcome(lambda: handler.record_handler(
            DynamoDBRecord(_raw('MODIFY', 2, old=REPLAYED, new=edited))))
    assert (arrived, modified) == ({'status': 'success'}, {'status': 'success'})
    average = _row(world[0], 'METRIC#daily_sentiment_avg', DAY)
    assert (average['sum'], average['count']) == (Decimal('0.2'), 1)


@pytest.mark.parametrize('score', ['n/a', 'NaN', 'Infinity', '-Infinity', '', '1E400', '-1E400', '1E200', '1E-400',
                                   '1E126', '0E-200', '0.1000000000000000000000000000000000000001', '1E-140'])
def test_text_no_n_could_hold_is_returned_unchanged(score):
    """Text that is no number a DynamoDB N could hold (non-numeric, non-finite, past N's range, or a value boto3 would
    refuse to send) keeps failing its own record, as the poison-record tests pin."""
    from aggregator import handler
    assert handler._image_score({'sentiment_score': score}) == score


@pytest.mark.parametrize(('score', 'expected'), [('0.6', Decimal('0.6')), (' -0.25 ', Decimal('-0.25')),
                                                 ('1', Decimal('1')), ('1E-1', Decimal('0.1')),
                                                 ('9E125', Decimal('9E125')), ('-1E-130', Decimal('-1E-130')),
                                                 ('9.9999999999999999999999999999999999999E+125',
                                                  Decimal('9.9999999999999999999999999999999999999E+125')),
                                                 ('0.000', Decimal('0'))])
def test_text_that_spells_a_number_an_n_can_hold_is_that_number(score, expected):
    """Every number a DynamoDB N can hold, its smallest and largest sizes included, is read as that number."""
    from aggregator import handler
    value = handler._image_score({'sentiment_score': score})
    assert isinstance(value, Decimal)
    assert value == expected

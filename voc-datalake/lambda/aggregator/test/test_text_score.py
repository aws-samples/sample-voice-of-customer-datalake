"""A `sentiment_score` stored as numeric TEXT aggregates as the number it spells.

A processor result answered from the Powertools idempotency store was serialised to
JSON, which writes a Decimal as a string. When that replay creates the feedback row (a
re-import of the same rows after they were erased, within the store's hour), the row
holds `sentiment_score` as S. The arrival transaction's average item then carried that
string as `:val` in `SET #sum = if_not_exists(#sum, :zero) + :val`, and DynamoDB
rejected the whole TransactWriteItems with "Incorrect operand type for operator or
function; operator or function: +". Every such record failed, so nothing was counted.

Against moto: an aggregates table and the idempotency table the dedupe claims live in.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
from unittest.mock import patch

import boto3
import pytest
from aws_lambda_powertools.utilities.batch import process_partial_response
from aws_lambda_powertools.utilities.data_classes.dynamo_db_stream_event import DynamoDBRecord
from moto import mock_aws

from aggregator.test.test_removal_run import _item, _raw
from shared.test.moto_tables import create_pk_sk_table

AGGREGATES = 'agg-text-score'
DEDUPE = 'dedupe-text-score'
ARITHMETIC_PLACEHOLDERS = (':inc', ':zero', ':val', ':one')


@pytest.fixture
def world() -> Iterator[tuple]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        aggregates = create_pk_sk_table(AGGREGATES, resource)
        resource.create_table(
            TableName=DEDUPE, KeySchema=[{'AttributeName': 'id', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'id', 'AttributeType': 'S'}], BillingMode='PAY_PER_REQUEST',
        )
        yield aggregates, resource.Table(DEDUPE)


@contextmanager
def _on(world):
    from aggregator import handler
    aggregates, dedupe = world
    # The transaction names the aggregates table by STRING, the single writes by resource.
    with patch.object(handler, 'aggregates_table', aggregates), \
            patch.object(handler, 'AGGREGATES_TABLE', AGGREGATES), \
            patch.object(handler, 'IDEMPOTENCY_TABLE', DEDUPE), \
            patch.object(handler, '_idempotency_table', return_value=dedupe):
        yield handler


def _row(aggregates, pk: str, sk: str) -> dict:
    return aggregates.get_item(Key={'pk': pk, 'sk': sk}).get('Item') or {}


# The shape a replayed processor result stores: the score is the JSON text of a Decimal.
REPLAYED = _item(1, sentiment_score='0.6')
DAY = REPLAYED['date']


def test_the_average_item_adds_a_number_not_the_text():
    """The exact transact item: `:val` of the METRIC#daily_sentiment_avg update is a Decimal."""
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


def test_a_text_score_insert_commits_its_transaction(world):
    """The real TransactWriteItems: before the fix moto raised the production ValidationException."""
    with _on(world) as handler:
        result = handler.record_handler(DynamoDBRecord(_raw('INSERT', 1, new=REPLAYED)))
    assert result == {'status': 'success'}
    aggregates = world[0]
    average = _row(aggregates, 'METRIC#daily_sentiment_avg', DAY)
    assert average['sum'] == Decimal('0.6')
    assert average['count'] == 1
    assert _row(aggregates, 'METRIC#daily_total', DAY)['count'] == 1


def test_a_run_of_text_score_inserts_fails_no_record(world):
    """The coalesced batch: before the fix every record failed ("All records failed processing")."""
    records = [_raw('INSERT', n, new=_item(n * 3 + 1, sentiment_score='0.6')) for n in range(3)]
    with _on(world) as handler:
        response = process_partial_response(event={'Records': records}, record_handler=handler.record_handler,
                                            processor=handler.processor)
    assert response == {'batchItemFailures': []}
    aggregates = world[0]
    assert _row(aggregates, 'METRIC#daily_total', DAY)['count'] == 3
    average = _row(aggregates, 'METRIC#daily_sentiment_avg', DAY)
    assert average['sum'] == Decimal('1.8')
    assert average['count'] == 3


@pytest.mark.parametrize('score', ['n/a', 'NaN', 'Infinity', ''])
def test_text_that_is_not_a_finite_number_is_returned_unchanged(score):
    """Non-numeric text keeps failing its own record, as the poison-record tests pin."""
    from aggregator import handler
    assert handler._image_score({'sentiment_score': score}) == score

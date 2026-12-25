"""A processor result answered from the idempotency store is stored with the same attribute types as its first copy
(from a user's report and patch).

Powertools saves an `idempotent_function`'s result with its JSON `Encoder`, which writes a Decimal as text. Without an
output serializer a replay (the same rows imported again into the same source and dataset within the store's hour,
after the first copies were erased) returned every number as a string, and `write_to_dynamodb` stored the item with
`sentiment_score`, `rating` and every other number as S; the aggregator then refused the item's whole arrival
transaction (aggregator/test/test_text_score.py). The processor's result now goes through a serializer that keeps each
Decimal a Decimal, at any depth, and nothing else changes type (`_RESULT_SERIALIZER`).

Since 7.604.00 the store holds the outcome, never the item (`_process_and_write`, idempotency's body, processes and
writes); these cases stand in a record a release before it stored, the item (or None), through `_process_and_write`:
what the serializer must still read back with its numbers' types, for the store's hour after that deploy.

Against moto: the idempotency table (Powertools' own layout, `id` its key) and a feedback table, the real store, the
real conditional put.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from decimal import Decimal
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from aws_lambda_powertools.utilities.idempotency import DynamoDBPersistenceLayer
from moto import mock_aws

from processor import handler
from shared.idempotency import get_idempotency_config
from shared.test.moto_tables import create_idempotency_table, create_pk_sk_table

IDEMPOTENCY = 'processor-replay-idempotency'
FEEDBACK = 'processor-replay-feedback'
KEY = 'csv:ds_row_1'

#: The item a first run builds: numbers at the top, in a nested map and in a list, beside text that only looks like a
#: number (which must stay text) and the other types a processed item carries.
FIRST_RUN: dict[str, Any] = {
    'pk': 'SOURCE#csv', 'sk': 'FEEDBACK#fb1', 'feedback_id': 'fb1', 'source_platform': 'csv',
    'sentiment_score': Decimal('0.6'), 'rating': Decimal('4'), 'ttl': Decimal('1797163200'),
    'llm_metadata': {'input_tokens': Decimal('512'), 'cost': Decimal('0.000125'), 'model': 'nova-pro'},
    'scores': [Decimal('-0.25'), Decimal('1')], 'source_id': '00123', 'text': 'Late again, 2 weeks.',
    'is_test': False, 'tags': ['delivery'],
}


@pytest.fixture
def stores() -> Iterator[tuple[Any, Any, Any]]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        create_idempotency_table(IDEMPOTENCY, resource.meta.client)
        feedback = create_pk_sk_table(FEEDBACK, resource)
        # The real store, its local cache off, so the replay is read back from DynamoDB as a cold process reads it.
        # Its region is the tables' own: another test package's conftest may have moved AWS_DEFAULT_REGION.
        layer = DynamoDBPersistenceLayer(table_name=IDEMPOTENCY, boto3_session=boto3.session.Session(region_name='us-east-1'))
        config = get_idempotency_config(use_local_cache=False)
        yield layer, config, feedback


def _run(layer: Any, config: Any) -> dict | None:
    return handler._process_feedback_idempotent(raw_record={'id': 'ds_row_1', 'source_platform': 'csv'},
                                                idempotency_key=KEY, persistence_store=layer, config=config)


def _types(value: object) -> object:
    """Each value's Python type name, at any depth (the shape DynamoDB's types follow)."""
    if isinstance(value, dict):
        return {key: _types(inner) for key, inner in value.items()}
    if isinstance(value, list):
        return [_types(inner) for inner in value]
    return type(value).__name__


def _attribute_types(client: Any, key: dict) -> dict:
    """The item's DynamoDB attribute types, as the table holds them (N, S, BOOL, M, L)."""
    item = client.get_item(TableName=FEEDBACK, Key={name: {'S': value} for name, value in key.items()})['Item']

    def of(attribute: dict) -> object:
        (kind, inner), = attribute.items()
        if kind == 'M':
            return {name: of(value) for name, value in inner.items()}
        if kind == 'L':
            return [of(value) for value in inner]
        return kind
    return {name: of(value) for name, value in item.items()}


def test_a_replayed_result_is_the_first_runs_item_with_every_number_a_decimal(stores):
    layer, config, _feedback = stores
    built = CountingBuild(FIRST_RUN)
    with patch.object(handler, '_process_and_write', side_effect=built):
        first = _run(layer, config)
        replayed = _run(layer, config)
    assert built.calls == 1   # (the replay is the store's, never a second run)
    assert replayed == first == FIRST_RUN
    assert _types(replayed) == _types(FIRST_RUN)


def test_a_replay_stored_after_the_first_copy_is_gone_keeps_every_numbers_type(stores):
    """A first run stores the item; it is erased; the same message's replay is stored with N for every number."""
    layer, config, feedback = stores
    client = boto3.client('dynamodb', region_name='us-east-1')
    key = {'pk': FIRST_RUN['pk'], 'sk': FIRST_RUN['sk']}
    with patch.object(handler, '_process_and_write', side_effect=CountingBuild(FIRST_RUN)), \
            patch.object(handler, 'feedback_table', feedback):
        first = _run(layer, config)
        assert first is not None
        assert handler.write_to_dynamodb(first) is True
        first_types = _attribute_types(client, key)
        feedback.delete_item(Key=key)
        replayed = _run(layer, config)
        assert replayed is not None
        assert handler.write_to_dynamodb(replayed) is True
    replayed_types = _attribute_types(client, key)
    assert replayed_types == first_types
    assert [replayed_types[name] for name in ('sentiment_score', 'rating', 'ttl')] == ['N', 'N', 'N']
    assert replayed_types['llm_metadata'] == {'input_tokens': 'N', 'cost': 'N', 'model': 'S'}
    assert replayed_types['scores'] == ['N', 'N']
    assert replayed_types['source_id'] == 'S'   # (text that looks like a number stays text)


def test_no_result_is_stored_as_none_and_replays_as_none(stores):
    layer, config, _feedback = stores
    with patch.object(handler, '_process_and_write', return_value=None):
        assert _run(layer, config) is None
        assert _run(layer, config) is None


@pytest.mark.parametrize('value', [
    {'a': Decimal('1.5'), 'b': [Decimal('-2'), {'c': Decimal('0E-3')}], 'd': 'text', 'e': None, 'f': True},
    # (the tag's key beside another: a map of the result's own, not a number)
    {'__decimal__': 'a key beside another', 'n': Decimal('7')},
])
def test_the_serializer_round_trips_any_result(value):
    serializer = handler._RESULT_SERIALIZER
    stored = json.loads(json.dumps(serializer.to_dict(value)))   # (what the store's JSON leaves of it)
    assert serializer.from_dict(stored) == value
    assert _types(serializer.from_dict(stored)) == _types(value)


class CountingBuild:
    """A `_process_and_write` double (a release before 7.604.00: the item) that returns a fresh copy of ``item`` and
    counts its calls."""

    def __init__(self, item: dict) -> None:
        self.item, self.calls = item, 0

    def __call__(self, *_args: Any, **_kwargs: Any) -> dict:
        self.calls += 1
        return dict(self.item)

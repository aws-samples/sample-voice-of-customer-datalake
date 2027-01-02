"""7.604.00 (the owner's (d), 12-15; voc-lead's 18:07): the idempotency record holds the outcome, never the item.

Before, ``_process_feedback_idempotent`` stored the whole processed item (the customer's text and its enrichment) for
an hour, in voc-idempotency and in each warm processor's memory, and a redelivery within that hour replayed it into
``write_to_dynamodb``: an item erased meanwhile came back (TENETS.md D5). Now the write runs inside the idempotent
function and its result is ``{status, feedback_id}`` only, so no copy of the item is kept and a replay writes nothing.
On real Powertools idempotency over a moto table; the enrichment and the feedback table's put are stubbed.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from processor import handler
from shared.idempotency import ThreadSafeDynamoDBPersistenceLayer, get_idempotency_config

TEXT = 'This product is amazing! Great quality and fast shipping.'


@pytest.fixture
def store() -> Iterator[Any]:
    """voc-idempotency on moto, the processor's own layer and config pointed at it; yields the table."""
    with mock_aws():
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        table = dynamodb.create_table(
            TableName='idem', BillingMode='PAY_PER_REQUEST',
            KeySchema=[{'AttributeName': 'id', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'id', 'AttributeType': 'S'}])
        layer = ThreadSafeDynamoDBPersistenceLayer(table_name='idem')
        config = get_idempotency_config(expires_after_seconds=3600, use_local_cache=True, local_cache_max_items=256)
        with patch.object(handler, 'persistence_layer', layer), patch.object(handler, 'idempotency_config', config):
            yield table


def _item(raw: dict[str, Any]) -> dict[str, Any]:
    """What ``process_feedback`` builds: the item, the customer's text and its enrichment in it."""
    return {'pk': f"SOURCE#{raw['source_platform']}", 'sk': 'FEEDBACK#f1', 'feedback_id': 'f1',
            'original_text': raw['text'], 'llm_metadata': {}, 'problem_summary': 'shipping praise'}


def _records(table: Any) -> list[dict[str, Any]]:
    return table.scan()['Items']


def test_the_stored_result_holds_no_text_and_a_redelivery_writes_nothing(store, sample_sqs_record):
    with patch.object(handler, 'process_feedback', side_effect=lambda raw, _scope: _item(raw)) as process, \
            patch.object(handler, 'write_to_dynamodb', return_value=True) as write:
        first = handler._process_record(dict(sample_sqs_record))
        again = handler._process_record(dict(sample_sqs_record))
    assert first == {'status': 'success', 'feedback_id': 'f1'}
    assert again == first
    (record,) = _records(store)
    assert json.loads(record['data']) == {'status': 'success', 'feedback_id': 'f1'}
    assert TEXT not in str(record)
    assert 'shipping praise' not in str(record)
    assert (process.call_count, write.call_count) == (1, 1)   # the redelivery replayed the outcome: no second put


@pytest.mark.usefixtures('store')
def test_a_crash_before_the_write_still_processes_on_retry(sample_sqs_record):
    throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'PutItem')
    with patch.object(handler, 'process_feedback', side_effect=lambda raw, _scope: _item(raw)) as process, \
            patch.object(handler, 'write_to_dynamodb', side_effect=[throttled, True]) as write:
        with pytest.raises(ClientError):
            handler._process_record(dict(sample_sqs_record))
        retried = handler._process_record(dict(sample_sqs_record))
    assert retried == {'status': 'success', 'feedback_id': 'f1'}
    assert (process.call_count, write.call_count) == (2, 2)


@pytest.mark.usefixtures('store')
def test_a_crash_after_the_write_skips_on_retry(sample_sqs_record):
    """The put went through, then an exception before the outcome was stored (Powertools deletes the in-progress
    record): the retry processes again, its put is refused (the item is there), and it ends a skipped duplicate,
    nothing overwritten. (An invocation killed outright leaves the in-progress record to its expiry instead.)"""
    crashed: list[bool] = []

    def metric(name: str, *_args: Any, **_kwargs: Any) -> None:
        if name == 'FeedbackProcessed' and not crashed:
            crashed.append(True)
            raise RuntimeError('the invocation died after the put')

    with patch.object(handler, 'process_feedback', side_effect=lambda raw, _scope: _item(raw)), \
            patch.object(handler, 'write_to_dynamodb', side_effect=[True, False]) as write, \
            patch.object(handler, 'count_metric', side_effect=metric), \
            patch.object(handler, 'load_stored_item', return_value=None):
        with pytest.raises(RuntimeError):
            handler._process_record(dict(sample_sqs_record))
        retried = handler._process_record(dict(sample_sqs_record))
    assert retried == {'status': 'skipped', 'reason': 'duplicate'}
    assert write.call_count == 2


def test_a_record_stored_before_the_change_still_replays_its_item(store, sample_sqs_record):
    """A record written by the release before (its result the whole item) is answered as it was then: the item is
    written, once. Such records are answered for at most the hour after the deploy (Powertools treats one past its
    expiration as absent; the TTL's lag only delays its deletion)."""
    old = _item(sample_sqs_record)
    with patch.object(handler, '_process_and_write', return_value=old), \
            patch.object(handler, 'write_to_dynamodb', return_value=True):
        handler._process_record(dict(sample_sqs_record))   # stores the old shape at the record's own key
    (record,) = _records(store)
    assert json.loads(record['data'])['original_text'] == TEXT   # the shape a release before stored
    with patch.object(handler, 'process_feedback') as process, \
            patch.object(handler, 'write_to_dynamodb', return_value=True) as write:
        replayed = handler._process_record(dict(sample_sqs_record))
    assert replayed == {'status': 'success', 'feedback_id': 'f1'}
    assert process.call_count == 0
    write.assert_called_once_with(old, None)


@pytest.mark.usefixtures('store')
@pytest.mark.parametrize('first', ['written', 'duplicate'])
def test_a_copy_in_another_upload_file_within_the_hour_still_links_its_file(sample_sqs_record, first):
    """The key names no upload file: the same row in a second upload within the hour is answered from the first
    copy's record, writes nothing, and still links its file, so an erasure of the item lists that file too."""
    written = _item(sample_sqs_record)
    with patch.object(handler, 'process_feedback', return_value=written if first == 'written' else None), \
            patch.object(handler, 'write_to_dynamodb', return_value=True) as write, \
            patch.object(handler, '_link_skipped') as link, \
            patch.object(handler, 'count_metric') as metric:
        handler._process_record({**sample_sqs_record, 's3_raw_uri': 's3://raw/first.csv'})
        linked_first = link.call_count
        replays_first = [c.args[0] for c in metric.call_args_list].count('IdempotencyReplayed')
        handler._process_record({**sample_sqs_record, 's3_raw_uri': 's3://raw/again.csv'})
    assert write.call_count == (1 if first == 'written' else 0)
    assert linked_first == (0 if first == 'written' else 1)   # a first copy that is a duplicate links once itself
    assert link.call_count == linked_first + 1
    assert replays_first == 0
    assert [c.args[0] for c in metric.call_args_list].count('IdempotencyReplayed') == 1
    (last_raw, _scope) = link.call_args.args
    assert last_raw['s3_raw_uri'] == 's3://raw/again.csv'

"""Feedback stored unenriched on an enrichment outage's last receive (8.01.00, G177; shared/enrichment_pending.py).

Through ``handler.lambda_handler``, with the model call (``converse_detailed``, the module's seam) standing in for
Bedrock and the aggregates table under moto: on the record's last SQS receive (``ApproximateReceiveCount`` at
``MAX_RECEIVE_COUNT``) an outage stores the item through the normal write, ``enrichment: 'pending'``, with no
category, sentiment, urgency or persona, and puts its registry row (``ENRICH_PENDING``, a workspace's
``WS#{ws}#ENRICH_PENDING``) first. On every earlier receive the record raises as before, so SQS retries it, and any
other failure raises on the last receive too (the DLQ keeps it).
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError, ReadTimeoutError

from processor import handler
from processor.test.sqs_fixtures import sqs_record
from shared.converse import BedrockThrottlingError
from shared.model_pick import NoModelAvailable
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
MAX = 3
TEXT = 'I was charged twice'
UNENRICHED = ('category', 'subcategory', 'sentiment_label', 'sentiment_score', 'urgency', 'persona_name',
              'persona_type', 'gsi2pk', 'gsi2sk', 'gsi3pk', 'gsi3sk')


def _client_error(code: str) -> ClientError:
    return ClientError({'Error': {'Code': code, 'Message': code}}, 'Converse')


def _after_retries(code: str) -> BedrockThrottlingError:
    """converse's own answer once its retries of a throttle ran out: the last attempt's error as its cause."""
    error = BedrockThrottlingError('Bedrock throttled after 5 retries')
    error.__cause__ = _client_error(code)
    return error


#: Each outage, as the model call raises it, and the cause the pending item records.
OUTAGES = [
    pytest.param(_after_retries('ThrottlingException'), 'ThrottlingException', id='throttled'),
    pytest.param(_after_retries('ServiceUnavailableException'), 'ServiceUnavailableException', id='unavailable'),
    pytest.param(_client_error('ModelNotReadyException'), 'ModelNotReadyException', id='not-ready'),
    pytest.param(ReadTimeoutError(endpoint_url='https://bedrock-runtime'), 'ReadTimeout', id='read-timeout'),
    pytest.param(NoModelAvailable(), 'NoModelAvailable', id='no-model-available'),
]


def _record(workspace: str | None = None) -> dict:
    body = {'id': 'r1', 'source_platform': 'manual_import', 'source_channel': 'e2e', 'text': TEXT,
            'created_at': '2026-10-05T00:00:00Z', 'pii_policy_applied': 'redact'}
    return body if workspace is None else {**body, 'workspace_id': workspace}


class _World:
    """The processor with its model call standing in: what it stored and registered."""

    def __init__(self, model: MagicMock, write: MagicMock, context: MagicMock) -> None:
        self.model, self.write, self.context = model, write, context

    def run(self, error: BaseException, receive: int, workspace: str | None = None, **fields: object) -> object:
        """One record through ``handler.lambda_handler`` on its ``receive``-th delivery, the model call raising
        (``fields`` over the record's body)."""
        self.model.side_effect = error
        record = sqs_record('m0', {**_record(workspace), **fields})
        record['attributes'] = {'ApproximateReceiveCount': str(receive)}
        try:
            return handler.lambda_handler({'Records': [record]}, self.context)
        except Exception as raised:  # noqa: BLE001 - (a batch whose every record failed raises: the test reads it)
            return {'raised': type(raised).__name__}

    @property
    def stored(self) -> dict:
        [call] = self.write.call_args_list
        return call.args[0]


def _registry(pk: str) -> list[dict]:
    """The registry partition's rows, as moto holds them."""
    return handler.aggregates_table.query(
        KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': pk})['Items']


@pytest.fixture
def world() -> Iterator[_World]:
    context = MagicMock(function_name='voc-processor', memory_limit_in_mb=1024, aws_request_id='req-1',
                        invoked_function_arn='arn:aws:lambda:us-east-1:123456789012:function:voc-processor')
    context.get_remaining_time_in_millis.return_value = 300_000
    with patch.object(handler, 'MAX_RECEIVE_COUNT', MAX), \
         patch.object(handler, 'converse_detailed') as model, \
         patch.object(handler, 'persistence_layer', None), patch.object(handler, 'idempotency_config', None), \
         patch.object(handler, 'check_duplicate', return_value=False), \
         patch.object(handler, '_erased_check', return_value=SimpleNamespace(refused=None, tombstone=None)), \
         patch.object(handler, 'get_categories_config', return_value=[]), \
         patch.object(handler, 'detect_language', return_value='en'), \
         patch.object(handler, 'translate_text', side_effect=lambda text, *_: text), \
         patch.object(handler, 'get_comprehend_sentiment', return_value={'label': 'negative', 'score': -0.6}), \
         patch.object(handler, 'build_categories_instruction', return_value=''), \
         patch.object(handler, 'get_dimensions_config', return_value=[]), \
         patch.object(handler, 'log_processing_error'), \
         patch.object(handler, 'write_to_dynamodb', return_value=True) as write:
        yield _World(model, write, context)


@pytest.mark.parametrize(('error', 'cause'), OUTAGES)
def test_an_outage_on_the_last_receive_stores_the_item_pending(world, error, cause):
    assert world.run(error, receive=MAX) == {'batchItemFailures': []}
    stored = world.stored
    assert (stored['enrichment'], stored['original_text'], stored['llm_metadata']['error'], stored['pii_policy']) == (
        'pending', TEXT, cause, 'redact')
    assert [field for field in UNENRICHED if field in stored] == []


@pytest.mark.parametrize(('error', 'cause'), OUTAGES)
def test_its_registry_row_names_the_item_and_the_cause(world, error, cause):
    world.run(error, receive=MAX)
    stored = world.stored
    [row] = _registry('ENRICH_PENDING')
    assert row == {'pk': 'ENRICH_PENDING', 'sk': f"FEEDBACK#{stored['feedback_id']}", 'item_pk': stored['pk'],
                   'item_sk': stored['sk'], 'feedback_id': stored['feedback_id'], 'source_platform': 'manual_import',
                   'date': stored['date'], 'cause': cause, 'pending_at': row['pending_at']}


def test_a_workspace_item_s_row_is_in_the_workspace_s_partition(world):
    world.run(_after_retries('ThrottlingException'), receive=MAX, workspace=WS)
    stored = world.stored
    [row] = _registry(f'WS#{WS}#ENRICH_PENDING')
    assert (stored['pk'].startswith(f'WS#{WS}#'), stored['enrichment'], row['item_pk'], row['sk']) == (
        True, 'pending', stored['pk'], f"FEEDBACK#{stored['feedback_id']}")
    assert _registry('ENRICH_PENDING') == []


@pytest.mark.parametrize('receive', [1, MAX - 1])
@pytest.mark.parametrize('error', [outage.values[0] for outage in OUTAGES], ids=[outage.id for outage in OUTAGES])
def test_an_earlier_receive_still_raises_so_sqs_retries_it(world, error, receive):
    response = world.run(error, receive=receive)
    assert response != {'batchItemFailures': []}
    assert (world.write.call_count, _registry('ENRICH_PENDING')) == (0, [])


def test_any_other_failure_raises_on_the_last_receive_too(world):
    with patch.object(handler, 'get_comprehend_sentiment', side_effect=RuntimeError('boom')):
        response = world.run(_after_retries('ThrottlingException'), receive=MAX)
    assert response != {'batchItemFailures': []}
    assert (world.write.call_count, _registry('ENRICH_PENDING')) == (0, [])


def test_with_no_max_receive_count_every_outage_raises_as_before(world):
    with patch.object(handler, 'MAX_RECEIVE_COUNT', 0):
        response = world.run(_after_retries('ThrottlingException'), receive=99)
    assert response != {'batchItemFailures': []}
    assert world.write.call_count == 0


def test_a_served_record_is_enriched_as_before(world):
    world.model.side_effect = None
    world.model.return_value = json.dumps({'category': 'billing', 'urgency': 'high'})
    record = sqs_record('m0', _record())
    record['attributes'] = {'ApproximateReceiveCount': str(MAX)}
    assert handler.lambda_handler({'Records': [record]}, world.context) == {'batchItemFailures': []}
    assert ('enrichment' in world.stored, 'category' in world.stored, 'gsi2pk' in world.stored,
            _registry('ENRICH_PENDING')) == (False, True, True, [])


def test_a_summary_only_record_with_no_raw_copy_raises_on_the_last_receive(world):
    """(8.01.00) Its stored text would be a placeholder: pending, the re-enrich pass could never enrich it and its words
    would be lost; it goes to the DLQ as before, which keeps the message for a redrive."""
    response = world.run(_after_retries('ThrottlingException'), receive=MAX, pii_policy_applied='summary_only')
    assert response != {'batchItemFailures': []}
    assert (world.write.call_count, _registry('ENRICH_PENDING')) == (0, [])


def test_a_summary_only_record_linking_its_raw_copy_is_stored_pending(world):
    """The pass reads the raw object then (jobs/category_reprocess/pending.py)."""
    uri = 's3://test-raw-data-bucket/raw/manual_import/2026/10/05/r1/0123456789abcdef.json'
    assert world.run(_after_retries('ThrottlingException'), receive=MAX, pii_policy_applied='summary_only',
                     s3_raw_uri=uri) == {'batchItemFailures': []}
    assert (world.stored['enrichment'], world.stored['original_text']) == ('pending', '[withheld]')

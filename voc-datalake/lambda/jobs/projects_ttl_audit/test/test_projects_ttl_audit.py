"""voc-projects-ttl-audit (lambda/jobs/projects_ttl_audit/handler.py, 8.00.00, G123): each row DynamoDB's TTL removes
from voc-projects gets one ``AUDIT#delete`` record, ids only (the key's digest, never a link id in clear), once however
often the stream redelivers it; any other stream record writes nothing; a failed write is the batch item's failure, so
the event source retries it (and finally sends its range to the failure queue)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from aws_lambda_powertools.utilities.batch.exceptions import BatchProcessingError
from moto import mock_aws

from jobs.projects_ttl_audit import handler
from shared.digests import sha256_hex
from shared.test.moto_tables import create_pk_sk_table

SHARE = 'shr_0123456789abcdef0123456789abcdef'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
TTL_IDENTITY = {'type': 'Service', 'principalId': 'dynamodb.amazonaws.com'}


def _record(pk: str, sk: str, *, event: str = 'REMOVE', identity: dict[str, str] | None = TTL_IDENTITY,
            event_id: str = 'e-1') -> dict[str, Any]:
    raw: dict[str, Any] = {
        'eventID': event_id, 'eventName': event, 'eventSource': 'aws:dynamodb',
        'eventSourceARN': 'arn:aws:dynamodb:us-east-1:111111111111:table/voc-projects/stream/2026-12-27T00:00:00.000',
        'dynamodb': {'Keys': {'pk': {'S': pk}, 'sk': {'S': sk}}, 'SequenceNumber': event_id,
                     'StreamViewType': 'KEYS_ONLY'},
    }
    if identity is not None:
        raw['userIdentity'] = identity
    return raw


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects = create_pk_sk_table('test-projects')
        with patch.object(handler, 'get_projects_table', return_value=projects):
            yield projects


def _records(table: Any) -> list[dict[str, Any]]:
    return table.query(KeyConditionExpression='pk = :pk',
                       ExpressionAttributeValues={':pk': 'AUDIT#delete'})['Items']


def test_a_review_links_ttl_removal_is_recorded_with_ids_only(table, lambda_context):
    answer = handler.lambda_handler({'Records': [_record(f'DOCSHARE#{SHARE}', 'META')]}, lambda_context)

    assert answer == {'batchItemFailures': []}
    [record] = _records(table)
    digest = sha256_hex(f'DOCSHARE#{SHARE}\nMETA')
    assert record['sk'] == f'ttl_expired#{digest}'
    assert (record['kind'], record['actor'], record['reason']) == (
        'ttl_expired', {'sub': 'dynamodb.amazonaws.com', 'kind': 'system'}, 'ttl')
    assert record['target'] == {'key_digest': digest, 'family': 'review_link'}
    assert SHARE not in str(record)


@pytest.mark.parametrize(('pk', 'sk', 'family'), [
    (f'DCRATE#{SHARE}#{"a" * 24}', '2026-12-25', 'reviewer_rate'),
    ('PROJECT#proj_vf_0123456789abcdef01234567', 'META', 'project_row'),
    ('SOMETHING#else', 'x', 'other'),
], ids=['rate', 'fixture', 'other'])
def test_each_family_is_named_by_its_keys_shape(table, lambda_context, pk, sk, family):
    handler.lambda_handler({'Records': [_record(pk, sk)]}, lambda_context)

    [record] = _records(table)
    assert record['target']['family'] == family
    assert 'workspace_id' not in record['target']


def test_a_workspaces_row_names_its_workspace_and_stays_in_the_deployments_partition(table, lambda_context):
    handler.lambda_handler({'Records': [_record(f'WS#{WS}#DOCSHARE#{SHARE}', 'META')]}, lambda_context)

    [record] = _records(table)
    assert record['target'] == {'key_digest': sha256_hex(f'WS#{WS}#DOCSHARE#{SHARE}\nMETA'), 'family': 'review_link',
                                'workspace_id': WS}


def test_a_redelivered_removal_is_recorded_once(table, lambda_context):
    removal = _record(f'DOCSHARE#{SHARE}', 'META')

    handler.lambda_handler({'Records': [removal]}, lambda_context)
    handler.lambda_handler({'Records': [{**removal, 'eventID': 'e-2'}]}, lambda_context)

    assert len(_records(table)) == 1


@pytest.mark.parametrize('raw', [
    _record(f'DOCSHARE#{SHARE}', 'META', identity=None),
    _record(f'DOCSHARE#{SHARE}', 'META', identity={'type': 'Service', 'principalId': 'someone.else'}),
    _record(f'DOCSHARE#{SHARE}', 'META', event='MODIFY'),
    {'eventID': 'e-1', 'eventName': 'REMOVE', 'userIdentity': TTL_IDENTITY, 'dynamodb': {'Keys': {'pk': {'S': 'P'}}}},
], ids=['a-person-delete', 'another-service', 'not-a-remove', 'no-sort-key'])
def test_any_other_record_writes_nothing(table, lambda_context, raw):
    answer = handler.lambda_handler({'Records': [raw]}, lambda_context)

    assert answer == {'batchItemFailures': []}
    assert _records(table) == []


def test_a_failed_write_is_the_items_failure_so_the_source_retries_it(lambda_context):
    failing = MagicMock()
    failing.put_item.side_effect = [None, RuntimeError('throttled')]
    written = _record(f'DOCSHARE#{SHARE}', 'META', event_id='e-8')
    removal = _record(f'DCRATE#{SHARE}#abc', '2026-12-01', event_id='e-9')

    with patch.object(handler, 'get_projects_table', return_value=failing):
        answer = handler.lambda_handler({'Records': [written, removal]}, lambda_context)

    assert answer == {'batchItemFailures': [{'itemIdentifier': 'e-9'}]}


def test_a_batch_whose_every_write_failed_is_raised_for_the_source_to_retry(lambda_context):
    """Powertools' whole-batch failure (raise_on_entire_batch_failure): the invocation fails, the event source retries
    the batch and bisects it."""
    failing = MagicMock()
    failing.put_item.side_effect = RuntimeError('throttled')
    removal = _record(f'DOCSHARE#{SHARE}', 'META', event_id='e-9')

    with patch.object(handler, 'get_projects_table', return_value=failing), \
            pytest.raises(BatchProcessingError, match='throttled'):
        handler.lambda_handler({'Records': [removal]}, lambda_context)

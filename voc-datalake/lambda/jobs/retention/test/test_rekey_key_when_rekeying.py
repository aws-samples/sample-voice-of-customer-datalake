"""voc-retention: only an erasure that re-keys +1s takes a re-key secret (7.544.00, 7.538.00's
follow-up from train 40's carry; jobs/retention/handler.py ``_erase_setup``, boards.py ``applies``).

7.538.00 made the erasure's secret row (``REKEY#<erasure_id>``, runs.py ``take_rekey_key``) at the first claim of every
erasure job, though only an erasure by email not limited to another source walks the boards and re-keys their +1s.
Now the others take none: no secret row, no mark on the job row; the boards phase, the one reader
(``erasure_key_id``), never runs for them.

In moto, through the handler.
"""
from __future__ import annotations

from typing import Any, Final

import pytest

from jobs.retention import handler
from shared.digests import sha256_hex

JOB_ID: Final = 'er_0123456789ab'


def _erase(aws: dict[str, Any], worker_context: Any, field: str, value: str, source: str | None = None) -> dict:
    item = {'pk': 'JOB#erasure', 'sk': JOB_ID, 'job_id': JOB_ID, 'status': 'queued', 'field': field,
            'value_hash': sha256_hex(value), 'legal_basis': 'GDPR art. 17', 'erasure_id': JOB_ID}
    if source is not None:
        item['source'] = source
    aws['aggregates'].put_item(Item=item)
    return handler.handle_event({'mode': 'erase', 'job_id': JOB_ID, 'value': value}, worker_context)


def _secret_rows(aws: dict[str, Any]) -> list[dict]:
    rows = aws['aggregates'].query(KeyConditionExpression='pk = :pk AND begins_with(sk, :rekey)',
                                   ExpressionAttributeValues={':pk': 'JOB#erasure', ':rekey': 'REKEY#'})['Items']
    return list(rows)


def _job_row(aws: dict[str, Any]) -> dict:
    return aws['aggregates'].get_item(Key={'pk': 'JOB#erasure', 'sk': JOB_ID})['Item']


@pytest.mark.parametrize(('field', 'value', 'source'), [
    ('csv_row_id', 'row-7', None),
    ('author', 'Jane Doe', 'web'),   # (8.00.00: a name limited to a source other than the boards')
    ('email', 'dana@example.com', 'web'),   # (limited to a source other than the boards')
])
def test_an_erasure_that_reaches_no_board_takes_no_secret(aws, worker_context, field, value, source):
    assert _erase(aws, worker_context, field, value, source)['status'] == 'completed'

    assert _secret_rows(aws) == []
    assert 'erasure_secret_taken' not in _job_row(aws)


@pytest.mark.parametrize('source', [None, 'feature_requests'], ids=['unlimited', "limited to the boards' own"])
def test_an_erasure_by_email_takes_one(aws, worker_context, source):
    """The ones that re-key: its row, its secret spent once it completed."""
    assert _erase(aws, worker_context, 'email', 'dana@example.com', source)['status'] == 'completed'

    [row] = _secret_rows(aws)
    assert 'rekey_key' not in row
    assert _job_row(aws)['erasure_secret_taken'] is True


def test_an_erasure_by_name_takes_one(aws, worker_context):
    """8.00.00 (G65): an erasure by name reaches the boards' reporter and supporter names, so it re-keys too."""
    assert _erase(aws, worker_context, 'author', 'Jane Doe')['status'] == 'completed'

    [row] = _secret_rows(aws)
    assert 'rekey_key' not in row
    assert _job_row(aws)['erasure_secret_taken'] is True

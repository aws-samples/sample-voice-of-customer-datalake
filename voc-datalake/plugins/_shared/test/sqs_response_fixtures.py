"""Test builders for SQS ``send_message_batch`` responses.

Shared by the BaseIngestor and BaseWebhook suites, which both exercise
``send_to_queue`` against the same response shapes.
"""
from typing import Any
from unittest.mock import MagicMock, patch


def echo_batch_success(**kwargs) -> dict:
    """``send_message_batch`` side_effect that confirms every entry it is sent.

    Deriving Successful from the actual Entries keeps the mock correct for any
    batch size and any number of calls: an unexpected extra call (e.g. a retry
    round) fails informatively instead of raising StopIteration, and a short
    final batch is never over-claimed.
    """
    return {
        'Successful': [{'Id': e['Id']} for e in kwargs['Entries']],
        'Failed': [],
    }


def permanent_failure_response(
    failed_id: str,
    message: str,
    code: str = 'MessageTooLarge',
    success_ids: tuple[str, ...] = (),
) -> dict:
    """Response confirming *success_ids* and failing *failed_id* with
    SenderFault=true (never retried)."""
    return {
        'Successful': [{'Id': sid} for sid in success_ids],
        'Failed': [
            {
                'Id': failed_id,
                'SenderFault': True,
                'Code': code,
                'Message': message,
            }
        ],
    }


def failing_last(**kwargs) -> dict:
    """``send_message_batch`` side_effect that confirms a batch but its last entry (a permanent failure: never
    retried)."""
    entries = kwargs['Entries']
    return permanent_failure_response(entries[-1]['Id'], 'lost', success_ids=tuple(e['Id'] for e in entries[:-1]))


def metrics_after_one_of_two_is_too_large(sender: Any, sqs: MagicMock) -> MagicMock:
    """``sender.send_to_queue`` of two items where SQS takes the first and refuses the second
    as too large; the send must raise, and the patched ``_shared.sqs_utils.metrics`` is returned."""
    sqs.send_message_batch.return_value = permanent_failure_response('1', 'Too large', success_ids=('0',))
    items = [{'id': '0', 'text': 'ok'}, {'id': '1', 'text': 'x' * 300_000}]
    with patch('_shared.sqs_utils.metrics') as mock_metrics:
        try:
            sender.send_to_queue(items)
        except RuntimeError:
            return mock_metrics
    raise AssertionError('send_to_queue did not raise for the refused item')

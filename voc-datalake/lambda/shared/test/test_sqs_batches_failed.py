"""``send_batches``' ``failed`` (7.183.00): the index of every message the queue did not take, whether it refused one
entry or the whole call, so a CSV upload counts only the link batches that were queued."""
from unittest.mock import MagicMock

from botocore.exceptions import ClientError

from shared.sqs_batches import send_batches


def test_failed_names_every_message_the_queue_did_not_take() -> None:
    sqs = MagicMock()
    answers = [
        {'Successful': [{'Id': str(i)} for i in range(10) if i != 3], 'Failed': [{'Id': '3', 'Message': 'throttled'}]},
        ClientError({'Error': {'Code': 'ServiceUnavailable', 'Message': 'down'}}, 'SendMessageBatch'),
    ]
    sqs.send_message_batch.side_effect = answers
    failed: list[int] = []
    sent, errors = send_batches(sqs, 'q', [str(n) for n in range(12)], label='link batch', failed=failed)
    assert (sent, failed) == (9, [3, 10, 11])
    assert errors[0] == 'link batch 3: throttled'


def test_without_failed_nothing_changes() -> None:
    sqs = MagicMock()
    sqs.send_message_batch.side_effect = lambda Entries, **_kw: {'Successful': [{'Id': e['Id']} for e in Entries]}
    assert send_batches(sqs, 'q', ['a', 'b']) == (2, [])

"""The ingestors' message limit is the processing queue's own, 1 MiB (7.624.00).

b-'s processing queue and its DLQ are 1 MiB (read on b-, 12-21). ``MAX_MESSAGE_BYTES`` is that limit, and
lib/stacks/ingestion-processing-queue.ts sets the queues' ``maxMessageSizeBytes`` to one constant of the same value
(pinned on both queues by ingestion-stack.test.ts): a message the queue would accept is sent, one it would refuse is
set aside before any call, never a refusal no one chose.
"""
import json
import re
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from _shared import sqs_utils
from _shared.sqs_utils import send_messages_to_queue

#: The processing queue's limit, as b- reads it (pinned here: it is the behaviour).
QUEUE_LIMIT = 1_048_576
STACK = Path(__file__).resolve().parents[3] / 'lib' / 'stacks' / 'ingestion-processing-queue.ts'


def sized(item_id: str, body_bytes: int) -> dict:
    """An item whose SQS body is exactly *body_bytes* bytes."""
    item = {'id': item_id, 'text': ''}
    item['text'] = 'x' * (body_bytes - len(json.dumps(item).encode()))
    return item


def sent_ids(items: list[dict]) -> tuple[list[str], BaseException | None]:
    client = MagicMock()
    client.send_message_batch.side_effect = lambda **kw: {'Successful': [{'Id': e['Id']} for e in kw['Entries']],
                                                          'Failed': []}
    try:
        send_messages_to_queue(client, 'https://sqs/q', items, metric_name='m', log_label='test', initial_delay=0)
        raised = None
    except RuntimeError as error:
        raised = error
    ids = [json.loads(e['MessageBody'])['id'] for call in client.send_message_batch.call_args_list
           for e in call.kwargs['Entries']]
    return ids, raised


def test_the_limit_is_the_queues():
    assert sqs_utils.MAX_MESSAGE_BYTES == QUEUE_LIMIT


def test_the_cdk_queues_take_the_same_constant():
    found = re.search(r'export const PROCESSING_QUEUE_MAX_MESSAGE_BYTES = ([0-9_]+);', STACK.read_text())
    assert found is not None
    assert int(found.group(1).replace('_', '')) == sqs_utils.MAX_MESSAGE_BYTES


def test_a_message_just_under_the_limit_is_sent():
    assert sent_ids([sized('under', QUEUE_LIMIT)]) == (['under'], None)


def test_a_message_just_over_the_limit_is_refused_before_any_call_and_set_aside():
    ids, raised = sent_ids([sized('over', QUEUE_LIMIT + 1)])
    assert (ids, type(raised).__name__, [code for _item, code in getattr(raised, 'refused', [])]) == (
        [], 'MessagesSetAside', ['MessageTooLong'])


@pytest.mark.parametrize('count', [2, 3])
def test_a_batch_splits_at_the_limits_sum(count):
    # (each message half the limit: two fill a batch, so a third starts the next)
    client = MagicMock()
    client.send_message_batch.side_effect = lambda **kw: {'Successful': [{'Id': e['Id']} for e in kw['Entries']],
                                                          'Failed': []}
    items = [sized(f'i{n}', QUEUE_LIMIT // 2) for n in range(count)]
    send_messages_to_queue(client, 'https://sqs/q', items, metric_name='m', log_label='test', initial_delay=0)
    assert [len(call.kwargs['Entries']) for call in client.send_message_batch.call_args_list] == [2] + [1] * (count - 2)

"""Which failures of a send are a message SQS refused as malformed, that an ingestor sets aside (7.624.00).

The bound: only a SenderFault entry whose code says the message itself is bad. A throttle, a timeout, access denied, a
KMS key's error, a code not listed and a response anomaly stay what they were: a plain ``RuntimeError``, which holds an
ingestor's watermarks back.
"""
from unittest.mock import MagicMock

import pytest

from _shared import sqs_utils
from _shared.sqs_utils import send_messages_to_queue

#: The codes of a message that is bad in itself (pinned here: the bound is the behaviour).
MESSAGE_FAULTS = ('InvalidAttributeName', 'InvalidAttributeValue', 'InvalidMessageContents', 'InvalidParameterValue',
                  'MessageTooLarge', 'MessageTooLong')
ITEMS = [{'id': f'i{n}', 'text': f'Review {n}'} for n in range(3)]


def refused(code: str, sender_fault: bool, *, failed: tuple[str, ...] = ('1',), entries: int = 3) -> dict:
    """An SQS answer failing the entries *failed* with *code*, confirming the rest of *entries*."""
    return {'Successful': [{'Id': str(n)} for n in range(entries) if str(n) not in failed],
            'Failed': [{'Id': i, 'SenderFault': sender_fault, 'Code': code, 'Message': 'm'} for i in failed]}


def send(*answers: dict):
    """The send of ITEMS over *answers*: what it raised (None when it raised nothing)."""
    client = MagicMock()
    client.send_message_batch.side_effect = list(answers)
    try:
        send_messages_to_queue(client, 'https://sqs/q', ITEMS, metric_name='ItemsIngested', log_label='test',
                               initial_delay=0)
    except RuntimeError as error:
        return error
    return None


def test_the_codes_are_the_ones_that_mean_the_message_is_bad():
    assert getattr(sqs_utils, 'MESSAGE_FAULT_CODES', None) == frozenset(MESSAGE_FAULTS)


@pytest.mark.parametrize('code', MESSAGE_FAULTS)
def test_a_malformed_message_is_refused_as_such_with_the_same_message(code):
    error = send(refused(code, True))
    assert (type(error).__name__, getattr(error, 'refused', None), getattr(error, 'sent', None), str(error)) == (
        'MessagesSetAside', [(ITEMS[1], code)], 2, "1 test item(s) could not be enqueued after retries; ids=['i1']")


@pytest.mark.parametrize('code', ['AccessDenied', 'KMS.AccessDeniedException', 'KMS.DisabledException',
                                  'KMS.ThrottlingException', 'ThrottlingException', 'RequestTimeout', 'Unlisted'])
def test_a_sender_fault_that_is_not_the_messages_own_holds_back(code):
    error = send(refused(code, True))
    assert (type(error), str(error)) == (RuntimeError, "1 test item(s) could not be enqueued after retries; ids=['i1']")


@pytest.mark.parametrize('code', ['ThrottlingException', 'RequestThrottled', 'RequestTimeout', 'ServiceUnavailable',
                                  'InternalError'])
def test_a_transient_failure_after_its_retries_holds_back(code):
    retried = {'Successful': [], 'Failed': [{'Id': '0', 'SenderFault': False, 'Code': code, 'Message': 'm'}]}
    error = send(refused(code, False), retried, retried, retried)
    assert type(error) is RuntimeError


def test_a_malformed_message_beside_another_failure_holds_back():
    answer = refused('InvalidMessageContents', True, failed=('1',))
    answer['Failed'].append({'Id': '2', 'SenderFault': True, 'Code': 'AccessDenied', 'Message': 'm'})
    answer['Successful'] = [{'Id': '0'}]
    assert type(send(answer)) is RuntimeError


def test_a_response_that_leaves_an_entry_unaccounted_holds_back():
    assert type(send({'Successful': [{'Id': '0'}, {'Id': '1'}], 'Failed': []})) is RuntimeError


def test_a_message_over_the_limit_is_refused_as_too_long_and_never_sent():
    # (SQS would refuse its whole batch: BatchRequestTooLong; json.dumps escapes non-ASCII, so 200,000 characters are
    # about 1.2 MB, over the queue's 1 MiB)
    big = {'id': 'big', 'text': 'é' * 200_000}
    client = MagicMock()
    client.send_message_batch.side_effect = lambda **kw: {'Successful': [{'Id': e['Id']} for e in kw['Entries']],
                                                          'Failed': []}
    with pytest.raises(RuntimeError) as raised:
        send_messages_to_queue(client, 'https://sqs/q', [ITEMS[0], big], metric_name='m', log_label='test',
                               initial_delay=0)
    sent = [entry['Id'] for call in client.send_message_batch.call_args_list for entry in call.kwargs['Entries']]
    assert (type(raised.value).__name__, getattr(raised.value, 'refused', None), sent) == (
        'MessagesSetAside', [(big, 'MessageTooLong')], ['0'])


def test_a_batch_is_split_by_bytes_so_valid_messages_are_never_refused_whole():
    items = [{'id': f'i{n}', 'text': 'x' * 150_000} for n in range(10)]
    client = MagicMock()
    client.send_message_batch.side_effect = lambda **kw: {'Successful': [{'Id': e['Id']} for e in kw['Entries']],
                                                          'Failed': []}
    assert send_messages_to_queue(client, 'https://sqs/q', items, metric_name='m', log_label='test',
                                  initial_delay=0) == 10
    sizes = [sum(len(e['MessageBody'].encode()) for e in call.kwargs['Entries'])
             for call in client.send_message_batch.call_args_list]
    assert (len(sizes) > 1, max(sizes) <= 1_048_576) == (True, True)

"""(8.00.00, the owner's decision of 2026-12-27) A stored item marked ``pii_check: pending`` records when
(``pii_pending_since``), and a recheck that redacts more asks voc-retention to redact the Silver versions other
changes kept since then (shared/pii_silver_rewrite.py): one message on the Silver rewrite queue (since the 8.00.00
review's cdk-iam-06; an async invoke of voc-retention by name before it, which let the processor start any mode), after
the recheck's own version and before its update, naming the item, the window, the changed fields and the stamp, no
text. A recheck that changes nothing asks nothing; a send that fails changes nothing. On moto, through the real
``record_handler``.

Before this release no request existed: the versions kept in the window held the patterns' redaction alone."""
from __future__ import annotations

import json
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest

from processor import handler
from processor.test.test_csv_updates import deliver, items, world
from processor.test.test_pii_check_owed import BUCKET, QUEUE, message
from shared import pii_redaction
from shared.pii_silver_rewrite import MODE, REWRITABLE_FIELDS
from shared.test.pii_fixtures import comprehend_client as comprehend

REWRITE_QUEUE = 'https://sqs.us-east-1.amazonaws.com/111122223333/voc-pii-silver-rewrite'


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    monkeypatch.setenv('PII_COMPREHEND', '1')


def _wired(sqs: MagicMock, rewrites: MagicMock) -> Any:
    """The processor wired to ``sqs`` for both its queues; ``rewrites`` records the rewrite queue's sends, so a test
    reads (or fails) them apart from the processing queue's."""
    def send_message(QueueUrl: str, MessageBody: str, **kwargs: Any) -> Any:
        if QueueUrl == REWRITE_QUEUE:
            return rewrites(QueueUrl, json.loads(MessageBody))
        return sqs.send_message(QueueUrl=QueueUrl, MessageBody=MessageBody, **kwargs)
    client = Mock(send_message=send_message)
    return patch.multiple(handler, PROCESSING_QUEUE_URL=QUEUE, get_sqs_client=Mock(return_value=client),
                          PII_SILVER_REWRITE_QUEUE_URL=REWRITE_QUEUE)


def _recheck_body(sqs: MagicMock) -> dict[str, Any]:
    (call,) = sqs.send_message.call_args_list
    return json.loads(call.kwargs['MessageBody'])


def _comprehend(**client: Any) -> Any:
    """Comprehend's entity pass as ``comprehend_client(**client)`` answers it."""
    return patch.object(pii_redaction, '_comprehend', return_value=comprehend(**client))


@contextmanager
def _stored_marked(sqs: MagicMock, rewrites: MagicMock) -> Generator[Any]:
    """The processor on moto, wired to ``sqs`` and ``rewrites``, the message stored marked (Comprehend's entity pass
    failed); yields the feedback table."""
    with world() as (feedback, _llm), _wired(sqs, rewrites):
        with _comprehend(fails=True):
            deliver(message())
        yield feedback


def test_an_item_stored_marked_records_when_its_window_opened() -> None:
    sqs, rewrites = MagicMock(), MagicMock()
    with _stored_marked(sqs, rewrites) as feedback:
        (item,) = items(feedback)
    assert item['pii_check'] == 'pending'
    assert item['pii_pending_since'] == item['processed_at']
    rewrites.assert_not_called()


def test_an_item_stored_clear_records_no_window() -> None:
    sqs, rewrites = MagicMock(), MagicMock()
    with world() as (feedback, _llm), _wired(sqs, rewrites), _comprehend(fails=False):
        deliver(message())
        (item,) = items(feedback)
    assert 'pii_pending_since' not in item


def test_a_recheck_that_redacts_more_asks_retention_to_redact_the_window_and_removes_its_start() -> None:
    # (The order, after the recheck's own version and before its update: shared/test/test_pii_silver_rewrite.py.)
    sqs, rewrites = MagicMock(), MagicMock()
    with _stored_marked(sqs, rewrites) as feedback:
        (marked,) = items(feedback)
        with _comprehend(fails=False):
            outcome = deliver(_recheck_body(sqs))
        (item,) = items(feedback)
    assert outcome['status'] == 'pii_check_passed'
    ((queue, event),) = [call.args for call in rewrites.call_args_list]
    assert queue == REWRITE_QUEUE
    request = event['rewrite']
    assert event['mode'] == MODE
    assert (request['source_platform'], request['feedback_id']) == ('feedback_form', item['feedback_id'])
    assert request['since'] == marked['pii_pending_since']
    assert 'original_text' in request['fields']
    assert set(request['fields']) <= REWRITABLE_FIELDS
    # The recheck's stamp names its own version, whose stricter texts voc-retention copies: no text travels.
    assert request['stamp_at'] == item['updated_at']
    assert request['until'] >= request['stamp_at']
    assert 'Jane Doe' not in json.dumps(event)
    assert '[NAME]' not in json.dumps(event)
    assert 'workspace_id' not in event
    assert 'pii_check' not in item
    assert 'pii_pending_since' not in item


def test_a_recheck_that_finds_nothing_new_asks_nothing() -> None:
    sqs, rewrites = MagicMock(), MagicMock()
    with _stored_marked(sqs, rewrites) as feedback:
        with _comprehend(fails=False, name='Nobody Here'):
            assert deliver(_recheck_body(sqs))['status'] == 'pii_check_passed'
        (item,) = items(feedback)
    rewrites.assert_not_called()
    assert 'pii_check' not in item
    assert 'pii_pending_since' not in item


def test_a_request_that_cannot_be_sent_changes_nothing() -> None:
    sqs, rewrites = MagicMock(), MagicMock(side_effect=RuntimeError('sqs down'))
    with _stored_marked(sqs, rewrites) as feedback:
        with _comprehend(fails=False), pytest.raises(RuntimeError):
            deliver(_recheck_body(sqs))
        (item,) = items(feedback)
    # The record is retried by SQS: the item is as it was, still marked, its window's start kept.
    assert (item['pii_check'], item['original_text']) == ('pending', 'Jane Doe here: the app crashes, mail [EMAIL]')
    assert 'pii_pending_since' in item

"""7.604.00 (voc-lead's 18:58): every producer of the processing queue sets the message's ``ingested_at``, so a
re-import after a whole-source erase or a retention removal is told from a redrive (shared/erased_items.py)."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import patch

from api import feedback_form_handler, manual_import_handler
from shared.csv_dataset_plan import CsvDatasetPlan
from shared.erased_items import queued_at
from shared.ingest_schemas import validate_link_batch

NOW = '2026-12-15T12:00:00+00:00'


def _capture(sent: list[list[str]]) -> Any:
    """A stand-in ``send_batches`` keeping each call's bodies in ``sent``, every one sent."""
    def send(_sqs: Any, _url: str, bodies: list[str], **_kwargs: Any) -> tuple[int, list[str]]:
        sent.append(bodies)
        return len(bodies), []

    return send


def test_a_manual_imports_message_carries_its_queued_time():
    with patch('shared.queued_stamp.now_iso', return_value=NOW):
        body = json.loads(manual_import_handler._queued({'id': 'r1', 'source_platform': 'manual_import'}, None))
    assert body['ingested_at'] == NOW
    assert queued_at(body['ingested_at'], None) is not None


def test_a_manual_imports_message_is_stamped_over_a_time_its_row_carries():
    with patch('shared.queued_stamp.now_iso', return_value=NOW):
        body = json.loads(manual_import_handler._queued({'id': 'r1', 'ingested_at': '2026-12-01T08:00:00+00:00'}, None))
    assert body['ingested_at'] == NOW


def test_a_link_batch_carries_no_queued_time_and_still_validates():
    """Round 3: a ``csv_links`` batch is no item; its schema forbids extra fields, so ``_queue_links`` never stamps
    it (through the import's own send)."""
    sent: list[list[str]] = []
    capture = _capture(sent)
    plan = CsvDatasetPlan(unchanged=[{'id': 'a'}, {'id': 'b'}])
    with patch.object(manual_import_handler, 'PROCESSING_QUEUE_URL', 'https://queue'), \
            patch.object(manual_import_handler, 'send_batches', side_effect=capture):
        queued, errors = manual_import_handler._queue_links(plan, 'src', 's3://bucket/raw/file.csv', None)
    assert (queued, errors) == (2, [])
    (bodies,) = sent
    for body in bodies:
        message = json.loads(body)
        assert 'ingested_at' not in message
        assert validate_link_batch(message).ids == ['a', 'b']


def test_a_form_imports_messages_carry_their_queued_time():
    sent: list[list[str]] = []
    capture = _capture(sent)
    with patch.object(feedback_form_handler, 'PROCESSING_QUEUE_URL', 'https://queue'), \
            patch.object(feedback_form_handler, 'send_batches', side_effect=capture), \
            patch('shared.queued_stamp.now_iso', return_value=NOW):
        feedback_form_handler._queue_batches([{'id': 'a'}, {'id': 'b', 'ingested_at': '2026-12-01T08:00:00+00:00'}],
                                             None)
    (bodies,) = sent
    assert [json.loads(body)['ingested_at'] for body in bodies] == [NOW, NOW]

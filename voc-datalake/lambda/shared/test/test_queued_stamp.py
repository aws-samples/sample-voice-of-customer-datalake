"""7.604.00: a message for the processing queue carries its queued time (shared/queued_stamp.py)."""
from __future__ import annotations

from shared.erased_items import queued_at
from shared.queued_stamp import stamped


def test_a_message_without_its_queued_time_is_stamped_now():
    assert stamped({'id': 'r1'}, now='2026-12-15T12:00:00+00:00') == {
        'id': 'r1', 'ingested_at': '2026-12-15T12:00:00+00:00'}


def test_a_time_the_message_carries_is_replaced_by_its_queued_time():
    """Round 3: each producer that stamps is the message's first send; a time from an uploaded file or a saved raw
    copy (older than a removal) is not when it was queued."""
    message = {'id': 'r1', 'ingested_at': '2026-12-01T08:00:00+00:00'}
    assert stamped(message, now='2026-12-15T12:00:00+00:00') == {
        'id': 'r1', 'ingested_at': '2026-12-15T12:00:00+00:00'}


def test_the_stamp_is_the_time_the_processor_reads():
    assert queued_at(stamped({})['ingested_at'], None) is not None

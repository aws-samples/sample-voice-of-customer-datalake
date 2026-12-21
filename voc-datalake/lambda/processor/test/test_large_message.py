"""A message between SQS's old 256 KiB limit and its 1 MiB one reaches the processor since 7.624.00, which set both
processing queues' limit to 1 MiB (lib/stacks/ingestion-processing-queue.ts); before, SQS refused it at the send and the
ingestor lost it.

What the processor does with it: an inline ``raw_data`` is archived to S3, never stored on the item; ``text`` is capped
at 50,000 characters, and the widest review a message can carry is stored whole. The item is not bounded under
DynamoDB's 400 KB by the schema alone: a failed translation stores the text twice (``normalized_text``), and
``metadata``'s extra keys and ``form_answers``' lists have no count cap. Such an outlier fails its record, the write's
error raised, the idempotency layer's record dropped with it: SQS delivers it again, then the processing DLQ takes it,
with its alarm. It is never stored in part, never dropped unseen.
"""
import json
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from processor import handler
from processor.test import test_source_updates as issues
from processor.test.test_workspace_path import review

#: SQS's old message limit, and the processing queues' since 7.624.00 (PROCESSING_QUEUE_MAX_MESSAGE_BYTES).
OLD_LIMIT, LIMIT = 262_144, 1_048_576
#: A character of 4 bytes in UTF-8 and 12 in the ingestors' JSON (``json.dumps``' escapes): the widest text.
WIDEST = '\U0001d538'
MAX_TEXT = 50_000


def widest_review() -> dict:
    return review(text=WIDEST * MAX_TEXT)


def refused_as_too_large(error: ClientError) -> bool:
    detail = error.response.get('Error', {})
    return detail.get('Code') == 'ValidationException' and 'size' in str(detail.get('Message', '')).lower()


def test_the_widest_review_is_past_the_old_limit_and_within_the_new():
    body = len(json.dumps(widest_review(), default=str).encode())
    assert OLD_LIMIT < body <= LIMIT


def test_the_widest_review_is_stored_whole():
    with issues.world() as (feedback, _llm):
        outcome = issues.deliver(widest_review())
        [item] = feedback.scan()['Items']
    assert (outcome['status'], item['original_text'] == WIDEST * MAX_TEXT) == ('success', True)


def test_a_failed_translation_of_it_with_no_other_large_field_is_stored_whole_just_under_the_limit():
    # (the translation's fallback is the original text, stored again as normalized_text: 400,000 bytes of text,
    # under DynamoDB's 409,600 by about 9 KB, no guarantee: a few KB more of any field fails it as below)
    with issues.world() as (feedback, _llm), patch.object(handler, 'detect_language', return_value='de'):
        outcome = issues.deliver(widest_review())
        [item] = feedback.scan()['Items']
    assert (outcome['status'], item['normalized_text'] == item['original_text']) == ('success', True)


def wide_metadata_review() -> dict:
    """A review whose metadata holds 450 extra keys of 1,000 characters each: the schema caps each value, not their
    count, so its item passes 400 KB while its message stays within the new limit."""
    return review(metadata={f'note_{n:03d}': 'x' * 1_000 for n in range(450)})


def test_an_item_past_the_limit_fails_its_record_and_stores_nothing():
    message = wide_metadata_review()
    with issues.world() as (feedback, _llm):
        with pytest.raises(ClientError) as raised:
            issues.deliver(message)
        items = feedback.scan()['Items']
    assert (OLD_LIMIT < len(json.dumps(message).encode()) <= LIMIT, refused_as_too_large(raised.value), items) == (
        True, True, [])


def test_under_the_idempotency_layer_it_fails_again_on_its_next_delivery():
    # (no outcome is kept for a record that raised: SQS's next delivery is processed again, then the DLQ takes it)
    with issues.world([issues.insights()] * 2, idempotent=True) as (feedback, llm):
        for _ in range(2):
            with pytest.raises(ClientError):
                issues.deliver(wide_metadata_review())
        items = feedback.scan()['Items']
    assert (items, llm.call_count) == ([], 2)

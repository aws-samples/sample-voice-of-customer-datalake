"""A message between SQS's old 256 KiB limit and its 1 MiB one reaches the processor since 7.624.00, which set both
processing queues' limit to 1 MiB (lib/stacks/ingestion-processing-queue.ts); before, SQS refused it at the send and the
ingestor lost it.

What the processor does with it: an inline ``raw_data`` is archived to S3, never stored on the item; ``text`` is capped
at 50,000 characters, and the widest review a message can carry is stored whole. Since 7.626.00 the stored item is
kept under DynamoDB's 400 KB for every real source: a failed translation stores no copy of the text
(``normalized_text``), and metadata is at most ``MAX_METADATA_BYTES`` (192 KiB). So the widest a real source sends (a
CSV row of 50,000 four-byte characters, its translation failed, its 30 metadata columns full) is stored, about 330 KB,
where it failed the write before; and
metadata past the cap, which no producer sends, is refused at validation, before its model call, and the record goes
to the processing DLQ after its receives, with its alarm. Since 8.00.00 so is a message whose fields are each within
their caps but whose item would pass 400 KB with its enrichment (``MAX_STORED_MESSAGE_BYTES``). It is never stored in
part, never dropped unseen.
"""
import json
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from processor import handler
from processor.test import test_source_updates as issues
from processor.test.test_workspace_path import review
from shared import categorization
from shared.ingest_schemas import (
    DYNAMODB_ITEM_BYTES,
    ENRICHMENT_RESERVE_BYTES,
    MAX_METADATA_BYTES,
    MAX_STORED_MESSAGE_BYTES,
)

#: SQS's old message limit, and the processing queues' since 7.624.00 (PROCESSING_QUEUE_MAX_MESSAGE_BYTES).
OLD_LIMIT, LIMIT = 262_144, 1_048_576
#: A character of 4 bytes in UTF-8 and 12 in the ingestors' JSON (``json.dumps``' escapes): the widest text.
WIDEST = '\U0001d538'
MAX_TEXT = 50_000
#: DynamoDB's item limit.
ITEM_LIMIT = 409_600


def widest_review(**fields) -> dict:
    return review(text=WIDEST * MAX_TEXT, **fields)


def widest_csv_row() -> dict:
    """The widest a real source sends: a CSV import's 30 metadata columns (shared/csv_columns.py MAX_METADATA_KEYS) of
    1,000 four-byte characters, beside the widest text."""
    return widest_review(metadata={WIDEST * 62 + f'{n:02d}': WIDEST * 1_000 for n in range(30)})


def test_the_widest_review_is_past_the_old_limit_and_within_the_new():
    body = len(json.dumps(widest_review(), default=str).encode())
    assert OLD_LIMIT < body <= LIMIT


def test_the_widest_review_is_stored_whole():
    with issues.world() as (feedback, _llm):
        outcome = issues.deliver(widest_review())
        [item] = feedback.scan()['Items']
    assert (outcome['status'], item['original_text'] == WIDEST * MAX_TEXT) == ('success', True)


def failing_translation():
    """``translate_text`` whose client fails: categorization's own fallback, the original text, is what it returns."""
    client = MagicMock()
    client.translate_text.side_effect = RuntimeError('translate is unavailable')
    return patch.object(handler, 'translate_text',
                        side_effect=lambda text, source, target: categorization.translate_text(client, text, source,
                                                                                               target))


def test_a_failed_translation_stores_no_copy_of_the_text():
    # (the translation's fallback is the original text: the item is as one in the primary language)
    with issues.world() as (feedback, _llm), patch.object(handler, 'detect_language', return_value='de'), \
            failing_translation():
        outcome = issues.deliver(widest_review())
        [item] = feedback.scan()['Items']
    assert (outcome['status'], item['original_language'], 'normalized_text' in item) == ('success', 'de', False)


def sized_writes(sizes: list[int]):
    """``write_to_dynamodb`` recording each item's size (UTF-8 JSON) before it writes it."""
    real = handler.write_to_dynamodb

    def write(item: dict, scope=None) -> bool:
        sizes.append(len(json.dumps(item, ensure_ascii=False, default=str).encode()))
        return real(item, scope)

    return patch.object(handler, 'write_to_dynamodb', write)


def test_the_widest_a_real_source_sends_is_stored_its_translation_failed():
    # (before 7.626.00 the copy took it to ~520 KB, and its write failed after three model calls)
    message = widest_csv_row()
    sizes: list[int] = []
    with issues.world() as (feedback, _llm), patch.object(handler, 'detect_language', return_value='de'), \
            failing_translation(), sized_writes(sizes):
        try:
            outcome = issues.deliver(message)
        except ClientError as error:
            pytest.fail(f'its write was refused ({error.response.get("Error", {}).get("Code")}): the item is '
                        f'{sizes} bytes, past {ITEM_LIMIT}')
        except Exception as error:  # noqa: BLE001 (any other refusal fails here too, by name)
            pytest.fail(f'it was refused before its write: {type(error).__name__}: {str(error)[:200]}')
        [item] = feedback.scan()['Items']
    stored = len(json.dumps(item, ensure_ascii=False, default=str).encode())
    assert (len(json.dumps(message).encode()) <= LIMIT, outcome['status'], stored < ITEM_LIMIT) == (
        True, 'success', True)


def refused_twice(message: dict) -> tuple[list[str], list[str], list, int]:
    """Two deliveries of *message* under the idempotency layer: each refusal's class and text, the stored items and
    the model calls."""
    caught: list[Exception] = []
    with issues.world([issues.insights()] * 2, idempotent=True) as (feedback, llm):
        for _ in range(2):
            try:
                issues.deliver(message)
            except Exception as error:  # noqa: BLE001 (any: the caller's assertion says which)
                caught.append(error)
        items = feedback.scan()['Items']
    return [type(error).__name__ for error in caught], [str(error) for error in caught], items, llm.call_count


def test_metadata_past_its_cap_is_refused_before_any_model_call():
    # (450 extra keys of 1,000 characters: no producer sends it; refused at validation, the record fails to the DLQ)
    names, texts, items, calls = refused_twice(review(metadata={f'note_{n:03d}': 'x' * 1_000 for n in range(450)}))
    # (the processor names the field and the error's kind only, never the message's content)
    assert (names, ['metadata: value_error' in text for text in texts], items, calls) == (
        ['MessageRejectedError'] * 2, [True, True], [], 0)


def past_the_item_limit() -> dict:
    """The Known gap of 7.626.00, closed in 8.00.00: a message whose item would pass DynamoDB's 400 KB. The widest
    text (200 KB) and metadata just under ``MAX_METADATA_BYTES`` (190 keys of 1,000 characters, ~193 KB): each field
    is within its own cap, the two together are past what one item may store (``MAX_STORED_MESSAGE_BYTES``)."""
    return widest_review(metadata={f'note_{n:03d}': 'x' * 1_000 for n in range(190)})


def test_the_parts_of_a_message_past_the_item_limit_are_each_within_their_caps():
    message = past_the_item_limit()
    metadata = len(json.dumps(message['metadata'], ensure_ascii=False).encode())
    assert (len(message['text']), metadata <= MAX_METADATA_BYTES) == (MAX_TEXT, True)


def test_a_message_past_the_item_limit_is_refused_before_any_model_call():
    # (before 8.00.00 it reached the model, then its write was refused for its size: three model calls lost)
    names, texts, items, calls = refused_twice(past_the_item_limit())
    # (a model-level refusal: the row names the message, never its content)
    assert (names, ['(message): value_error' in text for text in texts], items, calls) == (
        ['MessageRejectedError'] * 2, [True, True], [], 0)


def test_the_room_left_holds_the_processors_own_attributes():
    # (DynamoDB's item, less the widest message the schema takes, leaves the reserve the enrichment's fields fit in)
    assert (MAX_STORED_MESSAGE_BYTES + ENRICHMENT_RESERVE_BYTES, DYNAMODB_ITEM_BYTES) == (ITEM_LIMIT, ITEM_LIMIT)

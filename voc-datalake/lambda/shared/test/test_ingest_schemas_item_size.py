"""What one item may store of a message (8.00.00, ``MAX_STORED_MESSAGE_BYTES``): each field within its own cap, but
text and metadata together past what DynamoDB's 400 KB item holds beside the enrichment, is refused at validation,
before any model call. Before, the schema took it and its write failed after the model call (TENETS.md tenet 1)."""
import pytest

from shared.ingest_schemas import (
    MAX_STORED_MESSAGE_BYTES,
    MAX_TEXT_LENGTH,
    MessageMetadata,
    MessageValidationError,
    validate_message,
)

#: Four bytes in UTF-8: the widest a character of the text can be.
WIDEST = '\U0001d538'
#: 190 notes of 1,000 characters: ~193 KB, just under the metadata cap (192 KiB = 196,608 bytes).
NOTES = {f'note_{n:03d}': 'x' * 1_000 for n in range(190)}


def message(**fields) -> dict:
    return {'id': 'big-1', 'source_platform': 'csv_upload', 'text': WIDEST * MAX_TEXT_LENGTH,
            'created_at': '2026-01-01T00:00:00Z', **fields}


def test_the_widest_text_and_the_notes_are_each_taken_alone():
    # (so the refusal below is the combined bound, not the text's or the metadata's own cap)
    alone = validate_message(message())
    assert (len(alone.text), MessageMetadata.model_validate(NOTES).model_extra == NOTES) == (MAX_TEXT_LENGTH, True)


def test_together_they_are_refused_naming_the_bound_and_never_the_content():
    with pytest.raises(MessageValidationError) as refused:
        validate_message(message(metadata=NOTES))
    [line] = refused.value.errors
    size = int(line.removeprefix(': Value error, the message is ').split(' bytes')[0])
    assert (line.endswith(f'bytes, over the {MAX_STORED_MESSAGE_BYTES} one item may store'), size > 390_000,
            'xxxx' in line) == (True, True, False)


def test_the_widest_text_with_the_widest_csv_metadata_is_taken():
    # (a CSV import's 30 columns of 1,000 four-byte characters beside the widest text: ~330 KB, the widest a real
    # source sends)
    metadata = {f'{WIDEST * 62}{n:02d}': WIDEST * 1_000 for n in range(30)}
    assert validate_message(message(metadata=metadata)).id == 'big-1'


def test_an_inline_raw_copy_is_not_counted():
    # (the processor archives ``raw_data`` to S3 and never stores it on the item)
    raw = {'body': 'x' * 300_000}
    assert validate_message(message(raw_data=raw)).raw_data == raw

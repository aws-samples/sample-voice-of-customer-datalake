"""``MessageMetadata`` refuses metadata over ``MAX_METADATA_BYTES`` (192 KiB as UTF-8 JSON, 7.626.00): above every
producer's widest, so no message any source sends today is refused, and an outlier is refused before its model call."""
import pytest
from pydantic import ValidationError

from shared.ingest_schemas import MAX_METADATA_BYTES, MessageMetadata

#: A four-byte character: the widest a metadata value can be per character.
WIDE = '\U0001d538'


def validated(metadata: dict) -> MessageMetadata:
    """*metadata* as the schema takes it; a refusal fails the test at once, with the schema's own words."""
    try:
        return MessageMetadata.model_validate(metadata)
    except ValidationError as error:
        pytest.fail(f'refused under the cap: {error.errors()[0]["msg"]}')


def test_the_cap_is_192_kib():
    assert MAX_METADATA_BYTES == 196_608


def test_a_csv_rows_widest_metadata_passes():
    # (shared/csv_columns.py's bounds: 30 columns, keys of 64 and values of 1,000 four-byte characters, ~128 KB)
    assert validated({WIDE * 62 + f'{n:02d}': WIDE * 1_000 for n in range(30)}) is not None


def test_a_form_responses_widest_metadata_passes():
    # (shared/forms_v2_responses.py's bounds: 30 multi-choice answers of all 50 options with 40-character codes,
    # 20,000 characters of free text in all, 20 hidden values of 200: ~165 KB in a four-byte script)
    answers = {f'q{n:02d}': {'choices': [f'{m:02d}' + 'c' * 38 for m in range(50)],
                             **({'other': WIDE * 5_000} if n < 4 else {})} for n in range(30)}
    hidden = {f'h{n:02d}': WIDE * 200 for n in range(20)}
    assert validated({'form_answers': answers, 'form_hidden': hidden}) is not None


def test_metadata_past_the_cap_is_refused():
    with pytest.raises(ValidationError, match='over the 196608'):
        MessageMetadata.model_validate({f'note_{n:03d}': 'x' * 1_000 for n in range(200)})

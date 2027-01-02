"""``alias_ids`` (8.00.00, ingestion-plugins-05): the other ids a review is known by, checked by the processor's
duplicate check. Cleaned as an id is; at most ``MAX_ALIAS_IDS``, each 1-``MAX_ID_LENGTH`` characters."""
import pytest

from shared.ingest_schemas import MAX_ALIAS_IDS, MAX_ID_LENGTH, MessageValidationError, validate_message


def message(**fields) -> dict:
    return {'id': 'web_a', 'source_platform': 'web_trustpilot_example_air', 'text': 'Late again',
            'created_at': '2026-01-01T00:00:00Z', **fields}


def test_aliases_are_taken_without_control_characters():
    assert validate_message(message(alias_ids=['web_b\x00', ' web_c '])).alias_ids == ['web_b', 'web_c']


def test_a_record_that_sends_none_has_none():
    assert validate_message(message()).alias_ids is None


@pytest.mark.parametrize('aliases', [
    ['web_b'] * (MAX_ALIAS_IDS + 1),
    [''],
    ['\x01'],
    ['x' * (MAX_ID_LENGTH + 1)],
], ids=['too many', 'empty', 'blank after cleaning', 'too long'])
def test_a_malformed_list_is_refused(aliases):
    with pytest.raises(MessageValidationError):
        validate_message(message(alias_ids=aliases))

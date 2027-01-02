"""A PR/FAQ's or a PRD's feedback filters, read from its ``doc_config`` (shared/document_feedback.py): its own
lists checked as the route checks them (7.620.00), so a config stored before that is too."""
import pytest

from shared.document_feedback import document_feedback_filters, validated_feedback_lists
from shared.exceptions import ValidationError


def test_the_lists_a_config_names_are_read_checked_and_a_null_one_is_all():
    filters = document_feedback_filters({'feedback_sources': ['web'], 'feedback_categories': None})
    assert (filters['sources'], filters['categories']) == (['web'], [])


def test_a_config_that_names_neither_list_reads_all_and_keeps_its_shape():
    assert validated_feedback_lists({'days': 7}) == {}
    filters = document_feedback_filters({})
    assert (filters['sources'], filters['categories']) == ([], [])


@pytest.mark.parametrize(('config', 'message'), [
    ({'feedback_sources': 'web'}, 'feedback_sources must be a list of strings, got str'),
    ({'feedback_categories': ['app'] * 101}, 'feedback_categories must hold at most 100 entries'),
])
def test_a_stored_list_that_is_no_list_of_strings_within_the_caps_is_refused_before_the_read(config, message):
    with pytest.raises(ValidationError) as refusal:
        document_feedback_filters(config)
    assert refusal.value.message == message

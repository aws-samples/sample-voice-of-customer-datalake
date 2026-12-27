"""``readable_by_id`` (8.00.00, G215; shared/app_feedback_tag.py): a read by id answers a micro-feedback answer only
for its own form's pages (the form named, the answer that form's), and every other item as before."""
import pytest

from shared.app_feedback_tag import readable_by_id

ANSWER = {'source_platform': 'feedback_form', 'source_channel': 'form_frm_1', 'tags': ['voc_app']}


@pytest.mark.parametrize('form_id', [None, '', 'frm_2', 'form_frm_1', 7])
def test_an_answer_is_refused_unless_its_own_form_is_named(form_id):
    assert readable_by_id(ANSWER, form_id) is False


def test_its_own_form_reads_it_whatever_the_tags_case():
    assert readable_by_id({**ANSWER, 'tags': [' VOC_APP ']}, 'frm_1') is True


@pytest.mark.parametrize('form_id', [None, 'frm_1'])
def test_a_customers_review_tagged_before_the_tag_was_reserved_is_read_as_before(form_id):
    """Its own page is where the tag is taken off it (shared/app_feedback_tag.py ``refuses_tag_edit``)."""
    assert readable_by_id({**ANSWER, 'source_platform': 'webscraper'}, form_id) is True


@pytest.mark.parametrize('form_id', [None, 'frm_1'])
def test_every_other_item_is_read_as_before(form_id):
    assert readable_by_id({'source_platform': 'feedback_form', 'source_channel': 'form_frm_1', 'tags': ['beta']},
                          form_id) is True

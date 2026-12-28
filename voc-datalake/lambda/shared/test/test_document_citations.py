"""A generated document's ``[Review N]`` marks resolved to ``[fb:<id>]`` citations (shared/document_citations.py;
G138; TENETS.md D4): the number names the review at that place in the prompt, only the document's own reviews are
cited, and no mark or foreign citation is left in the text. The prompts ask for a mark right after the sentence it
backs (``Checkout stalls. [Review 1]``), where the lineage route reads a citation as that sentence's."""
from __future__ import annotations

import pytest

from shared.document_citations import cite_reviews, cited_analysis, review_numbers
from shared.document_lineage import cited_sentences

REVIEWS = ('fb_a', 'fb_b', 'fb_c')
ALLOWED = set(REVIEWS)


@pytest.mark.parametrize(('mark', 'expected'), [
    ('[Review 1]', '[fb:fb_a]'),
    ('[Review #2]', '[fb:fb_b]'),
    ('[review 1, 3]', '[fb:fb_a][fb:fb_c]'),
    ('[Reviews 1 and 3]', '[fb:fb_a][fb:fb_c]'),
    ('[Review 3 & #2]', '[fb:fb_c][fb:fb_b]'),
    ('[ Review 1, 1 ]', '[fb:fb_a]'),
])
def test_each_mark_becomes_the_citations_of_the_reviews_it_numbers(mark, expected):
    assert cite_reviews(f'Checkout stalls. {mark} Next.', REVIEWS, ALLOWED) == f'Checkout stalls. {expected} Next.'


@pytest.mark.parametrize('mark', ['[Review 0]', '[Review 4]', '[Review 99, 0]'])
def test_a_number_that_names_no_review_takes_its_mark_and_the_space_before_it_away(mark):
    assert cite_reviews(f'Checkout stalls. {mark}\nNext.', REVIEWS, ALLOWED) == 'Checkout stalls.\nNext.'


def test_a_number_out_of_range_is_dropped_from_a_mark_that_names_others():
    assert cite_reviews('Slow. [Review 2, 9]', REVIEWS, ALLOWED) == 'Slow. [fb:fb_b]'


def test_a_review_with_no_id_keeps_the_numbers_after_it_in_place():
    reviews = review_numbers([{'feedback_id': 'fb_a'}, {'text': 'no id'}, {'feedback_id': 'fb_c'}], 3)
    assert reviews == ('fb_a', '', 'fb_c')
    assert cite_reviews('A. [Review 2] C. [Review 3]', reviews, {'fb_a', 'fb_c'}) == 'A. C. [fb:fb_c]'


def test_review_numbers_count_only_the_reviews_the_prompt_held():
    items = [{'feedback_id': f'fb_{i}'} for i in range(5)]
    assert review_numbers(items, 2) == ('fb_0', 'fb_1')
    assert review_numbers(items, 0) == ()
    assert review_numbers(items, -1) == ()
    assert review_numbers([{'feedback_id': 7}], 1) == ('',)


def test_only_the_documents_own_reviews_are_cited():
    """A number past the stored lineage (its list was capped) and a citation the model invented both go, so every
    cited review is one the document's ``input_feedback_ids`` lists."""
    text = 'Slow. [Review 1, 2] Own. [fb:fb_a] Invented. [fb:zzz]'
    assert cite_reviews(text, REVIEWS, {'fb_a'}) == 'Slow. [fb:fb_a] Own. [fb:fb_a] Invented. '


def test_no_reviews_means_no_citation_at_all():
    assert cite_reviews('Slow. [Review 1] Said. [fb:fb_a]', (), ()) == 'Slow. Said. '


def test_text_without_marks_is_left_as_it_is():
    text = '# PRD\n\n1. **Goal**: fewer stalls (see section [2]).\n'
    assert cite_reviews(text, REVIEWS, ALLOWED) == text


def test_the_analysis_texts_are_cited_and_anything_else_kept():
    analysis = {'problem': 'Stalls. [Review 2]', 'count': 3}
    assert cited_analysis(analysis, REVIEWS, ALLOWED) == {'problem': 'Stalls. [fb:fb_b]', 'count': 3}


def test_the_lineage_route_reads_each_cited_sentence():
    """The point of the marks: the lineage route traces a generated document sentence by sentence."""
    content = cite_reviews('Checkout stalls. [Review 1] Refunds are slow. [Review 2, 3] Nothing cited here.',
                           REVIEWS, ALLOWED)
    sentences, truncated = cited_sentences(content)
    assert truncated is False
    assert sentences == [
        {'index': 0, 'text': 'Checkout stalls.', 'feedback_ids': ['fb_a']},
        {'index': 1, 'text': 'Refunds are slow.', 'feedback_ids': ['fb_b', 'fb_c']},
    ]

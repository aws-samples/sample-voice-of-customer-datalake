"""A generated PR/FAQ's or PRD's quotations are checked against the reviews its prompts held (8.00.00, Q1; TENETS.md
tenet 2; shared/document_quotes.py): a verbatim quote is attributed to its review, any other is marked illustrative,
and redacted evidence stays redacted."""
from __future__ import annotations

import pytest

from shared.document_quotes import (
    ILLUSTRATIVE_MARKERS,
    QuoteCounts,
    check_quotes,
    checked_document,
    quote_evidence,
    received_quote_evidence,
    with_quote_counts,
)
from shared.feedback import format_feedback_for_llm
from shared.pii_redaction import redact_text

REVIEWS = [
    {'feedback_id': 'fb_a', 'original_text': 'The checkout page froze twice, and I lost my whole basket of shoes.',
     'direct_customer_quote': 'I lost my whole basket', 'problem_summary': 'Checkout freezes and loses the basket'},
    {'feedback_id': 'fb_b', 'original_text': 'Delivery came three days late without any message from the courier.'},
]
ILLUSTRATIVE = ILLUSTRATIVE_MARKERS['en']


def _evidence(items=REVIEWS, writer_context=''):
    ids = tuple(item.get('feedback_id', '') for item in items)
    return [(feedback_id, words) for feedback_id, words in
            quote_evidence(format_feedback_for_llm(items), ids, writer_context)]


def _checked(text, items=REVIEWS, allowed=('fb_a', 'fb_b'), language=None):
    counts = QuoteCounts()
    return check_quotes(text, _evidence(items), allowed, language, counts), counts


def test_a_fabricated_customer_quote_is_marked_illustrative():
    text, counts = _checked('"I finally booked a whole family trip in under two minutes," says Maria, a parent.')
    assert text == f'"I finally booked a whole family trip in under two minutes," {ILLUSTRATIVE} says Maria, a parent.'
    assert counts.as_block() == {'checked': 1, 'verbatim': 0, 'illustrative': 1}


def test_a_verbatim_quote_is_kept_and_attributed_to_its_review():
    text, counts = _checked('One shopper wrote: “the checkout page froze TWICE, and I lost my whole basket”.')
    assert text == 'One shopper wrote: “the checkout page froze TWICE, and I lost my whole basket”[fb:fb_a].'
    assert counts.as_block() == {'checked': 1, 'verbatim': 1, 'illustrative': 0}


def test_a_verbatim_quote_already_cited_on_its_line_is_not_cited_again():
    line = 'A buyer said "delivery came three days late without any message". [fb:fb_b]'
    assert _checked(line)[0] == line


def test_an_elided_quote_is_verbatim_when_its_parts_are_in_one_review_in_order():
    assert _checked('"The checkout page froze ... my whole basket of shoes"')[1].verbatim == 1
    assert _checked('"my whole basket of shoes … The checkout page froze"')[1].illustrative == 1
    assert _checked('"The checkout page froze ... without any message from the courier"')[1].illustrative == 1


def test_the_enrichment_summary_is_not_a_customer_quote():
    """A quote of the Problem Summary line (the model's words, not the customer's) is not verbatim."""
    assert _checked('"checkout freezes and loses the basket for shoppers"')[1].illustrative == 1


def test_a_review_the_document_does_not_list_is_not_cited_and_short_quotes_are_not_read():
    text, counts = _checked('Tap "Save for later" and "the checkout page froze twice, and I lost"', allowed=())
    assert text == 'Tap "Save for later" and "the checkout page froze twice, and I lost"'
    assert counts.as_block() == {'checked': 1, 'verbatim': 1, 'illustrative': 0}


def test_a_heading_keeps_no_citation_and_a_mark_is_never_added_twice():
    heading = '### "The checkout page froze twice, and I lost my whole basket"'
    assert _checked(heading)[0] == heading
    once = _checked('"We are committed to making every trip easy to book."')[0]
    assert _checked(once)[0] == once


@pytest.mark.parametrize(('language', 'marker'), [('es', '(cita ilustrativa)'), ('pt-BR', '(citação ilustrativa)'),
                                                  ('th', ILLUSTRATIVE), (None, ILLUSTRATIVE)])
def test_the_mark_is_in_the_documents_language(language, marker):
    assert _checked('«Nunca había reservado un viaje tan rápido con mi familia»', language=language)[0].endswith(marker)


def test_a_cjk_quote_is_read_by_its_characters():
    items = [{'feedback_id': 'fb_j', 'original_text': '支払い画面が何度も固まってしまい、とても困りました。'}]
    assert _checked('「支払い画面が何度も固まってしまい」', items, ('fb_j',))[0] == '「支払い画面が何度も固まってしまい」[fb:fb_j]'
    assert _checked('「新しい予約機能がとても便利で助かりました」', items, ('fb_j',))[1].illustrative == 1


def test_an_agents_review_quotes_are_evidence_without_an_id():
    writer = ('<reviews>\n12 customer reviews in scope.\nQuotes from the reviews:\n'
              '- (Late delivery) "my parcel sat in a depot for a week"\n</reviews>\n'
              '<memory>\n- "we always answer within a day, said support"\n</memory>')
    evidence = _evidence([], writer)
    assert evidence == [('', 'myparcelsatinadepotforaweek')]
    assert check_quotes('"My parcel sat in a depot for a week."', evidence, ()) == '"My parcel sat in a depot for a week."'


def test_redacted_evidence_stays_redacted_and_the_address_it_removed_is_never_attributed():
    review = redact_text('Email me at jane.doe@example.com when the refund for order 7 is finally processed').text
    assert '[EMAIL]' in review
    items = [{'feedback_id': 'fb_p', 'original_text': review}]
    kept, counts = _checked('"Email me at [EMAIL] when the refund for order 7 is finally processed"', items, ('fb_p',))
    assert kept == '"Email me at [EMAIL] when the refund for order 7 is finally processed"[fb:fb_p]'
    assert counts.verbatim == 1
    unredacted, counts = _checked('"Email me at jane.doe@example.com when the refund for order 7 is finally processed"',
                                  items, ('fb_p',))
    assert counts.illustrative == 1
    assert '[fb:fb_p]' not in unredacted


def test_the_document_is_counted_once_and_its_sections_are_checked_alike():
    quote = '"I finally booked a whole family trip in under two minutes"'
    content, sections, counts = checked_document(quote, {'press_release': quote, 'n': 3}, _evidence(), ())
    assert content == sections['press_release'] == f'{quote} {ILLUSTRATIVE}'
    assert sections['n'] == 3
    assert counts.as_block() == {'checked': 1, 'verbatim': 0, 'illustrative': 1}


@pytest.mark.parametrize(('stashed', 'read'), [(None, None), ('x', None), ([], []),
                                               ([['fb_a', 'words'], ['fb_b'], [1, 'x']], [('fb_a', 'words')])])
def test_stashed_evidence_is_read_back_leniently(stashed, read):
    assert received_quote_evidence(stashed) == read


def test_the_counts_go_on_a_recorded_methodology_block_only():
    counts = QuoteCounts(2, 1, 1)
    assert with_quote_counts({'step': 'prd'}, counts) == {'step': 'prd',
                                                          'quotes': {'checked': 2, 'verbatim': 1, 'illustrative': 1}}
    assert with_quote_counts({}, counts) == {}

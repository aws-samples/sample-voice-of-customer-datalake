"""What cites or quotes a review in a conversation or memory, and its removal (8.00.00, W7b item 6;
shared/review_quotes.py): ids found however they are stored, quotes found from hashed runs alone, the review's record
replaced, the rest left as it was."""
from __future__ import annotations

import json
from typing import Final

from shared.review_quotes import ERASED_RECORD, ERASED_TEXT, QuoteGrams, cited_ids, quote_grams, redact, review_texts

REVIEW: Final = 'The checkout page froze twice and I lost my whole basket of groceries'
OTHER: Final = 'Delivery was quick and the driver was friendly'


def _review(feedback_id: str = 'f1', *texts: str) -> QuoteGrams:
    return QuoteGrams.of(feedback_id, quote_grams(feedback_id, texts or (REVIEW,)))


class TestCitedIds:
    def test_ids_are_found_in_records_lists_pages_citations_and_json_held_as_text(self):
        tool = json.dumps({'items': [{'feedback_id': 'f1', 'original_text': REVIEW}, {'feedback_id': 'f2'}]})
        messages = [{'role': 'tool', 'content': tool}, {'role': 'assistant', 'content': 'As [fb:f3] says'},
                    {'metadata': {'feedback_ids': ['f4', 'f1']}}]
        page = json.dumps({'kind': 'feedback', 'feedbackId': 'f5'})
        assert cited_ids([json.dumps(messages), page]) == ['f1', 'f2', 'f3', 'f4', 'f5']

    def test_an_id_in_json_cut_short_is_found(self):
        cut = json.dumps([{'feedback_id': 'f1', 'original_text': REVIEW}, {'feedback_id': 'f2', 'x': 1}])[:-9]
        assert cited_ids([{'role': 'tool', 'content': cut}]) == ['f1', 'f2']

    def test_no_id_is_found_in_plain_words(self):
        assert cited_ids(['feedback_id f1 without quotes', {'id': 'f9'}, 3]) == []


class TestQuotes:
    def test_the_grams_hold_no_word_of_the_review(self):
        grams = quote_grams('f1', [REVIEW])
        assert grams
        assert not any(word.lower() in ' '.join(grams) for word in ('checkout', 'groceries', 'basket'))

    def test_a_run_of_six_words_is_a_quote_whatever_its_case_and_spacing(self):
        text, hits = _review().strip_text('She wrote: "page   FROZE twice, and I lost" yesterday')
        assert (text, hits) == (f'She wrote: "{ERASED_TEXT}" yesterday', 1)

    def test_a_reworded_sentence_and_five_words_are_not(self):
        sentence = 'the basket was lost when the page froze twice'
        assert _review().strip_text(sentence) == (sentence, 0)
        assert _review().strip_text('The checkout page froze twice') == ('The checkout page froze twice', 0)

    def test_a_short_review_is_a_quote_whole_and_two_words_never(self):
        assert _review('f1', 'Love the app').strip_text('Users say love the app!') == (f'Users say {ERASED_TEXT}!', 1)
        assert quote_grams('f1', ['Great app']) == []

    def test_review_texts_are_the_items_words(self):
        assert review_texts({'original_text': REVIEW, 'title': ' ', 'translated_text': OTHER, 'rating': 2}) == [
            REVIEW, OTHER]


class TestRedact:
    def test_the_reviews_record_goes_whole_and_the_others_stay(self):
        tool = json.dumps({'items': [{'feedback_id': 'f1', 'original_text': REVIEW}, {'feedback_id': 'f2'}]})
        value, hits = redact([{'role': 'tool', 'content': tool}], _review())
        assert hits == 1
        assert json.loads(value[0]['content']) == {'items': [ERASED_RECORD, {'feedback_id': 'f2'}]}

    def test_its_quote_citation_listed_id_and_page_go(self):
        messages = [{'role': 'assistant', 'content': f'One said "{REVIEW}" [fb:f1]', 'ids': {'feedback_ids': ['f1', 'f2']}},
                    {'page': {'kind': 'feedback', 'feedbackId': 'f1', 'filters': {}}}]
        value, hits = redact(messages, _review())
        assert hits == 4
        assert value == [{'role': 'assistant', 'content': f'One said "{ERASED_TEXT}" {ERASED_TEXT}',
                          'ids': {'feedback_ids': ['f2']}}, {'page': {'kind': 'feedback', 'filters': {}}}]

    def test_in_json_cut_short_the_id_and_the_quote_go(self):
        cut = json.dumps([{'feedback_id': 'f1', 'original_text': REVIEW}, {'feedback_id': 'f12'}])[:-2]
        value, hits = redact(cut, _review())
        assert ('f1"' not in value, 'f12' in value, 'groceries' in value, hits) == (True, True, False, 2)

    def test_a_value_citing_another_review_is_returned_as_it_is(self):
        messages = [{'role': 'assistant', 'content': OTHER, 'n': 3}]
        value, hits = redact(messages, _review())
        assert (value is messages, hits) == (True, 0)

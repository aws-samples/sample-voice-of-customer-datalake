"""A review's sentences as hashes (shared/review_sentences.py, 8.00.00): a run keeps them instead of the text, and
the broker's write rules match a write's text against them exactly as against the text."""
import pytest
from hypothesis import given
from hypothesis import strategies as st

from shared.review_sentences import (
    MAX_HASHED_SENTENCES,
    SENTENCE_HASH_RE,
    normalise,
    quotes_hashed,
    review_hashes,
    sentences,
)

REVIEW = 'The refund took three weeks and nobody answered my emails about it. Great app otherwise!'


def test_a_review_keeps_only_hashes_of_its_long_enough_sentences():
    found = review_hashes(REVIEW)
    assert len(found) == 1   # ("Great app otherwise!" is too short to be the customer's own words)
    assert SENTENCE_HASH_RE.fullmatch(found[0])
    assert found[0].startswith('12:')   # (its 12 words)
    assert 'refund' not in found[0]


def test_its_original_and_its_normalised_text_together_each_sentence_once_and_bounded():
    translated = 'Die Erstattung dauerte drei Wochen und niemand hat geantwortet.'
    assert len(review_hashes(REVIEW, translated, REVIEW)) == 2
    many = ' '.join(f'Sentence number {n} is long enough to be the words of a customer.' for n in range(40))
    assert len(review_hashes(many)) == MAX_HASHED_SENTENCES
    assert review_hashes(None, 7, '') == []


@pytest.mark.parametrize('text', [
    'As a customer said: "the refund took three weeks, and nobody answered my emails about it".',
    'THE REFUND TOOK THREE WEEKS AND NOBODY ANSWERED MY EMAILS ABOUT IT',
    'x = "the refund\u200b took three weeks and nobody answered my emails about it"',
])
def test_a_quote_is_found_by_its_hashes_as_by_its_text(text):
    hashes = review_hashes(REVIEW)
    assert quotes_hashed(text, hashes) is True
    assert any(sentence in normalise(text) for sentence in sentences(REVIEW))


@pytest.mark.parametrize('text', [
    'Refunds are slow and support does not answer (fb_0123abcd).',
    'the refund took three weeks and nobody answered my email about it',   # (another word: a paraphrase passes)
    'the refund took three weeks and nobody answered my emails about itself',   # (whole words only)
])
def test_a_paraphrase_or_a_partial_word_is_not_a_quote(text):
    assert quotes_hashed(text, review_hashes(REVIEW)) is False


def test_a_malformed_hash_is_skipped():
    assert quotes_hashed(REVIEW, ['13:not-hex', 'refund took three weeks', '']) is False


_WORDS = st.lists(st.sampled_from(['refund', 'late', 'order', 'box', 'never', 'came', 'support', 'slow']),
                  min_size=1, max_size=12)


@given(review=st.lists(_WORDS, min_size=1, max_size=4), text=_WORDS, inner=st.integers(0, 3))
def test_matching_by_hashes_is_matching_by_text(review, text, inner):
    """Invariant: for any review and any text (with or without one of its sentences inside), the hashes find a quote
    exactly when the text's sentences do (the rule the broker held before 8.00.00, on whole words)."""
    body = '. '.join(' '.join(words) for words in review) + '.'
    quoted = review[inner % len(review)]
    haystack = ' '.join([*text, *quoted, *text])
    by_text = any(sentence in normalise(haystack) for sentence in sentences(body))
    assert quotes_hashed(haystack, review_hashes(body)) is by_text


def test_the_hash_form_is_the_runtimes():
    assert SENTENCE_HASH_RE.fullmatch('1:' + '0' * 32)
    assert not SENTENCE_HASH_RE.fullmatch('0:' + '0' * 32)

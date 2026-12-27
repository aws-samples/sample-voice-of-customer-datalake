"""The erasure's free-text rule (shared/erasure_redact.py, 8.01.00 G90): the erased value, matched as a literal and
case-insensitively, becomes ``[removed]``; nothing else in the text changes."""
from __future__ import annotations

import pytest

from shared.erasure_redact import PLACEHOLDER, LiteralRedactor

ADDRESS = 'jane@example.com'


def test_the_placeholder_is_fixed():
    assert PLACEHOLDER == '[removed]'


@pytest.mark.parametrize(('text', 'expected'), [
    ('write to jane@example.com please', 'write to [removed] please'),
    ('JANE@EXAMPLE.COM and Jane@Example.com', '[removed] and [removed]'),
    ('<jane@example.com>', '<[removed]>'),
    ('ends with jane@example.com.', 'ends with [removed].'),
    ('(jane@example.com)', '([removed])'),
])
def test_each_occurrence_is_replaced_whatever_its_case(text, expected):
    redactor = LiteralRedactor(ADDRESS)
    assert redactor.text(text) == (expected, expected.count(PLACEHOLDER))


@pytest.mark.parametrize('text', [
    'mary.jane@example.com', 'xjane@example.com', 'jane@example.com.au', 'jane@example.community',
    'jane+tag@example.com', 'jane-doe@example.com', 'no address here', ''])
def test_another_address_or_none_is_left_whole(text):
    redactor = LiteralRedactor(ADDRESS)
    assert redactor.text(text) == (text, 0)
    assert not redactor.holds(text)


@pytest.mark.parametrize('value', ['', '   '])
def test_a_blank_value_matches_nothing(value):
    redactor = LiteralRedactor(value)
    assert not redactor.active
    assert redactor.text('anything at all') == ('anything at all', 0)
    assert redactor.redacted({'a': 'anything'}) is None


def test_the_value_is_matched_as_a_literal_never_as_a_pattern():
    redactor = LiteralRedactor('a.b@x.io')
    assert redactor.text('aXb@x.io and a.b@x.io') == ('aXb@x.io and [removed]', 1)


def test_nested_values_are_rewritten_keys_never():
    redactor = LiteralRedactor(ADDRESS)
    value = {'jane@example.com': 'kept key', 'note': 'ask Jane@example.com', 'n': 3,
             'replies': [{'text': 'cc jane@example.com', 'by': 'sub-1'}, {'text': 'fine'}]}

    assert redactor.holds(value)
    assert redactor.redacted(value) == {
        'jane@example.com': 'kept key', 'note': 'ask [removed]', 'n': 3,
        'replies': [{'text': 'cc [removed]', 'by': 'sub-1'}, {'text': 'fine'}]}
    assert redactor.count == 2


def test_nothing_to_change_answers_none_and_counts_nothing():
    redactor = LiteralRedactor(ADDRESS)
    assert redactor.redacted({'note': 'nothing here', 'list': ['x', 1]}) is None
    assert redactor.redacted(7) is None
    assert redactor.count == 0


def test_a_bound_cuts_only_the_strings_that_changed():
    redactor = LiteralRedactor('a@b.io')
    long_kept = 'x' * 20
    assert redactor.redacted(['a@b.io', long_kept], limit=5) == ['[remo', long_kept]
    assert redactor.text('a@b.io', limit=4) == ('[rem', 1)

"""Passages between quotation marks that are nobody's words, left alone by the quotation check (8.00.00, Q2;
shared/quote_exemptions.py, shared/document_quotes.py): code, and a UI label named as one. A quote reported as
someone's words is never exempted, whatever stands around it."""
from __future__ import annotations

import pytest

from shared.document_quotes import ILLUSTRATIVE_MARKERS, QuoteCounts, check_quotes, checked_changes, checked_revision
from shared.quote_exemptions import code_masked, in_code, is_ui_label

ILLUSTRATIVE = ILLUSTRATIVE_MARKERS['en']
LONG = '"Pay later with no fees at all today"'


def _checked(text):
    """``text`` as the check leaves it with no evidence, and how many quotations it read."""
    counts = QuoteCounts()
    return check_quotes(text, [], (), counts=counts), counts.checked


@pytest.mark.parametrize('text', [
    'Call the API with `{"note": "I finally booked a whole family trip in under two minutes"}` as its body.',
    '```json\n{"message": "The payment could not be processed, please try again"}\n```',
    '~~~~\nerror = "The payment could not be processed, please try again"\n~~~~',
    '``` \nprint("an unclosed fence runs to the end of the document text")',
    'Inline code may span a line: `log("the payment could not be processed,\nplease try again now")`.',
    # (REVIEW-3 shared-misc-01) a fence in a nested list item, 4 or more spaces in, and one on a list marker's line,
    # each with a blank line inside (which ends an inline span: only the fence rule masks them)
    ('- Step one:\n  - Send:\n\n    ```json\n    {}\n\n    {"message": "The payment could not be processed, please '
     'try again"}\n    ```'),
    '1. ```\n   x = 1\n\n   y = "the payment could not be processed, please try again"\n   ```',
])
def test_a_quotation_in_code_is_not_read(text):
    assert _checked(text) == (text, 0)


def test_a_fence_ends_at_its_closing_line_and_a_quotation_after_it_is_read():
    text = f'```\nx = "the payment could not be processed, try again"\n```\n\n{LONG} says a buyer.'
    assert _checked(text) == (text.replace(LONG, f'{LONG} {ILLUSTRATIVE}'), 1)


def test_a_nested_fence_ends_at_its_indented_closing_line_and_a_quotation_after_it_is_read():
    text = (f'- Step:\n\n      ```\n      x = 1\n\n      y = "the payment could not be processed, try again"\n      ```\n\n'
            f'{LONG} says a buyer.')
    assert _checked(text) == (text.replace(LONG, f'{LONG} {ILLUSTRATIVE}'), 1)


def test_a_quotation_mark_in_code_never_pairs_with_one_outside():
    text = 'Type `"` then: "I finally booked a whole family trip in under two minutes" says Maria.'
    assert _checked(text)[0] == text.replace('minutes"', f'minutes" {ILLUSTRATIVE}')


def test_a_blank_line_ends_an_unclosed_inline_span():
    text = 'A stray ` here.\n\n"I finally booked a whole family trip in under two minutes" ` says Maria.'
    assert _checked(text)[1] == 1


@pytest.mark.parametrize('text', [
    f'Tap {LONG} to finish.', f'She clicked on **{LONG}** twice.', f'Tapping {LONG} opens the plan.',
    f'Press the {LONG} button.', f'Open the {LONG} _tab_.', f'A new button labelled {LONG} appears.',
    f'The links, called {LONG} read better.', f'The {LONG} checkbox is ticked by default.',
])
def test_a_ui_label_named_as_one_is_not_read(text):
    assert _checked(text) == (text, 0)


@pytest.mark.parametrize('text', [
    f'One customer said {LONG} in her review.', f'A reviewer wrote: {LONG}', f'One review reads {LONG} and more.',
    f'The CEO told the press {LONG} at launch.', f'A review titled {LONG} went viral.', f'{LONG} says Maria.',
    f'Customers select {LONG} less often.', f'The {LONG} screen confuses people.', f'Pulsa {LONG} para pagar.',
    '"I tap the button and nothing ever happens at all," a customer says.',
    '"Where is the checkout button on this page?" asked one buyer, "I clicked everything."',
])
def test_a_quote_reported_as_someones_words_is_always_read(text):
    checked, read = _checked(text)
    assert read >= 1
    assert ILLUSTRATIVE in checked


def test_the_label_words_are_those_right_beside_the_marks():
    assert is_ui_label('Tap ', ' now')
    assert is_ui_label('the ', ' button.')
    assert not is_ui_label('Tap it, then she said ', ' now')
    assert not is_ui_label('the ', ' and then the button')


def test_code_is_masked_in_place_and_located():
    text = 'a `b c` d\n```\ne\n```\nf'
    masked = code_masked(text)
    assert (len(masked), masked.count('\n')) == (len(text), text.count('\n'))
    assert masked == 'a       d\n   \n \n   \nf'
    assert [in_code(text, at) for at in (0, 3, 8, 12, len(text) - 1, len(text))] == [
        False, True, False, True, False, False]


def test_a_revision_change_that_starts_in_code_is_checked_in_the_whole_document_only():
    previous = '```\nold = "the payment could not be processed, try again"\n```\n\nThe end.'
    changes = [{'before': 'old =', 'after': 'new ='}, {'before': 'The end.', 'after': f'{LONG} says a buyer.'}]
    checked = checked_changes(previous, changes, [], ())
    assert [change['after'] for change in checked] == ['new =', f'{LONG} {ILLUSTRATIVE} says a buyer.']
    applied = previous.replace('old =', 'new =').replace('The end.', checked[1]['after'])
    revised, counts = checked_revision(previous, applied, [], ())
    assert revised.endswith(f'{LONG} {ILLUSTRATIVE} says a buyer.')
    assert counts.as_block() == {'checked': 1, 'verbatim': 0, 'illustrative': 1, 'carried': 0}

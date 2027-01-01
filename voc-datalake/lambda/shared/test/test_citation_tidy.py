"""8.00.00 (Q5): a removed ``[fb:<id>]`` citation takes its space with it (shared/focus_group_documents.py
``cited_only`` / ``without_citations``, every writer's and the erasure's removal): no space before punctuation, none
doubled, none at a line's end, a line's indentation kept, the citations kept untouched."""
import pytest

from shared.focus_group_documents import cited_only, without_citations


@pytest.mark.parametrize(('text', 'kept'), [
    ('Slow [fb:x].', 'Slow.'),
    ('Slow [fb:x], then late [fb:x]!', 'Slow, then late!'),
    ('Slow [fb:x] and late', 'Slow and late'),
    ('Slow [fb:x] [fb:y] and late', 'Slow and late'),
    ('a [fb:x]\t[fb:y].', 'a.'),
    ('Slow[fb:x] and late', 'Slow and late'),
    ('Slow[fb:x]late', 'Slowlate'),
    ('[fb:x] Slow', 'Slow'),
    ('  [fb:x] indented', '  indented'),
    ('Slow [fb:x]\nLate [fb:x]\n', 'Slow\nLate\n'),
    ('- [fb:x]', '-'),
    ('"It froze twice"[fb:x].', '"It froze twice".'),
    ('[fb:[fb:x]y] after', 'after'),
    ('Slow [fb:k] and [fb:x] late [fb:k].', 'Slow [fb:k] and late [fb:k].'),
])
def test_a_removed_citation_takes_its_space_with_it(text, kept):
    assert cited_only(text, ['k']) == kept


def test_the_erasures_removal_is_tidied_the_same_way():
    assert without_citations('Slow [fb:x] and late [fb:k].', {'x'}) == 'Slow and late [fb:k].'


def test_a_text_with_no_citation_to_remove_is_returned_as_it_is():
    text = 'Two  spaces , kept [fb:k] .'
    assert cited_only(text, ['k']) == text


def test_a_text_holding_every_gap_mark_keeps_its_spaces_but_loses_no_character():
    # Every private-use character the helper may take for a mark (focus_group_documents.py ``_GAP_MARKS``).
    marks = ''.join(chr(code) for code in range(0xE000, 0xE100))
    assert cited_only(f'{marks} Slow [fb:x].', []) == f'{marks} Slow .'

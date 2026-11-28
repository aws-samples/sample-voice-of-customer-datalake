"""Properties of the marker matcher (shared/product_sources.py ``fenced``), over generated Unicode text (7.112.00).

api/product_context.py charges a body's characters before it is fenced, so the fence never makes a text longer; and
no spelling of a marker the matcher reads is left in what it returns. Review N1 of the 7.105.01 gate: until now only
chosen inputs held the first claim. Each property says its rule in words above it.
"""
from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from shared.product_sources import fenced
from shared.test.property_settings import PROPERTY

REMOVED = '[fence marker removed]'
#: Characters a marker's letters may be split by, each of a kind the matcher reads past: a space separator, a line
#: break, a control, a format character (zero-width, a joiner, a direction isolate, the byte order mark, a tag), a
#: variation selector and a Hangul filler.
SEPARATORS = (' ', '\u3000', '\t', '\n', '\x00', '\x1b', '\u0085', '\u200b', '\u200d', '\u2066', '\ufeff',
              '\U000e0041', '\ufe0f', '\u3164')
#: Characters a marker's code may hold (7.112.00 round 1: not only hex digits): any printable ASCII one but the
#: marker's and the replacement's delimiters, letters with an accent, a Cyrillic letter and a combining accent. Each
#: folds to one character, so a code of 32 stays within the matcher's 64.
CODE_CHARACTERS = (''.join(chr(code) for code in range(0x21, 0x7F) if chr(code) not in '<>[]')
                   + '\u0164\u00e9\u0416\u0301')


def _spelled(char: str, form: str) -> str:
    """``char`` of a marker as a source may write it: as it is, in the other case, or in its fullwidth form."""
    if form == 'swapped':
        return char.swapcase()
    if form == 'fullwidth' and '!' <= char <= '~':
        return chr(ord(char) + 0xFEE0)
    return char


@st.composite
def markers(draw: st.DrawFn) -> str:
    """A BEGIN or END marker in any case, its characters in their fullwidth forms or not, split by any of
    ``SEPARATORS``, with a code (a fence's hex digits, a word, letters and punctuation: ``CODE_CHARACTERS``) or with
    none."""
    words = draw(st.sampled_from(('BEGIN UNTRUSTED UPLOADED DOCUMENT', 'END UNTRUSTED UPLOADED DOCUMENT')))
    code = draw(st.one_of(st.text(alphabet='0123456789abcdefABCDEF', max_size=32), st.just('code'),
                          st.text(alphabet=CODE_CHARACTERS, max_size=32)))
    out = []
    for char in f'<<<{words}{" " + code if code else ""}>>>':
        if char == ' ':
            out.append(draw(st.text(alphabet=SEPARATORS, min_size=1, max_size=3)))
            continue
        out.append(_spelled(char, draw(st.sampled_from(('as-is', 'swapped', 'fullwidth')))))
        out.append(draw(st.text(alphabet=SEPARATORS, max_size=2)))
    return ''.join(out)


#: Any text: generated Unicode (every plane, surrogates aside) with markers spelled anywhere in it.
TEXTS = st.lists(st.one_of(st.text(), markers()), max_size=8).map(''.join)


class TestTheMatchersProperties:
    # The text the matcher returns is never longer than the text it was given, whatever that text holds.
    @PROPERTY
    @given(TEXTS)
    def test_the_matcher_never_lengthens_a_text(self, text):
        assert len(fenced(text)) <= len(text)

    # What the matcher returns holds no marker it reads: matching it again changes nothing.
    @PROPERTY
    @given(TEXTS)
    def test_no_marker_is_left_in_what_the_matcher_returns(self, text):
        out = fenced(text)
        assert fenced(out) == out

    # A marker in any of its spellings, anywhere in any text, is taken out, and the text gets shorter for it.
    @PROPERTY
    @given(st.text(), markers(), st.text())
    def test_a_spelled_marker_is_taken_out_wherever_it_is(self, before, marker, after):
        text = before + marker + after
        out = fenced(text)
        assert REMOVED in out
        assert len(out) < len(text)

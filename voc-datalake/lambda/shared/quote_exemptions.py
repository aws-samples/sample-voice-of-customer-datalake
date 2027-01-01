"""Passages between quotation marks that are not anyone's words, so the quotation check of a generated or revised
PR/FAQ / PRD (shared/document_quotes.py) leaves them alone (8.00.00, Q2; docs/project-workspace.md → Lineage, "Its
quotations are checked").

- **Code**: a fenced block (a line opening with three or more backticks or tildes, up to the line that closes it with
  the same character, or the end of the text) and an inline code span (a run of backticks, up to the same run, within
  one paragraph). ``code_masked`` blanks them (newlines kept, so every offset and line stays), and the check reads its
  quotation marks in the masked text: a JSON example or an error string in code is never marked.
- **A UI label in running text**, by the words right beside its marks, in English: right after a click or tap verb
  (``tap "…"``, ``clicked on "…"``), right after a UI element named by its label (``the button labelled "…"``,
  ``a tab called "…"``), or right before a UI element (``the "…" button``). Those words make the passage the name of
  something on a screen, not words someone said, so none of them is a way to present a customer's words: a quote
  reported by a speech verb (``said``, ``wrote``, ``reads``, ``told the press``, ``a review titled``) is never
  exempted. ``is_ui_label`` is deliberately narrow: a label with other wording (``select "…"``, the ``"…" screen``, a
  label in another language) is still read as a quotation, and marked illustrative when no review holds it.

Pure functions, no AWS.
"""
from __future__ import annotations

import re
from typing import Final

__all__ = ['code_masked', 'in_code', 'is_ui_label']

#: A fence's opening line: at any indentation, also after list markers (a fenced block in a nested list item sits 4
#: or more spaces in, and Markdown still renders it as code; REVIEW-3 shared-misc-01). Its closing line is the same
#: character, at least as many, at any indentation (``_fences_masked``).
_FENCE: Final = re.compile(r'^[ \t]*(?:(?:[-*+]|\d{1,9}[.)])[ \t]+)*(`{3,}|~{3,})')
_INLINE_CODE: Final = re.compile(r'(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)+?)(?<!`)\1(?!`)', re.DOTALL)
#: How far before a quotation's opening mark the words that make it a label are looked for.
_LOOK_BEHIND: Final = 60
_EMPHASIS: Final = r'[*_]*'
_UI_NOUN: Final = r'(?:button|link|tab|toggle|checkbox|dropdown|menu)s?'
_LABEL_BEFORE: Final = re.compile(
    rf'(?:\b(?:click|clicks|clicked|clicking|tap|taps|tapped|tapping)(?: on)?'
    rf'|\b{_UI_NOUN},? (?:labell?ed|called|titled|named)){_EMPHASIS} {_EMPHASIS}\Z', re.IGNORECASE)
_LABEL_AFTER: Final = re.compile(rf'{_EMPHASIS} {_EMPHASIS}{_UI_NOUN}(?![^\W_])', re.IGNORECASE)


_NOT_NEWLINE: Final = re.compile(r'[^\n]')


#: What ``in_code`` blanks code with: no text holds it (clean_stored_text drops control characters).
_SENTINEL: Final = '\x00'


def _blanked(text: str, fill: str) -> str:
    return _NOT_NEWLINE.sub(fill, text)


def _fences_masked(text: str, fill: str) -> str:
    """``text`` with each fenced block blanked, from its opening line to the line that closes it (the same character,
    at least as many) or the end of the text."""
    lines = text.split('\n')
    closing: re.Pattern[str] | None = None
    for index, line in enumerate(lines):
        if closing is not None:
            lines[index] = _blanked(line, fill)
            closing = None if closing.fullmatch(line) else closing
        elif opening := _FENCE.match(line):
            fence = opening.group(1)
            closing = re.compile(rf'[ \t]*{re.escape(fence[0])}{{{len(fence)},}}\s*')
            lines[index] = _blanked(line, fill)
    return '\n'.join(lines)


def code_masked(text: str, fill: str = ' ') -> str:
    """``text`` with its fenced blocks and inline code spans blanked (``fill``), as long as ``text``, its newlines
    kept."""
    fenced = _fences_masked(text, fill)
    return _INLINE_CODE.sub(lambda match: _blanked(match.group(0), fill), fenced)


def in_code(text: str, at: int) -> bool:
    """Whether the character at ``at`` of ``text`` is in a fenced block or an inline code span."""
    return 0 <= at < len(text) and code_masked(text, _SENTINEL)[at] == _SENTINEL


def is_ui_label(before: str, after: str) -> bool:
    """Whether a quotation is a UI label by the words right beside it (the module docstring): ``before`` is the text
    up to its opening mark, ``after`` the rest of its line from its closing mark."""
    return bool(_LABEL_BEFORE.search(before[-_LOOK_BEHIND:]) or _LABEL_AFTER.match(after))

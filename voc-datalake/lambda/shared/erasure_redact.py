"""The erasure's free-text rule (8.00.00, G90; TENETS.md D5): the erased value taken out of text people typed.

An erasure by email keeps the rows a person's address shows up in when they are the team's (a comment thread, a pin's
replies, a run's journal, a board request, a product document's proposal), and takes the address out of their free
text: every occurrence of the erased value, matched as a literal, case-insensitively, becomes ``PLACEHOLDER``. Only
the value goes: a name beside it, the sentence around it and every other address stay (an erasure is about one
address; telling a name apart in free text would need a model, and would guess).

A literal match is held to whole values: the character before it may not continue an address (a letter, digit, ``.``,
``%``, ``+``, ``-`` or ``_``) and the one after it may not either (a letter, digit, ``_`` or ``-``, or a ``.`` that
goes on with one), so erasing ``an@example.com`` never cuts ``jan@example.com`` or ``an@example.com.au``. A value that
is blank matches nothing.

One redactor per erasure (``LiteralRedactor(value)``), shared by every walk that rewrites free text (the projects
walk's threads and pins, the agents' run journals, the boards, and the plans', product documents' and engineering
rows' passes):

- ``holds(value)``: whether a string, or any string inside a list or a map's values, holds the erased value;
- ``text(string)``: the string with each occurrence replaced, and how many were;
- ``redacted(value)``: a string, list or map (its values; keys are never rewritten) with each occurrence replaced, or
  None when nothing in it holds the value, so a caller writes only what changed (and conditions its write on the value
  as read: a row changed meanwhile is read again, never overwritten);
- ``count``: how many occurrences this redactor replaced so far (a walk adds it to its job's report).

The placeholder is ``[removed]``, nine characters: a value shorter than that grows the text, so a caller bound to a
length cuts the result (``text(string, limit)``).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Final

__all__ = ['PLACEHOLDER', 'LiteralRedactor']

#: What the erased value becomes in free text.
PLACEHOLDER: Final = '[removed]'
#: Before a match: nothing that continues an address (or a word) on its left.
_BEFORE: Final = r'(?<![\w.%+\-])'
#: After a match: nothing that continues it on its right (a ``.`` only when another word character follows it).
_AFTER: Final = r'(?![\w\-]|\.\w)'


class LiteralRedactor:
    """One erased value's free-text rule (the module docstring)."""

    def __init__(self, value: str) -> None:
        wanted = value.strip()
        self._pattern = re.compile(f'{_BEFORE}{re.escape(wanted)}{_AFTER}', re.IGNORECASE) if wanted else None
        self.count = 0

    @property
    def active(self) -> bool:
        """Whether there is a value to erase (a blank one matches nothing)."""
        return self._pattern is not None

    def holds(self, value: object) -> bool:
        """Whether ``value`` (a string, or any string inside a list or a map's values, at any depth) holds the
        erased value."""
        if self._pattern is None:
            return False
        if isinstance(value, str):
            return self._pattern.search(value) is not None
        if isinstance(value, Mapping):
            return any(self.holds(item) for item in value.values())
        if isinstance(value, list | tuple):
            return any(self.holds(item) for item in value)
        return False

    def text(self, value: str, limit: int | None = None) -> tuple[str, int]:
        """``value`` with each occurrence of the erased value replaced by ``PLACEHOLDER`` (cut to ``limit`` when
        given), and how many were replaced; counted in ``count``."""
        if self._pattern is None:
            return value, 0
        replaced, found = self._pattern.subn(PLACEHOLDER, value)
        self.count += found
        return (replaced if limit is None else replaced[:limit]), found

    def redacted(self, value: object, limit: int | None = None) -> object | None:
        """``value`` (a string, a list, a map's values, at any depth; anything else kept) with each occurrence
        replaced; None when nothing in it holds the erased value. A string is cut to ``limit`` when given."""
        if not self.holds(value):
            return None
        return self._rewrite(value, limit)

    def _rewrite(self, value: object, limit: int | None) -> object:
        if isinstance(value, str):
            # A string that holds no occurrence is kept whole (never cut): only what changed is bounded.
            replaced, found = self.text(value)
            return (replaced if limit is None else replaced[:limit]) if found else value
        if isinstance(value, Mapping):
            return {key: self._rewrite(item, limit) for key, item in value.items()}
        if isinstance(value, list | tuple):
            return [self._rewrite(item, limit) for item in value]
        return value

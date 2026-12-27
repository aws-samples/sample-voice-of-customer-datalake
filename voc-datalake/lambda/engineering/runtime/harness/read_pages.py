"""``read_file``'s pages (8.00.00): a file read from line ``offset`` (from 1), at most ``limit`` lines, and never more
than ``MAX_PAGE_LINES`` lines or ``MAX_PAGE_BYTES`` bytes at once, whichever comes first.

A page that stops before the end is followed by the platform's note, outside the file's DATA block: the lines shown,
how many the file has, and the offset to read on from. A whole file read from its first line is its text as it is,
with no note (a file under a page reads as it always did). Lines are counted as git counts them
(``outputs.lines_of``: split at ``\\n`` only), so a numbered page shows the numbers a citation names.

The idea is pi's (earendil-works/pi, MIT: its read tool's offset and limit, cut at 2,000 lines or 50 KB, with a note
naming the offset to continue from); this code and its wording are the platform's own.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

MAX_PAGE_LINES: Final = 2_000
MAX_PAGE_BYTES: Final = 50 * 1024
#: The most of one file ``read_file`` reads: its lines are counted, and its pages taken, within it.
MAX_FILE_BYTES: Final = 16 * 1024 * 1024
#: Why a page stopped before the end: the page's line cap, its byte cap, or the caller's ``limit``.
_WHY: Final = {'lines': f'a page holds at most {MAX_PAGE_LINES:,} lines',
               'bytes': f'a page holds at most {MAX_PAGE_BYTES // 1024} KB', 'limit': 'your limit'}


@dataclass(frozen=True)
class Page:
    """The lines ``page`` took: their text as the file has it, the first and last line numbers (``last`` is
    ``first - 1`` for none), the file's line count, why it stopped before the end ('' at the end, a key of ``_WHY``)
    and, when one line alone is longer than a page, that line's size in bytes (its first ``MAX_PAGE_BYTES`` shown)."""

    text: str
    first: int
    last: int
    total: int
    why: str = ''
    long_line: int = 0


def page_arguments(arguments: Mapping[str, Any]) -> tuple[int, int]:
    """``read_file``'s ``offset`` (1 when left out) and ``limit`` (a page's cap when left out, and never above it);
    ``ValueError`` for anything but whole numbers from 1."""
    offset, limit = arguments.get('offset'), arguments.get('limit')
    offset = 1 if offset is None else offset
    limit = MAX_PAGE_LINES if limit is None else limit
    if type(offset) is not int or offset < 1:
        raise ValueError('offset is a line number, from 1')
    if type(limit) is not int or limit < 1:
        raise ValueError(f'limit is a number of lines, from 1 (a page holds at most {MAX_PAGE_LINES:,})')
    return offset, min(limit, MAX_PAGE_LINES)


def kept_lines(text: str) -> list[str]:
    """``text``'s lines, each with its line end kept (a CRLF's ``\\r`` too), split at ``\\n`` only: as many as
    ``outputs.lines_of`` counts (no empty line after a final newline), and joined they are ``text`` again."""
    pieces = text.split('\n')
    lines = [piece + '\n' for piece in pieces[:-1]]
    if pieces[-1]:
        lines.append(pieces[-1])
    return lines


def page(text: str, offset: int = 1, limit: int = MAX_PAGE_LINES) -> Page:
    """The lines of ``text`` from line ``offset``, at most ``limit`` of them and ``MAX_PAGE_BYTES`` bytes; a line
    longer than a page alone is shown cut at it. ``ValueError`` for an offset past the end (an empty file has its
    first, empty, page)."""
    lines = kept_lines(text)
    total = len(lines)
    if offset > max(total, 1):
        raise ValueError(f'offset {offset} is past the end: the file has {total:,} line{"" if total == 1 else "s"}')
    taken: list[str] = []
    size, why, long_line = 0, '', 0
    for line in lines[offset - 1:]:
        if len(taken) == limit:
            why = 'lines' if limit == MAX_PAGE_LINES else 'limit'
            break
        width = len(line.encode('utf-8'))
        if size + width > MAX_PAGE_BYTES:
            if not taken:
                taken.append(line.encode('utf-8')[:MAX_PAGE_BYTES].decode('utf-8', errors='ignore'))
                long_line = width
            why = 'bytes'
            break
        taken.append(line)
        size += width
    return Page(''.join(taken), offset, offset + len(taken) - 1, total, why, long_line)


def page_note(shown: Page, *, file_cut: bool = False) -> str:
    """What the platform says after a page ('' for a whole file read from its first line): a line shown cut, the lines
    shown of how many and the offset to read on from, the end reached, or a file over ``MAX_FILE_BYTES``."""
    parts: list[str] = []
    if shown.long_line:
        parts.append(f'Line {shown.first:,} is {shown.long_line:,} bytes, longer than a page: only its first '
                     f'{MAX_PAGE_BYTES // 1024} KB are shown.')
    if shown.last < shown.total:
        parts.append(f'Lines {shown.first:,}-{shown.last:,} of {shown.total:,} shown ({_WHY[shown.why]}). '
                     f'Read on with offset={shown.last + 1}.')
    elif shown.first > 1:
        parts.append(f'Lines {shown.first:,}-{shown.last:,} of {shown.total:,}: the end of the file.')
    if file_cut:
        megabytes = MAX_FILE_BYTES // (1024 * 1024)
        parts.append(f'The file is over {megabytes} MB: only its first {megabytes} MB are read, and its lines counted '
                     'in them.')
    return f'[read_file: {" ".join(parts)}]' if parts else ''

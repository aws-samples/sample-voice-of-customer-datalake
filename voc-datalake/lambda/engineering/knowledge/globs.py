"""Repository globs, matched without a backtracking regex (8.00.00 review, engineering-10).

A connected repository names globs in its workspace manifests (npm, pnpm, uv and Cargo ``members``) and its
``CODEOWNERS``; each was compiled into a regex (``*`` as ``[^/]*``, ``**`` as ``.*``), which Python's engine
backtracks on: ``*a*a*a*a*a*a*b`` against a directory of a's took minutes, so a commit could hang the layout read.
Here a glob is matched a path segment at a time:

* a path splits on ``/``; a segment of the pattern that is exactly ``**`` matches zero or more whole segments; any
  other segment matches one segment, its ``*`` any run of characters and ``?`` one character (neither ever a ``/``,
  as before); every other character, ``[`` and ``]`` included, stands for itself;
* within a segment the match is the classic greedy one with one back-up point (the last ``*``): each character of the
  text is passed at most once per ``*`` of the pattern, never in nested retries;
* across segments, the path segments each prefix of the glob can reach are carried part by part, so a pattern of
  many ``**`` costs its parts times the path's segments, never an exponent (and no recursion).

Standard library only; nothing here does IO.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Final

ANY_SEGMENTS: Final = '**'


def _segment_matches(pattern: str, text: str) -> bool:
    """``text`` (one path segment) matches ``pattern`` (one segment of a glob: ``*`` and ``?`` its wildcards)."""
    p = t = 0
    star = mark = -1
    while t < len(text):
        if p < len(pattern) and pattern[p] == '*':
            star, mark, p = p, t, p + 1
        elif p < len(pattern) and pattern[p] in ('?', text[t]):
            p, t = p + 1, t + 1
        elif star != -1:
            mark += 1
            p, t = star + 1, mark
        else:
            return False
    return all(char == '*' for char in pattern[p:])


def _segments(path: str) -> tuple[str, ...]:
    """``path``'s segments; the root ('') is one empty segment, which a ``*`` matches (as the regexes did: a
    CODEOWNERS ``*`` owns the root package)."""
    return tuple(part for part in path.split('/') if part) or ('',)


@dataclass(frozen=True)
class Glob:
    """One glob, its segments as written (consecutive ``**`` segments are one), matched by ``match``."""

    parts: tuple[str, ...]

    @classmethod
    def of(cls, pattern: str, *, anywhere: bool = False, or_below: bool = False) -> Glob:
        """``pattern`` (``/``-separated); ``anywhere``: it may start at any directory (``**/`` before it),
        ``or_below``: it also matches every path under what it matches (``/**`` after it), as a CODEOWNERS line."""
        parts = [*((ANY_SEGMENTS,) if anywhere else ()), *_segments(pattern), *((ANY_SEGMENTS,) if or_below else ())]
        kept: list[str] = []
        for part in parts:
            if not (part == ANY_SEGMENTS and kept and kept[-1] == ANY_SEGMENTS):
                kept.append(part)
        return cls(tuple(kept))

    def match(self, path: str) -> bool:
        """Whether ``path`` (``/``-separated, '' for the repository's root) matches the whole glob: the path segments
        each prefix of the glob can have reached, walked part by part (no recursion, however deep the path)."""
        texts = _segments(path)
        reached = {0}
        for part in self.parts:
            if part == ANY_SEGMENTS:
                reached = set(range(min(reached), len(texts) + 1))
            else:
                reached = {at + 1 for at in reached if at < len(texts) and _segment_matches(part, texts[at])}
            if not reached:
                return False
        return len(texts) in reached

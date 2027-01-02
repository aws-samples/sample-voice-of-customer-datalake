"""The review citations a generated PR/FAQ or PRD carries, sentence by sentence (8.00.00, G138; TENETS.md D4;
docs/project-workspace.md → Lineage).

The document generator's prompts number the reviews they hold by position (``### Review 1``, ``### Review 2``, …:
shared/feedback.py ``format_feedback_for_llm``) and ask the model to end each sentence that rests on reviews with
their numbers, ``[Review 3]`` or ``[Review 3, 7]`` (api/prompts/prfaq-generation.json, prd-generation.json); the later
steps of the chain carry the marks onto the sentences they write from the analysis. The numbers mean something only
against the list formatted for that one run, so they are resolved here, before the document is stored, to the
citation every other writer of project text uses, ``[fb:<feedback id>]`` (shared/focus_group_documents.py
``CITATION``), which the lineage route traces to each review's Silver row and raw keys (shared/document_lineage.py).

- A number that names no review the prompts held (0, one past the list, one whose review had no id) resolves to
  nothing, and the mark goes: no number is ever left in the text, nor read as whatever sat at that position.
- A ``[fb:<id>]`` the model wrote itself is kept only when it names one of the document's own reviews
  (``input_feedback_ids``), so every cited review is one of its lineage and retention's lineage pass, which reads that
  list, reaches it (jobs/retention/lineage.py).

Pure functions, no AWS.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any, Final

from shared.focus_group_documents import cited_only

__all__ = ['cite_reviews', 'cited_analysis', 'review_numbers']

#: A mark as the prompts ask for it, and the shapes a model writes it in: ``[Review 3]``, ``[Review #3]``,
#: ``[Reviews 3, 7]``, ``[Review 3 and 7]``. Each run of spaces has one way to match (``\s*(?:#\s*)?``, never
#: ``\s*#?\s*``, whose two runs could split the spaces between them in every repetition: exponential backtracking on
#: a long ``[Review 1,  2,  3, …`` with no closing bracket), and the mark starts at its bracket: the spaces before it,
#: which go with it when it resolves to nothing, are taken by ``_cited_marks`` (a leading ``[ \t]*`` would rescan a
#: long run of spaces from each of its positions).
REVIEW_MARK: Final = re.compile(
    r'\[\s*reviews?\s*(?:#\s*)?(?P<numbers>\d+(?:\s*(?:,|and|&)\s*(?:#\s*)?\d+)*)\s*\]', re.IGNORECASE)
#: The spaces a mark that resolves to nothing takes with it: those right before its bracket.
_LEAD: Final = ' \t'


def review_numbers(items: Sequence[Mapping[str, Any]], used: int) -> tuple[str, ...]:
    """What each review number of a prompt names: the ``feedback_id`` of the first ``used`` items, in prompt order,
    ``''`` for an item without one (so the numbers after it keep their place)."""
    return tuple(_feedback_id(item) for item in items[:max(used, 0)])


def _feedback_id(item: Mapping[str, Any]) -> str:
    value = item.get('feedback_id')
    return value if isinstance(value, str) else ''


def _resolved(numbers: str, reviews: Sequence[str]) -> list[str]:
    ids: list[str] = []
    digits = ''.join(char if char.isdecimal() else ' ' for char in numbers)
    for number in (int(one) for one in digits.split()):
        feedback_id = reviews[number - 1] if 1 <= number <= len(reviews) else ''
        if feedback_id and feedback_id not in ids:
            ids.append(feedback_id)
    return ids


def cite_reviews(text: str, reviews: Sequence[str], allowed: Collection[str]) -> str:
    """``text`` with each ``[Review N]`` mark replaced by the ``[fb:<id>]`` citations of the reviews it names
    (``reviews``: ``review_numbers``), kept only for the ids ``allowed`` lists (the document's
    ``input_feedback_ids``); every other citation removed."""
    kept = frozenset(allowed)

    def citations(match: re.Match[str]) -> str:
        return ''.join(f'[fb:{one}]' for one in _resolved(match.group('numbers'), reviews) if one in kept)

    return cited_only(_cited_marks(text, citations), sorted(kept))


def _cited_marks(text: str, citations: Callable[[re.Match[str]], str]) -> str:
    """``text`` with each mark replaced by its ``citations``; a mark that resolves to none goes with the spaces right
    before it (after the previous mark, so a space it kept is never taken)."""
    parts: list[str] = []
    end = 0
    for match in REVIEW_MARK.finditer(text):
        cited = citations(match)
        before = text[end:match.start()]
        parts += [before if cited else before.rstrip(_LEAD), cited]
        end = match.end()
    parts.append(text[end:])
    return ''.join(parts)


def cited_analysis(analysis: Mapping[str, Any], reviews: Sequence[str], allowed: Collection[str]) -> dict[str, Any]:
    """A chain's stored step texts (``analysis``) cited the same way as the document; anything not text kept."""
    return {key: cite_reviews(value, reviews, allowed) if isinstance(value, str) else value
            for key, value in analysis.items()}

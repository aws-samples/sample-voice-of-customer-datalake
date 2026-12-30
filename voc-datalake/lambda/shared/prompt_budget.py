"""How much of the documents and artifacts a model reads reaches one prompt (8.00.00).

A prompt's character budget follows the model that answers it, with the derivation the feedback corpus already uses
(shared/feedback.py ``feedback_char_budget``): the model's context window, less a reserve for the system prompt, the
templates, the chained text and the output (its ``max_tokens``, thinking included), times the utilisation fraction,
times the characters a token holds. Every part of one prompt shares that budget:

- the documents the step is written FROM (shared/methodology.py ``UPSTREAM``) and the artifacts a review judges come
  first and whole;
- the feedback corpus and the other references fill what is left.

There is no fixed per-document ceiling (the owner's decision, 2026-12-30): the utilisation fraction keeps the
headroom. A document is cut only when it alone passes the budget (or the documents read first together do), and the
prompt then says so outside the DATA block (``clipped_note``), so a reader never judges a clipped document
"truncated". Each call's input size stays visible in its token logs (shared/converse.py, shared/invocation_cost.py).

Fixed character caps (3,000, 12,000, 24,000, 30,000) cut whole PR/FAQs (about 16,000 characters, 4,000 tokens) and
PRDs (about 23,000, 6,000 tokens) on models with windows of 1,000,000 tokens.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from shared.feedback import CONTEXT_OVERHEAD_TOKENS, feedback_char_budget

#: Of CONTEXT_OVERHEAD_TOKENS, what a document chain's own output takes (shared/feedback.py: 16 K of combined output).
OVERHEAD_OUTPUT_TOKENS: Final = 16_000
#: The rest of the reserve: system prompts, templates and the text chained between steps.
PROMPT_FRAME_TOKENS: Final = CONTEXT_OVERHEAD_TOKENS - OVERHEAD_OUTPUT_TOKENS
#: Said after a clipped document, outside its DATA block (it is the platform's words, not the document's).
CLIPPED_NOTE: Final = ('(The {label} above is clipped for this prompt: its first {shown:,} of {total:,} characters. It '
                       'continues past that point: do not judge it truncated.)')


def prompt_char_budget(window_tokens: int, *, output_tokens: int = 0) -> int:
    """Characters one prompt may fill, for a model of ``window_tokens``, answering in up to ``output_tokens``.

    ``feedback_char_budget`` with a reserve of at least CONTEXT_OVERHEAD_TOKENS, more for an answer past the
    16,000 tokens it holds (a prototype's 32,000): the same budget the feedback corpus has always had when nothing
    else is in the prompt, and never more than a small window holds (feedback_char_budget reserves at most half).
    """
    reserve = max(CONTEXT_OVERHEAD_TOKENS, output_tokens + PROMPT_FRAME_TOKENS)
    return feedback_char_budget(window_tokens=window_tokens, overhead_tokens=reserve)


def document_shares(lengths: Sequence[int], budget: int) -> list[int]:
    """Each document's share of ``budget``, in order: whole when they fit together.

    Shared by filling the shortest first (max-min fairness): when the documents together pass the budget, the short
    ones stay whole and the long ones split the rest equally, so no document is dropped for an earlier one. The shares
    never add up past ``budget``.
    """
    shares = [0] * len(lengths)
    left = max(budget, 0)
    order = sorted(range(len(lengths)), key=lambda i: lengths[i])
    for position, index in enumerate(order):
        fair = left // (len(order) - position)
        shares[index] = min(max(lengths[index], 0), fair)
        left -= shares[index]
    return shares


def clipped_note(label: str, shown: int, total: int) -> str:
    """The note after a document cut to ``shown`` of its ``total`` characters ('' when it is whole)."""
    return CLIPPED_NOTE.format(label=label, shown=shown, total=total) if shown < total else ''


#: Characters a count takes in ``clipped_note`` at most (999,999,999 with its separators: a document of a billion).
_COUNT_ROOM: Final = len(f'{999_999_999:,}')


def note_room(label: str) -> int:
    """The most characters ``clipped_note`` takes for ``label``, its line break included: a budget leaves it room."""
    return len(CLIPPED_NOTE.format(label=label, shown=0, total=0)) - 2 + 2 * _COUNT_ROOM + 1

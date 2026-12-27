"""The agent memory's retention pass (8.00.00, G204): what is past its review is hidden, never deleted (TENETS.md D1).

A memory holds the agents' lessons on a repository, in words that come from runs, reviews on the host and people (its
version rows keep the feedback ids and the provenance it came from), so it is kept as the memory layer keeps its
own: only voc-retention deletes, and only a person's own memories, on their erasure (erasure.py). A superseded version
and a forgotten memory are out of every recall already and stay as they are. What this pass does is the memory layer's
decay for the agents (``voc-memory-retention`` archives a memory nobody touched for 90 days): it forgets, on a person's
asking (an administrator of the connection, the routes' ``POST …/memory/<connection>/retention``), each live memory

- ``past_review``: approved, whose review date passed more than ``GRACE_DAYS`` ago (an edit, even one that changes
  nothing, is a person's "still true" and moves the date: store.py ``edit_agent_memory``), and
- ``unapproved_draft``: never approved, made more than ``DRAFT_DAYS`` ago, which recall never reads;

each forgotten by that administrator with the reason on its log row (store.py ``forget_agent_memory``), so it is out
of recall, is never learned again by automation and can be restored. A memory whose newest version waits for review
is left: its review decides. At most ``MAX_HIDDEN`` a pass (one transaction each, under API Gateway's 29 s): ``more``
says another pass has more to do.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Final

from engineering.agent_memory.model import DEFAULT_REVIEW_DAYS, Scope
from engineering.agent_memory.store import ACTIVE, PROPOSED, AgentMemory, AgentMemoryStore
from engineering.knowledge.store import Actor

__all__ = ['DRAFT_DAYS', 'GRACE_DAYS', 'MAX_HIDDEN', 'PAST_REVIEW', 'UNAPPROVED_DRAFT', 'Due', 'Pass', 'due_reason',
           'retention_pass']

#: Days past its review date an approved memory is kept live (the memory layer's decay period).
GRACE_DAYS: Final = DEFAULT_REVIEW_DAYS
#: Days a draft nobody approved is kept live.
DRAFT_DAYS: Final = DEFAULT_REVIEW_DAYS
#: Memories one pass forgets at most.
MAX_HIDDEN: Final = 50
PAST_REVIEW, UNAPPROVED_DRAFT = 'past_review', 'unapproved_draft'


def _day(text: str) -> date | None:
    try:
        return datetime.fromisoformat(text).date() if 'T' in text else date.fromisoformat(text)
    except ValueError:
        return None


def due_reason(memory: AgentMemory, today: date) -> str:
    """Why the pass forgets ``memory`` today (``past_review`` or ``unapproved_draft``), '' when it keeps it."""
    if memory.latest_version > memory.approved_version and memory.approved_version:
        return ''   # (a newer version waits for its review: that decides)
    if memory.status == ACTIVE:
        review = _day(memory.review_by)
        return PAST_REVIEW if review is not None and review + timedelta(days=GRACE_DAYS) < today else ''
    if memory.status == PROPOSED and not memory.approved_version:
        made = _day(memory.created_at)
        return UNAPPROVED_DRAFT if made is not None and made + timedelta(days=DRAFT_DAYS) < today else ''
    return ''


@dataclass(frozen=True)
class Due:
    memory: AgentMemory
    reason: str


@dataclass(frozen=True)
class Pass:
    #: What the pass found due, by scope order (at most ``MAX_HIDDEN``).
    due: tuple[Due, ...]
    #: The ids it forgot (empty for a preview).
    hidden: tuple[str, ...]
    #: Whether more were due than one pass takes.
    more: bool


def retention_pass(store: AgentMemoryStore, ws: str, scopes: Iterable[Scope], *, by: Actor, today: date,
                   apply: bool) -> Pass:
    """The memories of ``scopes`` due today (``due_reason``), forgotten by ``by`` when ``apply`` (else a preview).
    Every scope is read (15 bounded queries at most), so ``more`` is exact."""
    every = [Due(memory, reason) for scope in scopes for memory in store.agent_memories(ws, scope, by=by)
             if (reason := due_reason(memory, today))]
    found = every[:MAX_HIDDEN]
    hidden = tuple(store.forget_agent_memory(ws, item.memory.scope, item.memory.memory_id, by=by,
                                             reason=item.reason).memory_id
                   for item in found) if apply else ()
    return Pass(tuple(found), hidden, len(every) > MAX_HIDDEN)

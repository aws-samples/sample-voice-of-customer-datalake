"""Every review a stored document's text cites is in its lineage (8.00.00, Q4; TENETS.md D4, D5;
docs/project-workspace.md → Lineage).

A document cites a review as ``[fb:<id>]`` (shared/focus_group_documents.py ``CITATION``). Retention's lineage pass
finds the artifacts that cite an erased review by the ids they list (``input_feedback_ids``, jobs/retention/lineage.py)
and, since Q5, by the citations in their text too (jobs/retention/lineage_text.py ``text_cited_ids``). A citation
whose id the row does not list is still reached by an erasure, less directly, but it is a sentence the lineage route
cannot trace to a review its document was written from. The generator keeps its text to
its own list (shared/document_citations.py), a focus group to its cited reviews (``citable_ids``); ``lineage_of`` is
the same rule for every other writer of a document's text, which may also bring a citation in:

- a citation of an id the row already lists stays;
- one of an id ``known`` names (the lineage it came from: a merged document's list, the version a restore brings
  back, the citations the revised version already held) joins the list, no read;
- one of any other id joins the list only when ``visible`` says the writer may see that review (their category and
  source access in the request's scope, shared/persona_grounding.py ``visible_ids``): a person citing a review by hand.
  Without ``visible`` (a job, whose writer is a model) it is never added;
- every citation left is removed from the text, so no stored text cites a review its lineage does not list, nor one
  its writer could not open.

The list only grows: an id a text no longer cites stays, so every earlier version of the text is still reached. It is
capped at ``MAX_INPUT_FEEDBACK_IDS`` (shared/feedback_sampling.py); a citation of an id past the cap is removed too.

Pure, but for ``visible``'s reads (at most ``MAX_NEW_CITATIONS`` ids, one keyed Query each).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from shared.exceptions import ValidationError
from shared.feedback_sampling import INPUT_FEEDBACK_IDS_FIELD, MAX_INPUT_FEEDBACK_IDS, received_input_feedback_ids
from shared.focus_group_documents import CITATION, cited_only

__all__ = ['Lineage', 'cited_ids', 'lineage_of', 'stored_lineage']

#: The reviews a save may cite that its row does not list yet (each read once to see whether the writer may see it):
#: the bound of a hand-written PR/FAQ's ``cited_feedback_ids`` (shared/human_documents.py).
MAX_NEW_CITATIONS: Final = 200


@dataclass(frozen=True)
class Lineage:
    """A text kept to its lineage: the text, the list to store, and the ids it added to the list."""

    content: str
    ids: list[str]
    added: list[str]


def stored_lineage(row: Mapping[str, Any]) -> list[str]:
    """A row's lineage as stored (``input_feedback_ids``), [] when it has none or it is malformed."""
    return list(received_input_feedback_ids(row.get(INPUT_FEEDBACK_IDS_FIELD)) or [])


def cited_ids(text: str) -> list[str]:
    """The review ids ``text`` cites, in first-cited order, each once."""
    return list(dict.fromkeys(match.group(1) for match in CITATION.finditer(text)))


def lineage_of(text: str, listed: Sequence[str], *, known: Collection[str] = (),
               visible: Callable[[Sequence[str]], list[str]] | None = None) -> Lineage:
    """``text`` with only the citations its lineage lists, and that lineage: ``listed`` (the row's
    ``input_feedback_ids``), then the cited ids ``known`` names or ``visible`` admits, in first-cited order (the
    module docstring). More than ``MAX_NEW_CITATIONS`` ids to read for ``visible`` is a 400."""
    stored = list(dict.fromkeys(one for one in listed if one))[:MAX_INPUT_FEEDBACK_IDS]
    held = set(stored)
    new = [one for one in cited_ids(text) if one not in held]
    known_ids = set(known)
    unknown = [one for one in new if one not in known_ids]
    admitted: set[str] = set()
    if unknown and visible is not None:
        if len(unknown) > MAX_NEW_CITATIONS:
            raise ValidationError(f'The text cites {len(unknown)} reviews its document was not written from: at most '
                                  f'{MAX_NEW_CITATIONS} can be added at once')
        admitted = set(visible(unknown))
    ids = [*stored, *(one for one in new if one in known_ids or one in admitted)][:MAX_INPUT_FEEDBACK_IDS]
    return Lineage(content=cited_only(text, ids), ids=ids, added=ids[len(stored):])

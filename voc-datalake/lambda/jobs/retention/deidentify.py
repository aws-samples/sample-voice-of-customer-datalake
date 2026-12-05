"""voc-retention: what the projects walk (project_people.py) and the pins' (pins.py) share when they de-identify a row
an erasure by email reaches (7.98.00, 3g-pin round 1: one copy of the rule, so a later fix lands once).

- ``same_name``: whether a stored name or address is the erased address (``casefold``), or its first
  ``MAX_NAME_CHARS`` characters (before 7.43.00 a name that fell back to a long address was stored cut to that length);
- ``MAX_TRIES`` and ``RowKeptChanging``: a row that changed meanwhile is read again and rewritten at most that many
  times; past that, if it still holds the address, the job fails (an admin runs it again: every step is idempotent);
- ``id_page``: one page of a partition's sort keys under a prefix, the ids after it kept by their shape and the others
  counted (``project_ids_malformed``); ``id_rows_page`` the same with each id's row, of a projection the caller names
  (pins.py's prototype walk reads a workspace version's stored pin form id with its key, 3h-S7).
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final

from jobs.retention import workspaces
from shared.document_comments import MAX_NAME_CHARS
from shared.project_walk import ID_PAGE, checked_key, merged, query_page, sort_key
from shared.retention import MALFORMED_ID_COUNTER
from shared.scoped_query import SK_BEGINS

#: A row that changed meanwhile is read again and rewritten at most this many times, then the job fails.
MAX_TRIES: Final = 3


class RowKeptChanging(RuntimeError):
    """A row changed under every one of ``MAX_TRIES`` writes and still holds the address: the job fails and says
    so (an admin reruns it), never leaving the address silently."""


def same_name(value: object, wanted: str) -> bool:
    """Whether ``value`` is the address ``wanted`` (already stripped and casefolded), or its first ``MAX_NAME_CHARS``
    characters."""
    if not isinstance(value, str):
        return False
    held = value.strip().casefold()
    return held == wanted or (len(wanted) > MAX_NAME_CHARS and held == wanted[:MAX_NAME_CHARS])


#: The sort key alone: what ``id_page`` asks for unless told otherwise.
KEY_ONLY: Final = {'ProjectionExpression': '#sk'}


def id_rows_page(view: Any, pk: str, start: object, prefix: str, shaped: Callable[[str], bool], run: dict[str, Any],
                 projection: dict[str, Any] = KEY_ONLY) -> tuple[list[tuple[str, dict[str, Any]]], dict[str, Any] | None]:
    """One page (``ID_PAGE``, strongly consistent, ``projection``: the sort key alone by default) of ``pk``'s rows
    whose sort key starts with ``prefix``: each id after it that ``shaped`` accepts with its row, and the key the next
    page starts from (None at the end); an id of another shape is counted (``project_ids_malformed``), never read
    further."""
    rows, following = query_page(view, pk, checked_key(start), Limit=ID_PAGE, ConsistentRead=True,
                                 **merged(sort_key(SK_BEGINS, {':sk': prefix}), projection))
    listed = [(str(row.get('sk', '')).removeprefix(prefix), row) for row in rows]
    kept = [(each, row) for each, row in listed if shaped(each)]
    workspaces.count(run, MALFORMED_ID_COUNTER, len(listed) - len(kept))
    return kept, following


def id_page(view: Any, pk: str, start: object, prefix: str, shaped: Callable[[str], bool],
            run: dict[str, Any]) -> tuple[list[str], dict[str, Any] | None]:
    """``id_rows_page`` of the sort keys alone: the ids only."""
    kept, following = id_rows_page(view, pk, start, prefix, shaped, run)
    return [each for each, _row in kept], following

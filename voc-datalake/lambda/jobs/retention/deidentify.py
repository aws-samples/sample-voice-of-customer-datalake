"""voc-retention: what the projects walk (project_people.py) and the pins' (pins.py) share when they de-identify a row
an erasure by email reaches (7.98.00, 3g-pin round 1: one copy of the rule, so a later fix lands once).

- ``same_name``: whether a stored name or address is the erased address (``casefold``), or its first
  ``MAX_NAME_CHARS`` characters (before 7.43.00 a name that fell back to a long address was stored cut to that length);
- ``MAX_TRIES`` and ``RowKeptChanging``: a row that changed meanwhile is read again and rewritten at most that many
  times; past that, if it still holds the address, the job fails (an admin runs it again: every step is idempotent).
  ``rewrite_row`` is that loop, once (the projects', the product rows' and the pins' writes);
- ``id_page``: one page of a partition's sort keys under a prefix, the ids after it kept by their shape and the others
  counted (``project_ids_malformed``); ``id_rows_page`` the same with each id's row, of a projection the caller names
  (pins.py's prototype walk reads a workspace version's stored pin form id with its key, 3h-S7).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Final

from jobs.retention import exports, workspaces
from shared.document_comments import MAX_NAME_CHARS
from shared.project_walk import ID_PAGE, checked_key, merged, query_page, sort_key
from shared.retention import FREE_TEXT_COUNTER, MALFORMED_ID_COUNTER
from shared.scoped_query import SK_BEGINS, SK_EQUALS
from shared.ws_repo import WorkspaceScope

#: A row that changed meanwhile is read again and rewritten at most this many times, then the job fails.
MAX_TRIES: Final = 3


class RowKeptChanging(RuntimeError):
    """A row changed under every one of ``MAX_TRIES`` writes and still holds the address: the job fails and says
    so (an admin reruns it), never leaving the address silently."""


def record_key(run: Mapping[str, Any], scope: WorkspaceScope | None, kind: str, ref: str) -> str:
    """A row's de-identification record (its sort key): ``{kind}#{ref}#{job}``, a workspace's named first (the
    workspaces share one record partition, as the threads' records do)."""
    job = run.get('job_id') or run['run_id']
    return f'{kind}#{ref}#{job}' if scope is None else f'{scope.ws}#{kind}#{ref}#{job}'


def read_row(view: Any, key: Mapping[str, str], projection: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The row at ``key`` through ``view``, strongly consistent, of ``projection``'s attributes (none when it is
    gone)."""
    rows, _ = query_page(view, key['pk'], None, ConsistentRead=True,
                         **merged(sort_key(SK_EQUALS, {':sk': key['sk']}), projection))
    return rows


@dataclass(frozen=True)
class RowRecord:
    """Where one row's de-identification is recorded and counted: the run, voc-aggregates (a workspace's exports
    closed through it), ``record(sort key, action)`` (the caller's record row: ``deidentifying`` before each write,
    ``deidentified`` under ``{sort_key}#done`` after the one that landed), the run's ``counter``, and ``free_text``:
    whether the row as read held the address in free text too (counted ``FREE_TEXT_COUNTER``; None: never)."""

    run: dict[str, Any]
    aggregates: Any
    record: Callable[[str, str], None]
    sort_key: str
    counter: str
    free_text: Callable[[Mapping[str, Any]], bool] | None = None


def rewrite_row[T](row: Mapping[str, Any], scope: WorkspaceScope | None, recorded: RowRecord, *,
                   changes: Callable[[Mapping[str, Any]], T | None], write: Callable[[Mapping[str, Any], T], bool],
                   reread: Callable[[], list[dict[str, Any]]], what: str) -> bool:
    """De-identify one row: ``changes`` worked out from it as read (None: nothing to change); before each write a
    workspace's exports closed (they copy the row: cleared by the ``exports`` phase) and the attempt recorded;
    ``write`` conditional on the row as read (False: it changed), then the outcome recorded and counted. A row that
    changed is read again (``reread``: none when it is gone) and tried again, at most ``MAX_TRIES`` times; past that,
    ``RowKeptChanging`` while it still has changes to make (``what`` names the row in it). Whether it was rewritten."""
    current: Mapping[str, Any] = row
    for _try in range(MAX_TRIES):
        found = changes(current)
        if found is None:
            return False
        if scope is not None:
            exports.note_workspace(recorded.run, scope, recorded.aggregates)
        recorded.record(recorded.sort_key, 'deidentifying')
        if write(current, found):
            recorded.record(f'{recorded.sort_key}#done', 'deidentified')
            workspaces.count(recorded.run, recorded.counter)
            if recorded.free_text is not None and recorded.free_text(current):
                workspaces.count(recorded.run, FREE_TEXT_COUNTER)
            return True
        rows = reread()
        if not rows:
            return False
        current = rows[0]
    if changes(current) is not None:
        raise RowKeptChanging(f'{what} kept changing while an address was being erased from it')
    return False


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

"""voc-retention: an erasure by email takes the person off the flag rows they edited (8.00.00, G69; TENETS.md D5), the
``flags`` part of person_walks.py's walk, in the deployment's scope only (a person's flags are keyed alike in every
scope: shared/user_flags.py, shared/ai_mode.py).

An admin who sets another person's flags (``PUT /users/{username}/flags``: the fallback owner, the memory reviewer,
the way of working) is stamped on that person's row as ``updated_by`` (their ``sub``), and since 8.00.00 the same write
puts the editor's row ``USERFLAGS#{editor}`` / ``EDITED#{person}#{flag row's sk}`` (shared/user_flags.py
``editor_row``). Rows stamped before 8.00.00 are listed so by ``voc-datalake/scripts/workspaces/flag_editors_backfill.py``.

For each of the person's subs (sorted): their editor rows a page a step (a strongly consistent Query of their own
``USERFLAGS#{sub}`` partition, ``EDITED#`` sort keys, keys only); each named flag row loses ``updated_by`` in one update
while it is still that sub (shared ``person_fields.cleared``: a row saved again since by someone else is left), counted
in ``flag_editors_cleared``, and the editor row is deleted (it names who edited whom). The flag rows themselves stay:
the person's own way of working decides what AI may write for them while their account exists (tenet 3), so an
erasure never resets it. The audit trail is board_ballots.py's (``started`` before the first change).

The cursor: ``{person, from}`` (``person`` the index of the sub being walked); another shape fails the job (ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, Final

from jobs.retention import person_fields, workspaces
from shared.ingest_tables import table_view
from shared.project_walk import checked_key, merged, query_page, sort_key
from shared.retention import FLAG_EDITORS_COUNTER
from shared.scoped_query import SK_BEGINS
from shared.user_flags import EDITED_SK_PREFIX, USERFLAGS_PREFIX, edited_key
from shared.ws_repo import WorkspaceScope

__all__ = ['flags_start', 'flags_step']

PAGE: Final = 100
_KEYS: Final = {'ProjectionExpression': '#rk, #rs', 'ExpressionAttributeNames': {'#rk': 'pk', '#rs': 'sk'}}
_BAD_PART: Final = 'a carried flags walk is not one'


def flags_start(tables: Mapping[str, Any], scope: WorkspaceScope | None) -> dict[str, Any] | None:
    """The walk's first part: the deployment's scope only (voc-aggregates is every run's)."""
    if scope is not None or tables.get('aggregates') is None:
        return None
    return {'person': 0, 'from': None}


def flags_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
               people: Collection[str], started: Callable[[], None]) -> dict[str, Any] | None:
    """One page of the current sub's editor rows, each named flag row taken off them and the editor row deleted; at
    its end the next sub; None once every sub is walked."""
    if scope is not None:
        raise ValueError(_BAD_PART)   # (a workspace's part never names the deployment's flag rows)
    subs = sorted(people)
    part = _checked(carried, len(subs))
    if part['person'] == len(subs):
        return None
    sub = subs[part['person']]
    view = table_view(scope, tables['aggregates'])   # (the deployment's: ``scope`` is None)
    rows, following = query_page(view, f'{USERFLAGS_PREFIX}{sub}', part['from'], Limit=PAGE, ConsistentRead=True,
                                 **merged(sort_key(SK_BEGINS, {':sk': EDITED_SK_PREFIX}), _KEYS))
    for row in rows:
        target = edited_key(row.get('sk'))
        started()
        if target is not None and person_fields.cleared(view, target, ('updated_by',), sub):
            workspaces.count(run, FLAG_EDITORS_COUNTER)
        view.delete_item({'pk': row['pk'], 'sk': row['sk']})
    if following is not None:
        return {**part, 'from': following}
    return {'person': part['person'] + 1, 'from': None}


def _checked(carried: object, subs: int) -> dict[str, Any]:
    if not isinstance(carried, Mapping) or set(carried) != {'person', 'from'}:
        raise ValueError(_BAD_PART)
    person = carried['person']
    if not isinstance(person, int) or isinstance(person, bool) or not 0 <= person <= subs:
        raise ValueError(_BAD_PART)
    return {'person': person, 'from': checked_key(carried['from'])}

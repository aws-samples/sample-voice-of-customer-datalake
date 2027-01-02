"""voc-retention: the engineering scopes one job's walk takes, one at a time, in an order a hand-over keeps (8.00.00
per workspace; TENETS.md D5 and D8; docs/source-policies.md, docs/multi-workspace.md).

Since 8.00.00 every workspace has its own engineering agents, keyed by its id (``WS#<ws>#RUN#…``, ``ISSUE_RUN#<ws>``,
``WS#<ws>#AMEM#…``, ``ws/<ws>/runs/…`` in voc-eng-workspace; shared/engineering_scope.py), beside the deployment's own
scope (``default``, or the default workspace's id after the cut-over). A walk of the engineering data (the lineage
marks, engineering_lineage.py; the agents' memory, agent_memory.py) takes, in this order, each once:

1. the job's FIXED scopes (``fixed``, engineering_lineage.py ``fixed_scopes``): the deployment's walk (the deployment's
   job, and the engineering scope's own workspace's) walks ``walked_scopes()`` (``default``, then the engineering
   scope's id and the migrating default's, the copies M2 makes); any other workspace's own job its own id alone;
2. then, for the deployment's job only (it names no workspace, ``workspaces.named``), the workspaces beyond them
   (``beyond``): every workspace the platform lists (``LISTING``: an erasure, whose person may be in any workspace's
   runs and memory, and a window that deleted items of more workspaces than the run lists, ``LINEAGE_ALL``), or the
   workspaces whose items the run deleted (``NAMED``: a retention window, runs.py ``LINEAGE_WORKSPACES``, a list the
   run no longer changes once its last phase is reached). Each one not already a fixed scope.

Why the listing and not a list kept on the job row: no row names the workspaces that have engineering data
(``RUN_SCOPES``, shared/engineering_run_scopes.py, names the runs the supervisor still watches, and loses each at its
release), and a list of every workspace on the run would ride every hand-over's payload (256 KB) beside the lists it
carries already. The listing is read a page at a time, as every other workspace walk of the job reads it
(workspaces.py ``listing_page``, its re-walk passes for a workspace renamed or created meanwhile): a workspace a pass
reads again is walked again (every step is idempotent: what was erased is gone, what was marked is marked), so "each
once" holds for every workspace but such a moved one.

The position (carried inside each walk's own cursor, so the cursor's index means the same scope at every hand-over):
``{scope: i}`` (``i`` into the fixed scopes), ``{named: i}`` (into the run's lineage workspaces less the fixed ones,
in the run's order), or ``{listed: <the listing walk's state>}`` (workspaces.py, its page's first id the scope
walked). One of the wrong shape fails the job (ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any, Final

from jobs.retention import workspaces
from jobs.retention.runs import LINEAGE_ALL, LINEAGE_WORKSPACES
from shared.workspace_ids import is_workspace_id

#: The position's three kinds (the module docstring).
FIXED: Final = 'scope'
NAMED: Final = 'named'
LISTED: Final = 'listed'
#: What a job walks beyond its fixed scopes (``beyond``).
LISTING: Final = 'listing'
_BAD: Final = 'a carried engineering scope position is not one'


class ListingUnavailable(RuntimeError):
    """The walk must reach every workspace the platform lists (an erasure, or a window past the run's list) and
    voc-workspaces, which lists them, is not configured: the job fails and says so, never skips them (as lineage.py's
    ``ListingUnavailable``)."""


def beyond(run: Mapping[str, Any], *, erasure: bool) -> str | None:
    """What the job walks past its fixed scopes: ``LISTING``, ``NAMED`` or None. Only the deployment's job (it names no
    workspace) walks other workspaces; ``erasure``: the walk serves an erasure of a person (whose data may be in any
    workspace), else a retention window's lineage (only the workspaces whose items it deleted)."""
    if workspaces.named(run) is not None:
        return None
    if erasure or run.get(LINEAGE_ALL) is True:
        return LISTING
    return NAMED if run.get(LINEAGE_WORKSPACES) else None


def _named(run: Mapping[str, Any], fixed: Sequence[str]) -> list[str]:
    """The run's lineage workspaces less the fixed scopes, in the run's order, each once (a malformed one fails)."""
    listed = run.get(LINEAGE_WORKSPACES) or []
    if not isinstance(listed, list) or not all(is_workspace_id(ws) for ws in listed):
        raise ValueError(_BAD)
    return [ws for ws in dict.fromkeys(listed) if ws not in fixed]


def first(fixed: Sequence[str]) -> dict[str, Any] | None:
    """The first position (the first fixed scope); None when the job has no fixed scope (none happens: a job always
    walks its own)."""
    return {FIXED: 0} if fixed else None


def current(run: Mapping[str, Any], fixed: Sequence[str], position: Mapping[str, Any], *, erasure: bool) -> str:
    """The scope ``position`` names, checked against what the job walks (ValueError otherwise: a hand-over of a
    workspace's job never reaches another workspace, a fixed index never another scope)."""
    kind = _kind(position)
    if kind == FIXED:
        index = position[FIXED]
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(fixed):
            raise ValueError(_BAD)
        return fixed[index]
    if beyond(run, erasure=erasure) != (LISTING if kind == LISTED else NAMED):
        raise ValueError(_BAD)
    if kind == NAMED:
        index, named = position[NAMED], _named(run, fixed)
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(named):
            raise ValueError(_BAD)
        return named[index]
    page = _listed_page(run, position[LISTED])
    if not page or page[0] in fixed:
        raise ValueError(_BAD)
    return page[0]


def following(run: dict[str, Any], fixed: Sequence[str], position: Mapping[str, Any], listing_table: Any,
              clock: Callable[[], datetime], *, erasure: bool) -> dict[str, Any] | None:
    """The position after ``position``; None once every scope is walked. Past the fixed scopes the run's lineage
    workspaces or the platform's listing (``beyond``): a listing page is read here, as many as it takes to find a
    workspace that is not a fixed scope (each one Query; a page counts its malformed rows, workspaces.py)."""
    current(run, fixed, position, erasure=erasure)   # (the position checked before it moves)
    kind, scope_beyond = _kind(position), beyond(run, erasure=erasure)
    if kind == FIXED and position[FIXED] + 1 < len(fixed):
        return {FIXED: position[FIXED] + 1}
    if kind == NAMED or (kind == FIXED and scope_beyond == NAMED):
        index = position[NAMED] + 1 if kind == NAMED else 0
        return {NAMED: index} if index < len(_named(run, fixed)) else None
    if scope_beyond != LISTING:
        return None
    if listing_table is None:
        if run.get(LINEAGE_ALL) is True:
            raise ListingUnavailable('voc-workspaces is not configured: the engineering data of the workspaces whose '
                                     'items the run deleted cannot be reached')
        return None   # (an erasure in a build without voc-workspaces: no workspace to walk, as lineage.py's)
    if kind == FIXED:
        here: dict[str, Any] = workspaces.listing_start(clock())
    else:
        state = dict(position[LISTED])
        here = {**state, 'ws': _listed_page(run, state)[1:]}
    while True:
        page = [ws for ws in _listed_page(run, here) if ws not in fixed]
        if page:
            return {LISTED: {**here, 'ws': page, 'at': {}}}
        if here.get('listing_done') is True:
            return None
        here = workspaces.listing_page(run, listing_table, {**here, 'ws': []}, clock())


def _kind(position: object) -> str:
    """The position's one kind (ValueError for any other shape)."""
    if not isinstance(position, Mapping) or len(position) != 1:
        raise ValueError(_BAD)
    kind = next(iter(position))
    if kind not in (FIXED, NAMED, LISTED):
        raise ValueError(_BAD)
    if kind == LISTED and not isinstance(position[LISTED], Mapping):
        raise ValueError(_BAD)
    return kind


def _listed_page(run: Mapping[str, Any], state: Mapping[str, Any]) -> list[str]:
    """The listing walk's carried page of workspace ids (workspaces.py ``checked_page``)."""
    return workspaces.checked_page(run, state)

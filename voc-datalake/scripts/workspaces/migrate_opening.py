"""3h-M3, the cut-over's opening (docs/multi-workspace.md, "The cut-over mark", steps 5 and 7; M3-5): ``run_step``'s
``opening``, after the mark, in the run's one hold.

``opening_for(steps)`` is the callable ``migrate_cutover.run_step`` takes as ``opening(held, holder, default,
freeze_holder)``. It runs, in this order, each stop ending it there, named by its step (``stopped_at``), nothing after
it run and the freeze kept under the mark (forward with a resume, back with M4's rollback):

0. **Default's listing key**, before any write (round 1's S-1): default's id checked (``default_not_a_workspace``) and
   its name read (``default_name_unread``, ``migrate_cutover.listing_key_held``), so nothing but the close's own
   transaction can stop the opening after ``open_writes`` deletes the saved links.
1. **The routes** (step 5; scripts/workspaces/migration_routes.py, M3-4): ``tokens``, ``voice-sessions``,
   ``deleted-projects``, ``forms``, ``plugins``, ``review-links``, each recording the rows that now serve default
   (their keyed digests, the migration key's) for the hold's rollback and the cleanup.
2. **The counters** (step 5's "Default's counters are rebuilt now"): ``steps.counters(held, default)``, injected (M2's
   rebuild, not built here).
3. **Step 7's last check of the deployment's side**: ``steps.last_check(held, holder)``, injected (M3-3b's read-back:
   the deployment-side digests read again and compared with M3's record; a late write since step 3 is a
   difference). It runs here, before ``open_writes`` deletes the review links' saved deployment rows, so a check that
   refuses leaves M4's rollback the rows it writes the links back from (7.505.00's carry, the design's "What waits for
   the maintainers"): ``last_check_refused`` at ``last_check``.
4. **``open_writes``** (scripts/workspaces/migrate_open_writes.py, M3-5a: default's copied agents on, an agent whose
   owner left default kept off, counted and named; ``migration_pending`` cleared; default's data_version bumped once;
   the saved links dropped, its last write).
5. **The close** (``migrate_cutover.close_held``: default's listing row ``active`` and the freeze row lifted, in one
   transaction conditional on the lock and the mark), handed step 0's listing key and step 3's answer as its
   ``last_check`` (one check, never taken again after the delete): its answer is the opening's.

The design's named gap is wider here than step 7's own text: a late write on the deployment's side that lands
after the last check and before the close, ``open_writes`` included, is found by the cleanup's comparison against
M3's record (the routes' writes and the open-writes steps are the run's own, under the lock; the deployment's side is
frozen).

Every page of every step renews the run's hold (``guard``: the held store's ``renew_lock``; a lost hold stops the step
``lock_lost``). A route's or ``open_writes``' stop is ``opening`` refused at that step with its reason; an AWS error in
a route or ``open_writes`` raises, for the run's error (the run keeps the freeze under the mark), while step 0's name
read answers one named (``default_name_unread``, its code kept) and an injected step's is its own answer. Its
answer carries codes only (the run's report keeps its status, reason, step, freeze state and the step's own reason:
``migrate_cutover._opening_kept``).

No caller yet: ``run --apply`` stays refused from the command line, and the injected steps (the verify, the counters,
the last check) are M3-3b's and M2's, not built.
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, Path(__file__).parent.resolve().as_posix())  # the cut-over, the routes and open-writes, beside it

import migrate_cutover as cutover  # this folder: close_held, its store, the run's names
import migrate_open_writes as writes  # this folder: M3-5a's engine
import migration_routes as routes  # this folder: M3-4's routes

from shared.workspace_ids import is_workspace_id

#: The opening's own step names (``stopped_at``) beside the routes' and ``open_writes``' own.
STEP_COUNTERS: Final = 'counters'
STEP_LAST_CHECK: Final = cutover.STEP_LAST_CHECK
#: The counters' rebuild answered anything but ready.
COUNTERS_REFUSED: Final = 'counters_refused'
LAST_CHECK_REFUSED: Final = cutover.LAST_CHECK_REFUSED
#: A step's stop when the run's hold was lost before one of its pages.
LOCK_LOST: Final = cutover.LOCK_LOST
#: The routes, in the order the opening runs them.
ROUTES: Final = ('tokens', 'voice-sessions', 'deleted-projects', 'forms', 'plugins', 'review-links')


@dataclass(frozen=True)
class OpeningSteps:
    """What the opening runs (``opening_for``): the stores and the injected steps."""

    #: The cut-over's store (the close's writer and its name read).
    store: cutover.Store
    #: The open-writes steps' store, whose routes' store the routes use too (one store, so the routes and
    #: ``open_writes`` read and write the same tables: the commit review's nit).
    writes_store: writes.Store
    #: The migration key for default (the serving rows' keyed digests: migrate_copy.py ``migration_key``).
    key: Callable[[str], bytes]
    #: The plugins whose ``PLUGIN#`` rows the ``plugins`` route records (M2's plugins step's).
    plugins: Sequence[str]
    #: The run's clock (a route's ``deleted_at``, a lookup's ``created_at``).
    now: Callable[[], datetime]
    #: Default's counters' rebuild, given the held store and default's id: its answer, ``status`` ready or not.
    counters: Callable[[Any, str], Mapping[str, Any]]
    #: Step 7's last check of the deployment's side, given the held store and the run's holder.
    last_check: Callable[[Any, str], Mapping[str, Any]]
    max_pages: int = routes.MAX_PAGES


def _route(steps: OpeningSteps, name: str, default: str, key: bytes,
           guard: Callable[[], None]) -> Mapping[str, Any]:
    """One route's report, by its name (``ROUTES``), each with its own arguments."""
    common: dict[str, Any] = {'apply': True, 'guard': guard, 'max_pages': steps.max_pages}
    store = steps.writes_store.routes
    if name == 'tokens':
        return routes.route_tokens(store, default, key, **common)
    if name == 'voice-sessions':
        return routes.route_voice_sessions(store, default, key, **common)
    if name == 'deleted-projects':
        return routes.route_deleted_projects(store, default, key, now=steps.now, **common)
    if name == 'forms':
        return routes.route_forms(store, default, key, now=steps.now, **common)
    if name == 'plugins':
        return routes.route_plugins(store, default, key, plugins=steps.plugins, **common)
    return routes.route_review_links(store, default, key, now=steps.now, **common)


def _stop(reason: object, at: str, status: str = cutover.m1.REFUSED) -> dict[str, Any]:
    """The opening's stop: nothing after ``at`` run, the freeze kept (``freeze_lifted`` false)."""
    return {'status': status, 'reason': reason, 'stopped_at': at, 'freeze_lifted': False}


def _injected_stop(answer: Mapping[str, Any], reason: str, at: str) -> dict[str, Any]:
    """An injected step's answer that is not ready: an AWS error (status error) is the run's error, anything else
    the opening's refusal, by ``reason`` at ``at`` (the cut-over's rule for its seams), with the step's own reason or
    AWS code kept as ``step_reason`` (a code: the run's report and record keep it, so an operator facing the standing
    mark sees why, the validate's commit review)."""
    errored = answer.get('status') == cutover.m1.ERROR
    own = answer.get('reason') or answer.get('error_code')
    return {**_stop(reason, at, cutover.m1.ERROR if errored else cutover.m1.REFUSED),
            **({'step_reason': own} if own is not None else {})}


def opening_for(steps: OpeningSteps) -> Callable[[Any, str, str, str], dict[str, Any]]:
    """``run_step``'s ``opening`` (the module docstring's order)."""
    def opening(held: Any, holder: str, default: str, freeze_holder: str) -> dict[str, Any]:
        def guard() -> None:
            if not held.renew_lock(holder):
                raise routes.RouteStopped(LOCK_LOST)

        if not is_workspace_id(default):
            return _stop(cutover.DEFAULT_NOT_A_WORKSPACE, cutover.STEP_CLOSE)
        listing = cutover.listing_key_held(steps.store, default)   # before any write (round 1's S-1)
        if 'pk' not in listing:
            return dict(listing)
        key = steps.key(default)
        for name in ROUTES:
            routed = _route(steps, name, default, key, guard)
            if routed.get('status') != 'ready':
                return _stop(routed.get('reason'), name)
        counted = steps.counters(held, default)
        if counted.get('status') != cutover.m1.READY:
            return _injected_stop(counted, COUNTERS_REFUSED, STEP_COUNTERS)
        checked = steps.last_check(held, holder)
        if checked.get('status') != cutover.m1.READY:   # before open_writes drops the saved links (7.505.00's carry)
            return _injected_stop(checked, LAST_CHECK_REFUSED, STEP_LAST_CHECK)
        opened = writes.open_writes(steps.writes_store, default, apply=True, guard=guard, max_pages=steps.max_pages)
        if opened.get('status') != 'ready':
            return _stop(opened.get('reason'), str(opened.get('stopped_at') or writes.OPEN_WRITES))
        # the check's answer handed to the close, never taken again after the saved links' delete
        return cutover.close_held(steps.store, held, holder, default, freeze_holder,
                                  last_check=lambda _held, _holder: checked, listing=listing)

    return opening

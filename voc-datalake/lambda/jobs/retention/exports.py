"""An erasure reaches a workspace's exports (TENETS.md D5; docs/source-policies.md, "Workspace items";
docs/multi-workspace.md, "Export and delete").

A workspace's export (``ws/{ws}/exports/{export id}/…``, the zip and its work objects) is a derived copy of its
feedback and members. So once an erasure deleted any item of a workspace (by email, author, source id or CSV row;
the deployment's erasure by email or the workspace's own), or (8.00.00, G87) a daily retention window deleted one
past its source's period, or an erasure de-identified one of its membership rows (an erasure
by email: the export's ``members/`` holds the email), it closes that workspace's exports as soon as it first meets
the workspace, before it deletes the item or changes the row (``note_workspace``: step 1 below; a job that names
one workspace does it at its start), and its ``exports`` phase, after the item scan and the memberships, for each
such workspace:

1. takes the workspace's export lock for itself (shared/export_jobs.py ``hold_for_erasure``), so a start during the
   sweep answers 409, then marks every export of the workspace that may still have objects (queued, running or
   completed) ``erased`` (``mark_erased``): no download link is signed for it any more, and a running job can no
   longer record its progress or itself completed (it then aborts its upload and deletes the work objects it wrote:
   lambda/jobs/workspace_export/handler.py);
2. aborts every multipart upload still open under its exports (a running export's zip: its completion then fails);
   one gone since it was listed (the export aborted it, or completed it) is done, and step 3, which lists after
   the aborts, deletes a zip completed in that window;
3. deletes every version of every object under ``ws/{ws}/exports/`` (shared/retention.py ``delete_raw_prefix_page``,
   page by page), counted in ``deleted_export_objects``;
4. (8.00.00, G88) waits until ``LATE_SWEEP_SECONDS`` (16 minutes) have passed since the run last closed a
   workspace's exports for the first time (``MARKED_AT``, carried across hand-overs): by then every export invocation
   that was running at that close has ended (an invocation lasts at most 15 minutes, and the next one reads its row
   erased and never writes), whether it stopped by itself, completed a large zip, or was killed by its timeout or
   memory. It sleeps toward it in steps of at most ``_WAIT_STEP_SECONDS`` while the invocation has time, else hands
   over (the next invocation resumes from step 1). Then it sweeps once more (steps 2 and 3): a work object written
   after the first sweep, a noncurrent version of one the export deleted itself, a zip whose completion ran past the
   first sweep and a killed export's open parts and work objects are all gone;
5. frees the export lock (only while the erasure still holds it), held through the wait, so no new export's objects
   are swept: the workspace may export again. A run that fails before this leaves the lock to go stale (an hour).

A workspace leaves the list (``CLEARED_THROUGH``, the last workspace cleared, carried) only once all of it is done, so a
hand-over mid-way resumes it from step 1 (every step is idempotent; only objects actually deleted are counted). A
daily retention window runs this phase too (8.00.00, G87), for the workspaces whose item it deleted only: a window
that deleted none of a workspace's items leaves its exports as they are.

The list (8.00.00, G81): rows of the run's own job partition (run_lists.py), never the hand-over's payload, which
Lambda caps at 256 KB (about 8,000 workspace ids before); a run that reaches every workspace of a large deployment
carries only ``NOTED``, ``CLEARED``, its two cursors and ``MARKED_AT``. ``note_workspace`` adds a workspace once per
run (a put only while absent, remembered for the invocation), and closes its exports the first time (and sets
``MARKED_AT``). ``clear`` walks the rows in order from ``CLEARED_THROUGH``. ``renew`` (each hand-over) re-closes at
most ``RENEW_PER_HAND_OVER`` workspaces not yet cleared, from where the last renewal stopped (``RENEWED_THROUGH``),
and starts over past the last: every lock is renewed within the hour while a run has at most four times that many
pending (a hand-over about every 14 minutes); past that a lock may go stale before the phase reaches its workspace,
an export may then start there, and the phase closes it and deletes it like any other (step 1). A hand-over from
before 8.00.00 carries the list itself (``ERASED_WORKSPACES``): the first read moves it into rows.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from jobs.retention.run_lists import RunList
from jobs.retention.workspaces import inside as _inside
from shared import retention
from shared.export_jobs import ERASURE_HOLDER_PREFIX, hold_for_erasure, mark_erased, release_after_erasure
from shared.retention import EXPORT_OBJECT_COUNTER
from shared.tables import get_workspaces_table
from shared.timestamps import parse_iso
from shared.workspace_ids import ERASURE_REACHES, is_workspace_id
from shared.ws_repo import (
    WORKSPACE_FIELD,
    ExportObjects,
    WorkspaceScope,
    exports_prefix,
    scope_from_message,
    workspace_status,
    ws_table,
)

#: A hand-over from before 8.00.00 carries the list itself (the first read moves it into rows: ``_adopt``).
ERASED_WORKSPACES: Final = 'erased_workspaces'
#: The run's list of the workspaces whose exports it has to clear (run_lists.py), by this name.
EXPORTS_LIST: Final = 'exports'
#: Carried: the run noted a workspace (its list has rows), and the ``exports`` phase cleared every one.
NOTED: Final = 'exports_noted'
CLEARED: Final = 'exports_cleared'
CARRIED_FLAGS: Final = (NOTED, CLEARED)
#: Carried: the last workspace the phase cleared, and the last one a hand-over renewed (each a workspace id).
CLEARED_THROUGH: Final = 'exports_cleared_through'
RENEWED_THROUGH: Final = 'exports_renewed_through'
CARRIED_CURSORS: Final = (CLEARED_THROUGH, RENEWED_THROUGH)
#: The most workspaces one hand-over re-closes (about 3 calls each: a few seconds of the hand-over's minute).
RENEW_PER_HAND_OVER: Final = 200
#: The workspaces one read of the list takes while the phase clears them.
CLEAR_PAGE: Final = 100
#: This invocation's noted workspaces (never carried: the rows are the list).
_SEEN: Final = '_exports_seen'
#: (8.00.00, G88) The run's carried time it last closed a workspace's exports for the first time (ISO 8601, UTC).
MARKED_AT: Final = 'exports_marked_at'
#: How long after ``MARKED_AT`` the last sweep runs: past an export invocation's 15-minute timeout (step 4).
LATE_SWEEP_SECONDS: Final = 16 * 60
#: The longest one sleep toward the last sweep lasts, so the invocation's time budget is checked between sleeps.
_WAIT_STEP_SECONDS: Final = 30
#: How the wait sleeps (tests replace it).
_sleep: Callable[[float], None] = time.sleep


def checked_marked_at(value: object) -> str | None:
    """A carried ``MARKED_AT`` when it is an ISO 8601 time, else None (a run without one waits from its exports
    phase: ``_due``)."""
    return value if isinstance(value, str) and parse_iso(value) is not None else None


def erasure_holder(run: Mapping[str, Any]) -> str:
    """The id the erasure holds a workspace's export lock under (one per run, the same across hand-overs), and the
    migration lock too (migration_hold.py)."""
    return f"{ERASURE_HOLDER_PREFIX}{run['run_id']}"


def erasure_reaches(table: Any, scope: WorkspaceScope) -> bool:
    """Whether the workspace's ``META`` in ``table`` reads a status the erasure reaches now (``ERASURE_REACHES``:
    ``active``, or ``migrating``, which the migration into ``default`` sets while it copies: precondition 8, so an
    erasure during the copy closes default's exports as it would an active workspace's; a fresh read, no cache). The
    migration's dry run runs it on stand-in answers, so it judges this decision itself."""
    return workspace_status(table, scope) in ERASURE_REACHES


def _erasure_reaches(scope: WorkspaceScope) -> bool:
    """``erasure_reaches`` on voc-workspaces; True where the deployment has no voc-workspaces configured (no workspace
    can be deleted there)."""
    table = get_workspaces_table()
    return True if table is None else erasure_reaches(table, scope)


def _close(run: dict[str, Any], scope: WorkspaceScope, aggregates: Any) -> None:
    """Take the workspace's export lock for the erasure, then mark its exports ``erased`` (step 1). A workspace
    delete holding the lock keeps it (``hold_for_erasure``: its sweeps rely on it to the end), and a workspace the
    erasure does not reach (deleting, or deleted; ``migrating`` is reached) gets no lock row created: one made after
    the delete removed the lock would
    outlive the workspace. The exports are marked all the same (nothing is created for a row that is gone), so a
    delete cancelled later leaves none to download."""
    jobs = ws_table(scope, aggregates)
    hold_for_erasure(jobs, erasure_holder(run), datetime.now(UTC), workspace_active=_erasure_reaches(scope))
    mark_erased(jobs, datetime.now(UTC))


def _list(run: Mapping[str, Any], aggregates: Any) -> RunList:
    return RunList.of(run, aggregates, EXPORTS_LIST)


def _adopt(run: dict[str, Any], aggregates: Any) -> None:
    """A list a hand-over from before 8.00.00 carried, moved into rows (no close: each was closed when noted, and the
    phase closes it again); none: nothing."""
    carried = run.pop(ERASED_WORKSPACES, None) or []
    if not carried:
        return
    listing, now = _list(run, aggregates), datetime.now(UTC)
    for ws in carried:
        if not is_workspace_id(ws):
            raise ValueError('a carried exports list names no workspace')
        listing.add(ws, now)
    run[NOTED] = True


def note_workspace(run: dict[str, Any], scope: WorkspaceScope, aggregates: Any) -> None:
    """Remember a workspace this run is about to erase an item or a membership of (the ``exports`` phase clears it),
    and the first time, close its exports at once (step 1: the lock, then every export marked ``erased``): from
    then on no link is signed for a zip that holds what the erasure deletes, and no export starts, while the item
    scan and the other phases run. The callers note a workspace before they delete its item or change its row. Once
    per run: a row of the run's list, put only while absent (one put per workspace and invocation)."""
    seen: set[str] = run.setdefault(_SEEN, set())
    if scope.ws in seen:
        return
    if _list(run, aggregates).add(scope.ws, datetime.now(UTC)):
        _close(run, scope, aggregates)
        # (8.00.00, G88) the first close in this run: the last sweep waits from here (step 4)
        run[MARKED_AT] = datetime.now(UTC).isoformat()
    run[NOTED] = True
    seen.add(scope.ws)


def renew(run: dict[str, Any], aggregates: Any) -> None:
    """Close the pending workspaces' exports again (each lock renewed, any export that slipped in marked ``erased``):
    the handler does it at each hand-over, so a lock taken by ``note_workspace`` does not go stale while the run is
    still on its way to the ``exports`` phase (an invocation lasts 15 minutes, the lock an hour). At most
    ``RENEW_PER_HAND_OVER`` workspaces a hand-over, from where the last one stopped, never one already cleared (its
    lock is freed): the module docstring."""
    _adopt(run, aggregates)
    if not pending(run):
        return
    after = max((run[name] for name in CARRIED_CURSORS if run.get(name)), default=None)
    members, more = _list(run, aggregates).page(after, RENEW_PER_HAND_OVER)
    for ws in members:
        scope = scope_from_message({WORKSPACE_FIELD: ws})
        with _inside(scope):
            _close(run, scope, aggregates)
    if more and members:
        run[RENEWED_THROUGH] = members[-1]
    else:
        run.pop(RENEWED_THROUGH, None)   # past the last: the next renewal starts over


def pending(run: Mapping[str, Any]) -> bool:
    """Whether the run has workspaces whose exports it still has to clear."""
    return bool(run.get(ERASED_WORKSPACES)) or (run.get(NOTED) is True and run.get(CLEARED) is not True)


def clear(run: dict[str, Any], s3: Any, bucket: str, aggregates: Any, time_left: Callable[[], bool]) -> bool:
    """Clear the exports of every pending workspace, in the list's order (see the module docstring); False when the
    time ran low first (the phase resumes the workspace it was in: each step is idempotent)."""
    _adopt(run, aggregates)
    listing = _list(run, aggregates)
    more = run.get(NOTED) is True
    while more:
        members, more = listing.page(run.get(CLEARED_THROUGH), CLEAR_PAGE)
        for ws in members:
            scope = scope_from_message({WORKSPACE_FIELD: ws})
            # Inside the workspace (7.84.00): a line about its exports is that workspace's.
            with _inside(scope):
                if not _clear_one(run, scope, s3, bucket, aggregates, time_left):
                    return False
            run[CLEARED_THROUGH] = ws
    run[CLEARED] = True
    return True


def _clear_one(run: dict[str, Any], scope: WorkspaceScope, s3: Any, bucket: str, aggregates: Any,
               time_left: Callable[[], bool]) -> bool:
    """One workspace's exports closed again, its open uploads aborted, every version deleted and swept once more, and
    its export lock freed; False when the time ran low first."""
    # Again (the lock may have gone stale over a long item scan, and an export may have started since).
    _close(run, scope, aggregates)
    objects = ExportObjects(scope, s3, bucket)
    if not _sweep(run, scope, objects, s3, bucket, time_left):
        return False
    # (G88) the last sweep once every export invocation running at the close has ended (step 4).
    if not _waited(_due(run), time_left) or not _sweep(run, scope, objects, s3, bucket, time_left):
        return False
    release_after_erasure(ws_table(scope, aggregates), erasure_holder(run), datetime.now(UTC))
    return True


def _sweep(run: dict[str, Any], scope: WorkspaceScope, objects: ExportObjects, s3: Any, bucket: str,
           time_left: Callable[[], bool]) -> bool:
    """Steps 2 and 3: every open upload under the workspace's exports aborted, then every version of every object
    deleted, page by page; False when the time ran low first."""
    for key, upload_id in objects.open_uploads():
        objects.abort_multipart_upload(key, upload_id)
    more = True
    while more:
        if not time_left():
            return False
        deleted, more = retention.delete_raw_prefix_page(s3, bucket, exports_prefix(scope))
        run[EXPORT_OBJECT_COUNTER] = int(run.get(EXPORT_OBJECT_COUNTER) or 0) + deleted
    return True


def _due(run: dict[str, Any]) -> datetime:
    """When the last sweep may run: ``LATE_SWEEP_SECONDS`` after ``MARKED_AT`` (a run carried across the upgrade
    without one starts its wait now, and carries it)."""
    marked = parse_iso(checked_marked_at(run.get(MARKED_AT)))
    if marked is None:
        marked = datetime.now(UTC)
        run[MARKED_AT] = marked.isoformat()
    return marked + timedelta(seconds=LATE_SWEEP_SECONDS)


def _waited(due: datetime, time_left: Callable[[], bool]) -> bool:
    """Sleep toward ``due`` in steps while the invocation has time; whether it was reached."""
    while (remaining := (due - datetime.now(UTC)).total_seconds()) > 0:
        if not time_left():
            return False
        _sleep(min(remaining, _WAIT_STEP_SECONDS))
    return True

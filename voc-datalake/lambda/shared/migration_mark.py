"""The migration's mark (docs/multi-workspace.md, "The cut-over mark", step 4).

M3 writes one row in voc-workspaces, ``MIGRATION#mark`` / ``mark``, naming default's id as where the deployment
moved (``migrated_to``), with the release, the verified digests' summary, when and the operator; conditioned on no
mark and on the freeze row being M3's own (scripts/workspaces/migrate_cutover.py, M3-4). From then on the deployment
has moved for good (the migration is forward-only once writes open; before that only M4's rollback removes the
mark): a freeze never starts again (``marked``), and an erasure of the deployment's scope still reaches default's
copies (shared/platform_workspaces.py ``migrating_default``), though default is no longer ``migrating``.

A reader holds GetItem on this one key, these attributes only (lib/stacks/retention-worker.ts, LOCKSTEP with
``MARK_KEY`` and ``MARK_READ_ATTRIBUTES``).
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, ClassVar, Final, Literal

from shared.aws import consistent_item
from shared.migration_freeze import deployment_frozen
from shared.workspace_ids import is_workspace_id

#: The mark's partition in voc-workspaces (a control-plane row, never a workspace's ``WS#…``).
MARK_PARTITION: Final = 'MIGRATION#mark'
MARK_KEY: Final = {'pk': MARK_PARTITION, 'sk': 'mark'}
#: The attribute naming the workspace the deployment moved into.
MIGRATED_TO: Final = 'migrated_to'
#: What a reader reads of the row: its keys and where the deployment moved.
MARK_READ_ATTRIBUTES: Final = ('pk', 'sk', MIGRATED_TO)


def marked_workspace(workspaces: Any) -> str | None:
    """The workspace the mark names (``migrated_to``), else None (no mark, or one naming no workspace id): one strongly
    consistent GetItem of its key, ``MARK_READ_ATTRIBUTES`` only. A failed read raises (never read as no mark)."""
    ws = (consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) or {}).get(MIGRATED_TO)
    return ws if isinstance(ws, str) and is_workspace_id(ws) else None


class MalformedMark(RuntimeError):
    """A mark row a strict reader must stop on, never read as no mark (its "no mark" would let a job miss data): one
    naming no workspace id (``mark_names``), or, under the freeze, one naming another workspace than the slug guard's
    default (shared/platform_workspaces.py ``migrating_default``, 7.483.00). A RuntimeError with a fixed what-to-do,
    so the retention worker ends the job failed and says it (jobs/retention/handler.py), never as an unexpected fault
    that leaves the job row unfinished (7.483.00's review round 1, F-2)."""

    what_to_do: ClassVar[str] = ("the deployment's cut-over mark is faulty (it names no workspace the default slug "
                                 'guard holds): ask the operator running the cut-over to correct it (MIGRATION#mark in '
                                 "voc-workspaces, to name the guard's workspace; no run of M3 rewrites a mark, and "
                                 "removing it is M4's rollback, scripts/workspaces/migrate_rollback.py, which returns default to migrating in "
                                 'the same write), then run the job again')


class FaultyGuard(MalformedMark):
    """The ``default`` slug's guard row names no workspace while M3's freeze or a mark stands (7.496.00; the freeze,
    with a mark or not, for ``migrating_default``; a mark naming the job's workspace, at any time, for the reverse
    reach, which runs until M4's cleanup): the fault is
    the guard's, not the mark's, so its what-to-do sends the operator there and says to leave the mark alone (a mark
    removed alone would leave a frozen, active default no erasure reaches). A ``MalformedMark``, so every reader that
    stops on one stops on it."""

    what_to_do: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "
                                 "while the deployment's cut-over (its freeze or its mark) stands: ask the operator "
                                 "running the cut-over to restore its workspace_id to default's id (M2's create-default "
                                 'run record, MIGRATION#runs), leaving any mark as it is, then run the job again')


class GuardAndMarkFaulty(FaultyGuard):
    """The double fault (7.496.00, voc-lead's carry review): no guard names a workspace and the mark names no
    workspace id, so nothing tells which workspace is default. Every reader that meets it stops (a delay, never a
    miss of default's copies), and its what-to-do names both rows, since either alone sends the operator to fix one
    and meet the other."""

    what_to_do: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "
                                 "and the deployment's cut-over mark (MIGRATION#mark) names no workspace id: ask the "
                                 "operator running the cut-over to restore the guard's workspace_id to default's id "
                                 "(M2's create-default run record, MIGRATION#runs) and correct the mark to name that "
                                 'same id, then run the job again')


def mark_names(workspaces: Any) -> str | None:
    """The workspace the mark names, None when there is no mark row, and ``MalformedMark`` for a row naming no
    workspace id (M3-4 part 2: M3 writes a well-formed mark only, so such a row is a fault to stop on). The strict
    reader of ``marked_workspace``'s one GetItem, for a reader that must fail closed: ``migrating_default``, whose
    "no mark" under the freeze would let a deployment erasure miss default's copies while ``deployment_moved`` (any
    row) still lets it run. A failed read raises."""
    row = consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES)
    if row is None:
        return None
    ws = row.get(MIGRATED_TO)
    if not isinstance(ws, str) or not is_workspace_id(ws):
        raise MalformedMark
    return ws


def mark_names_without_a_guard(workspaces: Any) -> str | None:
    """``mark_names`` for a reader that found no guard naming a workspace (7.496.00): a malformed mark there is the
    double fault, ``GuardAndMarkFaulty`` (its text names both rows), never the mark's own text. One strongly
    consistent GetItem; a failed read raises."""
    try:
        return mark_names(workspaces)
    except MalformedMark as error:
        raise GuardAndMarkFaulty('the slug guard names no workspace and the cut-over mark names no workspace id') from error


def deployment_moved(workspaces: Any) -> bool:
    """Whether the deployment has moved and writes are open: a mark row is there (any mark, a malformed one too: only
    an absent row is "not moved", so a guard that reads it never fails open) and M3's freeze row is gone
    (shared/migration_freeze.py; M3 lifts it as default opens to writes). From then on default's partitions hold its
    own data too, so an erasure that stays the deployment's must not run (jobs/retention/handler.py
    ``DeploymentMoved``). One or two strongly consistent GetItems (the freeze row only when a mark exists); a failed
    read raises (never read as not moved)."""
    return consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) is not None and not deployment_frozen(workspaces)


#: Why a scheduled job leaves the deployment's branch (``deployment_branch_closed``).
BranchClosed = Literal['frozen', 'moved']


def deployment_branch_closed(workspaces: Any, *, read_freeze: Callable[[Any], bool] = deployment_frozen,
                             ) -> BranchClosed | None:
    """Why a scheduled job leaves the deployment's branch, else None (the route split's slice C1, 7.581.00):
    ``'frozen'`` while M3's freeze row stands (the mark is not read then), else ``'moved'`` while a mark row is there
    (any mark, a malformed one too: only an absent row opens the branch, so no job writes the deployment's old keys
    once default holds them, docs/multi-workspace.md "The scheduled jobs"). The freeze row then the mark, each one
    strongly consistent GetItem, never cached; a failed read raises (never read as open). ``read_freeze``: the
    freeze's reader, a job's own name for ``deployment_frozen`` (the one its tests stand in for)."""
    if read_freeze(workspaces):
        return 'frozen'
    return 'moved' if consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) is not None else None


def branch_skip(closed: BranchClosed | bool | None) -> str:
    """A skip's reason in a job's result: ``deployment_moved`` for ``'moved'``, else ``deployment_frozen`` (any other
    reason that closes the branch, a job's stand-in's True too, reads as the freeze, as before the mark)."""
    return 'deployment_moved' if closed == 'moved' else 'deployment_frozen'


def branch_closed_because(closed: BranchClosed | bool | None) -> str:
    """The end of a skip's log line, ``branch_skip``'s reason in words."""
    return 'the deployment moved into default' if closed == 'moved' else "the migration's freeze is set"

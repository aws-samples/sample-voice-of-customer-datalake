"""3h-M3, the cut-over (docs/multi-workspace.md, "The cut-over mark"): its steps, run by an operator. Built: the
freeze (step 1: M3-1, ``freeze_opening`` and ``freeze_held``) and ``unfreeze``, the freeze's lift before any mark; and
the cut-over's one process, ``run`` (M3-3, part 1: ``run_step``, the freeze, the delta and the counts' check under one hold,
``held_store``, on 3h-M3-3b's delta pass, which puts a changed item again over the migration's own copy); and the
mark's writer (M3-4 part 2, ``mark_held``: step 4, written only after a verify that is ready, scripts/workspaces/
migrate_mark.py's one transaction; once a mark exists no run lifts the freeze); and the opening's close (M3-5,
``close_held``: scripts/workspaces/migrate_close.py's one transaction, which opens writes and lets the schedules
take default), called by the opening (M3-5, scripts/workspaces/migrate_opening.py, 7.525.00: the routes, the
counters, step 7's last check, ``open_writes``, then the close); and the hold (step 6, 7.533.00: ``run --hold`` ends
after the routes, ``resume_step`` takes step 7 in a new run). M3-3b's verify, step 7's last check, M3's counters' rebuild and the
opening's real steps are built (7.603.00, scripts/workspaces/migration_m3_checks.py and migration_wiring.py), and
``run --apply --hold`` and ``resume --apply`` run them (``applied_run``; their refusal lifted at 7.603.00, the
owner's word of 12-14 20:25). Their preconditions are held at run time: M1's dry run (the freeze's opening, step 5)
refuses anything but ready.

**The cut-over runs as one process, under one hold of the migration lock, from the freeze to the opening of writes**
(the lock's own design, shared/migration_lock.py: "M3 from its freeze to its last step before writes open"). The
erasure and the retention window's own run take the lock, so the lock stays held (renewed) for as long as the row
stands, and only a live process can hold it (it goes stale an hour after its last renewal); the one exception is
step 6's hold, a stopped run: they read the row then and wait while its hold's end is ahead
(7.533.00, lambda/jobs/retention/migration_hold.py). The scheduled jobs' skips read the row, and that is
what defers the retention window's scheduled run.
So every applied freeze, alone or in ``run``, lifts its row before it releases the lock (``lifted``) unless a mark
exists (M3-4 part 2: from the mark the row stands until step 7 or the rollback). The command line refuses
``freeze --apply`` (the freeze runs with the cut-over, ``run``) and ``run --apply`` without ``--hold``; ``run --apply
--hold`` and ``resume --apply`` run since 7.603.00 (since 7.606.00 with no ``--accept-erasure-panel-gap``: (e4)'s
follow-up closed TENETS.md D5's gap, and argparse stops a command line that still passes it), M1's dry run (its release check: the deployment's writes answer
503 under the row, M3-2) refusing anything but ready before any lock. The freeze's engine:

1. no mark (``marked``: the deployment has moved, the cut-over cannot start again);
2. default is the migration's own, still ``migrating`` (none: ``no_default``; another workspace holds the slug:
   ``default_taken``);
3. a freeze row already there must be M3's own (its holder starts with ``migration-m3-``), from an earlier run that
   stopped: this run resumes it, never puts a second (anyone else's: ``freeze_foreign``, never touched);
4. the wait: the longest timeout of the stacks' functions plus twice a reader's cache of the row (``CACHE_SECONDS``,
   the design's 30 seconds: a write already under way when the row landed, or a reader that has not seen it yet,
   could still let one write through); unknown: ``timeout_unknown``;
5. M1's dry run (scripts/workspaces/migrate_default.py), as M2's steps run it, before any lock: anything but ready
   refuses (``dry_run_refused``, each failed check named);
6. without ``--apply``, nothing is written (``would_freeze``, with the wait);
7. with ``apply``, under the migration lock (shared/migration_lock.py) held as ``migration-m3-<run>`` (held by
   another: ``migration_lock``): the mark and the freeze row read again (a mark set meanwhile: ``marked``; a row
   gone meanwhile is put again; one not M3's: ``freeze_foreign``); the freeze row put, only if absent (lost to
   another: ``freeze_foreign``), with its holder, when, the release and the operator; from then on every scheduled
   job skips the deployment's branch (the M3s jobs' skips read the row's presence, ``deployment_frozen``). Then the
   wait, slept in parts of at most ``RENEW_SECONDS``, the lock renewed after each, the last right before M1's check (a
   renewal that finds the hold lost: ``lock_lost``). Then M1 again, under the freeze, its precondition 7 passing this
   run's own holder alone (``own_lock_holder``), its drain (``--wait``) capped at ``UNDER_FREEZE_MAX_WAIT``, well under
   the lock's hour: the queues and the dead-letter queues drained, quiescence and every precondition checked again;
   anything but ready refuses (``refused_under_freeze``, its failed checks named). Then the lock's holder read again
   (M1's scans run after the last renewal and may outlast it): not this run's, ``lock_lost``. Ready: ``frozen``.

``freeze_step`` is ``freeze_opening`` and then ``freeze_held`` under a hold of its own; whatever it found, it lifts
the row before it releases the lock (``lifted``; a release that fails is said, ``lock_released: false``). ``run``
calls the two inside the hold it keeps through the delta and the counts' check, and lifts the row the same way at its end;
once a mark exists the row stays (``_lift`` leaves it: M3-4 part 2), and once M3-5 exists, under that same hold,
until default's writes open. A freeze row left by an
earlier run that stopped before its lift (a killed process) is M3's own and is resumed (``resumed``), or lifted
(``unfreeze``). While the row stands, the retention window's scheduled run waits too (the jobs' skip reads the row;
it is deferred, the design's step 7: "a retention run the freeze deferred runs now"), which is why, before any mark,
no row outlives a run that kept its hold (one whose hold went stale, or whose lift failed, leaves it, said as
``freeze_lifted: false``, for the run that resumes it or for ``unfreeze``). From a mark on the row stays on purpose
(``freeze_kept``), for step 7's opening inside the same hold or M4's rollback.

``unfreeze`` lifts M3's own freeze before any mark: no freeze, nothing to do (``not_frozen``); a mark: refused
(``marked``: after the mark only M4's rollback, while the hold stands, can go back); a freeze M3 did not write
(``freeze_foreign``): never lifted here; with ``--apply``, under the lock, the mark read again and the row deleted
only while its holder is M3's (``unfrozen``). Nothing else is undone: default stays ``migrating`` with what M2
copied.

Every applied run is recorded in the deployment (voc-aggregates ``MIGRATION#runs`` / ``{at}#{holder}``, as M2's
steps'), with who ran it (``operator``). The report (``--report``, JSON, by default under ``~/voc-migrate-reports/``)
holds the step, its outcome or reason, default's id, the freeze's holder and time, the wait, M1's answers before and
under the freeze (their failed checks' names), the region, the stacks and the commit: no sub, no name. Exit status as
M1's: 0 done (or would be), 1 refused (named), 2 an AWS error or a setup it cannot read.

``run`` (``run_step``): ``freeze_opening``; then, applied, one take of the lock, kept and renewed to the run's end:
``freeze_held``, the delta (each M2 step after create-default in M2's order, the objects walk just before feedback,
delta-gone last,
``delta_steps``, inside the hold through ``held_store``: a fresh walk under the run's own walk name, a step's per-page
take only renewing M3's hold, its release letting nothing go, an erasure waiting still yielded to; M1's answer
under the freeze, asked once with this run's own holder, given to every step, ``answered_once``; ``more_pages`` run
again, at most ``MAX_STEP_RUNS``; the first refusal stops it, ``delta_refused`` (an AWS error: ``delta_error``, the
run's error); an item changed since M2 is put again over the migration's own copy by the step itself, 3h-M3-3b's
``recopied``), then the counts' check (no row object removed since M2, else ``delta_changed``); then, whatever it found, the row lifted and
the lock released. A complete delta is ``delta_unchanged``; then the design's verify (step 3, built in 7.603.00: every count and digest
compared with M2's own records, ``migration_m3_checks.verify_all``) runs before the mark.

Usage (from voc-datalake/, a clean checkout of the deployed release; ``freeze --apply`` refused, ``run --apply``
only with ``--hold``):
    .venv/bin/python scripts/workspaces/migrate_cutover.py {freeze,unfreeze,run,resume} [--apply]
        [--hold] [--hold-max SECONDS]  (run: end after step 5's routes, for resume; the hold an hour, four at most)
        [--prefix PREFIX] [--region REGION] [--report PATH]
        [--wait SECONDS]  (M1's drain of the queues and running work, as M1's own flag; not the freeze's wait)
        [--max-pages N]   (M1's page cap, as M1's own flag)
"""
from __future__ import annotations

import argparse
import re
import secrets
import sys
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migrate_copy and migrate_default, beside this script

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts (7.605.00)

# isort: split
import migrate_close as closer  # this folder too: the opening's close, its one transaction (M3-5)
import migrate_copy as m2  # this folder: M2's steps (own_default, the lock's run wrapper, the run record)
import migrate_hold_alarm as hold_alarm  # this folder too: the alarm at the hold's end (7.534.00)
import migrate_mark as mark_writer  # this folder too: the mark's one transaction (M3-4 part 2)
import migrate_switch as switch  # this folder too: the projects' switch on every function (the route split, B)
from botocore.exceptions import BotoCoreError, ClientError

from shared import migration_freeze, migration_lock, migration_mark
from shared.aws import cancelled_by_condition, is_conditional_check_failure, update_unless_condition_fails
from shared.migration_freeze import FREEZE_KEY
from shared.workspace_ids import is_workspace_id

m1 = m2.m1  # scripts/workspaces/migrate_default.py, as M2 loaded it

FREEZE: Final = 'freeze'
UNFREEZE: Final = 'unfreeze'
#: M3's lock holders: the migration's prefix (M1 and the erasure read it as "a migration step") and ``m3-``.
HOLDER_PREFIX: Final = migration_freeze.M3_HOLDER_PREFIX   # shared/: the retention's hold reader reads it too
#: A reader's cache of the freeze row, in seconds (docs/multi-workspace.md, "The cut-over mark", step 1).
CACHE_SECONDS: Final = 30
#: The wait is slept in parts of at most this, the lock renewed after each (it goes stale an hour after its last).
RENEW_SECONDS: Final = 300
#: M1's drain under the freeze (its ``--wait``) is capped at this, well under the lock's hour: nothing renews the
#: lock while M1 samples, and a lock gone stale would read as free there.
UNDER_FREEZE_MAX_WAIT: Final = 1800
#: The command line's refusal of ``freeze --apply`` until the cut-over runs as one process (the module docstring).
FREEZE_RUNS_WITH_THE_CUT_OVER: Final = 'freeze_runs_with_the_cut_over'
#: (7.603.00, precondition (j)) The freeze check not put: the run stops before a new row lands (a resumed row's is
#: lifted).
FREEZE_ALARM_NOT_SET: Final = 'freeze_alarm_not_set'
#: The mark M3-4 writes in voc-workspaces (``migrated_to``; shared/migration_mark.py, the one key every reader
#: shares); read here so a freeze never starts, and an unfreeze never lifts, once the deployment has moved.
MARK_KEY: Final = migration_mark.MARK_KEY

FROZEN: Final = 'frozen'
WOULD_FREEZE: Final = 'would_freeze'
UNFROZEN: Final = 'unfrozen'
WOULD_UNFREEZE: Final = 'would_unfreeze'
NOT_FROZEN: Final = 'not_frozen'
#: Three refusals the mark's transaction names too: one spelling each, the writer's (migrate_mark.py).
MARKED: Final = mark_writer.MARKED
FREEZE_FOREIGN: Final = mark_writer.FREEZE_FOREIGN
TIMEOUT_UNKNOWN: Final = 'timeout_unknown'
LOCK_LOST: Final = mark_writer.LOCK_LOST
REFUSED_UNDER_FREEZE: Final = 'refused_under_freeze'
#: The mark written (M3-4 part 2); a store with no writer for it; a verify given with no opening to follow the mark
#: (round 1's F-2: a mark with nothing after it leaves the deployment frozen, with no tool to go on or back); a
#: summary the mark cannot keep (``mark_writer.summary_of``).
MARK_WRITTEN: Final = 'mark_written'
MARK_NOT_WIRED: Final = 'mark_not_wired'
OPENING_NOT_BUILT: Final = 'opening_not_built'
OPENING_STOPPED: Final = 'opening_stopped'
SUMMARY_INVALID: Final = 'summary_invalid'
#: The run's default is no workspace id at all (7.496.00: its own name, not ``default_not_migrating``).
DEFAULT_NOT_A_WORKSPACE: Final = 'default_not_a_workspace'
#: Why a run left the freeze row standing on purpose (``freeze_kept``): a mark exists, or the mark's write did not
#: answer (a mark may have landed).
KEPT_MARKED: Final = 'marked'
KEPT_MARK_UNANSWERED: Final = 'mark_unanswered'
#: The opening's close (M3-5, ``close_held``): its outcome once it lifted the freeze; a store with no writer for it;
#: step 7's last check that is not ready; default's name unread (its listing row's key); the close's two step names
#: (the opening's ``stopped_at``).
WRITES_OPEN: Final = 'writes_open'
CLOSE_NOT_WIRED: Final = 'close_not_wired'
#: The close's transaction sent with no answer (an AWS error): the run's error, the freeze row read again to say
#: whether writes opened (round 1's S-1).
CLOSE_UNANSWERED: Final = 'close_unanswered'
#: That read-back failing too: whether writes opened is unknown (``freeze_state``, kept in the report as a code).
FREEZE_UNREAD: Final = 'unread'
#: That read-back's other two states, as seen (7.525.00): the row gone (writes open), or still standing.
FREEZE_GONE: Final = 'gone'
FREEZE_STANDING: Final = 'standing'
LAST_CHECK_REFUSED: Final = 'last_check_refused'
DEFAULT_NAME_UNREAD: Final = 'default_name_unread'
STEP_LAST_CHECK: Final = 'last_check'
STEP_CLOSE: Final = 'close'
#: The hold (step 6, 7.533.00): ``resume``'s step name; ``--hold-max``'s default and cap, in seconds (precondition
#: (d), decided 2026-12-09, from M1's 0 s sender windows: nothing resends a refused write, so a hold is
#: the operator's check, kept short); the freeze row's attribute that records the hold's end; ``resume``'s refusals
#: (no mark, a mark that names no guard's default, no freeze row, a freeze no hold recorded, a hold past its end,
#: a ``--hold-max`` over the cap) and its outcomes.
RESUME: Final = 'resume'
HOLD_MAX_DEFAULT_SECONDS: Final = 3600
HOLD_MAX_CAP_SECONDS: Final = migration_freeze.HOLD_CAP_SECONDS
HOLD_UNTIL: Final = migration_freeze.HOLD_UNTIL
NOT_MARKED: Final = 'not_marked'
MARK_NOT_DEFAULT: Final = 'mark_not_default'
NOT_HELD: Final = 'not_held'
HOLD_PAST_MAX: Final = 'hold_past_max'
HOLD_MAX_TOO_LONG: Final = 'hold_max_too_long'
HOLD_UNREADABLE: Final = 'hold_unreadable'
#: When the hold was recorded, on the freeze row: its end is this plus ``--hold-max`` (the decision of 2026-12-10).
HELD_AT: Final = migration_freeze.HELD_AT
#: The freeze row's attribute that marks step 7 begun (round 1's S-2: forward-only from there).
OPENING_BEGUN_AT: Final = 'opening_begun_at'
WOULD_RESUME: Final = 'would_resume'
RESUMED: Final = 'resumed'
#: ``_lift``'s own word for a row it found gone under a mark (lifted by the opening's close): never reported.
_GONE_UNDER_THE_MARK: Final = 'gone_under_the_mark'

#: The report's fields an applied run's record keeps (``RUN_FIELDS``): what the step did, never a person's data.
#: M4's rollback records through this store too (``store_for``), so its fields are here as well. (7.610.00) The
#: TTL's warning and its code (``ttl_warning``, ``ttl_status``: codes, as every field here, never ``ttl_detail``'s
#: sentence) stay in the record: the one sign, after the run, that a begun step 7 or the rollback went on with the
#: TTL off, and, for a resume refused under the lock, what it read.
RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'freeze_holder',
                     'frozen_at', 'wait_seconds', 'resumed', 'under_freeze', 'operator', 'freeze_lifted',
                     'delta_steps', 'delta_step', 'delta_reason', 'delta_status', 'changed', 'verify_reason',
                     'verify_step',
                     'marked_at', 'freeze_kept', 'opening_reason', 'opening_stopped_at', 'opening_freeze_state',
                     'opening_step_reason', 'opening_step_part', 'opening_held', HOLD_UNTIL, 'opening_begun',
                     'hold_alarm_left', 'freeze_check_left', 'ttl_warning', 'ttl_status')


@dataclass(frozen=True)
class Store:
    """What a step reads and writes, injected (tests pass stubs or moto; ``main`` wires boto3)."""

    #: The workspace the ``default`` slug's guard names, or None; a workspace's ``META``, or None.
    default_holder: Callable[[], str | None]
    meta: Callable[[str], Mapping[str, Any] | None]
    #: Who runs the step, in S0's form.
    operator: Callable[[], str]
    take_lock: Callable[[str], None]
    release_lock: Callable[[str], None]
    #: Renew the lock's ``locked_at`` while the holder has it: False when the hold was lost.
    renew_lock: Callable[[str], bool]
    #: Record an applied step's run in the deployment: True when written.
    record_run: Callable[[str, Mapping[str, Any]], bool]
    #: The freeze row (strongly consistent), or None; the mark, or None.
    freeze_row: Callable[[], Mapping[str, Any] | None]
    mark_row: Callable[[], Mapping[str, Any] | None]
    #: Put the freeze row only if absent (False: one is there); delete it only while its holder starts with the
    #: prefix (False: none, or not M3's).
    put_freeze: Callable[[Mapping[str, Any]], bool]
    delete_freeze: Callable[[str], bool]
    #: The longest timeout of the stacks' functions, in seconds, or None when none was read.
    longest_timeout: Callable[[], int | None]
    #: Whether ``holder`` still holds the lock (its live holder read; ``main`` wires shared/migration_lock.py
    #: ``holder``): asked after M1's check under the freeze, whose scans may outlast a renewal. Required: a store that
    #: cannot say never reads as held.
    still_held: Callable[[str], bool]
    sleep: Callable[[float], None] = time.sleep
    #: The release this checkout is (the freeze row names it).
    release: Callable[[], str] = lambda: ''
    #: Write the mark (scripts/workspaces/migrate_mark.py's one transaction): ``(row, freeze_holder)``, None when
    #: written, else the refusal. Unwired (a store that cannot write it) refuses, named.
    write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: MARK_NOT_WIRED
    #: Write the opening's close (scripts/workspaces/migrate_close.py's one transaction): ``(default, listing key,
    #: freeze_holder, holder)``, None when written, else the refusal. Unwired refuses, named.
    write_close: Callable[[str, Mapping[str, str], str, str], str | None] = (
        lambda _default, _listing, _freeze, _holder: CLOSE_NOT_WIRED)
    #: A workspace's name from its ``META`` (strongly consistent, the name only), or None: default's listing row's key
    #: (``meta``'s read projects the status and creator only). Unwired reads None: the close refuses, named.
    listing_name: Callable[[str], str | None] = lambda _ws: None
    #: Record the hold's end and start (``hold_until``, ``held_at``, ISO times) on the freeze row, only while its holder
    #: is the one given: False when not (7.533.00). Unwired records nothing: the held opening stops
    #: ``hold_not_recorded``.
    record_hold: Callable[[str, str, str], bool] = lambda _freeze_holder, _until, _at: False
    #: Mark step 7 begun (``opening_begun_at``) on the freeze row, only while its holder is the one given: False when
    #: not (round 1's S-2). Unwired marks nothing: the opening stops ``opening_not_marked`` before ``open_writes``.
    mark_opening_begun: Callable[[str, str], bool] = lambda _freeze_holder, _at: False
    #: The alarm at the hold's end (7.534.00, scripts/workspaces/migrate_hold_alarm.py): its one-time schedule put for
    #: the freeze's holder at the hold's end (False when not: the held run stops ``hold_alarm_not_set`` before it
    #: records the hold), and deleted (False when an AWS error left it: it then fires and finds the hold lifted).
    #: Unwired puts nothing, and deletes nothing (True: nothing to delete).
    schedule_hold: Callable[[str, str], bool] = lambda _freeze_holder, _until: False
    delete_hold_schedule: Callable[[str], bool] = lambda _freeze_holder: True
    #: (7.603.00, precondition (j)) The freeze check (scripts/workspaces/migrate_hold_alarm.py, its module docstring):
    #: put for the freeze's holder just before a new row lands, or for a resumed row's own holder (False when not:
    #: the run stops ``freeze_alarm_not_set`` before a new row, a resumed row's lifted), pushed forward on the run's
    #: renewals by the wiring (``renew_lock``; the timing: docs/multi-workspace.md (j)), deleted once the freeze is
    #: lifted or its hold recorded (False when an AWS error left it: it then fires and finds the freeze gone, or a
    #: hold, and prints nothing). The stubs' defaults put and
    #: delete nothing (True); ``store_for`` wires both.
    schedule_freeze_check: Callable[[str], bool] = lambda _freeze_holder: True
    delete_freeze_check: Callable[[str], bool] = lambda _freeze_holder: True
    #: M1's release check read again (the route split, slice B: the hold's deploy changes every function): None when
    #: the checkout is clean and the release every function carries, else the check's detail. Unwired refuses: resume
    #: stops ``release_not_deployed``.
    release_differs: Callable[[], str | None] = lambda: RELEASE_NOT_WIRED
    #: What keeps the projects' switch off on the stacks' functions (scripts/workspaces/migrate_switch.py
    #: ``switch_off``: each ``<name>: <reason>``; empty when every one carries it, its update finished). Unwired names
    #: that it is not wired: resume stops ``projects_switch_off``.
    projects_switch: Callable[[], list[str]] = lambda: [SWITCH_NOT_WIRED]
    #: What keeps the projects' switch on (migrate_switch.py ``switch_on``: each ``<name>: <reason>``; empty when no
    #: function carries it, every update finished): M4's rollback lifts the freeze only with none. Unwired names that
    #: it is not wired, so the rollback refuses.
    projects_switch_on: Callable[[], list[str]] = lambda: [SWITCH_NOT_WIRED]
    #: (7.610.00) voc-projects' ``TimeToLiveDescription`` read again (M1's ``read_projects_ttl``): resume, before it
    #: opens writes, refuses unless it is on (``ttl_refusal``) before its step 7 begins; a begun step 7 and M4's
    #: rollback, before its undo, name it off (``ttl_warning``) and go on. Unwired reads None: taken as off.
    projects_ttl: Callable[[], Mapping[str, Any] | None] = lambda: None


def new_holder() -> str:
    """This run's lock holder: M3's prefix and a random id, so two runs never share one."""
    return HOLDER_PREFIX + secrets.token_hex(6)


def is_m3s(row: Mapping[str, Any] | None) -> bool:
    return row is not None and str(row.get('holder') or '').startswith(HOLDER_PREFIX)


def freeze_row_for(holder: str, at: datetime, *, release: str, operator: str) -> dict[str, Any]:
    """The freeze row: its key (its presence is the freeze for every reader), who holds it, when, from which release,
    and who ran it (an account and a role, S0's form)."""
    return {**FREEZE_KEY, 'holder': holder, 'frozen_at': at.isoformat(), 'release': release, 'operator': operator}


def wait_frozen(store: Store, holder: str, seconds: int) -> bool:
    """Sleep ``seconds`` in parts of at most ``RENEW_SECONDS``, renewing the lock after each: False when a renewal
    finds the hold lost. The freeze's wait, and M4's rollback's two: after its undo, before it reads the
    participants again, and before it lifts the freeze (scripts/workspaces/migrate_rollback.py)."""
    left = seconds
    while left > 0:
        part = min(RENEW_SECONDS, left)
        store.sleep(part)
        left -= part
        if not store.renew_lock(holder):
            return False
    return True


def freeze_step(store: Store, dry_run: Callable[[str | None], Mapping[str, Any]], *, apply: bool, holder: str,
                now: Callable[[], datetime]) -> dict[str, Any]:
    """The freeze's report (the module docstring's order): ``freeze_opening``, then, applied, ``freeze_held`` under a
    hold of its own (taken, the run recorded, released). The cut-over's one process (M3-3) calls the two itself,
    ``freeze_held`` inside the hold it keeps through the delta. ``dry_run(own)``: M1's report, its precondition 7
    passing the holder ``own`` (None: no lock of this run's)."""
    report = m2.Reporter(FREEZE, apply, now)
    opened = freeze_opening(store, dry_run, report)
    if not isinstance(opened, FreezePlan):
        return opened
    if not apply:
        return report(m1.READY, outcome=WOULD_FREEZE, **opened.shown)
    return m2.under_lock(store, holder, report, lambda: lifted(
        store, holder, lambda: freeze_held(store, dry_run, report, holder, opened.wait, opened.shown, now)))


def lifted(store: Store, holder: str, work: Callable[[], dict[str, Any]],
           keep: Callable[[], bool] = lambda: False) -> dict[str, Any]:
    """``work``'s report, the freeze row lifted after it whatever it found (M3's own row only, ``delete_freeze``),
    while ``holder`` still holds the lock and before that hold is released: before any mark, a freeze row never
    outlives the lock that keeps the erasure and the retention window out (they take the lock; step 6's hold aside),
    and a run that lost its hold never lifts the row another run resumed. Once a mark exists, or when ``keep()`` says
    a mark may have landed (its write raised with its outcome unknown), the row stays (M3-4 part 2): from the mark
    until M3-5 opens writes, the run's end releases the lock with the row standing, the gap the design names
    (docs/multi-workspace.md, "The cut-over mark", step 5's "A gap, named")."""
    try:
        result = work()
    finally:
        # Lifted whatever the work found, but only while this run still holds the lock: a run whose hold went stale
        # may have been followed by another that resumed the row (the same row, its first holder kept) and relies on
        # it, so a lost hold leaves the row for that run or for unfreeze. A lift that fails or is left (False, or an
        # AWS fault) is said, never raised over the work's own fault.
        if keep():
            print('the mark\'s write did not answer: the freeze row stays (a mark may have landed)', file=sys.stderr)
            lifted_now, kept = False, KEPT_MARK_UNANSWERED
        else:
            lifted_now, kept = _lift(store, holder)
    if kept == _GONE_UNDER_THE_MARK:
        # lifted only as far as this run saw it: the row gone under the mark, and the opening saying it lifted it, or
        # saying it sent its close with no answer (a freeze_state of its read-back, whatever it saw: 7.525.00; only
        # the close deletes the row under a mark, so this run's own read of it gone is the lift); round 3's F3-1: an
        # opening's word alone over a standing row is never read as writes open
        opening = result.get('opening') or {}
        lifted_now = opening.get('freeze_lifted') is True or 'freeze_state' in opening
        kept = None
    # 7.603.00 (j): the freeze check goes with the row (the close's lift too); one left fires, finds it gone, prints
    # nothing
    if lifted_now and not store.delete_freeze_check(str(result.get('freeze_holder') or holder)):
        result = {**result, 'freeze_check_left': True}
    return {**result, 'freeze_lifted': lifted_now, **({'freeze_kept': kept} if kept else {})}


def _lift(store: Store, holder: str) -> tuple[bool, str | None]:
    """Whether the row was lifted, and why it was not: ``KEPT_MARKED`` (a mark stands: kept on purpose, a lost hold
    after the mark included), ``_GONE_UNDER_THE_MARK`` (``lifted``'s alone: the opening's close lifted it), else None
    (a hold lost before any mark, a delete refused by the holder's check, or a fault: left for the run that resumes it
    or for unfreeze)."""
    try:
        if not store.still_held(holder):
            print('the migration lock is no longer this run\'s: the freeze row is left for the run that holds it, '
                  'or for unfreeze', file=sys.stderr)
            # a mark that stands tells this case apart from a hold lost before any mark (round 3's F3-4)
            return False, (KEPT_MARKED if store.mark_row() is not None else None)
        marked = store.mark_row() is not None
        if marked and store.freeze_row() is None:
            return False, _GONE_UNDER_THE_MARK   # the opening's close lifted it (under the mark): seen gone here
        if marked:
            # M3-4 part 2: once a mark exists (this run's, or an earlier one's that a resume found: ``marked``) the
            # freeze stands until step 7 opens writes or M4's rollback lifts it; lifted here, writes would open with
            # no routes and default read-only (the GO agent's 00:4x)
            print('a mark exists: the freeze row stays, for the opening of writes or the rollback', file=sys.stderr)
            return False, KEPT_MARKED
        if store.projects_switch_on():   # deployed during the run: lifted, nobody's keys would serve (7.603.00)
            print("a function carries the projects' switch: the freeze row stays; redeploy without it, then unfreeze",
                  file=sys.stderr)
            return False, KEPT_SWITCH_ON
        if store.delete_freeze(HOLDER_PREFIX):
            return True, None
        # refused: by the delete's own check that no mark is there (one landed since the read just above), or by the
        # holder's; the mark read again names which
        return False, (KEPT_MARKED if store.mark_row() is not None else None)
    except (ClientError, BotoCoreError) as error:
        print(f'the freeze row could not be lifted ({m1.s0.error_code(error)}): lift it with unfreeze',
              file=sys.stderr)
        return False, None
    except Exception as error:  # noqa: BLE001 -- in lifted's finally: any fault here would replace the work's own
        print(f'the freeze row could not be lifted ({type(error).__name__}): lift it with unfreeze', file=sys.stderr)
        return False, None


@dataclass(frozen=True)
class FreezePlan:
    """What the opening checks found: the wait, and what the report shows (default's id, the wait, a resume)."""

    wait: int
    shown: Mapping[str, Any]


def freeze_opening(store: Store, dry_run: Callable[[str | None], Mapping[str, Any]],
                   report: m2.Reporter) -> FreezePlan | dict[str, Any]:
    """The freeze's opening checks, nothing written (the module docstring's 1 to 5): the plan, or the refusal's
    report."""
    if store.mark_row() is not None:
        return report(m1.REFUSED, reason=MARKED)
    found, ours = m2.own_default(store)
    if found is None:
        return report(m1.REFUSED, reason=m2.NO_DEFAULT)
    if not ours:
        return report(m1.REFUSED, reason=m2.DEFAULT_TAKEN, workspace_id=found)
    frozen = store.freeze_row()
    if frozen is not None and not is_m3s(frozen):
        return report(m1.REFUSED, reason=FREEZE_FOREIGN, workspace_id=found)
    # the switch is deployed during the hold, after the mark: a run (or freeze) starting with it on (a rollback
    # stopped before its lift leaves that state) would lift the freeze into nobody's keys on any stop before the mark
    on = store.projects_switch_on()
    if on:
        return report(m1.REFUSED, reason=PROJECTS_SWITCH_ON, switch_on=list(on), workspace_id=found)
    timeout = store.longest_timeout()
    if timeout is None:
        return report(m1.REFUSED, reason=TIMEOUT_UNKNOWN, workspace_id=found)
    wait = timeout + 2 * CACHE_SECONDS
    refused = report.dry_run(lambda: dry_run(None))
    if refused is not None:
        return {**refused, 'workspace_id': found}
    return FreezePlan(wait, {'workspace_id': found, 'wait_seconds': wait, 'resumed': frozen is not None})


def freeze_held(store: Store, dry_run: Callable[[str | None], Mapping[str, Any]], report: m2.Reporter, holder: str,
                wait: int, shown: Mapping[str, Any], now: Callable[[], datetime]) -> dict[str, Any]:
    """The freeze, inside a hold of the lock its caller has as ``holder`` (it takes and releases none): the mark and
    the row read again (both may have changed since the opening checks: an unfreeze that lifted the row, a mark),
    the row put when absent, the wait (its last renewal right before M1), M1 under the freeze, then the hold read
    again."""
    if store.mark_row() is not None:
        return report(m1.REFUSED, reason=MARKED, **shown)
    frozen, resumed, refused = _standing_freeze(store, holder, now)
    if frozen is None:   # another's row read (shown as it was), or no row of this run's (shown not resumed)
        return report(m1.REFUSED, reason=refused, **(shown if resumed else {**shown, 'resumed': False}))
    shown = {**shown, 'resumed': resumed}
    held = {**shown, 'freeze_holder': frozen['holder'], 'frozen_at': frozen.get('frozen_at')}
    if refused is not None:   # a resumed row whose check could not be put: lifted by ``lifted``
        return report(m1.REFUSED, reason=refused, **held)
    if not wait_frozen(store, holder, wait):
        return report(m1.REFUSED, reason=LOCK_LOST, **held)
    under = dry_run(holder)
    under_freeze = {'status': under.get('status'), 'refused': m2.failed_checks(under)}
    if under.get('status') == m1.ERROR:
        return report(m1.ERROR, error_code=under.get('error_code'), under_freeze=under_freeze, **held)
    if under.get('status') != m1.READY:
        return report(m1.REFUSED, reason=REFUSED_UNDER_FREEZE, under_freeze=under_freeze, **held)
    if not store.still_held(holder):  # M1's scans ran after the last renewal: the hold read again before ready
        return report(m1.REFUSED, reason=LOCK_LOST, under_freeze=under_freeze, **held)
    return report(m1.READY, outcome=FROZEN, under_freeze=under_freeze, **held)


def _standing_freeze(store: Store, holder: str,
                     now: Callable[[], datetime]) -> tuple[Mapping[str, Any] | None, bool, str | None]:
    """``freeze_held``'s row, its freeze check put (7.603.00 (j): from here a freeze this run leaves standing is
    alarmed once its renewals stop): M3's own row already there (resumed), its check put for the row's own holder;
    else this run's check put first and then its row, only if absent (a kill between the two leaves a check that finds
    no row and prints nothing; a put lost to another deletes the check). Returns the row (None: none of this run's),
    whether a row was there, and the refusal (``FREEZE_FOREIGN``, ``FREEZE_ALARM_NOT_SET``) or None."""
    frozen = store.freeze_row()
    if frozen is not None:
        if not is_m3s(frozen):
            return None, True, FREEZE_FOREIGN
        return frozen, True, None if store.schedule_freeze_check(str(frozen['holder'])) else FREEZE_ALARM_NOT_SET
    if not store.schedule_freeze_check(holder):
        return None, False, FREEZE_ALARM_NOT_SET
    row = freeze_row_for(holder, now(), release=store.release(), operator=store.operator())
    if store.put_freeze(row):
        return row, False, None
    store.delete_freeze_check(holder)   # a check left finds another's row and prints nothing
    return None, False, FREEZE_FOREIGN


def held_store(store: m2.Store, holder: str, renew: Callable[[str], bool], *, delta: str) -> m2.Store:
    """An M2 step's store for the cut-over's one process (M3-3): its lock callables replaced so the step runs inside
    M3's hold, held as ``holder`` from the freeze to the run's end. A step's take (before each page, or the member
    pass) renews that hold and refuses (``MigrationLockHeld``: the step stops, ``migration_lock``) when the hold is
    lost or the take names another holder; its release lets nothing go; its renewal renews M3's. The step still yields
    to an erasure waiting for the lock (``erasure_waiting``), as it does outside: the run then stops by name.

    And M2's delta pass is set (``Store.delta``, 3h-M3-3b): named for the freeze the run holds (``delta``, the freeze
    row's holder), so each walk is keyed on that pass's own checkpoint
    (migration_copy.py ``walk_step``: ``MIGRATION#{table}#{step}#delta#{pass}``), a new freeze's delta walks every page
    again (M2's finished walk would report ``copied`` without walking), and a run that resumes an earlier run's freeze
    resumes that pass. Each pass's records stay in default's control partition as the evidence of what it walked,
    until the reviewed cleanup or the discard (M4)."""
    def take(asked: str) -> None:
        if asked != holder or not renew(holder):
            raise migration_lock.MigrationLockHeld

    return replace(store, take_lock=take, release_lock=lambda _asked: None,
                   renew_lock=lambda asked: asked == holder and renew(holder), delta=delta)


RUN: Final = 'run'
#: A complete run's outcome so far: the freeze, and the delta pass walked every step without a refusal (items changed
#: since M2 put again over the migration's own copy, ``recopied``, as 3h-M3-3b's steps do) and no row object removed
#: since M2 (``objects_removed``). Not the design's full verify (counts and digests against M2's own): M3-3b's.
DELTA_UNCHANGED: Final = 'delta_unchanged'
WOULD_RUN: Final = 'would_run'
DELTA_REFUSED: Final = 'delta_refused'
DELTA_CHANGED: Final = 'delta_changed'
#: A delta step whose writes were made but whose own run record (D4) failed to write: the run stops there, named.
STEP_NOT_RECORDED: Final = 'step_not_recorded'
#: Step 3's verify answered anything but ready (its own reason kept as ``verify_reason``): no mark is written.
VERIFY_REFUSED: Final = 'verify_refused'
#: A delta step that answered an AWS error (its ``error_code`` kept as ``delta_reason``): the run's status is error.
DELTA_ERROR: Final = 'delta_error'
#: A step reporting ``more_pages`` is run again, at most this many times in one run (then it refuses, named).
MAX_STEP_RUNS: Final = 1000
#: M3-3b's ``delta-gone`` (``migrate_copy.py``'s, voc-mp-h's part 3a): it reads every copy the migration made again
#: and judges a source gone since M2. No delta step removes a copy, so its verdict is the same wherever it runs after
#: create-default; it runs last, when the delta reaches it, by choice: it then also sees a late write that landed
#: during the delta, and a gone source is judged after the re-copy. M2's own constant, so both share one spelling.
DELTA_GONE: Final = m2.DELTA_GONE


def delta_steps() -> list[str]:
    """The delta's steps: every M2 step after ``create-default``, in M2's own order (``STEP_RUNS``), so a step M2
    gains is in the delta too, but for two moves: ``objects`` runs just before ``feedback``, whose gate reads the
    objects walk's end (``_objects_walk_done``) under the delta's own walk name, which only the delta's objects walk
    writes; and ``delta-gone`` (``DELTA_GONE``) last (when the delta reaches it: a refusal ends the delta before it).
    ``members`` adds the accounts added to the groups since M2's pass and settles default to them (7.603.00, ruling
    B: a member no group lists removed, a role the groups changed set, each named)."""
    names = [name for name in m2.STEP_RUNS if name not in (m2.CREATE_DEFAULT, m2.OBJECTS, DELTA_GONE)]
    names.insert(names.index(m2.FEEDBACK_STEP), m2.OBJECTS)
    return [*names, DELTA_GONE]


#: A family's counts that, in a delta pass, still mean a difference since M2 the pass does not repair: a row object
#: removed since its copy (P2, P4). Not ``changed`` nor ``objects_changed``: 3h-M3-3b's delta puts a changed item
#: or object again over the migration's own copy (``recopied``, ``objects_recopied``), so those stay 0 there. Not
#: ``objects_missing``: an object missing already when M2 ran is counted again by the fresh walk (M3-3b's verify).
#: A step's own stop (``object_differs`` in a delta: a copy changed between its compare and its put, or unlike its
#: source in an append-only prefix, a foreign write) refuses by its own name, ``delta_refused``.
CHANGED_COUNTS: Final = ('objects_removed',)


def _changed_families(report: Mapping[str, Any]) -> list[str]:
    families = report.get('families') or {}
    return sorted(name for name, counts in families.items()
                  if any(int((counts or {}).get(count) or 0) for count in CHANGED_COUNTS))


#: The members step's names of what it settled (ruling B, 7.603.00; migrate_copy.py ``Settled.named``), carried into
#: the run's report from the delta on, so the owner reads every new admin, removal and role set before default opens.
MEMBERS_NAMED: Final = ('members_raised_to_admin', 'members_removed', 'members_roles_set')


def _delta(m2_store: m2.Store, steps: Mapping[str, Callable[..., dict[str, Any]]], dry_run: Callable[[], Any],
           holder: str, now: Callable[[], datetime], named: dict[str, Any],
           ) -> tuple[dict[str, Any] | None, dict[str, list[str]]]:
    """Each delta step, inside the hold (``m2_store`` is ``held_store``'s), rerun while it says ``more_pages``: the
    first refusal or error (the step, its reason) or None, and each step's families that changed since M2; every
    step's ``MEMBERS_NAMED`` fields, stopped or not, gathered into ``named``."""
    changed: dict[str, list[str]] = {}
    for name, step in steps.items():
        for _ in range(MAX_STEP_RUNS):
            done = step(m2_store, dry_run, apply=True, holder=holder, now=now)
            for field in MEMBERS_NAMED:
                if done.get(field):
                    named[field] = [*named.get(field, []), *done[field]]
            if done.get('run_recorded') is False:  # its writes made, its D4 record missing: stop, named, whatever else
                if families := _changed_families(done):
                    changed[name] = families
                return {'delta_step': name, 'delta_reason': STEP_NOT_RECORDED, 'delta_status': m1.REFUSED}, changed
            if done.get('status') != m1.READY:
                return {'delta_step': name, 'delta_reason': done.get('reason') or done.get('error_code'),
                        'delta_status': done.get('status')}, changed
            if done.get('outcome') != m2.MORE_PAGES:
                break
        else:
            return {'delta_step': name, 'delta_reason': 'step_runs_cap', 'delta_status': m1.REFUSED}, changed
        if families := _changed_families(done):
            changed[name] = families
    return None, changed


def answered_once(dry_run: Callable[[str | None], Mapping[str, Any]], holder: str
                  ) -> Callable[[str | None], Mapping[str, Any]]:
    """M1 under this run's own holder asked once: its drain (up to ``UNDER_FREEZE_MAX_WAIT``) and scans run under the
    freeze, right after the wait (``freeze_held``, the hold read again after it), and every delta step and rerun takes
    that answer. Asked again per step it would add M1's cost to every page's take, with no renewal while it ran, so
    one slow M1 could outlast the lock's hour; nothing it checks can change while the freeze and the hold stand (no
    other holder, no scheduled job, and, after M3-2, no write). Any other holder's ask (the opening's, before the
    lock) is asked as it comes."""
    answers: dict[str, Mapping[str, Any]] = {}

    def ask(own: str | None) -> Mapping[str, Any]:
        if own != holder:
            return dry_run(own)
        if holder not in answers:
            answers[holder] = dry_run(own)
        return answers[holder]

    return ask


def run_step(store: Store, m2_store: m2.Store, dry_run: Callable[[str | None], Mapping[str, Any]], *, apply: bool,
             holder: str, now: Callable[[], datetime],
             steps: Mapping[str, Callable[..., dict[str, Any]]] | None = None,
             verify: Callable[[m2.Store, str, str], Mapping[str, Any]] | None = None,
             opening: Callable[[m2.Store, str, str, str], Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """The cut-over's one process, so far (M3-3): ``freeze_opening``; then, applied, one take of the lock as
    ``holder``, kept, renewed, until the run's end: ``freeze_held``, the delta (each M2 step after create-default in
    M2's order but the objects walk just before feedback and delta-gone last, inside the hold: ``held_store``; M1 asked once, under the
    freeze, with this run's own holder, and every step and rerun given that one answer: ``answered_once``; a step's
    refusal ends it, ``delta_refused``, its step and reason named; a step whose own record failed, ``step_not_recorded``),
    the counts' check (a row object removed since M2, ``CHANGED_COUNTS``: ``delta_changed``, named). With no
    ``verify`` (so until M3-3b builds it) a complete run is ``delta_unchanged``. With one, ``opening`` is required
    (``opening_not_built`` before anything is read: a mark with nothing after it would leave the deployment frozen with
    no tool to go on or back, round 1's F-2); the verify, given the held store, the holder and default's id
    (migration_m3_checks.py ``verify_all``; a read-back of default renews the hold as the delta does), answers ready
    with its summary or refuses (``verify_refused``); ready, the mark
    (``mark_held``, ``mark_written``), then the opening inside the same hold: ``opening(held, holder, default,
    freeze_holder)``, steps 5 to 7. Its contract, for M3-4's routes and M3-5: the routes, step 5's record of the rows
    that now serve default with their digests (the runner's, which the rollback and the cleanup compare against) and
    the counters, step 7's last check of the deployment's side (before ``open_writes`` deletes the saved links,
    7.525.00), then ``open_writes`` (M3-5a; its last step is ``drop_saved_links``, the last write before
    the close), then M3-5's own close, ``close_held`` (7.505.00, handed the check's answer: default's listing row
    ``migrating`` to ``active`` and the freeze row's lift, one transaction conditional on the lock and on the mark
    naming default, scripts/workspaces/migrate_close.py; scripts/workspaces/migrate_opening.py builds this opening:
    ``delete_freeze`` refuses under any mark, so the ordinary lift never does it). It answers ready with ``freeze_lifted: true`` once it lifted;
    anything else is ``opening_stopped``, its report kept (its reason and step in the run's record). A mark that
    stands (an opening that stopped, a mark's write with no answer, a hold lost after the mark) is resumed by
    ``resume_step`` (7.533.00) when its hold was recorded, else the rollback's (M4). Every run ends the same way:
    the freeze lifted (``delete_freeze``, M3's own row only) unless a mark exists or the mark's write did not answer
    (``freeze_kept``), the run recorded, then the lock released."""
    runs = {name: m2.STEP_RUNS[name] for name in delta_steps()} if steps is None else dict(steps)
    report = m2.Reporter(RUN, apply, now)
    if verify is not None and opening is None:
        return report(m1.REFUSED, reason=OPENING_NOT_BUILT)
    opened = freeze_opening(store, dry_run, report)
    if not isinstance(opened, FreezePlan):
        return opened
    if not apply:
        return report(m1.READY, outcome=WOULD_RUN, delta_steps=list(runs), **opened.shown)

    under_freeze = answered_once(dry_run, holder)

    def work() -> dict[str, Any]:
        frozen = freeze_held(store, under_freeze, report, holder, opened.wait, opened.shown, now)
        if frozen.get('status') != m1.READY:
            return frozen
        held = held_store(m2_store, holder, store.renew_lock, delta=str(frozen['freeze_holder']))
        named: dict[str, Any] = {}
        stopped, changed = _delta(held, runs, lambda: under_freeze(holder), holder, now, named)
        shown = {**{key: frozen[key] for key in ('workspace_id', 'wait_seconds', 'resumed', 'freeze_holder',
                                                   'frozen_at', 'under_freeze') if key in frozen},
                 **named}   # the members the delta settled, by sub, on every report from here (the raises first)
        if stopped is not None:  # an AWS error in a step is the run's own error (exit 2), a refusal its refusal
            errored = stopped['delta_status'] == m1.ERROR
            status, reason = (m1.ERROR, DELTA_ERROR) if errored else (m1.REFUSED, DELTA_REFUSED)
            return report(status, reason=reason, **stopped, **({'changed': changed} if changed else {}), **shown)
        if changed:
            return report(m1.REFUSED, reason=DELTA_CHANGED, changed=changed, **shown)
        if verify is None:  # no verify yet (M3-3b's): no mark either, the run ends here as before
            return report(m1.READY, outcome=DELTA_UNCHANGED, delta_steps=list(runs), **shown)
        verified = verify(held, holder, str(shown['workspace_id']))  # step 3: READY with the summary, else a stop
        if verified.get('status') != m1.READY:
            status, reason = _stopped(verified, VERIFY_REFUSED)
            return report(status, reason=reason, verify_reason=_why(verified), delta_steps=list(runs),
                          **({'verify_step': step} if (step := _code(verified.get('verify_step'))) else {}),
                          **shown)
        marked = mark_held(store, report, holder, {**shown, 'delta_steps': list(runs)},
                           verified.get('summary') or {}, now, marking=marking)
        if marked.get('outcome') != MARK_WRITTEN or opening is None:   # opening is never None here (refused at
            return marked                                                  # the start); the check narrows its type
        after = opening(held, holder, str(shown['workspace_id']), str(shown['freeze_holder']))   # steps 5 to 7
        kept = _opening_kept(after)
        if after.get('status') != m1.READY:
            # the report keeps ``outcome: mark_written`` (the mark stands) beside the stop's own status and reason
            status, reason = _stopped(after, OPENING_STOPPED)
            return {**marked, 'status': status, 'reason': reason, **_opening_stop_fields(kept)}
        held_fields = {'opening_held': True, HOLD_UNTIL: after.get(HOLD_UNTIL)} if kept.get('held') else {}
        return {**marked, 'opening': kept, **held_fields}

    marking = {'unanswered': False}
    return m2.under_lock(store, holder, report,
                         lambda: lifted(store, holder, work, keep=lambda: marking['unanswered']))


def _alarm_deleted(store: Store, freeze_holder: str) -> dict[str, Any]:
    """The hold's alarm deleted once its hold is over (resumed: writes open), for the report: ``hold_alarm_left``
    when an AWS error left it (it fires, finds the hold lifted and prints nothing)."""
    return {} if store.delete_hold_schedule(freeze_holder) else {'hold_alarm_left': True}


def _opening_stop_fields(kept: Mapping[str, Any]) -> dict[str, Any]:
    """A stopped opening's fields in the run's and the resume's report and record alike (round 1's S-4): its reason
    and step, the freeze's state a lost close read back, an injected step's own reason, the opening's codes."""
    return {'opening_reason': kept.get('reason'), 'opening_stopped_at': kept.get('stopped_at'), 'opening': kept,
            **({'opening_freeze_state': kept['freeze_state']} if 'freeze_state' in kept else {}),
            **({'opening_step_reason': kept['step_reason']} if 'step_reason' in kept else {}),
            **({'opening_step_part': kept['step_part']} if 'step_part' in kept else {})}


def _stopped(answer: Mapping[str, Any], refused: str) -> tuple[str, str]:
    """A seam's stop as the run's: an AWS error (status error) is the run's own error (``DELTA_ERROR``'s rule, exit
    2), anything else the run's refusal ``refused``."""
    return (m1.ERROR, refused) if answer.get('status') == m1.ERROR else (m1.REFUSED, refused)


#: A seam's reason kept in the report and the run's record: a code only, never a message (round 2's S2-5).
_REASON_CODE: Final = re.compile(r'[A-Za-z0-9_.-]{1,64}')


def _code(value: object) -> str | None:
    """A seam's value as the report and the run's record keep it: a code, else ``unnamed``; None stays None."""
    if value is None:
        return None
    return value if isinstance(value, str) and _REASON_CODE.fullmatch(value) else 'unnamed'


def _why(answer: Mapping[str, Any]) -> str | None:
    """The verify's or the opening's reason (or its AWS error code) as a code (``_code``)."""
    return _code(answer.get('reason') or answer.get('error_code'))


def _codes(value: object) -> list[str] | None:
    """A list as the report keeps it, each entry ``_code``'s (a code, else ``unnamed``), or None for none."""
    if not isinstance(value, list):
        return None
    kept = [code for code in (_code(item) for item in value) if code is not None]
    return kept or None


def _opening_kept(answer: Mapping[str, Any]) -> dict[str, Any]:
    """What the run's report keeps of the opening's answer (round 3's S3-3): its status, its reason and step as codes,
    whether it lifted the freeze, and the freeze's state when it could not tell (``freeze_state``, a code: 7.505.00's
    close with no answer whose read-back failed too); nothing else of it reaches the report."""
    kept = {'status': _code(answer.get('status')), 'reason': _why(answer),
            'stopped_at': _code(answer.get('stopped_at')), 'freeze_lifted': answer.get('freeze_lifted') is True,
            'freeze_state': _code(answer.get('freeze_state')),
            # 7.525.00: why an injected step (the counters, the last check) stopped, its own reason or AWS code
            'step_reason': _code(answer.get('step_reason') or answer.get('last_check_reason')),
            # 7.603.00: the injected step's own part that stopped (the last check's rows, members or tokens)
            'step_part': _code(answer.get('step_part')),
            # 7.533.00: a held opening (``run --hold``: it ended after the routes, for ``resume``)
            'held': True if answer.get('outcome') == 'held' else None,
            # 7.603.00: the counters' note of the deployment's drift (its metric families as codes, and its rows)
            'counters_drift': _codes(answer.get('counters_drift')),
            'counters_drift_rows': answer.get('counters_drift_rows') if isinstance(
                answer.get('counters_drift_rows'), int) else None,
            'counters_drift_unread': True if answer.get('counters_drift_unread') is True else None,
            # 7.603.00 (5d-2): the seconds from the participants' re-read to the close's end, and its carries
            'reread_seconds': answer.get('reread_seconds') if isinstance(answer.get('reread_seconds'), int | float)
            and not isinstance(answer.get('reread_seconds'), bool) else None,
            'reread_carried': answer.get('reread_carried') if isinstance(answer.get('reread_carried'), int)
            and not isinstance(answer.get('reread_carried'), bool) else None}
    return {name: value for name, value in kept.items() if value is not None}


def mark_held(store: Store, report: m2.Reporter, holder: str, shown: Mapping[str, Any], summary: Mapping[str, Any],
              now: Callable[[], datetime], *, marking: dict[str, bool] | None = None) -> dict[str, Any]:
    """Step 4, the mark, inside the hold its caller has as ``holder`` (``shown``: the run's report so far, default's
    id and the freeze's holder among it): the mark and default's ``META`` read again, then the mark's one transaction
    (scripts/workspaces/migrate_mark.py). Refused, named, when a mark is there (``marked``), default's id is no
    workspace id (``default_not_a_workspace``, before default's ``META`` read), default is not the migration's
    ``migrating`` one (``default_not_migrating``), the summary is not counts and digests or is empty
    (``summary_invalid``) or the transaction's own conditions fail. ``marking['unanswered']`` is True only while the
    transaction is out (set just around it): a raise there leaves its outcome unknown, so the caller keeps the
    freeze."""
    if store.mark_row() is not None:
        return report(m1.REFUSED, reason=MARKED, **shown)
    default = str(shown.get('workspace_id') or '')
    if not is_workspace_id(default):   # 7.496.00 (voc-lead's nit on 7.476.00): its own name, before META's read
        return report(m1.REFUSED, reason=DEFAULT_NOT_A_WORKSPACE, **shown)
    meta = store.meta(default)
    if not m1.is_migrations_default(meta):
        return report(m1.REFUSED, reason=mark_writer.DEFAULT_NOT_MIGRATING, **shown)
    try:
        row = mark_writer.mark_row_for(default, holder, now(), release=store.release(), operator=store.operator(),
                                       summary=summary)
    except ValueError:
        return report(m1.REFUSED, reason=SUMMARY_INVALID, **shown)
    sent = marking if marking is not None else {}
    sent['unanswered'] = True
    refusal = store.write_mark(row, str(shown['freeze_holder']))
    sent['unanswered'] = False
    if refusal is not None:
        return report(m1.REFUSED, reason=refusal, **shown)
    return report(m1.READY, outcome=MARK_WRITTEN, marked_at=row['marked_at'], **shown)


def close_held(store: Store, held: m2.Store, holder: str, default: str, freeze_holder: str, *,
               last_check: Callable[[m2.Store, str], Mapping[str, Any]],
               listing: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Step 7's close (M3-5), the opening's last part, inside the hold its caller has as ``holder``, after everything
    else of the opening (scripts/workspaces/migrate_opening.py: the routes, their record, the counters, step 7's last
    check of the deployment's side, then ``open_writes``, which also clears ``migration_pending`` off default's
    ``USER#`` rows and bumps default's ``data_version`` once, and its ``drop_saved_links``, its last write; the close
    bumps neither): first default's listing row's key (``listing``, when the opening read it before its first write,
    7.525.00 round 1's S-1, so nothing but the transaction can stop the close after ``open_writes``' delete; else
    ``store.listing_name`` read here: before the check, so a fault there stops early), then ``last_check(held,
    holder)``'s answer (7.525.00: the opening takes the real check
    before ``open_writes`` deletes the saved links, so a refused check leaves M4's rollback the rows it writes the
    links back from, and hands that answer here: one check, never taken after the delete), then
    scripts/workspaces/migrate_close.py's one transaction (the mark naming default, the live hold, default ``active``,
    its listing row ``migrating`` to ``active``, the freeze row lifted). A write on the deployment's side that lands
    between the last check and the transaction (with the check before ``open_writes``, that window holds all of it) is
    the design's named gap, found by the cleanup's comparison; the lock's condition keeps the erasure and the
    retention window out.

    Its answer is the opening's (``run_step``'s contract): ready with ``outcome: writes_open`` and
    ``freeze_lifted: true`` once the transaction landed; else stopped, named, with nothing written and the freeze
    standing (the mark kept: forward with a resume, back with M4's rollback): ``default_not_a_workspace`` or
    ``default_name_unread`` at ``close``, ``last_check_refused`` at ``last_check`` (an error of the check is the run's
    error), the transaction's refusal at ``close`` (``migrate_close.REASONS``, ``close_cancelled``,
    ``close_not_wired``). A transaction sent with no answer (an AWS error) is the run's error,
    ``close_unanswered``, the freeze row read again and reported exactly as seen (``freeze_state``: ``gone``,
    ``standing`` or ``unread``; ``freeze_lifted`` only for ``gone``; 7.525.00): ``lifted`` then reports the lift by its
    own read of the row at the run's end, never a bare error over open writes, and an unread row is said, never read as
    standing."""
    if not is_workspace_id(default):   # its own name, as mark_held's (the validate's commit review)
        return {'status': m1.REFUSED, 'reason': DEFAULT_NOT_A_WORKSPACE, 'stopped_at': STEP_CLOSE,
                'freeze_lifted': False}
    if listing is None:
        read = listing_key_held(store, default)
        if 'pk' not in read:
            return read
        listing = read
    checked = last_check(held, holder)
    if checked.get('status') != m1.READY:
        status, _reason = _stopped(checked, LAST_CHECK_REFUSED)
        return {'status': status, 'reason': LAST_CHECK_REFUSED, 'stopped_at': STEP_LAST_CHECK,
                'last_check_reason': _why(checked), 'freeze_lifted': False}
    try:
        refusal = store.write_close(default, listing, freeze_holder, holder)
    except (ClientError, BotoCoreError) as error:
        return {'status': m1.ERROR, 'reason': CLOSE_UNANSWERED, 'stopped_at': STEP_CLOSE,
                'error_code': _aws_code(error),
                **_freeze_read_back(store)}
    if refusal is not None:
        return {'status': m1.REFUSED, 'reason': refusal, 'stopped_at': STEP_CLOSE, 'freeze_lifted': False}
    return {'status': m1.READY, 'outcome': WRITES_OPEN, 'freeze_lifted': True}


def listing_key_held(store: Store, default: str) -> dict[str, Any]:
    """Default's listing row's key (its name read, ``store.listing_name``), or the close's stop at ``close``:
    ``default_name_unread`` refused (no name) or the run's error (the read failed), nothing written."""
    try:
        return closer.listing_key(default, store.listing_name(default))
    except ValueError:
        return {'status': m1.REFUSED, 'reason': DEFAULT_NAME_UNREAD, 'stopped_at': STEP_CLOSE, 'freeze_lifted': False}
    except (ClientError, BotoCoreError) as error:   # the read itself failed: nothing written, the run's error, named
        return {'status': m1.ERROR, 'reason': DEFAULT_NAME_UNREAD, 'stopped_at': STEP_CLOSE,
                'error_code': _aws_code(error), 'freeze_lifted': False}


def _aws_code(error: ClientError | BotoCoreError) -> str:
    """An AWS error as the report keeps it: its code (a client error's), else its class name."""
    return m1.s0.error_code(error) if isinstance(error, ClientError) else type(error).__name__


def _freeze_read_back(store: Store) -> dict[str, Any]:
    """After a close with no answer, the freeze row exactly as read back (7.525.00): ``freeze_state`` ``gone`` (writes
    open: ``freeze_lifted`` true), ``standing``, or ``unread`` when that read fails too (nobody knows: never read as
    standing), never raising over the close's own error."""
    try:
        gone = store.freeze_row() is None
    except (ClientError, BotoCoreError):
        return {'freeze_lifted': False, 'freeze_state': FREEZE_UNREAD}
    return {'freeze_lifted': gone, 'freeze_state': FREEZE_GONE if gone else FREEZE_STANDING}


def hold_max_valid(hold_max_seconds: int) -> bool:
    """Whether ``--hold-max`` is a hold the run may take: more than none, at most ``HOLD_MAX_CAP_SECONDS``
    (precondition (d)). The command line refuses any other before any read, and ``hold_until_for`` raises."""
    return 0 < hold_max_seconds <= HOLD_MAX_CAP_SECONDS


def hold_until_for(held_at: str, hold_max_seconds: int) -> str:
    """The hold's end: when it was recorded (``held_at``) plus ``--hold-max`` (``ValueError`` for a hold
    ``hold_max_valid`` refuses)."""
    if not hold_max_valid(hold_max_seconds):
        raise ValueError(HOLD_MAX_TOO_LONG)
    return (datetime.fromisoformat(held_at) + timedelta(seconds=hold_max_seconds)).isoformat()


def resume_step(store: Store, m2_store: m2.Store, *, apply: bool, holder: str, now: Callable[[], datetime],
                opening: Callable[[m2.Store, str, str, str], Mapping[str, Any]]) -> dict[str, Any]:
    """``resume`` (7.533.00, the hold's way forward): a held run's step 7, in a new process under a new hold of the
    lock. Refused, nothing written: no mark (``not_marked``), a mark naming another workspace than the guard's
    default (``mark_not_default``), no freeze row (``not_frozen``) or another's (``freeze_foreign``), a freeze no
    hold recorded (``not_held``: a run that stopped, not held), a hold past its end (``hold_past_max``: the way back
    is M4's rollback), the checkout not the release deployed (``release_not_deployed``: M1's release check read again,
    the hold's deploy changing every function) or a function of the stacks without the projects' switch, or its
    update not finished (``projects_switch_off``, each named: the route split, slice B), or voc-projects' TTL off
    before step 7 began (``projects_ttl_on``, 7.610.00: step 7's routes take a row past its ``ttl`` for an expiry;
    once begun, step 7 is forward-only and the report names it, ``ttl_warning``), each read again under the lock. A
    dry run reports ``would_resume`` and the hold's end. Applied, under the lock: the mark and
    the row read again, then ``opening(held, holder, default, freeze_holder)`` (``migrate_opening.resumed_opening_for``:
    step 7), its freeze holder the held run's (the close's transaction checks that row and this run's live hold).
    Its report is the run's: the opening kept as codes, the freeze as ``lifted`` finds it (never lifted under the
    mark but by the close)."""
    report = m2.Reporter(RESUME, apply, now)
    checked = _resume_checks(store, now)
    if 'status' in checked:
        return report(**checked)
    shown = {key: checked[key] for key in ('workspace_id', 'freeze_holder', HOLD_UNTIL)}
    if checked.get('opening_begun'):
        shown['opening_begun'] = True   # step 7 began in an earlier resume: taken whatever the hold's end
    if not apply:
        return report(m1.READY, outcome=WOULD_RESUME, **shown, **ttl_warned(checked))

    def work() -> dict[str, Any]:
        again = _resume_checks(store, now)   # read again under the lock: an unfreeze, a rollback, the hold's end
        if 'status' in again:
            return report(**again)
        told = {**shown, **ttl_warned(again)}   # the TTL as read under the lock
        report.note(**ttl_warned(again))   # (7.612.00) a fault's record keeps it too (m2._recorded)
        held = held_store(m2_store, holder, store.renew_lock, delta=str(again['freeze_holder']))
        after = opening(held, holder, str(again['workspace_id']), str(again['freeze_holder']))
        kept = _opening_kept(after)
        if after.get('status') != m1.READY:
            status, reason = _stopped(after, OPENING_STOPPED)
            return report(status, reason=reason, **_opening_stop_fields(kept), **told)
        return report(m1.READY, outcome=RESUMED, opening=kept, **told)

    def resumed() -> dict[str, Any]:
        # the hold's alarm deleted only once the freeze is lifted (7.534.00): a lift that failed keeps the row, and
        # its alarm with it
        result = lifted(store, holder, work)
        if result.get('outcome') == RESUMED and result.get('freeze_lifted') is True:
            return {**result, **_alarm_deleted(store, str(result.get('freeze_holder')))}
        return result

    return m2.under_lock(store, holder, report, resumed)


def _resume_checks(store: Store, now: Callable[[], datetime]) -> dict[str, Any]:
    """``resume``'s checks: the refusal (``status`` and ``reason``), or what it resumes (default, the freeze's holder,
    the hold's end)."""
    mark = store.mark_row()
    if mark is None:
        return {'status': m1.REFUSED, 'reason': NOT_MARKED}
    default = mark.get(migration_mark.MIGRATED_TO)
    if not isinstance(default, str) or default != store.default_holder():
        return {'status': m1.REFUSED, 'reason': MARK_NOT_DEFAULT}
    frozen = store.freeze_row()
    if frozen is None:
        return {'status': m1.REFUSED, 'reason': NOT_FROZEN, 'workspace_id': default}
    if not is_m3s(frozen):
        return {'status': m1.REFUSED, 'reason': FREEZE_FOREIGN, 'workspace_id': default}
    held = _hold_checks(frozen, {'workspace_id': default, 'freeze_holder': frozen['holder']}, now)
    return held if 'status' in held else _deploy_checks(store, held)


def _deploy_checks(store: Store, held: dict[str, Any]) -> dict[str, Any]:
    """``_resume_checks``' deploy (the route split, slice B): the hold's deploy of ``-c workspacesNative=true``
    changes every function, so the checkout must be the release again (M1's release check), and writes open only once
    every function of the stacks carries the projects' switch, its update finished, so a projects write naming no
    workspace lands in default's keys. A begun step 7 is held to it too: its writes are the same."""
    shown = {key: held[key] for key in ('workspace_id', 'freeze_holder')}
    release = store.release_differs()
    if release is not None:
        return {'status': m1.REFUSED, 'reason': RELEASE_NOT_DEPLOYED, 'release_detail': release, **shown}
    off = store.projects_switch()
    if off:
        return {'status': m1.REFUSED, 'reason': PROJECTS_SWITCH_OFF, 'switch_off': list(off), **shown}
    # (7.610.00) a hold deploy without -c enableProjectsTtl=true turns the TTL off: refused before step 7 begins; a
    # begun step 7 is forward-only, so it goes on and names it (a refusal there would hold the freeze, writes
    # answering 503, until DynamoDB lets the TTL on again, about an hour after it went off)
    if held.get('opening_begun'):
        return {**held, **ttl_warning(store)}
    ttl = ttl_refusal(store)
    return held if ttl is None else {**ttl, **shown}


def ttl_refusal(store: Store) -> dict[str, Any] | None:
    """(7.610.00) None while voc-projects' TTL is on, on ``ttl`` (M1's ``projects_ttl_check``, read again through
    ``store.projects_ttl``), else the refusal by M1's check's name with what it read: M3's routes take a row past its
    ``ttl`` for an expiry, which holds only while DynamoDB sweeps the table. Only resume before its step 7 refuses by
    it; a begun step 7 and M4's rollback name it instead (``ttl_warning``). Beside the check's sentence
    (``ttl_detail``, the report's only) its code (``ttl_status``, ``ttl_status_code``), which the run's record keeps."""
    description = store.projects_ttl()
    check = m1.projects_ttl_check(description)
    return None if check.passed else {'status': m1.REFUSED, 'reason': PROJECTS_TTL_ON, 'ttl_detail': check.detail,
                                      TTL_STATUS: ttl_status_code(description)}


def ttl_status_code(description: Mapping[str, Any] | None) -> str:
    """(7.610.00) What voc-projects' TTL read as, a code for the run's record (``_code``: never the check's
    sentence): DynamoDB's ``TimeToLiveStatus`` (``DISABLED``, ``DISABLING``, ``ENABLING``), ``ENABLED_elsewhere``
    when on another attribute than ``ttl``, ``no_description`` or ``no_status`` when it named none."""
    if description is None:
        return 'no_description'
    status = description.get('TimeToLiveStatus')
    if not isinstance(status, str) or not status:
        return 'no_status'
    return 'ENABLED_elsewhere' if status == 'ENABLED' else str(_code(status))


def ttl_warned(checked: Mapping[str, Any]) -> dict[str, Any]:
    """The TTL's warning in a run's checks (``ttl_warning``'s keys), for its report; empty when none."""
    return {key: checked[key] for key in (TTL_WARNING, 'ttl_detail', TTL_STATUS) if key in checked}


def ttl_warning(store: Store) -> dict[str, Any]:
    """(7.610.00) Empty while voc-projects' TTL is on, else its warning by the same name (``ttl_warning``:
    ``projects_ttl_on``) with what it read (``ttl_detail``), for a run that must go on: a begun step 7 (forward-only)
    and M4's rollback (the way back, which no ``ttl`` it reads makes unsafe), so a TTL off never closes every way out
    of a freeze. A store that cannot answer (unwired: None) reads as off, and a read that fails (no
    ``dynamodb:DescribeTimeToLive``, throttling) is named too (``ttl_detail``: ``not read: <code>``), never the run's
    error. Redeploy with ``-c enableProjectsTtl=true`` once DynamoDB allows it (docs/multi-workspace.md's runbook)."""
    try:
        refused = ttl_refusal(store)
    except (ClientError, BotoCoreError) as error:
        code = _aws_code(error)
        return {TTL_WARNING: PROJECTS_TTL_ON, 'ttl_detail': f'not read: {code}', TTL_STATUS: _code(f'not_read.{code}')}
    return {} if refused is None else {TTL_WARNING: PROJECTS_TTL_ON,
                                       **{key: refused[key] for key in ('ttl_detail', TTL_STATUS)}}


def _hold_checks(frozen: Mapping[str, Any], shown: dict[str, Any], now: Callable[[], datetime]) -> dict[str, Any]:
    """``_resume_checks``' hold: a begun step 7 taken whatever the hold's end; else a readable end still ahead."""
    until = frozen.get(HOLD_UNTIL)
    if isinstance(frozen.get(OPENING_BEGUN_AT), str):
        # step 7 began (round 1's S-2): forward-only, so it is resumed whatever the hold's end, never stranded
        return {**shown, HOLD_UNTIL: until, 'opening_begun': True}
    if not isinstance(until, str):
        return {'status': m1.REFUSED, 'reason': NOT_HELD, **shown}
    end = migration_freeze.aware_time(until)
    if end is None:   # a naive or malformed end, never compared (round 1's S-3)
        return {'status': m1.REFUSED, 'reason': HOLD_UNREADABLE, **shown}
    if now() > end:
        return {'status': m1.REFUSED, 'reason': HOLD_PAST_MAX, HOLD_UNTIL: until, **shown}
    return {**shown, HOLD_UNTIL: until}


def unfreeze_step(store: Store, *, apply: bool, holder: str, now: Callable[[], datetime]) -> dict[str, Any]:
    """The unfreeze's report (the module docstring's order)."""
    report = m2.Reporter(UNFREEZE, apply, now)
    frozen = store.freeze_row()
    if frozen is None:
        return report(m1.READY, outcome=NOT_FROZEN)
    if store.mark_row() is not None:
        return report(m1.REFUSED, reason=MARKED)
    if not is_m3s(frozen):
        return report(m1.REFUSED, reason=FREEZE_FOREIGN)
    shown = {'freeze_holder': frozen['holder'], 'frozen_at': frozen.get('frozen_at')}
    on = store.projects_switch_on()   # lifted with the projects' switch on, nobody's keys would serve (M4's rule)
    if on:
        return report(m1.REFUSED, reason=PROJECTS_SWITCH_ON, switch_on=list(on), **shown)
    if not apply:
        return report(m1.READY, outcome=WOULD_UNFREEZE, **shown)

    def lift() -> dict[str, Any]:
        if store.mark_row() is not None:  # read again under the lock: a mark set meanwhile keeps the freeze
            return report(m1.REFUSED, reason=MARKED, **shown)
        again = store.projects_switch_on()   # and the switch: a deploy may have landed meanwhile
        if again:
            return report(m1.REFUSED, reason=PROJECTS_SWITCH_ON, switch_on=list(again), **shown)
        if not store.delete_freeze(HOLDER_PREFIX):  # the delete's own mark check, or its holder's: named by which
            return report(m1.REFUSED, reason=MARKED if store.mark_row() is not None else FREEZE_FOREIGN, **shown)
        # no hold alarm to delete (7.540.00): unfreeze lifts only before any mark, and a hold is put only after one;
        # the freeze check of the run that left the row goes with it (7.603.00)
        left = {} if store.delete_freeze_check(str(frozen['holder'])) else {'freeze_check_left': True}
        return report(m1.READY, outcome=UNFROZEN, **shown, **left)

    return m2.under_lock(store, holder, report, lift)


# ── boto3 ────────────────────────────────────────────────────────────────────

def read_freeze_row(workspaces: Any) -> dict[str, Any] | None:
    return workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True).get('Item')


def read_workspace_name(workspaces: Any, ws: str) -> str | None:
    """A workspace's name from its ``META`` (strongly consistent, the name only: M2's ``workspace_text``), or None."""
    return m2.workspace_text(workspaces, ws, 'name')


def set_freeze_attributes(workspaces: Any, freeze_holder: str, values: Mapping[str, str]) -> bool:
    """``values`` (the hold's end and start, or step 7's start) set on the freeze row in one update, only while its
    holder is ``freeze_holder``: False when not."""
    names = {f'#a{n}': name for n, name in enumerate(values)}
    return update_unless_condition_fails(
        workspaces, Key=dict(FREEZE_KEY), UpdateExpression='SET ' + ', '.join(f'{key} = :v{key[2:]}' for key in names),
        ConditionExpression='#holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},
        ExpressionAttributeValues={**{f':v{n}': value for n, value in enumerate(values.values())},
                                   ':holder': freeze_holder})


def read_mark_row(workspaces: Any) -> dict[str, Any] | None:
    return workspaces.get_item(Key=dict(MARK_KEY), ConsistentRead=True).get('Item')


def put_freeze_row(workspaces: Any, row: Mapping[str, Any]) -> bool:
    """Put the row only if absent: False when one is there (another run's freeze, never overwritten)."""
    try:
        workspaces.put_item(Item=dict(row), ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def delete_freeze_row(workspaces: Any, holder_prefix: str) -> bool:
    """Delete the row only while it is there, its holder starts with ``holder_prefix`` and no mark exists: False
    otherwise. One transaction with a check that the mark is absent (M3-4 part 2, round 1's S-1): the read of the mark
    before it (``_lift``) cannot see a mark whose transaction is still landing, so the delete and the mark exclude each
    other where they are stored, and a freeze is never lifted under a mark."""
    try:
        workspaces.meta.client.transact_write_items(TransactItems=[
            {'Delete': {'TableName': workspaces.name, 'Key': dict(FREEZE_KEY),
                        'ConditionExpression': 'attribute_exists(pk) AND begins_with(#holder, :prefix)',
                        'ExpressionAttributeNames': {'#holder': 'holder'},
                        'ExpressionAttributeValues': {':prefix': holder_prefix}}},
            {'ConditionCheck': {'TableName': workspaces.name, 'Key': dict(MARK_KEY),
                                'ConditionExpression': 'attribute_not_exists(pk)'}}])
    except ClientError as error:
        if cancelled_by_condition(error):
            return False
        raise
    return True


def longest_function_timeout(lambda_client: Any, resources: Iterable[Mapping[str, Any]]) -> int | None:
    """The longest ``Timeout`` of the stacks' functions, in seconds; None when the stacks hold none."""
    timeouts = [int(lambda_client.get_function_configuration(FunctionName=str(resource['PhysicalResourceId']))
                    .get('Timeout') or 0)
                for resource in resources if resource.get('ResourceType') == 'AWS::Lambda::Function']
    return max(timeouts) if timeouts else None


def release_differs(lambda_client: Any, resources: Iterable[Mapping[str, Any]], *,
                    checkout: Callable[[], tuple[str, bool]], version: Callable[[], str]) -> str | None:
    """M1's release check read again (the route split, slice B): None when the checkout is clean and every function
    carrying ``APP_VERSION`` carries its version; else the check's detail. A failed read of the functions is a
    refusal, never a pass; a checkout that cannot be read (its commit or its release) raises, as M1's own check does,
    and the resume stops before step 7."""
    try:
        deployed = m1.deployed_versions(lambda_client, resources)
    except (ClientError, BotoCoreError) as error:
        return f'the functions could not be read: {type(error).__name__}'
    check = m1.release_check(version(), checkout()[1], deployed)
    return None if check.passed else check.detail


def store_for(aws: Any, deployment: m1.Deployment, now: Callable[[], datetime] = m1.utc_now) -> Store:
    dynamodb = aws.resource('dynamodb')
    workspaces = dynamodb.Table(deployment.tables['workspaces'])
    aggregates = dynamodb.Table(deployment.family_tables['voc-aggregates'])
    lock = m2.lock_wiring(aggregates, now)
    alarm = _hold_alarm_wiring(aws, deployment)
    check = FreezeCheckWiring(alarm.found, now)
    return Store(
        default_holder=lambda: m1.slug_holder(workspaces, m2.DEFAULT_WORKSPACE_SLUG),
        meta=lambda ws: m1.workspace_meta(workspaces, ws),
        operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
        record_run=lambda holder, report: m2.record_run(aggregates, holder, report, m1.checkout_version(),
                                                        now().isoformat(), RUN_FIELDS),
        freeze_row=lambda: read_freeze_row(workspaces), mark_row=lambda: read_mark_row(workspaces),
        put_freeze=lambda row: put_freeze_row(workspaces, row),
        delete_freeze=lambda prefix: delete_freeze_row(workspaces, prefix),
        longest_timeout=lambda: longest_function_timeout(aws.client('lambda'), deployment.resources),
        release=m1.checkout_version,
        still_held=lambda holder: migration_lock.holder(aggregates, now()) == holder,
        take_lock=lock.take, release_lock=lock.release,
        # 7.603.00 (j): each renewal pushes the freeze check forward (a push that fails reads as a lost hold)
        renew_lock=renewing(lock.renew, check.push),
        write_mark=lambda row, freeze_holder: mark_writer.write_mark(
            workspaces.meta.client.transact_write_items,
            mark_writer.mark_items(row, workspaces_table=workspaces.name, aggregates_table=aggregates.name,
                                   freeze_holder=freeze_holder, holder=str(row['holder']), now=now()),
            str(row['holder'])),
        write_close=lambda default, listing, freeze_holder, holder: closer.write_close(
            workspaces.meta.client.transact_write_items,
            closer.close_items(default, dict(listing), workspaces_table=workspaces.name,
                               aggregates_table=aggregates.name, freeze_holder=freeze_holder, holder=holder,
                               now=now()),
            holder),
        listing_name=lambda ws: read_workspace_name(workspaces, ws),
        record_hold=lambda freeze_holder, until, at: set_freeze_attributes(
            workspaces, freeze_holder, {HOLD_UNTIL: until, HELD_AT: at}),
        mark_opening_begun=lambda freeze_holder, at: set_freeze_attributes(workspaces, freeze_holder,
                                                                           {OPENING_BEGUN_AT: at}),
        schedule_hold=alarm.schedule, delete_hold_schedule=alarm.delete,
        schedule_freeze_check=check.schedule, delete_freeze_check=check.delete,
        release_differs=lambda: release_differs(aws.client('lambda'), deployment.resources,
                                                checkout=m1.checkout_commit, version=m1.checkout_version),
        projects_switch=lambda: switch.switch_off(switch.function_switches(aws.client('lambda'),
                                                                           deployment.resources)),
        projects_switch_on=lambda: switch.switch_on(switch.function_switches(aws.client('lambda'),
                                                                             deployment.resources)),
        projects_ttl=projects_ttl_reader(aws, deployment))


def projects_ttl_reader(aws: Any, deployment: Any) -> Callable[[], Mapping[str, Any] | None]:
    """(7.610.00) ``Store.projects_ttl``: the deployment's voc-projects' TTL, read as M1 reads it, when asked (only
    resume and the rollback ask)."""
    return lambda: m1.read_projects_ttl(aws.resource('dynamodb').meta.client, deployment.tables['projects'])


@dataclass(frozen=True)
class HoldAlarmWiring:
    """The store's two alarm callables (``Store.schedule_hold``, ``Store.delete_hold_schedule``)."""

    schedule: Callable[[str, str], bool]
    delete: Callable[[str], bool]
    #: The deployment's alarm, found on first use (None: it has none); an AWS error finding it raises.
    found: Callable[[], hold_alarm.HoldAlarm | None]


def _hold_alarm_wiring(aws: Any, deployment: m1.Deployment) -> HoldAlarmWiring:
    """``schedule_hold`` and ``delete_hold_schedule`` over the deployment's hold alarm, found on first use (no AWS
    call before it); a deployment without it puts nothing (``hold_alarm_not_set``) and has nothing to delete."""
    found: list[hold_alarm.HoldAlarm | None] = []

    def alarm() -> hold_alarm.HoldAlarm | None:
        """The deployment's alarm (None: it has none); an AWS error finding it raises, for its caller to answer."""
        if not found:
            found.append(hold_alarm.alarm_for(aws, deployment.resources))
        return found[0]

    def schedule(freeze_holder: str, until: str) -> bool:
        try:
            wired = alarm()
        except (ClientError, BotoCoreError):
            return False   # not put: the held run stops hold_alarm_not_set
        return wired is not None and wired.put(freeze_holder, until)

    def delete(freeze_holder: str) -> bool:
        try:
            wired = alarm()
        except (ClientError, BotoCoreError):
            return False   # left: said in the report, never raised over the step's own outcome
        return wired is None or wired.delete(freeze_holder)

    return HoldAlarmWiring(schedule, delete, alarm)


@dataclass
class FreezeCheckWiring:
    """(7.603.00, precondition (j)) The freeze check's schedule for this process's one freeze: put (``schedule``),
    pushed forward from the renewals (``push``) once it is due within ``FREEZE_CHECK_PUSH_WITHIN``, and deleted."""

    found: Callable[[], hold_alarm.HoldAlarm | None]
    now: Callable[[], datetime]
    armed: str | None = None
    due: datetime | None = None

    def schedule(self, freeze_holder: str) -> bool:
        """The check put (again) ``FREEZE_CHECK_AFTER`` from now and armed: False when not (no alarm here, or an AWS
        error)."""
        due = self.now() + hold_alarm.FREEZE_CHECK_AFTER
        try:
            wired = self.found()
        except (ClientError, BotoCoreError):
            return False
        if wired is None or not wired.put_freeze_check(freeze_holder, due.isoformat()):
            return False   # no alarm on this deployment (built before 7.534.00), or an AWS error
        self.armed, self.due = freeze_holder, due
        return True

    def push(self) -> bool:
        """True when nothing is armed or the check is not due soon; else the push's own answer, except that a push that
        fails while the check standing is still due past the lock's staleness is tried again on the next renewal (a
        scheduler error is not a lost hold; it stops the run only once the check would fire while the lock reads
        live)."""
        if self.armed is None or self.due is None or self.due - self.now() > hold_alarm.FREEZE_CHECK_PUSH_WITHIN:
            return True
        if self.schedule(self.armed):
            return True
        print('the freeze check could not be pushed forward: tried again on the next renewal', file=sys.stderr)
        return self.due - self.now() > migration_lock.STALE_AFTER

    def delete(self, freeze_holder: str) -> bool:
        try:
            wired = self.found()
        except (ClientError, BotoCoreError):
            return False
        gone = wired is None or wired.delete_freeze_check(freeze_holder)
        if gone and self.armed == freeze_holder:
            self.armed, self.due = None, None
        return gone


def renewing(renew: Callable[[str], bool], push: Callable[[], bool]) -> Callable[[str], bool]:
    """(7.603.00) The store's ``renew_lock``: the lock renewed, then the freeze check pushed (``FreezeCheckWiring``);
    False when either fails (a hold lost, or no switch left behind the run: it stops either way)."""
    return lambda holder: renew(holder) and push()




#: The report's file name, before its step and time (M2's ``report_path`` builds it).
REPORT_NAME: Final = 'migrate-cutover-m3'


def cli_step(step: str, store: Store, dry_run: Callable[[str | None], Mapping[str, Any]], *, apply: bool, holder: str,
             now: Callable[[], datetime]) -> dict[str, Any]:
    """The command line's run of a step: ``freeze --apply`` refused (``FREEZE_RUNS_WITH_THE_CUT_OVER``, nothing
    written) until the cut-over runs as one process; the freeze's dry run and ``unfreeze`` as their steps."""
    if step == FREEZE and apply:
        return freeze_apply_refused(now)
    if step == FREEZE:
        return freeze_step(store, dry_run, apply=False, holder=holder, now=now)
    return unfreeze_step(store, apply=apply, holder=holder, now=now)


# ``run --apply``'s preconditions (the refusal ``runs_after_m3_2``, lifted at 7.603.00) are held at run time, per
# deployment: M1's dry run (the freeze's opening) refuses anything but ready before any lock: its release check
# holds every function to the checkout's release (M3-2's 503s and (e4)'s route split, 7.551.00, deployed), with
# voc-projects' TTL on (7.552.00's flag; M1's ``projects_ttl_on`` since 7.610.00, a check beside the release check)
# and the flip's backfill preflight (7.558.00); the projects' switch must be off. ``resume`` reads the TTL again
# before it opens writes, in its dry checks and again under the lock: off, it refuses (``ttl_refusal``) before step 7
# begins and only names it (``ttl_warning``) once step 7 has begun; M4's rollback names it before its undo and goes on
# (never at its lift or on its tail), so a TTL off never closes every way out of a freeze.
# ``resume --apply`` reads the release check again and needs the switch on every function (``_deploy_checks``).
#: ``run --apply`` and ``resume --apply`` with no region for the session: refused before any read, by name (the stacks' read
#: would fail on it too; the counters' aggregator reads it at import).
REGION_UNKNOWN: Final = 'region_unknown'
#: The command line's refusal of ``run --apply`` without ``--hold`` (the route split, slice B): the projects' switch is
#: deployed during the hold (``-c workspacesNative=true``), so a run that would open writes at once never runs.
RUN_APPLY_NEEDS_HOLD: Final = 'run_apply_needs_hold'
#: resume's refusals of the hold's deploy (``_deploy_checks``), and their unwired stores' answers.
RELEASE_NOT_DEPLOYED: Final = 'release_not_deployed'
PROJECTS_SWITCH_OFF: Final = 'projects_switch_off'
#: (7.610.00) resume's refusal before its step 7 while voc-projects' TTL is off: M1's check's own name; a begun
#: step 7 and M4's rollback report it under ``TTL_WARNING`` and go on.
PROJECTS_TTL_ON: Final = 'projects_ttl_on'
#: (7.610.00) The report's key naming a TTL off that did not stop the run (``ttl_warning``).
TTL_WARNING: Final = 'ttl_warning'
#: (7.610.00) The report's and the run record's code for what the TTL read as (``ttl_status_code``).
TTL_STATUS: Final = 'ttl_status'
#: The freeze lifted (``unfreeze``, M4's rollback) only with no function carrying the projects' switch.
PROJECTS_SWITCH_ON: Final = 'projects_switch_on'
#: ``_lift``'s answer when a function carries the switch at the run's end (deployed during it): the row kept.
KEPT_SWITCH_ON: Final = 'kept_projects_switch_on'
RELEASE_NOT_WIRED: Final = 'the release check is not wired'
SWITCH_NOT_WIRED: Final = "(the projects' switch check is not wired)"


# (7.598.00) What the CHANGELOG's Upgrade notes of the release that lifts ``run --apply`` (removes
# ``RUNS_AFTER_M3_2``'s refusal) must name, each by every one of its phrases, matched literally and case-insensitive:
# question 13 (the owner, 2026-12-10 23:23, "1. accept"): after the move a deployment token routed into default loses
# the agents tools (api/mcp_global_handler.py ``NOT_OFFERED_TO_A_WORKSPACE_TOKEN``).
# lambda/shared/test/test_run_apply_lift_notes.py holds the lifting release to it.
LIFT_UPGRADE_NOTES: Final = (('question 13', ('question 13', 'token', 'agents tools')),)
_RELEASE_HEADING: Final = re.compile(r'^## \[(\d+\.\d+\.\d+)\][^\n]*$', re.MULTILINE)
_SECTION_HEADING: Final = re.compile(r'^### ', re.MULTILINE)


def lift_notes_missing(changelog: str,
                       notes: tuple[tuple[str, tuple[str, ...]], ...] = LIFT_UPGRADE_NOTES) -> list[str]:
    """Of ``notes``, each one that no "### Upgrade notes" of ``changelog`` names, all its phrases in that one
    section, in a release newer than the one that brought this check: the numbered sections above the oldest one
    naming ``LIFT_UPGRADE_NOTES`` (so a renumber moves the anchor with it, and a release after the lifting one need not
    repeat the note; 7.598.00's entry must keep that name). [Unreleased] never counts; with no section naming the
    check, nothing is newer."""
    parts = _RELEASE_HEADING.split(changelog)
    bodies = parts[2::2]   # newest first: each numbered section's body
    bringing = [index for index, body in enumerate(bodies) if 'LIFT_UPGRADE_NOTES' in body]
    newer = bodies[:bringing[-1]] if bringing else []
    upgrades = [part.lower() for body in newer for part in _SECTION_HEADING.split(body)
                if part.startswith('Upgrade notes')]
    return [name for name, phrases in notes
            if not any(all(phrase.lower() in upgrade for phrase in phrases) for upgrade in upgrades)]


def run_apply_without_hold_refused(now: Callable[[], datetime]) -> dict[str, Any]:
    """``run --apply``'s refusal without ``--hold`` (``RUN_APPLY_NEEDS_HOLD``), before any read."""
    return m2.Reporter(RUN, True, now)(m1.REFUSED, reason=RUN_APPLY_NEEDS_HOLD)


def freeze_apply_refused(now: Callable[[], datetime]) -> dict[str, Any]:
    """``freeze --apply``'s refusal from the command line (``FREEZE_RUNS_WITH_THE_CUT_OVER``), before any read."""
    return m2.Reporter(FREEZE, True, now)(m1.REFUSED, reason=FREEZE_RUNS_WITH_THE_CUT_OVER)


def applied_run(aws: Any, deployment: m1.Deployment, store: Store, m2_store: m2.Store,
                dry_run: Callable[[str | None], Mapping[str, Any]], *, step: str, hold_max: int, max_pages: int | None,
                holder: str, now: Callable[[], datetime]) -> dict[str, Any]:
    """``run --apply --hold`` and ``resume --apply`` on their real steps (7.603.00;
    scripts/workspaces/migration_wiring.py): default's recorded plugins asked first, before any lock (none: refused
    ``plugins_not_recorded``, nothing written; no default: the run's own refusal, nothing else read); the participant
    tokens' cap sized from the table; the opening's steps built with this run's store, holder and clock; then
    ``run_step`` with the verify and the held opening (``held_opening_for``, ``hold_max`` its hold's cap), or
    ``resume_step`` with the resumed one."""
    # beside this module; each imports this one, so they are read here, not at import (run as a script, they load
    # their own copy of this module: nothing compares a class or catches an exception across the two)
    import migrate_opening as opening
    import migration_wiring as wiring

    default = store.default_holder()
    if not isinstance(default, str):   # refused at once: a run handed no opening never reaches a mark
        return m2.Reporter(step, True, now)(m1.REFUSED, reason=m2.NO_DEFAULT if step == RUN else MARK_NOT_DEFAULT)
    aggregates = aws.resource('dynamodb').Table(deployment.family_tables['voc-aggregates'])
    try:
        plugins = wiring.enabled_plugins(aggregates, default)
    except wiring.routes.RouteStopped as stopped:   # (7.610.00: the run records' page cap, by its own name)
        return m2.Reporter(step, True, now)(m1.REFUSED, reason=stopped.reason, workspace_id=default)
    if plugins is None:
        return m2.Reporter(step, True, now)(m1.REFUSED, reason=opening.PLUGINS_NOT_RECORDED, workspace_id=default)
    floor = max_pages or wiring.routes.MAX_PAGES
    scan = wiring.scan_pages(*wiring.participants_size(aws, deployment.family_tables['voc-participants']), floor=floor)
    steps = wiring.opening_steps_for(aws, deployment, holder=holder, now=now, max_pages=floor, scan=scan, store=store)
    if step == RESUME:
        return resume_step(store, m2_store, apply=True, holder=holder, now=now,
                           opening=opening.resumed_opening_for(steps))
    return run_step(store, m2_store, dry_run, apply=True, holder=holder, now=now, verify=wiring.verify_for(now),
                    opening=opening.held_opening_for(steps, hold_max_seconds=hold_max))


def capped_options(options: argparse.Namespace, own: str | None) -> argparse.Namespace:
    """M1's options for one of its runs: under the freeze (``own`` set), its drain (``--wait``) capped at
    ``UNDER_FREEZE_MAX_WAIT``; before any lock, as given."""
    if own is None:
        return options
    return argparse.Namespace(**{**vars(options), 'wait': min(options.wait, UNDER_FREEZE_MAX_WAIT)})


def held_dry_run(answer: Mapping[str, Any], *, hold: bool, hold_max_seconds: int) -> dict[str, Any]:
    """``run``'s dry run, saying the hold it would take with ``--hold`` (7.540.00): ``hold`` and
    ``hold_max_seconds`` beside the run's own answer."""
    return {**answer, 'hold': True, 'hold_max_seconds': hold_max_seconds} if hold else dict(answer)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    return _hold_options(m2.step_arguments("The migration's cut-over into default, one step a run.",
                                           (FREEZE, UNFREEZE, RUN, RESUME), REPORT_NAME)).parse_args(argv)


def _hold_options(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """``run --hold [--hold-max N]`` (7.533.00, step 6)."""
    parser.add_argument('--hold', action='store_true',
                        help="run: end after step 5's routes, the freeze and the mark standing, for resume")
    parser.add_argument('--hold-max', type=int, default=HOLD_MAX_DEFAULT_SECONDS,
                        help=f'run --hold: the hold at most this many seconds (default {HOLD_MAX_DEFAULT_SECONDS}, '
                             f'at most {HOLD_MAX_CAP_SECONDS}: precondition (d))')
    return parser


def refused_before_any_read(options: argparse.Namespace, region: str | None) -> dict[str, Any] | None:
    """The command line's refusals before any read, so no AWS error can stand in their place: ``freeze --apply``; a
    hold the rule refuses (precondition (d)); ``run --apply`` without ``--hold`` (the switch is deployed during the
    hold); ``run`` or ``resume --apply`` with
    no region for the session. None: none applies."""
    if options.step == FREEZE and options.apply:
        return freeze_apply_refused(m1.utc_now)
    if options.step == RUN and options.hold and not hold_max_valid(options.hold_max):
        return m2.Reporter(options.step, options.apply, m1.utc_now)(m1.REFUSED, reason=HOLD_MAX_TOO_LONG)
    if options.step == RUN and options.apply and not options.hold:
        return run_apply_without_hold_refused(m1.utc_now)
    if options.step in (RUN, RESUME) and options.apply and not region:
        return m2.Reporter(options.step, True, m1.utc_now)(m1.REFUSED, reason=REGION_UNKNOWN)
    return None


def main(argv: list[str] | None = None) -> int:
    """Run the step on boto3 (M1's wiring), write the report on every outcome, print its outcome (M2's
    ``run_and_report``)."""
    options = parse_args(argv)
    context: dict[str, Any] = {'region': options.region, 'stacks': m1.deployment_stacks(options.prefix)}
    holder = new_holder()

    def dry_run(own: str | None) -> Mapping[str, Any]:  # M1's own session and reads, its lock check given ``own``
        return m1.wired_dry_run(capped_options(options, own), context, own_lock_holder=own)

    def run(aws: Any) -> dict[str, Any]:
        refused = refused_before_any_read(options, aws.region_name)
        if refused is not None:
            return refused
        deployment = m1.read_deployment(aws, options.prefix)
        store = store_for(aws, deployment)
        if options.step in (RUN, RESUME):
            m2_store = m2.store_for(aws, deployment, max_pages=options.max_pages, prefix=options.prefix)
            if options.apply:   # the real steps; M1's dry run refuses anything but ready before any lock
                return applied_run(aws, deployment, store, m2_store, dry_run, step=options.step,
                                   hold_max=options.hold_max, max_pages=options.max_pages, holder=holder,
                                   now=m1.utc_now)
            if options.step == RESUME:   # a dry run: what it would resume (the apply ran above)
                return resume_step(store, m2_store, apply=False, holder=holder, now=m1.utc_now,
                                   opening=lambda *_args: {'status': m1.REFUSED})
            return held_dry_run(run_step(store, m2_store, dry_run, apply=False, holder=holder, now=m1.utc_now),
                                hold=options.hold, hold_max_seconds=options.hold_max)
        return cli_step(options.step, store, dry_run, apply=options.apply, holder=holder, now=m1.utc_now)

    return m2.run_and_report(options, context, run, REPORT_NAME)


if __name__ == '__main__':
    sys.exit(main())

"""3h-M3, the cut-over (docs/multi-workspace.md, "The cut-over mark"): its steps, run by an operator. Built: the
freeze (step 1: M3-1, ``freeze_opening`` and ``freeze_held``) and ``unfreeze``, the freeze's lift before any mark; and
the cut-over's one process, ``run`` (M3-3, part 1: ``run_step``, the freeze, the delta and the counts' check under one hold,
``held_store``, on 3h-M3-3b's delta pass, which puts a changed item again over the migration's own copy). The rest of
M3-3b (the tombstones and deletes, the ``If-Match`` puts, the full verify), the mark and the routes (M3-4), and the
hold and the opening of writes (M3-5) come in their own slices.

**The cut-over runs as one process, under one hold of the migration lock, from the freeze to the opening of writes**
(the lock's own design, shared/migration_lock.py: "M3 from its freeze to its last step before writes open"). The
erasure and the retention window's own run never read the freeze row: they take the lock, so the lock stays held
(renewed) for as long as the row stands, and only a live process can hold it (it goes stale an hour after its last
renewal). The scheduled jobs' skips read the row, and that is what defers the retention window's scheduled run.
So every applied freeze, alone or in ``run``, lifts its row before it releases the lock (``lifted``), and the command
line refuses ``freeze --apply`` and ``run --apply`` until the deployment's writes answer 503 under the row (M3-2):
without them a freeze stops the scheduled jobs only, and M1's check under it reads queues and running work, not
request writes. The dry runs (``freeze``, ``run``) and ``unfreeze`` run now. The freeze's engine:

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
once M3-4 and M3-5 exist the row stays, under that same hold, until default's writes open. A freeze row left by an
earlier run that stopped before its lift (a killed process) is M3's own and is resumed (``resumed``), or lifted
(``unfreeze``). While the row stands, the retention window's scheduled run waits too (the jobs' skip reads the row;
it is deferred, the design's step 7: "a retention run the freeze deferred runs now"), which is why no row outlives
a run that kept its hold (one whose hold went stale, or whose lift failed, leaves it, said as ``freeze_lifted:
false``, for the run that resumes it or for ``unfreeze``).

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
the lock released. A complete run is ``delta_unchanged``: **not yet the design's verify** (step 3: every count and
digest compared with M2's own records, which also finds an item deleted since M2), which is M3-3b's with the re-copy.

Usage (from voc-datalake/, a clean checkout of the deployed release; no ``--apply`` of ``freeze`` or ``run`` yet):
    .venv/bin/python scripts/workspaces/migrate_cutover.py {freeze,unfreeze,run} [--apply]
        [--prefix PREFIX] [--region REGION] [--report PATH]
        [--wait SECONDS]  (M1's drain of the queues and running work, as M1's own flag; not the freeze's wait)
        [--max-pages N]   (M1's page cap, as M1's own flag)
"""
from __future__ import annotations

import argparse
import secrets
import sys
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migrate_copy and migrate_default, beside this script

import migrate_copy as m2  # this folder: M2's steps (own_default, the lock's run wrapper, the run record)
from botocore.exceptions import BotoCoreError, ClientError

from shared import migration_lock, migration_mark
from shared.aws import is_conditional_check_failure
from shared.migration_freeze import FREEZE_KEY

m1 = m2.m1  # scripts/workspaces/migrate_default.py, as M2 loaded it

FREEZE: Final = 'freeze'
UNFREEZE: Final = 'unfreeze'
#: M3's lock holders: the migration's prefix (M1 and the erasure read it as "a migration step") and ``m3-``.
HOLDER_PREFIX: Final = f'{migration_lock.MIGRATION_HOLDER_PREFIX}m3-'
#: A reader's cache of the freeze row, in seconds (docs/multi-workspace.md, "The cut-over mark", step 1).
CACHE_SECONDS: Final = 30
#: The wait is slept in parts of at most this, the lock renewed after each (it goes stale an hour after its last).
RENEW_SECONDS: Final = 300
#: M1's drain under the freeze (its ``--wait``) is capped at this, well under the lock's hour: nothing renews the
#: lock while M1 samples, and a lock gone stale would read as free there.
UNDER_FREEZE_MAX_WAIT: Final = 1800
#: The command line's refusal of ``freeze --apply`` until the cut-over runs as one process (the module docstring).
FREEZE_RUNS_WITH_THE_CUT_OVER: Final = 'freeze_runs_with_the_cut_over'
#: The mark M3-4 writes in voc-workspaces (``migrated_to``; shared/migration_mark.py, the one key every reader
#: shares); read here so a freeze never starts, and an unfreeze never lifts, once the deployment has moved.
MARK_KEY: Final = migration_mark.MARK_KEY

FROZEN: Final = 'frozen'
WOULD_FREEZE: Final = 'would_freeze'
UNFROZEN: Final = 'unfrozen'
WOULD_UNFREEZE: Final = 'would_unfreeze'
NOT_FROZEN: Final = 'not_frozen'
MARKED: Final = 'marked'
FREEZE_FOREIGN: Final = 'freeze_foreign'
TIMEOUT_UNKNOWN: Final = 'timeout_unknown'
LOCK_LOST: Final = 'lock_lost'
REFUSED_UNDER_FREEZE: Final = 'refused_under_freeze'

#: The report's fields an applied run's record keeps (``RUN_FIELDS``): what the step did, never a person's data.
RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'freeze_holder',
                     'frozen_at', 'wait_seconds', 'resumed', 'under_freeze', 'operator', 'freeze_lifted',
                     'delta_steps', 'delta_step', 'delta_reason', 'delta_status', 'changed')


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


def new_holder() -> str:
    """This run's lock holder: M3's prefix and a random id, so two runs never share one."""
    return HOLDER_PREFIX + secrets.token_hex(6)


def is_m3s(row: Mapping[str, Any] | None) -> bool:
    return row is not None and str(row.get('holder') or '').startswith(HOLDER_PREFIX)


def freeze_row_for(holder: str, at: datetime, *, release: str, operator: str) -> dict[str, Any]:
    """The freeze row: its key (its presence is the freeze for every reader), who holds it, when, from which release,
    and who ran it (an account and a role, S0's form)."""
    return {**FREEZE_KEY, 'holder': holder, 'frozen_at': at.isoformat(), 'release': release, 'operator': operator}


def _wait_frozen(store: Store, holder: str, seconds: int) -> bool:
    """Sleep ``seconds`` in parts of at most ``RENEW_SECONDS``, renewing the lock after each: False when a renewal
    finds the hold lost."""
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


def lifted(store: Store, holder: str, work: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """``work``'s report, the freeze row lifted after it whatever it found (M3's own row only, ``delete_freeze``),
    while ``holder`` still holds the lock and before that hold is released: a freeze row never outlives the lock that
    keeps the erasure and the retention window out (they take the lock and never read the row), and a run that lost
    its hold never lifts the row another run resumed."""
    try:
        result = work()
    finally:
        # Lifted whatever the work found, but only while this run still holds the lock: a run whose hold went stale
        # may have been followed by another that resumed the row (the same row, its first holder kept) and relies on
        # it, so a lost hold leaves the row for that run or for unfreeze. A lift that fails or is left (False, or an
        # AWS fault) is said, never raised over the work's own fault.
        lifted_now = _lift(store, holder)
    return {**result, 'freeze_lifted': lifted_now}


def _lift(store: Store, holder: str) -> bool:
    try:
        if not store.still_held(holder):
            print('the migration lock is no longer this run\'s: the freeze row is left for the run that holds it, '
                  'or for unfreeze', file=sys.stderr)
            return False
        return store.delete_freeze(HOLDER_PREFIX)
    except (ClientError, BotoCoreError) as error:
        print(f'the freeze row could not be lifted ({m1.s0.error_code(error)}): lift it with unfreeze',
              file=sys.stderr)
        return False
    except Exception as error:  # noqa: BLE001 -- in lifted's finally: any fault here would replace the work's own
        print(f'the freeze row could not be lifted ({type(error).__name__}): lift it with unfreeze', file=sys.stderr)
        return False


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
    frozen = store.freeze_row()
    if frozen is not None and not is_m3s(frozen):
        return report(m1.REFUSED, reason=FREEZE_FOREIGN, **shown)
    shown = {**shown, 'resumed': frozen is not None}
    if frozen is None:
        row = freeze_row_for(holder, now(), release=store.release(), operator=store.operator())
        if not store.put_freeze(row):
            return report(m1.REFUSED, reason=FREEZE_FOREIGN, **shown)
        frozen = row
    held = {**shown, 'freeze_holder': frozen['holder'], 'frozen_at': frozen.get('frozen_at')}
    if not _wait_frozen(store, holder, wait):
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
    ``members`` adds the accounts added to the groups since M2's pass."""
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


def _delta(m2_store: m2.Store, steps: Mapping[str, Callable[..., dict[str, Any]]], dry_run: Callable[[], Any],
           holder: str, now: Callable[[], datetime]) -> tuple[dict[str, Any] | None, dict[str, list[str]]]:
    """Each delta step, inside the hold (``m2_store`` is ``held_store``'s), rerun while it says ``more_pages``: the
    first refusal or error (the step, its reason) or None, and each step's families that changed since M2."""
    changed: dict[str, list[str]] = {}
    for name, step in steps.items():
        for _ in range(MAX_STEP_RUNS):
            done = step(m2_store, dry_run, apply=True, holder=holder, now=now)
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
             steps: Mapping[str, Callable[..., dict[str, Any]]] | None = None) -> dict[str, Any]:
    """The cut-over's one process, so far (M3-3): ``freeze_opening``; then, applied, one take of the lock as
    ``holder``, kept, renewed, until the run's end: ``freeze_held``, the delta (each M2 step after create-default in
    M2's order but the objects walk just before feedback and delta-gone last, inside the hold: ``held_store``; M1 asked once, under the
    freeze, with this run's own holder, and every step and rerun given that one answer: ``answered_once``; a step's
    refusal ends it, ``delta_refused``, its step and reason named; a step whose own record failed, ``step_not_recorded``),
    the counts' check (a row object removed since M2, ``CHANGED_COUNTS``: ``delta_changed``, named). Until the mark exists (M3-4), every run ends the same way, whatever it found: the
    freeze lifted (``delete_freeze``, M3's own row only), the run recorded, then the lock released, so no freeze row
    outlives the hold. A complete run is ``delta_unchanged`` (not yet the design's full verify: the module docstring)."""
    runs = {name: m2.STEP_RUNS[name] for name in delta_steps()} if steps is None else dict(steps)
    report = m2.Reporter(RUN, apply, now)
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
        stopped, changed = _delta(held, runs, lambda: under_freeze(holder), holder, now)
        shown = {key: frozen[key] for key in ('workspace_id', 'wait_seconds', 'resumed', 'freeze_holder',
                                                'frozen_at', 'under_freeze') if key in frozen}
        if stopped is not None:  # an AWS error in a step is the run's own error (exit 2), a refusal its refusal
            errored = stopped['delta_status'] == m1.ERROR
            status, reason = (m1.ERROR, DELTA_ERROR) if errored else (m1.REFUSED, DELTA_REFUSED)
            return report(status, reason=reason, **stopped, **({'changed': changed} if changed else {}), **shown)
        if changed:
            return report(m1.REFUSED, reason=DELTA_CHANGED, changed=changed, **shown)
        return report(m1.READY, outcome=DELTA_UNCHANGED, delta_steps=list(runs), **shown)

    return m2.under_lock(store, holder, report, lambda: lifted(store, holder, work))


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
    if not apply:
        return report(m1.READY, outcome=WOULD_UNFREEZE, **shown)

    def lift() -> dict[str, Any]:
        if store.mark_row() is not None:  # read again under the lock: a mark set meanwhile keeps the freeze
            return report(m1.REFUSED, reason=MARKED, **shown)
        if not store.delete_freeze(HOLDER_PREFIX):
            return report(m1.REFUSED, reason=FREEZE_FOREIGN, **shown)
        return report(m1.READY, outcome=UNFROZEN, **shown)

    return m2.under_lock(store, holder, report, lift)


# ── boto3 ────────────────────────────────────────────────────────────────────

def read_freeze_row(workspaces: Any) -> dict[str, Any] | None:
    return workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True).get('Item')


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
    """Delete the row only while it is there and its holder starts with ``holder_prefix``: False otherwise."""
    try:
        workspaces.delete_item(Key=dict(FREEZE_KEY),
                               ConditionExpression='attribute_exists(pk) AND begins_with(#holder, :prefix)',
                               ExpressionAttributeNames={'#holder': 'holder'},
                               ExpressionAttributeValues={':prefix': holder_prefix})
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def longest_function_timeout(lambda_client: Any, resources: Iterable[Mapping[str, Any]]) -> int | None:
    """The longest ``Timeout`` of the stacks' functions, in seconds; None when the stacks hold none."""
    timeouts = [int(lambda_client.get_function_configuration(FunctionName=str(resource['PhysicalResourceId']))
                    .get('Timeout') or 0)
                for resource in resources if resource.get('ResourceType') == 'AWS::Lambda::Function']
    return max(timeouts) if timeouts else None


def store_for(aws: Any, deployment: m1.Deployment, now: Callable[[], datetime] = m1.utc_now) -> Store:
    dynamodb = aws.resource('dynamodb')
    workspaces = dynamodb.Table(deployment.tables['workspaces'])
    aggregates = dynamodb.Table(deployment.family_tables['voc-aggregates'])
    lock = m2.lock_wiring(aggregates, now)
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
        take_lock=lock.take, release_lock=lock.release, renew_lock=lock.renew)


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


#: The command line's refusal of ``run --apply`` until the deployment's writes answer 503 under the freeze (M3-2):
#: without them the delta and the counts' check read a deployment still taking writes.
RUNS_AFTER_M3_2: Final = 'runs_after_m3_2'


def run_apply_refused(now: Callable[[], datetime]) -> dict[str, Any]:
    """``run --apply``'s refusal from the command line (``RUNS_AFTER_M3_2``), before any read."""
    return m2.Reporter(RUN, True, now)(m1.REFUSED, reason=RUNS_AFTER_M3_2)


def freeze_apply_refused(now: Callable[[], datetime]) -> dict[str, Any]:
    """``freeze --apply``'s refusal from the command line (``FREEZE_RUNS_WITH_THE_CUT_OVER``), before any read."""
    return m2.Reporter(FREEZE, True, now)(m1.REFUSED, reason=FREEZE_RUNS_WITH_THE_CUT_OVER)


def capped_options(options: argparse.Namespace, own: str | None) -> argparse.Namespace:
    """M1's options for one of its runs: under the freeze (``own`` set), its drain (``--wait``) capped at
    ``UNDER_FREEZE_MAX_WAIT``; before any lock, as given."""
    if own is None:
        return options
    return argparse.Namespace(**{**vars(options), 'wait': min(options.wait, UNDER_FREEZE_MAX_WAIT)})


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    return m2.step_arguments("The migration's cut-over into default, one step a run.", (FREEZE, UNFREEZE, RUN),
                             REPORT_NAME).parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the step on boto3 (M1's wiring), write the report on every outcome, print its outcome (M2's
    ``run_and_report``)."""
    options = parse_args(argv)
    context: dict[str, Any] = {'region': options.region, 'stacks': m1.deployment_stacks(options.prefix)}
    holder = new_holder()

    def dry_run(own: str | None) -> Mapping[str, Any]:  # M1's own session and reads, its lock check given ``own``
        return m1.wired_dry_run(capped_options(options, own), context, own_lock_holder=own)

    def run(aws: Any) -> dict[str, Any]:
        if options.step == FREEZE and options.apply:  # refused before any read: no AWS error can stand in its place
            return freeze_apply_refused(m1.utc_now)
        if options.step == RUN and options.apply:
            return run_apply_refused(m1.utc_now)
        deployment = m1.read_deployment(aws, options.prefix)
        store = store_for(aws, deployment)
        if options.step == RUN:
            m2_store = m2.store_for(aws, deployment, max_pages=options.max_pages, prefix=options.prefix)
            return run_step(store, m2_store, dry_run, apply=False, holder=holder, now=m1.utc_now)
        return cli_step(options.step, store, dry_run, apply=options.apply, holder=holder, now=m1.utc_now)

    return m2.run_and_report(options, context, run, REPORT_NAME)


if __name__ == '__main__':
    sys.exit(main())

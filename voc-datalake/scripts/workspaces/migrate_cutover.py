"""3h-M3, the cut-over (docs/multi-workspace.md, "The cut-over mark"): its steps, run by an operator. Slice M3-1 is
built: the freeze (step 1, ``freeze_step``) and ``unfreeze``, the freeze's lift before any mark. The delta and the
verify (M3-3), the mark and the routes (M3-4), and the hold and the opening of writes (M3-5) come in their own slices.

**The cut-over runs as one process, under one hold of the migration lock, from the freeze to the opening of writes**
(the lock's own design, shared/migration_lock.py: "M3 from its freeze to its last step before writes open"). The
erasure and the retention window never read the freeze row: they take the lock, so the lock must stay held (renewed)
for as long as the row stands, and only a live process can hold it (it goes stale an hour after its last renewal).
So the command line refuses ``freeze --apply`` (``freeze_runs_with_the_cut_over``) until that one process exists
(M3-3 joins the delta and the verify to ``freeze_step``, under the same hold), and until the deployment's writes
answer 503 under the row (M3-2): without them a freeze stops the scheduled jobs only, and M1's check under it reads
queues and running work, not request writes. The freeze's dry run (the opening checks and the wait it would take) and
``unfreeze`` run now. ``freeze_step`` is the engine the cut-over's process calls:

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
   wait, slept in parts of at most ``RENEW_SECONDS``, the lock renewed after each and once more right before M1's
   check (a renewal that finds the hold lost: ``lock_lost``, the freeze kept for the operator). Then M1 again, under
   the freeze, its precondition 7 passing this run's own holder alone (``own_lock_holder``), its drain (``--wait``)
   capped at ``UNDER_FREEZE_MAX_WAIT``, well under the lock's hour: the queues and the dead-letter queues drained,
   quiescence and every precondition checked again; anything but ready refuses (``refused_under_freeze``, its failed
   checks named), the freeze kept. Then the lock's holder read again (M1's scans run after the last renewal and may
   outlast it): not this run's, ``lock_lost``, the freeze kept. Ready: ``frozen``.

``freeze_step`` is ``freeze_opening`` and then ``freeze_held`` under a hold of its own, released when it ends (a
release that fails is said, ``lock_released: false``); the cut-over's one process (M3-3) calls the two itself,
``freeze_held`` inside the hold it keeps through the delta and the verify. The freeze row stays until M3-5 opens
default's writes, or ``unfreeze`` lifts it. A run of ``freeze_step`` on M3's own freeze resumes it (``resumed``): the
wait and the check under the freeze again. While the row stands, the retention window waits too (it is deferred,
the design's step 7: "a retention run the freeze deferred runs now"), so a freeze lasts the cut-over only: one that
does not go on is lifted (``unfreeze``).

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

Usage (from voc-datalake/, a clean checkout of the deployed release; ``freeze`` without ``--apply`` only, for now):
    .venv/bin/python scripts/workspaces/migrate_cutover.py {freeze,unfreeze} [--apply]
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
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migrate_copy and migrate_default, beside this script

import migrate_copy as m2  # this folder: M2's steps (own_default, the lock's run wrapper, the run record)
from botocore.exceptions import ClientError

from shared import migration_lock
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
#: The mark M3-4 writes in voc-workspaces (``migrated_to``); read here only, so a freeze never starts, and an
#: unfreeze never lifts, once the deployment has moved.
MARK_KEY: Final = {'pk': 'MIGRATION#mark', 'sk': 'mark'}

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
                     'frozen_at', 'wait_seconds', 'resumed', 'under_freeze', 'operator')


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
    sleep: Callable[[float], None] = time.sleep
    #: Whether ``holder`` still holds the lock (its live holder read; ``main`` wires shared/migration_lock.py
    #: ``holder``): asked after M1's check under the freeze, whose scans may outlast a renewal.
    still_held: Callable[[str], bool] = lambda _holder: True
    #: The release this checkout is (the freeze row names it).
    release: Callable[[], str] = lambda: ''


def new_holder() -> str:
    """This run's lock holder: M3's prefix and a random id, so two runs never share one."""
    return HOLDER_PREFIX + secrets.token_hex(6)


def own_default(store: Store) -> tuple[str | None, bool]:
    """The slug's holder, and whether it is the migration's own default, still ``migrating`` (M2's rule)."""
    holder = store.default_holder()
    return holder, holder is None or m1.is_migrations_default(store.meta(holder))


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
    return m2.under_lock(store, holder, report,
                         lambda: freeze_held(store, dry_run, report, holder, opened.wait, opened.shown, now))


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
    found, ours = own_default(store)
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
    return m2.step_arguments("The migration's cut-over into default, one step a run.", (FREEZE, UNFREEZE),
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
        store = store_for(aws, m1.read_deployment(aws, options.prefix))
        return cli_step(options.step, store, dry_run, apply=options.apply, holder=holder, now=m1.utc_now)

    return m2.run_and_report(options, context, run, REPORT_NAME)


if __name__ == '__main__':
    sys.exit(main())

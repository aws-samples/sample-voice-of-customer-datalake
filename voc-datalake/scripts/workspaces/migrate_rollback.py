"""3h-M4, the rollback (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): the way back
from a cut-over whose mark stands but whose writes never opened (step 6's hold, or a run that stopped after its mark
before step 7 began), run by an operator under its own hold of the migration lock. The deployment serves its own
data again; default goes back to ``migrating`` with its copy, for another cut-over or a discard.

**The checks** (``rollback_checks``), by the dry run and again under the lock, each refusal named:

1. a mark that names the ``default`` slug guard's workspace (none: ``not_marked``, unless an earlier rollback cleared
   it and stopped before its end: then this run finishes it, ``tail``; another's: ``mark_not_default``), written by M3
   (its ``holder`` M3's prefix, else ``mark_foreign``);
2. M3's own freeze row (none: ``not_frozen``; another's: ``freeze_foreign``);
3. step 7 not begun (``opening_begun``: ``open_writes`` turns agents on and drops the saved links, so from there the
   way is forward only, ``resume``). A hold's end past is no refusal: the rollback is the way back past it.

**Applied**, under the lock (``m2.under_lock``: one take, the run recorded, the lock released whatever happened), each
stop ending it there with the freeze kept (rerun the rollback):

1. the checks again;
2. the comparison (``compare``, injected: M3-3b's per-item digests of default, its members and its serving rows
   against M3's record; anything but ready refuses, ``compare_refused``);
3. step 5's routes undone (scripts/workspaces/migration_unroute.py: tokens, voice sessions, form lookups, review links
   put back with no erased address; checked first, then written);
4. the mark cleared and default put back, in one transaction (``unmark_items``): the mark deleted only while it is
   this one (its ``holder`` and ``migrated_to``), default's ``META`` ``active`` to ``migrating``, conditional on the
   freeze row's holder and this run's live hold;
5. the review links' saved rows dropped (migration_routes.py ``drop_saved_links``: they hold the links' secrets and
   reviewers' addresses);
6. the wait: the longest timeout of the stacks' functions plus twice a reader's cache (the freeze's own wait), the
   lock renewed after each part, so no reader still acts on the mark when writes open (but for the global MCP
   endpoint, which reads the mark without the freeze row and keeps a seen move: recycle it, below);
7. the freeze lifted (``delete_freeze``: M3's own row, no mark left), then the hold's alarm deleted (7.534.00; one an
   AWS error left fires, finds the hold lifted and prints nothing: ``hold_alarm_left``).

A run whose step 4 wrote but which stopped later (a lost hold, an AWS error) left no mark: its rerun (``tail``) takes
steps 5 to 7 alone. The same state is what a cut-over leaves whose mark's write never landed (M3's freeze, no mark,
default ``migrating``): the tail then drops nothing and lifts the freeze, as ``unfreeze`` would (no mark is lost: the
lift's delete refuses under any mark, and a mark landing after it fails its own freeze check). Its report says
``tail``, never which of the two it was: the run records name that. What it leaves: default ``migrating`` with its copy, the deleted projects' marks in its registry
(true, the copy's), its plugin rows (M2's), and the routes' serving records (a later cut-over's routes write them again;
no cleanup runs without a mark). It does not recycle the global MCP endpoint's function: do it after the rollback
(docs/multi-workspace.md, the rollback's hard step; 7.574.00).

**Not yet for a real deployment:** ``--apply`` is refused from the command line (``compare_not_built``) until M3-3b's
comparison lands; the dry run runs now.

Usage (from voc-datalake/, a clean checkout of the deployed release):
    .venv/bin/python scripts/workspaces/migrate_rollback.py rollback [--prefix PREFIX] [--region REGION] [--report PATH]
"""
from __future__ import annotations

import sys
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the cut-over, the mark's writer and the routes, beside it

import migrate_copy as m2
import migrate_cutover as cutover
import migrate_mark as mark_writer
import migration_routes as routes
import migration_unroute as unrouting

from shared import migration_mark
from shared.migration_freeze import FREEZE_KEY
from shared.workspace_ids import ACTIVE, MIGRATING

m1 = m2.m1

ROLLBACK: Final = 'rollback'
REPORT_NAME: Final = 'migrate-rollback-m4'
WOULD_ROLL_BACK: Final = 'would_roll_back'
ROLLED_BACK: Final = 'rolled_back'
#: The refusals (the module docstring), the checks' and the steps'.
NOT_MARKED: Final = cutover.NOT_MARKED
MARK_NOT_DEFAULT: Final = cutover.MARK_NOT_DEFAULT
MARK_FOREIGN: Final = 'mark_foreign'
NOT_FROZEN: Final = cutover.NOT_FROZEN
FREEZE_FOREIGN: Final = cutover.FREEZE_FOREIGN
OPENING_BEGUN: Final = 'opening_begun'
COMPARE_REFUSED: Final = 'compare_refused'
UNROUTE_STOPPED: Final = 'unroute_stopped'
SAVED_LINKS_LEFT: Final = 'saved_links_left'
TIMEOUT_UNKNOWN: Final = cutover.TIMEOUT_UNKNOWN
LOCK_LOST: Final = cutover.LOCK_LOST
FREEZE_NOT_LIFTED: Final = 'freeze_not_lifted'
#: The unmark transaction's refusals, in its entries' order (``unmark_items``), and its other cancellation.
MARK_CHANGED: Final = 'mark_changed'
DEFAULT_NOT_ACTIVE: Final = 'default_not_active'
UNMARK_REASONS: Final = (MARK_CHANGED, FREEZE_FOREIGN, LOCK_LOST, DEFAULT_NOT_ACTIVE)
UNMARK_CANCELLED: Final = 'unmark_cancelled'
#: The command line's refusal of ``rollback --apply`` until M3-3b's comparison lands.
COMPARE_NOT_BUILT: Final = 'compare_not_built'
#: What ``rollback_checks`` answers for a run whose mark an earlier rollback cleared: steps 5 to 7 alone.
TAIL: Final = 'tail'


@dataclass(frozen=True)
class RollbackSteps:
    """What the rollback runs beside the cut-over's store: the undo's store, the migration key, the injected
    comparison, the unmark transaction's writer, and the page cap."""

    unroute_store: unrouting.Store
    #: The migration key for default (the serving rows' keyed digests: migrate_copy.py ``migration_key``).
    key: Callable[[str], bytes]
    #: M3-3b's comparison, given the held store and the run's holder: its answer, ``status`` ready or not.
    compare: Callable[[Any, str], Mapping[str, Any]]
    #: The unmark transaction (``unmark_items``): ``(default, mark_holder, freeze_holder, holder)``, None when written,
    #: else its refusal.
    unmark: Callable[[str, str, str, str], str | None]
    max_pages: int = routes.MAX_PAGES
    #: The undo's clock (epoch seconds), set from the run's own ``now`` (``rollback_step``): a link past its ``ttl``
    #: whose copy voc-projects' TTL swept is judged by the run's time, never the wall clock.
    clock: Callable[[], float] | None = None


def _clock(steps: RollbackSteps) -> Callable[[], float]:
    """The undo's clock: the run's own (``rollback_step`` sets it), else the wall clock."""
    return time.time if steps.clock is None else steps.clock


def rollback_checks(store: cutover.Store) -> dict[str, Any]:
    """The checks (the module docstring): the refusal (``status`` and ``reason``), or what is rolled back (default,
    the freeze's and the mark's holders, the hold's end, ``tail`` for a mark already cleared)."""
    frozen = store.freeze_row()
    mark = store.mark_row()
    default = store.default_holder()
    if mark is None:
        if frozen is not None and cutover.is_m3s(frozen) and isinstance(default, str) and \
                (store.meta(default) or {}).get('status') == MIGRATING:
            return {TAIL: True, 'workspace_id': default, 'freeze_holder': frozen['holder']}
        return {'status': m1.REFUSED, 'reason': NOT_MARKED}
    marked = mark.get(migration_mark.MIGRATED_TO)
    if not isinstance(marked, str) or marked != default:
        return {'status': m1.REFUSED, 'reason': MARK_NOT_DEFAULT}
    if not str(mark.get('holder') or '').startswith(cutover.HOLDER_PREFIX):
        return {'status': m1.REFUSED, 'reason': MARK_FOREIGN, 'workspace_id': marked}
    if frozen is None:
        return {'status': m1.REFUSED, 'reason': NOT_FROZEN, 'workspace_id': marked}
    if not cutover.is_m3s(frozen):
        return {'status': m1.REFUSED, 'reason': FREEZE_FOREIGN, 'workspace_id': marked}
    if isinstance(frozen.get(cutover.OPENING_BEGUN_AT), str):
        return {'status': m1.REFUSED, 'reason': OPENING_BEGUN, 'workspace_id': marked}
    return {'workspace_id': marked, 'freeze_holder': frozen['holder'], 'mark_holder': mark['holder'],
            **({cutover.HOLD_UNTIL: frozen[cutover.HOLD_UNTIL]} if cutover.HOLD_UNTIL in frozen else {})}


def rollback_step(store: cutover.Store, m2_store: m2.Store, *, apply: bool, holder: str,
                  now: Callable[[], datetime], steps: RollbackSteps) -> dict[str, Any]:
    """The rollback's report (the module docstring's order). A dry run checks and, for a mark that stands, runs the
    undo's check pass (reads only, no lock): ``would_roll_back`` with each route's counts."""
    report = m2.Reporter(ROLLBACK, apply, now)
    steps = replace(steps, clock=lambda: now().timestamp())
    checked = rollback_checks(store)
    if 'status' in checked:
        return report(**checked)
    shown = {key: checked[key] for key in ('workspace_id', 'freeze_holder', cutover.HOLD_UNTIL, TAIL)
             if key in checked}
    if not apply:
        if checked.get(TAIL):
            return report(m1.READY, outcome=WOULD_ROLL_BACK, **shown)
        planned = unrouting.unroute(steps.unroute_store, str(checked['workspace_id']),
                                    steps.key(str(checked['workspace_id'])), apply=False, max_pages=steps.max_pages,
                                    now=_clock(steps))
        if planned['status'] != 'ready':
            return report(m1.REFUSED, reason=UNROUTE_STOPPED, unroute_reason=planned['reason'],
                          unroute_step=planned['stopped_at'], **shown)
        return report(m1.READY, outcome=WOULD_ROLL_BACK, routes=planned['routes'], **shown)
    return m2.under_lock(store, holder, report, lambda: _rolled_back(store, m2_store, holder, steps, report))


def _rolled_back(store: cutover.Store, m2_store: m2.Store, holder: str, steps: RollbackSteps,
                 report: Callable[..., dict[str, Any]]) -> dict[str, Any]:
    """Steps 1 to 7 under the lock (the module docstring)."""
    again = rollback_checks(store)
    if 'status' in again:
        return report(**again)
    default, freeze_holder = str(again['workspace_id']), str(again['freeze_holder'])
    shown = {key: again[key] for key in ('workspace_id', 'freeze_holder', cutover.HOLD_UNTIL, TAIL) if key in again}
    held = cutover.held_store(m2_store, holder, store.renew_lock, delta=freeze_holder)
    undone: dict[str, Any] = {}
    if not again.get(TAIL):
        stopped = _before_the_unmark(store, held, holder, steps, again, undone)
        if stopped is not None:
            return report(**stopped, **shown)
    return _after_the_unmark(store, holder, steps, default, freeze_holder, report,
                             {**shown, **({'routes': undone} if undone else {})})


def _before_the_unmark(store: cutover.Store, held: Any, holder: str, steps: RollbackSteps, checked: Mapping[str, Any],
                       undone: dict[str, Any]) -> dict[str, Any] | None:
    """Steps 2 to 4: the comparison, the undo, the unmark; None when all three are done, else the stop."""
    default = str(checked['workspace_id'])
    compared = steps.compare(held, holder)
    if compared.get('status') != m1.READY:
        # an AWS error in the comparison is the run's own (exit 2), anything else its refusal: the cut-over's rule
        status = m1.ERROR if compared.get('status') == m1.ERROR else m1.REFUSED
        why = compared.get('reason') or compared.get('error_code')
        return {'status': status, 'reason': COMPARE_REFUSED,
                **({'compare_reason': str(why)} if why is not None else {})}
    result = unrouting.unroute(steps.unroute_store, default, steps.key(default), apply=True,
                               guard=_guard(store, holder), max_pages=steps.max_pages, now=_clock(steps))
    if result['status'] != 'ready':
        return {'status': m1.REFUSED, 'reason': UNROUTE_STOPPED, 'unroute_reason': result['reason'],
                'unroute_step': result['stopped_at'], 'routes': result['routes']}
    undone.update(result['routes'])
    refused = steps.unmark(default, str(checked['mark_holder']), str(checked['freeze_holder']), holder)
    if refused is not None:
        return {'status': m1.REFUSED, 'reason': refused, 'routes': undone}
    return None


def _after_the_unmark(store: cutover.Store, holder: str, steps: RollbackSteps, default: str, freeze_holder: str,
                      report: Callable[..., dict[str, Any]], shown: Mapping[str, Any]) -> dict[str, Any]:
    """Steps 5 to 7: the saved links dropped, the wait, the freeze lifted and the hold's alarm deleted."""
    dropped = routes.drop_saved_links(steps.unroute_store.routes, default, apply=True, guard=_guard(store, holder),
                                      max_pages=steps.max_pages)
    if dropped['status'] != 'ready':
        return report(m1.REFUSED, reason=SAVED_LINKS_LEFT, drop_reason=dropped['reason'], **shown)
    timeout = store.longest_timeout()
    if timeout is None:
        return report(m1.REFUSED, reason=TIMEOUT_UNKNOWN, **shown)
    if not cutover.wait_frozen(store, holder, timeout + 2 * cutover.CACHE_SECONDS):
        return report(m1.REFUSED, reason=LOCK_LOST, **shown)
    if not store.delete_freeze(cutover.HOLDER_PREFIX):
        return report(m1.REFUSED, reason=FREEZE_NOT_LIFTED, **shown)
    alarm = {} if store.delete_hold_schedule(freeze_holder) else {'hold_alarm_left': True}
    return report(m1.READY, outcome=ROLLED_BACK, freeze_lifted=True, saved_links_dropped=dropped['dropped'],
                  **shown, **alarm)


def _guard(store: cutover.Store, holder: str) -> Callable[[], None]:
    """A page's guard: the run's hold renewed, a lost hold stopping ``lock_lost``."""
    def guard() -> None:
        if not store.renew_lock(holder):
            raise routes.RouteStopped(LOCK_LOST)
    return guard


def unmark_items(default: str, mark_holder: str, *, workspaces_table: str, aggregates_table: str, freeze_holder: str,
                 holder: str, now: datetime) -> list[dict[str, Any]]:
    """The unmark transaction's four entries (``UNMARK_REASONS``' order): the mark deleted only while it is this one,
    the freeze row this run holds checked, this run's live hold checked, default's ``META`` ``active`` to
    ``migrating``."""
    return [
        {'Delete': {'TableName': workspaces_table, 'Key': dict(migration_mark.MARK_KEY),
                    'ConditionExpression': '#to = :default AND #holder = :mark_holder',
                    'ExpressionAttributeNames': {'#to': migration_mark.MIGRATED_TO, '#holder': 'holder'},
                    'ExpressionAttributeValues': {':default': default, ':mark_holder': mark_holder}}},
        {'ConditionCheck': {'TableName': workspaces_table, 'Key': dict(FREEZE_KEY),
                            **mark_writer.held_freeze(freeze_holder)}},
        mark_writer.live_hold_check(aggregates_table, holder, now),
        {'Update': {'TableName': workspaces_table, 'Key': {'pk': f'WS#{default}', 'sk': 'META'},
                    'UpdateExpression': 'SET #status = :migrating', 'ConditionExpression': '#status = :active',
                    'ExpressionAttributeNames': {'#status': 'status'},
                    'ExpressionAttributeValues': {':migrating': MIGRATING, ':active': ACTIVE}}},
    ]


def unmark_for(transact: Callable[..., Any], *, workspaces_table: str, aggregates_table: str,
               now: Callable[[], datetime]) -> Callable[[str, str, str, str], str | None]:
    """``RollbackSteps.unmark`` over the resource client's ``transact_write_items``: the transaction sent with the
    run's holder as its token (the mark's writer's ``send``)."""
    def unmark(default: str, mark_holder: str, freeze_holder: str, holder: str) -> str | None:
        items = unmark_items(default, mark_holder, workspaces_table=workspaces_table,
                             aggregates_table=aggregates_table, freeze_holder=freeze_holder, holder=holder, now=now())
        return mark_writer.send(transact, items, holder, UNMARK_REASONS, UNMARK_CANCELLED)
    return unmark


def compare_apply_refused(now: Callable[[], datetime]) -> dict[str, Any]:
    """``rollback --apply``'s refusal from the command line (``COMPARE_NOT_BUILT``), before any read."""
    return m2.Reporter(ROLLBACK, True, now)(m1.REFUSED, reason=COMPARE_NOT_BUILT)


def main(argv: list[str] | None = None) -> int:
    """The dry run on boto3 (M1's wiring): the checks and the undo's check pass, the report written (M2's
    ``run_and_report``); ``--apply`` refused before any read."""
    options = m2.step_arguments("M4's rollback of a held cut-over.", (ROLLBACK,), REPORT_NAME).parse_args(argv)
    context: dict[str, Any] = {'region': options.region, 'stacks': m1.deployment_stacks(options.prefix)}

    def run(aws: Any) -> dict[str, Any]:
        if options.apply:
            return compare_apply_refused(m1.utc_now)
        deployment = m1.read_deployment(aws, options.prefix)
        tables = {routes.PROJECTS_TABLE: deployment.family_tables[routes.PROJECTS_TABLE],
                  routes.AGGREGATES_TABLE: deployment.family_tables[routes.AGGREGATES_TABLE]}
        workspaces = deployment.tables['workspaces']
        control = aws.resource('dynamodb').Table(workspaces)
        steps = RollbackSteps(
            unroute_store=unrouting.dynamodb_store(aws.resource('dynamodb'), tables, workspaces),
            key=lambda ws: m2.migration_key(control, aws.client('kms'), m1.kms_key(deployment.resources), ws, False),
            compare=lambda _held, _holder: {'status': m1.REFUSED, 'reason': COMPARE_NOT_BUILT},
            # the real transaction, wired now; the dry run never sends it, and the apply is refused above
            unmark=unmark_for(aws.resource('dynamodb').meta.client.transact_write_items, workspaces_table=workspaces,
                              aggregates_table=tables[routes.AGGREGATES_TABLE], now=m1.utc_now),
            # M1's page cap (--max-pages, as the copy's): revoked tokens are kept for good, so a large deployment
            # passes a larger one rather than meet the routes' default under the freeze
            max_pages=options.max_pages or routes.MAX_PAGES)
        store = cutover.store_for(aws, deployment)
        m2_store = m2.store_for(aws, deployment, max_pages=options.max_pages, prefix=options.prefix)
        return rollback_step(store, m2_store, apply=False, holder=cutover.new_holder(), now=m1.utc_now, steps=steps)

    return m2.run_and_report(options, context, run, REPORT_NAME)


if __name__ == '__main__':
    sys.exit(main())

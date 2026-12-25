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

1. the checks again, and the deploy again (``deploy_refusal``: the release and the switch, as resume reads them
   under its lock; then, except on the tail, voc-projects' TTL, named in the report if off: ``ttl_warning``);
2. the comparison (``compare``, injected: migration_rollback_compare.py, default's projects, members, one-record
   steps and rows against M3's record; anything but ready refuses, ``compare_refused``, with the comparison's own
   reason, part and counts (an AWS error in it is the run's own, ``compare_error``); a ready one's summary and notes
   are the report's ``compared``, never over the report's own keys);
3. step 5's routes undone (scripts/workspaces/migration_unroute.py: tokens, participant tokens, voice sessions, form
   lookups, review links put back with no erased address; checked first, then written);
4. the opt-outs made in default during the hold written back (voc-lead's (a) of 12-15 18:06): from step 5's
   ``participant-tokens`` route until its undo, a one-click unsubscribe writes default's copy (the comparison's note,
   ``unsubscribed_in_default``), and for a while after it too: an unsubscribe already running when its token was
   unstamped (its token read, shared/participants_asks.py ``resolve_token``, is strongly consistent, so a request
   that starts after the undo sees no stamp). An invocation is bounded by its function's timeout (one caller, the
   API's, which never retries it), so after the undo the rollback waits the stacks' longest function timeout plus
   twice a reader's cache (the freeze's own wait, ``cutover.wait_frozen``, the hold renewed through it:
   ``timeout_unknown``, ``lock_lost``), and only then reads the participants again (``reread``: migration_rollback_compare.py
   ``participants_again``, the comparison's rows part on that table alone; anything but ready refuses
   ``rollback_reread_refused``, its counts kept, an AWS error ``rollback_reread_error``, the undo kept and the mark
   standing: rerun the rollback); each
   opt-out it names (``unsubscribed_back``) is written back (``write_back_for``, the hold renewed every
   ``RENEW_EVERY`` people: ``lock_lost``; an AWS error or a lost connection, ``write_back_error``, its code; the
   counts so far kept either way; its ``ClientRequestToken`` is botocore's resend's own, so a request sent again
   after a lost answer is never read as unsubscribed already). Each person's deployment row
   (``PERSON#{id}`` / ``META``) gets ``mark_unsubscribed``'s fields only (``status`` ``unsubscribed``,
   ``unsubscribed_at`` if it has none, ``updated_at``: the opt-out's own times), only while it exists and is not
   unsubscribed already, in one transaction with an audit row of its own, put only if new
   (``AUDIT#migration_unsubscribe`` / ``{default}#{keyed digest of the row's key}#{the run's holder}``: the time;
   no address, and the person's id only as the migration key's HMAC, as the serving records keep theirs, so nobody
   holding the id alone can link the row), so the opt-out stands on both sides whatever happens next. One unsubscribed already, or gone from
   the deployment, is counted ``unsubscribes_already`` and left; the report counts the rest,
   ``unsubscribes_written_back``, on every stop after it too. A rerun's comparison finds a row written back alike on
   both sides (a note, ``matched_in_default``), and one the deployment unsubscribed by itself meanwhile
   (``unsubscribed_both_sides``), so it names neither again;
5. the mark cleared and default put back, in one transaction (``unmark_items``): the mark deleted only while it is
   this one (its ``holder`` and ``migrated_to``), default's ``META`` ``active`` to ``migrating``, conditional on the
   freeze row's holder and this run's live hold;
6. the review links' saved rows dropped (migration_routes.py ``drop_saved_links``: they hold the links' secrets and
   reviewers' addresses);
7. the wait: the longest timeout of the stacks' functions plus twice a reader's cache (the freeze's own wait), the
   lock renewed after each part, so no reader still acts on the mark when writes open;
8. the freeze lifted (``delete_freeze``: M3's own row, no mark left), then the hold's alarm deleted (7.534.00; one an
   AWS error left fires, finds the hold lifted and prints nothing: ``hold_alarm_left``).

A run whose step 5 wrote but which stopped later (a lost hold, an AWS error) left no mark: its rerun (``tail``) takes
steps 6 to 8 alone (the opt-outs' write-back, step 4, ran before its mark was cleared). The same state is what a cut-over leaves whose mark's write never landed (M3's freeze, no mark,
default ``migrating``): the tail then drops nothing and lifts the freeze, as ``unfreeze`` would (no mark is lost: the
lift's delete refuses under any mark, and a mark landing after it fails its own freeze check). Its report says
``tail``, never which of the two it was: the run records name that. What it leaves: default ``migrating`` with its copy, the deleted projects' marks in its registry
(true, the copy's), its plugin rows (M2's), and the routes' serving records (a later cut-over's routes write them again;
no cleanup runs without a mark).

**Applied from the command line** since 7.603.00 (its refusal ``compare_not_built`` lifted with the cut-over's, the
owner's word of 12-14 20:25): ``rollback --apply`` runs ``rollback_steps_for``'s real steps under its own hold.

**The deploy** (``deploy_refusal``): a held run's hold deploys the projects' switch (``-c workspacesNative=true``),
under which a projects request naming no workspace answers 409 and default's agents may wake; lifting the freeze
under it would leave the deployment serving nobody's keys. So the rollback, the dry run included, refuses before
anything is written unless the checkout is the release every function carries (M1's release check read again:
``release_not_deployed``) and no function carries the switch, every update finished (``projects_switch_on``, each
named): redeploy without it first (keeping ``-c enableProjectsTtl=true`` while the TTL is on; with it off, the
flag only once DynamoDB allows a TTL change again: docs/multi-workspace.md's runbook). Both are read by the dry checks
and again under the lock before the comparison, as resume reads them. voc-projects' TTL is read there too, except on
the tail, and never refuses (7.610.00, voc-lead's 21:28: a refusal would leave a freeze with no way out, writes
answering 503, for the hour DynamoDB takes to let the TTL on again): off, unread or unwired, the report names it
(``ttl_warning``: ``projects_ttl_on``, with ``ttl_detail`` and ``ttl_status``, the code its record keeps) and the
rollback goes on. Nothing the rollback does
needs the sweep: the undo counts a link past its ``ttl`` expired only when its copy is really gone and puts back one
still there, and the comparison judges a row by its ``ttl``'s value, never by whether DynamoDB deleted it, so the
TTL off leaves expired rows for the sweep a later redeploy with the flag turns on, nothing wrong. The release and
the switch are read once more right before the freeze is lifted (the rollback waits twice meanwhile): either not so
stops there, the mark cleared, the freeze standing, for a rerun (the tail). The TTL is not read there or on the
tail: the undo is done.

Usage (from voc-datalake/, a clean checkout of the deployed release):
    .venv/bin/python scripts/workspaces/migrate_rollback.py rollback [--apply] [--prefix PREFIX] [--region REGION]
        [--report PATH]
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

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts (7.605.00)

# isort: split
import migrate_copy as m2
import migrate_cutover as cutover
import migrate_mark as mark_writer
import migration_rollback_compare as comparing
import migration_routes as routes
import migration_unroute as unrouting
import migration_wiring as wiring
from botocore.exceptions import BotoCoreError, ClientError

from shared import migration_mark
from shared.aws import cancelled_by_condition
from shared.migration_freeze import FREEZE_KEY
from shared.participants_store import STATUS_UNSUBSCRIBED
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
#: An AWS error in the comparison (the run's own, exit 2), apart from a refusal.
COMPARE_ERROR: Final = 'compare_error'
UNROUTE_STOPPED: Final = 'unroute_stopped'
#: The deploy's refusals (``deploy_refusal``).
RELEASE_NOT_DEPLOYED: Final = cutover.RELEASE_NOT_DEPLOYED
PROJECTS_SWITCH_ON: Final = cutover.PROJECTS_SWITCH_ON
SAVED_LINKS_LEFT: Final = 'saved_links_left'
TIMEOUT_UNKNOWN: Final = cutover.TIMEOUT_UNKNOWN
LOCK_LOST: Final = cutover.LOCK_LOST
FREEZE_NOT_LIFTED: Final = 'freeze_not_lifted'
#: The unmark transaction's refusals, in its entries' order (``unmark_items``), and its other cancellation.
MARK_CHANGED: Final = 'mark_changed'
DEFAULT_NOT_ACTIVE: Final = 'default_not_active'
UNMARK_REASONS: Final = (MARK_CHANGED, FREEZE_FOREIGN, LOCK_LOST, DEFAULT_NOT_ACTIVE)
UNMARK_CANCELLED: Final = 'unmark_cancelled'
#: The opt-outs' write-back: the participants' read after the undo, or the writer, not wired (never an opt-out left
#: unwritten), that read refusing, and the audit rows.
WRITE_BACK_NOT_WIRED: Final = 'write_back_not_wired'
REREAD_REFUSED: Final = 'rollback_reread_refused'
REREAD_ERROR: Final = 'rollback_reread_error'
WRITE_BACK_ERROR: Final = 'write_back_error'
UNSUBSCRIBE_AUDIT_PK: Final = 'AUDIT#migration_unsubscribe'
#: What ``rollback_checks`` answers for a run whose mark an earlier rollback cleared: steps 6 to 8 alone.
TAIL: Final = 'tail'
#: The rollback's own report keys, which a comparison's answer never overrides.
REPORT_KEYS: Final = ('workspace_id', 'freeze_holder', cutover.HOLD_UNTIL, TAIL, 'routes', 'outcome')


@dataclass(frozen=True)
class RollbackSteps:
    """What the rollback runs beside the cut-over's store: the undo's store, the migration key, the injected
    comparison, the unmark transaction's writer, and the page cap."""

    unroute_store: unrouting.Store
    #: The migration key for default (the serving rows' keyed digests: migrate_copy.py ``migration_key``).
    key: Callable[[str], bytes]
    #: M3-3b's comparison (migration_rollback_compare.py ``compare``), given the held store, the run's holder and
    #: default's id: its answer, ``status`` ready or not.
    compare: Callable[[Any, str, str], Mapping[str, Any]]
    #: The unmark transaction (``unmark_items``): ``(default, mark_holder, freeze_holder, holder)``, None when written,
    #: else its refusal.
    unmark: Callable[[str, str, str, str], str | None]
    max_pages: int = routes.MAX_PAGES
    #: The participant tokens' Scan's own cap in the undo (migration_wiring.py ``scan_pages``), or how to size it
    #: (``size``: read once the checks pass, so a mark that is not there answers without reading the table).
    scan_pages: int = routes.MAX_PAGES
    size: Callable[[], int] | None = None
    #: The participants read again after the undo (migration_rollback_compare.py ``participants_again``), given the
    #: held store, the run's holder and default's id, and the opt-outs' write-back (``write_back_for``):
    #: ``(entries, default, holder, renew)``, its counts (``lock_lost`` True when a renewal failed; ``error_code``
    #: an AWS error's). Either None: refused ``write_back_not_wired`` after the undo, nothing written back.
    reread: Callable[[Any, str, str], Mapping[str, Any]] | None = None
    write_back: Callable[[list[Mapping[str, str]], str, str, Callable[[], bool]], Mapping[str, Any]] | None = None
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


def deploy_refusal(store: cutover.Store) -> dict[str, Any] | None:
    """The module docstring's deploy: None when the checkout is the release every function carries and none carries
    the projects' switch, every update finished; else the refusal, naming what differs. voc-projects' TTL is never a
    refusal here (``undo_warning``): the rollback is the way back, and no ``ttl`` it reads needs DynamoDB's sweep."""
    release = store.release_differs()
    if release is not None:
        return {'status': m1.REFUSED, 'reason': RELEASE_NOT_DEPLOYED, 'release_detail': release}
    on = store.projects_switch_on()
    if on:
        return {'status': m1.REFUSED, 'reason': PROJECTS_SWITCH_ON, 'switch_on': list(on)}
    return None


def undo_warning(store: cutover.Store, checked: Mapping[str, Any]) -> dict[str, Any]:
    """(7.610.00) voc-projects' TTL read before the undo (the tail's undoes nothing: never read there), off named by
    ``cutover.ttl_warning`` and the rollback going on: the undo puts back a link past its ``ttl`` whose copy is still
    there, and counts one ``expired`` only when its copy is really gone, so with the TTL off it leaves an expired
    routing row for the sweep a later redeploy with ``-c enableProjectsTtl=true`` turns on, never an error."""
    return {} if checked.get(TAIL) else cutover.ttl_warning(store)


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
    refused = deploy_refusal(store)   # before anything is written, the dry run's too
    if refused is not None:
        return report(**refused, **shown)
    shown.update(undo_warning(store, checked))
    if steps.size is not None and not checked.get(TAIL):   # the tail undoes no route: nothing to size
        steps = replace(steps, scan_pages=steps.size(), size=None)
    if not apply:
        if checked.get(TAIL):
            return report(m1.READY, outcome=WOULD_ROLL_BACK, **shown)
        planned = unrouting.unroute(steps.unroute_store, str(checked['workspace_id']),
                                    steps.key(str(checked['workspace_id'])), apply=False, max_pages=steps.max_pages,
                                    now=_clock(steps), scan_pages=steps.scan_pages)
        if planned['status'] != 'ready':
            return report(m1.REFUSED, reason=UNROUTE_STOPPED, unroute_reason=planned['reason'],
                          unroute_step=planned['stopped_at'], **shown)
        return report(m1.READY, outcome=WOULD_ROLL_BACK, routes=planned['routes'], **shown)
    return m2.under_lock(store, holder, report, lambda: _rolled_back(store, m2_store, holder, steps, report))


def _rolled_back(store: cutover.Store, m2_store: m2.Store, holder: str, steps: RollbackSteps,
                 report: m2.Reporter) -> dict[str, Any]:
    """Steps 1 to 8 under the lock (the module docstring)."""
    again = rollback_checks(store)
    if 'status' in again:
        return report(**again)
    default, freeze_holder = str(again['workspace_id']), str(again['freeze_holder'])
    shown = {key: again[key] for key in ('workspace_id', 'freeze_holder', cutover.HOLD_UNTIL, TAIL) if key in again}
    # (7.610.00) the deploy read again under the lock, as resume reads it: the release and the switch, then the TTL
    # named (never on the tail, which undoes no route)
    refused = deploy_refusal(store)
    if refused is not None:
        return report(**refused, **shown)
    warned = undo_warning(store, again)
    shown.update(warned)
    report.note(**warned)   # (7.612.00) a fault's record keeps it too (m2._recorded)
    held = cutover.held_store(m2_store, holder, store.renew_lock, delta=freeze_holder)
    undone: dict[str, Any] = {}
    compared: dict[str, Any] = {}
    written: dict[str, Any] = {}
    if not again.get(TAIL):
        stopped = _before_the_unmark(store, held, holder, steps, again, undone, compared, written)
        if stopped is not None:
            return report(**stopped, **shown)
    return _after_the_unmark(store, holder, steps, default, freeze_holder, report,
                             {**shown, **({'compared': compared} if compared else {}),
                              **({'routes': undone} if undone else {}), **written})


def _before_the_unmark(store: cutover.Store, held: Any, holder: str, steps: RollbackSteps, checked: Mapping[str, Any],
                       undone: dict[str, Any], kept: dict[str, Any], written: dict[str, Any]) -> dict[str, Any] | None:
    """Steps 2 to 5: the comparison (its ready answer kept in ``kept``, for the report), the undo, the opt-outs'
    write-back (its counts in ``written``, kept on every later stop), the unmark; None when all are done, else the
    stop."""
    default = str(checked['workspace_id'])
    compared = steps.compare(held, holder, default)
    told = {name: value for name, value in compared.items()
            if name not in ('status', 'reason', 'error_code', comparing.UNSUBSCRIBED_BACK, *REPORT_KEYS)}
    if compared.get('status') != m1.READY:
        # an AWS error in the comparison is the run's own (exit 2), anything else its refusal: the cut-over's rule;
        # the comparison's part (compare_step) and counts kept, so the operator sees which part stopped and how
        errored = compared.get('status') == m1.ERROR
        why = compared.get('reason') or compared.get('error_code')
        return {'status': m1.ERROR if errored else m1.REFUSED, 'reason': COMPARE_ERROR if errored else COMPARE_REFUSED,
                **({'compare_reason': str(why)} if why is not None else {}), **told}
    kept.update(told)
    result = unrouting.unroute(steps.unroute_store, default, steps.key(default), apply=True,
                               guard=_guard(store, holder), max_pages=steps.max_pages, now=_clock(steps),
                               scan_pages=steps.scan_pages)
    if result['status'] != 'ready':
        return {'status': m1.REFUSED, 'reason': UNROUTE_STOPPED, 'unroute_reason': result['reason'],
                'unroute_step': result['stopped_at'], 'routes': result['routes']}
    undone.update(result['routes'])
    back = _written_back(store, steps, held, holder, default)
    if 'status' in back:
        return {**back, 'routes': undone}
    written.update(back)
    refused = steps.unmark(default, str(checked['mark_holder']), str(checked['freeze_holder']), holder)
    if refused is not None:
        return {'status': m1.REFUSED, 'reason': refused, 'routes': undone, **written}
    return None


def _written_back(store: cutover.Store, steps: RollbackSteps, held: Any, holder: str, default: str) -> dict[str, Any]:
    """Step 4 (the module docstring): the wait after the undo, the participants read again, each opt-out it names
    written back; its counts, or the stop (the counts written so far kept)."""
    if steps.reread is None or steps.write_back is None:
        return {'status': m1.REFUSED, 'reason': WRITE_BACK_NOT_WIRED}
    timeout = store.longest_timeout()
    if timeout is None:
        return {'status': m1.REFUSED, 'reason': TIMEOUT_UNKNOWN}
    if not cutover.wait_frozen(store, holder, timeout + 2 * cutover.CACHE_SECONDS):
        return {'status': m1.REFUSED, 'reason': LOCK_LOST}
    again = steps.reread(held, holder, default)
    if again.get('status') != m1.READY:
        errored = again.get('status') == m1.ERROR
        why = again.get('reason') or again.get('error_code')
        told = {name: value for name, value in again.items()
                if name not in ('status', 'reason', 'error_code', comparing.UNSUBSCRIBED_BACK, *REPORT_KEYS)}
        return {'status': m1.ERROR if errored else m1.REFUSED, 'reason': REREAD_ERROR if errored else REREAD_REFUSED,
                **({'compare_reason': str(why)} if why is not None else {}), **told}
    counts = dict(steps.write_back(list(again.get(comparing.UNSUBSCRIBED_BACK) or []), default, holder,
                                   lambda: store.renew_lock(holder)))
    if counts.pop('lock_lost', False):
        return {'status': m1.REFUSED, 'reason': LOCK_LOST, **counts}
    if 'error_code' in counts:
        return {'status': m1.ERROR, 'reason': WRITE_BACK_ERROR, **counts}
    return counts


def _after_the_unmark(store: cutover.Store, holder: str, steps: RollbackSteps, default: str, freeze_holder: str,
                      report: Callable[..., dict[str, Any]], shown: Mapping[str, Any]) -> dict[str, Any]:
    """Steps 6 to 8: the saved links dropped, the wait, the freeze lifted and the hold's alarm deleted."""
    dropped = routes.drop_saved_links(steps.unroute_store.routes, default, apply=True, guard=_guard(store, holder),
                                      max_pages=steps.max_pages)
    if dropped['status'] != 'ready':
        return report(m1.REFUSED, reason=SAVED_LINKS_LEFT, drop_reason=dropped['reason'], **shown)
    timeout = store.longest_timeout()
    if timeout is None:
        return report(m1.REFUSED, reason=TIMEOUT_UNKNOWN, **shown)
    if not cutover.wait_frozen(store, holder, timeout + 2 * cutover.CACHE_SECONDS):
        return report(m1.REFUSED, reason=LOCK_LOST, **shown)
    # read again: the waits are long, and a deploy may have landed meanwhile
    refused = deploy_refusal(store)
    if refused is not None:
        return report(**refused, **shown)
    if not store.delete_freeze(cutover.HOLDER_PREFIX):
        return report(m1.REFUSED, reason=FREEZE_NOT_LIFTED, **shown)
    alarm = {} if store.delete_hold_schedule(freeze_holder) else {'hold_alarm_left': True}
    # 7.603.00 (j): the freeze check of a run that left the row with no hold goes with it too
    check = {} if store.delete_freeze_check(freeze_holder) else {'freeze_check_left': True}
    return report(m1.READY, outcome=ROLLED_BACK, freeze_lifted=True, saved_links_dropped=dropped['dropped'],
                  **shown, **alarm, **check)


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


def write_back_items(entry: Mapping[str, str], *, table: str, default: str, holder: str, at: str,
                     key: bytes) -> list[dict[str, Any]]:
    """One opt-out's write-back, in the resource client's plain values (the module docstring's step 4): the
    deployment's row set unsubscribed while it exists and is not already, and its audit row, put only if new."""
    row_key = {'pk': entry['pk'], 'sk': entry['sk']}
    return [
        {'Update': {'TableName': table, 'Key': row_key,
                    'UpdateExpression': 'SET #s = :u, unsubscribed_at = if_not_exists(unsubscribed_at, :at), '
                                        'updated_at = :updated',
                    'ConditionExpression': 'attribute_exists(pk) AND #s <> :u',
                    'ExpressionAttributeNames': {'#s': 'status'},
                    'ExpressionAttributeValues': {':u': STATUS_UNSUBSCRIBED, ':at': entry['unsubscribed_at'],
                                                  ':updated': entry['updated_at']}}},
        {'Put': {'TableName': table, 'ConditionExpression': 'attribute_not_exists(pk)',
                 'Item': {'pk': UNSUBSCRIBE_AUDIT_PK,
                          'sk': f"{default}#{m2.copier.keyed_digest(key, entry['pk'] + '#' + entry['sk'])}#{holder}",
                          'kind': 'rollback_unsubscribe', 'at': at, 'rolled_back_by': holder}}},
    ]


def write_back_for(transact: Callable[..., Any], *, participants_table: str, now: Callable[[], datetime],
                   key: Callable[[str], bytes]
                   ) -> Callable[[list[Mapping[str, str]], str, str, Callable[[], bool]], dict[str, Any]]:
    """``RollbackSteps.write_back`` over the resource client's ``transact_write_items``: each opt-out's transaction
    (the audit row's digest keyed by default's migration key, ``key``), the hold renewed every ``RENEW_EVERY`` (a
    failed renewal stops, ``lock_lost``); one whose row is unsubscribed already (or gone) counted apart; any other
    AWS error stops with its code (``error_code``: a conflict, throttling, an audit row already there, which is never
    overwritten), the counts so far kept either way."""
    def write_back(entries: list[Mapping[str, str]], default: str, holder: str,
                   renew: Callable[[], bool]) -> dict[str, Any]:
        counts: dict[str, Any] = {'unsubscribes_written_back': 0, 'unsubscribes_already': 0}
        digest_key = key(default)
        for done, entry in enumerate(entries):
            if done % m2.RENEW_EVERY == 0 and not renew():
                return {**counts, 'lock_lost': True}
            try:
                # the run's and the row's token: a retry of a write that landed (its answer lost) is idempotent,
                # never read as unsubscribed already (DynamoDB keeps a token ten minutes)
                token = m2.copier.keyed_digest(digest_key, f"{holder}#{entry['pk']}#{entry['sk']}")[:36]
                transact(TransactItems=write_back_items(entry, table=participants_table, default=default,
                                                        holder=holder, at=now().isoformat(), key=digest_key),
                         ClientRequestToken=token)
            except (ClientError, BotoCoreError) as error:   # a lost connection too: the counts so far kept
                if not isinstance(error, ClientError) or not cancelled_by_condition(error, 0):
                    return {**counts, 'error_code': str(m1.s0.error_code(error))}
                counts['unsubscribes_already'] += 1
                continue
            counts['unsubscribes_written_back'] += 1
        return counts
    return write_back


def rollback_steps_for(aws: Any, deployment: m1.Deployment, *, max_pages: int | None,
                       now: Callable[[], datetime] = m1.utc_now) -> RollbackSteps:
    """The rollback's steps on boto3 for its command line: the undo's store, default's migration key (unwrapped once
    a run), the comparison (migration_rollback_compare.py ``compare``), the unmark transaction, the participants'
    read after the undo and the opt-outs' write-back, M1's page cap (``max_pages``, as the copy's: revoked tokens are
    kept for good, so a large deployment passes a larger one rather than meet the routes' default under the freeze),
    and the participant tokens' cap sized from the table once the checks pass (migration_wiring.py ``scan_pages``,
    at least M1's). Every step on the run's clock ``now``."""
    tables = {name: deployment.family_tables[name]
              for name in (routes.PROJECTS_TABLE, routes.AGGREGATES_TABLE, routes.PARTICIPANTS_TABLE,
                           routes.AGENTS_TABLE)}
    workspaces = deployment.tables['workspaces']
    resource = aws.resource('dynamodb')
    transact = resource.meta.client.transact_write_items
    key = wiring.key_for(aws, deployment)
    floor = max_pages or routes.MAX_PAGES
    return RollbackSteps(
        unroute_store=unrouting.dynamodb_store(resource, tables, workspaces), key=key,
        compare=lambda held, holder, default: comparing.compare(held, holder, default,
                                                                now=lambda: now().isoformat()),
        unmark=unmark_for(transact, workspaces_table=workspaces, aggregates_table=tables[routes.AGGREGATES_TABLE],
                          now=now),
        reread=lambda held, holder, default: comparing.participants_again(held, holder, default,
                                                                           at=now().isoformat()),
        write_back=write_back_for(transact, participants_table=tables[routes.PARTICIPANTS_TABLE], now=now, key=key),
        max_pages=floor, scan_pages=floor,
        size=lambda: wiring.scan_pages(*wiring.scanned_size(aws, tables[routes.PARTICIPANTS_TABLE],
                                                            tables[routes.AGENTS_TABLE]), floor=floor))


def main(argv: list[str] | None = None) -> int:
    """The rollback on boto3 (M1's wiring), the report written (M2's ``run_and_report``): the dry run's checks and
    the undo's check pass, or, with ``--apply``, the rollback under its own hold."""
    options = m2.step_arguments("M4's rollback of a held cut-over.", (ROLLBACK,), REPORT_NAME).parse_args(argv)
    context = m1.run_context(options)

    def run(aws: Any) -> dict[str, Any]:
        if options.apply and not aws.region_name:   # by name, before any read (the cut-over's rule)
            return m2.Reporter(ROLLBACK, True, m1.utc_now)(m1.REFUSED, reason=cutover.REGION_UNKNOWN)
        deployment = m1.read_deployment(aws, options.prefix)
        steps = rollback_steps_for(aws, deployment, max_pages=options.max_pages)
        store = cutover.store_for(aws, deployment)
        m2_store = m2.store_for(aws, deployment, max_pages=options.max_pages, prefix=options.prefix)
        return rollback_step(store, m2_store, apply=options.apply, holder=cutover.new_holder(), now=m1.utc_now,
                             steps=steps)

    return m2.run_and_report(options, context, run, REPORT_NAME)


if __name__ == '__main__':
    sys.exit(main())

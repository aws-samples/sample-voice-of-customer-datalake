"""voc-retention holds the migration lock (docs/multi-workspace.md, precondition 7; shared/migration_lock.py).

A run of the deployment's scope (an erasure that names no workspace, the daily retention window) holds the lock from
its first step to its last, so the migration never copies a page into default while the run walks the deployment:
each invocation takes it before its first phase (a hand-over takes it again, as its own), the hand-over renews it,
the finish releases it. A workspace's own erasure (``walk_scope``) does not take it: it walks that workspace only.

While another holder has it (the migration, or another run of the deployment's scope), the run waits: it tries again
every ``WAIT_SECONDS``, at most ``MAX_TRIES`` times and only while the invocation has time left, then hands over
unchanged (its event, phase and cursor as they came); its job stays ``running``, its ``progress_at`` moved. Such a
hand-over is counted apart from the run's generations (``lock_waits``, never against ``MAX_GENERATIONS``), up to
handler.py's ``MAX_LOCK_WAITS`` (2000 of about 13 minutes: at least 17 days), past which the run fails, named
(``WaitedTooLong``, its row saying what to do). A waiting invocation sleeps in the Lambda (pay per use: billed
while it waits, nothing when no run waits). A daily retention window starting (its first invocation) tries as an
erasure does within that invocation, marking the lock wanted (7.612.00, TENETS D5: a deletion its schedule promised),
so a holder that yields (M2's steps, the gone-copies job, at their next page or record) lets it run that same day;
still held after its tries (a holder that never yields: M3's steps, its hold), it completes having run nothing
(``skipped: migration_lock`` on its audit row), never handed over, since the next day's run covers the same windows;
only an erasure, which nothing starts again, keeps waiting past its invocation.

**M3's hold** (7.533.00, TENETS.md D5): M3's ``run --hold`` ends with its freeze standing and the lock free. A try
that takes the lock while that hold stands (shared/migration_freeze.py ``held_until``: the freeze row M3's, its hold's
end ahead, at most four hours past the hold's start) frees it again and counts as held: the run waits as above, so an
erasure waits at most the hold, then runs; a daily window starting skips the day.

**The alarm at the hold's end** (7.534.00): ``run --hold`` leaves one one-time EventBridge Scheduler entry at the
hold's end, which invokes this worker in ``migration_hold_check`` mode with the hold it was made for
(``check_hold``). It prints ``MigrationHoldPastMax`` (its own alarm, shared/ops_alerts.py) only while
that hold still stands past its end: M3's freeze row, its holder and its ``hold_until`` the schedule's, the end
passed. Anything else (the row gone or lifted, another run's, a hold recorded again since) prints nothing. It writes
nothing and takes no lock. A failed read prints the metric too (``hold_unread``), then raises: the schedule invokes
the worker asynchronously and the worker never retries, so the alarm fails closed rather than silent.

**The freeze check** (7.603.00, precondition (j)): an applied M3 run puts a one-time schedule just before its freeze
row lands and pushes it forward on its renewals (a dead man's switch: scripts/workspaces/migrate_cutover.py
``FreezeCheckWiring``; the schedule itself, scripts/workspaces/migrate_hold_alarm.py), which
invokes this worker in ``migration_freeze_check`` mode with the freeze it was made for (``check_freeze``). It
prints the same metric as ``freeze_left_standing`` only when that freeze still stands with no hold recorded on it and
no live M3 holder of the migration lock (the run died or lost the lock), so a freeze nobody holds is never left
silent; else nothing. It writes nothing and takes no lock; a failed read prints the metric (``freeze_unread``), then
raises, as the hold check does.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, ClassVar, Final

from botocore.exceptions import BotoCoreError, ClientError

from jobs.retention import registries
from jobs.retention.exports import erasure_holder
from jobs.retention.runs import WAITING_FOR_MIGRATION, walk_scope
from shared import migration_freeze, migration_lock, ops_alerts
from shared.logging import logger

#: How long a run waits between two tries of a held lock.
WAIT_SECONDS: Final = 30
#: The most tries in one invocation (``WAIT_SECONDS`` apart: about 13 minutes of a 15-minute invocation), whatever
#: the clock answers: every wait is finite.
MAX_TRIES: Final = 26


class WaitedTooLong(registries.NeedsAnAdmin):
    """The run waited for the migration lock past its cap (handler.py ``MAX_LOCK_WAITS``): it fails, named, its row
    saying what to do."""

    what_to_do: ClassVar[str] = ('the migration lock was held for over two weeks (by a migration step, or another run '
                                 "of the deployment's scope): once its holder ends (or its lock goes stale), start this "
                                 'erasure again (a retention window needs nothing: the next daily run covers it)')


def holds(run: dict[str, Any]) -> bool:
    """Whether the run holds the migration lock: a run of the deployment's scope (no workspace job; a default's job
    run as the deployment's scope past the mark too, runs.py ``walk_scope``), with its id."""
    return walk_scope(run) is None and bool(run.get('run_id'))


#: The run's name on the lock (the same across its hand-overs): the one it holds a workspace's export lock under.
holder_id = erasure_holder


#: What ``take`` answers: the run holds the lock and goes on; it holds it but too little of the invocation is left
#: (it hands over, its next invocation takes it again as its own: not a wait); another holder has it (it waits).
#: On a daily window's audit row when it ran nothing: the lock was held through its first invocation (handler.py).
SKIPPED_FOR: Final = WAITING_FOR_MIGRATION
HELD: Final = 'held'
HELD_LATE: Final = 'held_late'
HELD_AFTER_WAIT: Final = 'held_after_wait'
LOCKED_OUT: Final = 'locked_out'


def _take_once(table: Any, run: dict[str, Any], now: datetime, *, mark: bool, workspaces: Any) -> None:
    """One try: the lock taken, then, M3's hold standing (read only now, the lock free), freed again and
    ``MigrationLockHeld`` (a hold is no holder of the lock: nothing to mark wanted). A failed read of the row
    frees the lock and raises (fails closed, never read as not held: the job fails, named, and an admin reruns it)."""
    migration_lock.take(table, holder_id(run), now, mark=mark)
    if workspaces is None:
        return
    try:
        held = migration_freeze.held_until(workspaces, now) is not None
    except Exception:
        # a failed read takes nothing: the lock freed, best effort, and the read's own error raised
        release(table, run)
        raise
    if held:
        release(table, run)   # best effort: a lock left taken goes stale, never held through the whole hold
        raise migration_lock.MigrationLockHeld


def take(table: Any, run: dict[str, Any], time_left: Callable[[], bool], *,
         sleep: Callable[[float], None] | None = None, tries: int = MAX_TRIES, mark: bool = True,
         now: Callable[[], datetime] = lambda: datetime.now(UTC), workspaces: Any = None) -> str:
    """Take the lock for the run, waiting while another holder has it: ``HELD`` taken at once (or for a run that does
    not hold it), ``HELD_AFTER_WAIT`` taken after a wait with time left (the caller checks its job again first),
    ``HELD_LATE`` taken after a wait with too little of the invocation left, ``LOCKED_OUT`` when another holder still
    has it. At most ``tries`` tries (``MAX_TRIES``; every caller asks them all since 7.612.00, a daily window starting
    too). A refused try marks the lock as wanted (shared/migration_lock.py: a migration step, and the gone-copies job,
    yields to it before its next page or record) unless ``mark`` is False (no caller asks that since 7.612.00: a window
    starting marks too, so a holder that yields lets it run that day). With ``workspaces`` (voc-workspaces), a lock
    taken while M3's hold stands is freed and the try is refused (``_take_once``). An AWS error raises (the run fails as
    for any other read)."""
    if not holds(run):
        return HELD
    tries = max(1, min(tries, MAX_TRIES))
    for attempt in range(tries):
        try:
            _take_once(table, run, now(), mark=mark, workspaces=workspaces)
        except migration_lock.MigrationLockHeld:
            if attempt == tries - 1 or not time_left():
                break
            (sleep or time.sleep)(WAIT_SECONDS)
        else:
            # Taken after a wait with too little of the invocation left: hand over holding it rather than start a
            # page in the last seconds. Taken after a wait with time left: the caller checks its job again (another
            # delivery of it may have finished it meanwhile).
            if attempt == 0:
                return HELD
            return HELD_AFTER_WAIT if time_left() else HELD_LATE
    logger.info('The migration lock is held by another holder', extra={'mode': run.get('mode'), 'tries': tries})
    return LOCKED_OUT


def _quietly(operation: Callable[[Any, str, datetime], object], table: Any, run: dict[str, Any], action: str) -> None:
    """Renew or release the run's hold, best effort (as the erasure's other locks): a failure is logged by its type,
    and a lock left unrenewed or unreleased goes stale after ``STALE_AFTER``. Its answer (a renewal's: still held)
    is not read: the run's next step takes the lock again, as its own, and waits if it is another's."""
    if not holds(run):
        return
    try:
        operation(table, holder_id(run), datetime.now(UTC))
    except (ClientError, BotoCoreError) as error:
        logger.warning('Could not update the migration lock', extra={'action': action,
                                                                       'error_type': type(error).__name__})


def renew(table: Any, run: dict[str, Any]) -> None:
    """At a hand-over: renew the run's hold (a no-op when another holder has it)."""
    _quietly(migration_lock.renew, table, run, 'renew')


def release(table: Any, run: dict[str, Any]) -> None:
    """At the finish, completed or failed: free the run's hold (a no-op when another holder has it)."""
    _quietly(migration_lock.release, table, run, 'release')


#: The schedule's mode (handler.py) and the metric it prints, its error type the hold's reason (7.534.00).
MODE_HOLD_CHECK: Final = 'migration_hold_check'
HOLD_PAST_MAX_METRIC: Final = ops_alerts.MIGRATION_HOLD_PAST_MAX_METRIC   # its alarm's, one home
HOLD_PAST_MAX: Final = 'hold_past_max'
HOLD_UNREAD: Final = 'hold_unread'


def check_hold(workspaces: Any, event: dict[str, Any], now: datetime) -> dict[str, str]:
    """The alarm's check (``MODE_HOLD_CHECK``): ``HOLD_PAST_MAX_METRIC`` once, and ``hold_past_max``, only when M3's
    freeze row stands with the event's ``freeze_holder`` and ``hold_until`` and that end has passed; else
    ``nothing_to_do`` (an event naming no hold, no voc-workspaces, the row gone or another's, a hold recorded again
    since, or the end still ahead). A failed read is counted (``HOLD_UNREAD``), then raises."""
    holder, until = event.get('freeze_holder'), event.get('hold_until')
    if workspaces is None or not isinstance(holder, str) or migration_freeze.aware_time(until) is None:
        # 7.540.00: no hold named, or an end that cannot be read (none, or no time): nothing to read
        return {'status': 'nothing_to_do'}
    try:
        row = migration_freeze.hold_row(workspaces)
    except Exception as error:
        registries.emit(HOLD_PAST_MAX_METRIC, HOLD_UNREAD)
        logger.warning("M3's hold could not be read at its end", extra={'error_type': type(error).__name__})
        raise
    if row is None or row.get('holder') != holder or row.get(migration_freeze.HOLD_UNTIL) != until:
        return {'status': 'nothing_to_do'}
    end = migration_freeze.hold_end(row)   # the take's own reader (its cap)
    if end is None or end > now:
        return {'status': 'nothing_to_do'}
    registries.emit(HOLD_PAST_MAX_METRIC, HOLD_PAST_MAX)
    logger.warning('M3\'s hold is past its end: resume or roll back', extra={'freeze_holder': holder[:64]})
    return {'status': HOLD_PAST_MAX}


#: (7.603.00, precondition (j)) The freeze check's mode (handler.py; its schedule: scripts/workspaces/
#: migrate_hold_alarm.py ``freeze_schedule_name`` and ``freeze_check_input``) and its reasons, on the hold alarm's
#: metric.
MODE_FREEZE_CHECK: Final = 'migration_freeze_check'
FREEZE_LEFT_STANDING: Final = 'freeze_left_standing'
FREEZE_UNREAD: Final = 'freeze_unread'


def check_freeze(workspaces: Any, aggregates: Any, event: dict[str, Any], now: datetime) -> dict[str, str]:
    """The freeze check (``MODE_FREEZE_CHECK``), due a while after the last renewal of the run that froze: the hold
    alarm's metric once, as ``freeze_left_standing``, only when M3's freeze row still stands with the event's
    ``freeze_holder``, no hold is recorded on it (a recorded hold has its own alarm at its end) and the migration lock
    has no live M3 holder (the run died, or another job took the lock since; a resumed run holds it under a holder of
    its own, so any live ``migration-m3-`` holder is a live run); else ``nothing_to_do`` (no holder named, no
    voc-workspaces, the row gone or another's, a hold recorded, a run of M3's holding the lock).
    A failed read is counted (``FREEZE_UNREAD``), then raises."""
    holder = event.get('freeze_holder')
    if workspaces is None or aggregates is None or not isinstance(holder, str):
        return {'status': 'nothing_to_do'}
    try:
        row = migration_freeze.hold_row(workspaces)
        if row is None or row.get('holder') != holder or row.get(migration_freeze.HOLD_UNTIL) is not None:
            return {'status': 'nothing_to_do'}
        live = migration_lock.holder(aggregates, now)
    except Exception as error:
        registries.emit(HOLD_PAST_MAX_METRIC, FREEZE_UNREAD)
        logger.warning("M3's freeze could not be read at its check", extra={'error_type': type(error).__name__})
        raise
    if live is not None and live.startswith(migration_freeze.M3_HOLDER_PREFIX):
        return {'status': 'nothing_to_do'}
    registries.emit(HOLD_PAST_MAX_METRIC, FREEZE_LEFT_STANDING)
    logger.warning("M3's freeze is left standing with no run holding it: unfreeze, resume or roll back",
                   extra={'freeze_holder': holder[:64]})
    return {'status': FREEZE_LEFT_STANDING}

"""A discard's hold of the migration lock, page by page (M4, docs/multi-workspace.md "The discard"; shared/
migration_lock.py).

A discard (shared/workspace_deletes.py ``request_discard``) deletes the migration's ``default`` through this job. Its
request takes the migration lock as ``migration-discard-{d}#{token}`` (``discard_holder``, one token per request)
and keeps it until the job's first sweep page, which
takes it again as the same holder. From there each sweep page runs under the lock (``before_page``, taken; the page;
``after_page``, released), so an erasure of the deployment's scope, which holds the lock from its first step to its
last, waits for one page at most, never for the whole delete:

* ``before_page`` first reads who marked the lock as wanted (``migration_lock.wanted``): an erasure (any holder that
  is not ``migration-``) is let in first: the page waits ``WAIT_SECONDS`` and tries again, while it still has time;
  the page first lets go of a hold it still has (the request's, or one a hand-over cut short), so the erasure can
  take it; a mark of a ``migration-`` holder (an M2 step, M3) is not yielded to: neither runs on a ``deleting`` default
  (M2's page check, ``_still_migrating``; M3 refuses with no migrating default). Then it takes the lock (no mark of
  its own: nothing yields to a discard); held by another, it waits the same way. At most ``MAX_TRIES`` tries, and
  only while the invocation has time left: then ``OutOfTime``, and the job hands over at its checkpoint, so the
  next invocation tries again (a hand-over is a generation: at most ``MAX_TRIES`` x ``WAIT_SECONDS`` of an
  invocation's 15 minutes is spent waiting, and the job's 600 generations bound the whole wait);
* ``after_page`` releases it (a no-op once it is another's), and so does ``end`` when the job completes or fails.

A delete that is not a discard holds nothing (``for_job`` is None): its sweeps are unchanged.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from jobs.workspace_delete.sweeps import OutOfTime
from shared import migration_lock, workspace_deletes
from shared.erasure_jobs import release_quietly
from shared.logging import logger

#: How long a page waits before it tries the lock again (an erasure tries every 30 s: jobs/retention/
#: migration_hold.py ``WAIT_SECONDS``, so one wait lets a waiting erasure take it).
WAIT_SECONDS: Final = 35
#: The most tries before one page (``WAIT_SECONDS`` apart: about 12 minutes), whatever the clock says.
MAX_TRIES: Final = 20


@dataclass
class DiscardLock:
    """The migration lock as one discard holds it (the module docstring)."""

    table: Any
    holder: str
    time_left: Callable[[], bool]
    now: Callable[[], datetime]
    sleep: Callable[[float], None]

    def _yields(self) -> bool:
        """Whether an erasure (a holder that is not the migration's) marked the lock as wanted and has not taken it."""
        waiting = migration_lock.wanted(self.table, self.now())
        return waiting is not None and not waiting.startswith(migration_lock.MIGRATION_HOLDER_PREFIX)

    def before_page(self) -> None:
        """Hold the lock for the next page, or ``OutOfTime`` (the job hands over and tries again)."""
        for attempt in range(MAX_TRIES):
            if attempt:
                self.sleep(WAIT_SECONDS)  # between two tries only: never after the last
            if not self.time_left():
                break
            if self._yields():
                # Still held from the request (or a page a hand-over cut short): let the erasure in first.
                self.after_page()
            else:
                try:
                    migration_lock.take(self.table, self.holder, self.now(), mark=False)
                except migration_lock.MigrationLockHeld:
                    pass
                else:
                    return
        logger.info('Discard waits for the migration lock; handing over', extra={'holder': self.holder})
        raise OutOfTime

    def after_page(self) -> None:
        """Let go of the lock between two pages, best effort: a release that fails (a throttle) never takes a page's
        own outcome or the job's with it; a hold left behind goes stale after ``STALE_AFTER``."""
        release_quietly(lambda: migration_lock.release(self.table, self.holder, self.now()), 'discard page')

    def end(self) -> None:
        """Let go of the lock at the job's end (completed or failed): a no-op unless it still holds it."""
        self.after_page()


def for_job(row: Mapping[str, Any], table: Any, time_left: Callable[[], bool], now: Callable[[], datetime],
            sleep: Callable[[float], None]) -> DiscardLock | None:
    """The lock a discard job holds page by page (its row's ``discard`` mark), under its request's holder (the row's
    ``lock_holder``); None for any other delete, and for a discard row that names no holder of its own workspace's
    (the handler fails that job before any sweep: ``NO_HOLDER``)."""
    holder = workspace_deletes.discard_lock_holder(row)
    if not workspace_deletes.is_discard(row) or holder is None:
        return None
    return DiscardLock(table=table, holder=holder, time_left=time_left, now=now, sleep=sleep)


#: A discard's job row that names no lock holder of its own workspace's: failed before any sweep.
NO_HOLDER: Final = "The discard's job row names no migration lock holder of its own: it is not swept"

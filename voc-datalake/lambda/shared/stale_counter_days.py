"""The counter days the aggregator leaves stale while a workspace is not active (8.00.00, G114).

While a workspace is ``deleting`` the aggregator skips its stream records (lambda/aggregator/handler.py
``_skip_inactive_workspace_record``): its counters stop moving, so a delete that is then cancelled leaves them out of
step with the stored items. This records the day each skipped record counts under (its image's ``date``, the
aggregator's own bucket: both images of a MODIFY, the old image of a REMOVE, the new of an INSERT, today for an INSERT
with none, as the aggregator would count it) on the workspace's stale counter days, so the rebuild after the cancel
recounts exactly those days (jobs/aggregates_check/after_cancel.py): none missed, none recounted for nothing. Its row,
in voc-workspaces, beside the delete's job row (kept for good, day strings only)::

    WSDELETE / {ws}#STALE   stale_days (a string set)

A warm container writes each (workspace, day) once an hour (``REMEMBER_SECONDS``): one UpdateItem per new day, so a
burst of skipped records (the delete's own sweeps remove a workspace's items) costs a write per day, not per record.
The hour is far shorter than the time before the rebuild takes a day out (at the earliest the day after the cancel,
once the day has ended), so a later delete's skipped record of a day already taken out is written again, never
forgotten. A failed write raises, so the record fails and the stream retries it: a day is never lost to a throttled
write. A light module (the aggregator imports it on its hot path), apart from shared/workspace_deletes.py.
"""
from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from shared.aws import consistent_item
from shared.workspace_ids import is_workspace_id

__all__ = ['StaleDayRecorder', 'read_stale_days', 'record_days', 'record_stale_days', 'stale_days_key',
           'take_out_stale_days']

#: The delete job rows' partition (shared/workspace_deletes.py ``JOB_PARTITION``, LOCKSTEP: test_stale_counter_days.py).
DELETE_JOB_PARTITION: Final = 'WSDELETE'
STALE_SORT_SUFFIX: Final = '#STALE'
STALE_DAYS_FIELD: Final = 'stale_days'
_DAY: Final = re.compile(r'\d{4}-\d{2}-\d{2}\Z')
#: A container forgets the days it wrote past this many (the next write of one is a repeat, which changes nothing).
MAX_REMEMBERED: Final = 10_000
#: How long a container remembers a (workspace, day) it wrote (the module docstring).
REMEMBER_SECONDS: Final = 3600.0


def stale_days_key(ws: str) -> dict[str, str]:
    """The key of a workspace's stale counter days, ``WSDELETE`` / ``{ws}#STALE``; ValueError for an id that is not a
    workspace id."""
    if not is_workspace_id(ws):
        raise ValueError('not a workspace id')
    return {'pk': DELETE_JOB_PARTITION, 'sk': f'{ws}{STALE_SORT_SUFFIX}'}


def record_stale_days(workspaces: Any, ws: str, days: set[str]) -> None:
    """Add ``days`` to the workspace's stale counter days: one UpdateItem of ``stale_days`` alone (a string set's ADD:
    no read, nothing returned), the row made by the first. A failed write raises."""
    if days:
        workspaces.update_item(Key=stale_days_key(ws), UpdateExpression='ADD #days :days',
                               ExpressionAttributeNames={'#days': STALE_DAYS_FIELD},
                               ExpressionAttributeValues={':days': set(days)}, ReturnValues='NONE')


def read_stale_days(workspaces: Any, ws: str) -> set[str]:
    """The workspace's stale counter days now (strongly consistent; none when there is no row)."""
    found = consistent_item(workspaces, stale_days_key(ws), ('pk', 'sk', STALE_DAYS_FIELD)) or {}
    days = found.get(STALE_DAYS_FIELD)
    return {day for day in days if isinstance(day, str)} if isinstance(days, (set, frozenset)) else set()


def take_out_stale_days(workspaces: Any, ws: str, days: set[str]) -> None:
    """Take ``days`` out of the workspace's stale counter days once a rebuild recounted them (a set's DELETE, only
    those days: a day added meanwhile, by a later delete's skipped records, stays for that delete's own rebuild)."""
    if days:
        workspaces.update_item(Key=stale_days_key(ws), UpdateExpression='DELETE #days :days',
                               ConditionExpression='attribute_exists(pk)',
                               ExpressionAttributeNames={'#days': STALE_DAYS_FIELD},
                               ExpressionAttributeValues={':days': set(days)}, ReturnValues='NONE')


def _day(image: object) -> str | None:
    day = image.get('date') if isinstance(image, Mapping) else None
    return day if isinstance(day, str) and _DAY.fullmatch(day) else None


def record_days(event_name: object, new_image: object, old_image: object) -> set[str]:
    """The days a stream record moves counters on, as the aggregator buckets them (the module docstring)."""
    days = {day for day in (_day(new_image), _day(old_image)) if day is not None}
    if not days and event_name == 'INSERT':
        days.add(datetime.now(UTC).strftime('%Y-%m-%d'))   # the aggregator's _image_date fallback
    return days


class StaleDayRecorder:
    """``recorder(ws, days)``: the days this container has not written within ``REMEMBER_SECONDS``, written (one
    UpdateItem), then remembered."""

    def __init__(self, workspaces: Any, clock: Callable[[], float] = time.monotonic) -> None:
        self._workspaces = workspaces
        self._clock = clock
        self._lock = threading.Lock()
        self._written: dict[tuple[str, str], float] = {}

    def __call__(self, ws: str, days: Iterable[str]) -> None:
        now = self._clock()
        with self._lock:
            new = {day for day in days if self._due(ws, day, now)}
        if not new:
            return
        record_stale_days(self._workspaces, ws, new)
        with self._lock:
            if len(self._written) >= MAX_REMEMBERED:
                self._written.clear()
            self._written.update(dict.fromkeys(((ws, day) for day in new), now))

    def _due(self, ws: str, day: str, now: float) -> bool:
        last = self._written.get((ws, day))
        return last is None or now - last >= REMEMBER_SECONDS

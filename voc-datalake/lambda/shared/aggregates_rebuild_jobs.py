"""The aggregates rebuild an admin starts from Administration (8.00.00, G135; docs/processing-pipeline.md "Rebuilding
aggregates from Administration", docs/categories.md): its job rows, shared by the settings API (start, read) and its
worker (``voc-aggregates-rebuild``, jobs/aggregates_check/rebuild.py).

A rebuild recounts one scope's counters for a date range from the stored items and writes them as absolute values,
the operator script's own procedure (shared/aggregate_rebuild.py): it never deletes, a bucket that emptied is
zeroed, and every put is conditional on the row being unchanged since the job started.

Its rows sit in the scope's reprocess partition (``JOB#category_reprocess``, ``WS#{ws}#JOB#category_reprocess``),
ids ``ab_`` + the creation time in ms as 12 hex digits, and it takes that partition's one lock
(shared/reprocess_jobs.py ``claim_lock_for``): one replay of a scope at a time, so a rebuild never recounts what a
reprocess is still changing. Claim, checkpoint and finish are the reprocess jobs' own (a worker token, a stale lock
reclaimed after ``STALE_AFTER_SECONDS``); the progress is this module's (``PROGRESS``).
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any, Final

from shared import reprocess_jobs as jobs
from shared.dynamo_values import as_count
from shared.exceptions import ValidationError
from shared.ingest_tables import table_view
from shared.timestamps import now_iso
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

JOB_ID_PREFIX: Final = 'ab_'
JOB_ID_PATTERN: Final = re.compile(r'^ab_[0-9a-f]{12}\Z')
#: The notice's ``job_type`` (shared/job_notices.py): the rebuild panel listens for it.
JOB_TYPE: Final = 'aggregates_rebuild'
#: The widest range one job rebuilds (about a quarter).
MAX_RANGE_DAYS: Final = 92
#: What the worker counts as it goes.
PROGRESS: Final = ('days_done', 'items', 'rows_written', 'rows_unchanged', 'rows_zeroed', 'rows_conflicted',
                   'days_unsettled', 'days_too_large', 'days_empty')


def new_job_id(now: datetime) -> str:
    return jobs.new_job_id(now, JOB_ID_PREFIX)


def is_job_id(value: object) -> bool:
    return isinstance(value, str) and bool(JOB_ID_PATTERN.fullmatch(value))


def _day(value: object, name: str) -> date:
    if not isinstance(value, str):
        raise ValidationError(f'{name} must be a date (YYYY-MM-DD)')
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValidationError(f'{name} must be a date (YYYY-MM-DD)') from error
    if parsed.isoformat() != value:
        raise ValidationError(f'{name} must be a date (YYYY-MM-DD)')
    return parsed


def parse_range(body: dict[str, Any], today: date) -> tuple[str, str]:
    """``{date_from, date_to}``: both real days, ``date_from`` first, none after today, at most ``MAX_RANGE_DAYS``
    days (400 otherwise). No other field."""
    unknown = sorted(set(body) - {'date_from', 'date_to'})
    if unknown:
        raise ValidationError(f'Unknown field: {unknown[0]}')
    first, last = _day(body.get('date_from'), 'date_from'), _day(body.get('date_to'), 'date_to')
    if first > last:
        raise ValidationError('date_from must not be after date_to')
    if last > today:
        raise ValidationError('date_to must not be after today')
    if (last - first).days + 1 > MAX_RANGE_DAYS:
        raise ValidationError(f'A rebuild covers at most {MAX_RANGE_DAYS} days')
    return first.isoformat(), last.isoformat()


def days_between(first: str, last: str) -> list[str]:
    """Every day from ``first`` to ``last``, both included."""
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    return [(start + timedelta(days=offset)).isoformat() for offset in range((end - start).days + 1)]


def start_job(table: Any, *, date_from: str, date_to: str, started_by: str, started_by_sub: str, now: datetime,
              scope: WorkspaceScope | None = None) -> dict[str, Any] | None:
    """A queued job holding the scope's replay lock; None while another replay of the scope (a rebuild or a reprocess)
    is active."""
    job_id = new_job_id(now)
    if not jobs.claim_lock_for(table, job_id, now, scope):
        return None
    stamp = now_iso(now)
    item: dict[str, Any] = {
        'pk': jobs.job_partition(scope), 'sk': job_id, 'kind': JOB_TYPE, 'status': jobs.STATUS_QUEUED,
        'date_from': date_from, 'date_to': date_to, 'days_total': len(days_between(date_from, date_to)),
        **dict.fromkeys(PROGRESS, 0), 'started_by': started_by, 'started_by_sub': started_by_sub,
        'created_at': stamp, 'updated_at': stamp,
    }
    if scope is not None:
        item[WORKSPACE_FIELD] = scope.ws
    try:
        table_view(scope, table).put_item(item, ConditionExpression='attribute_not_exists(sk)')
    except Exception:
        jobs.release_lock(table, job_id, scope)
        raise
    return item


def latest_job(table: Any, scope: WorkspaceScope | None = None) -> dict[str, Any] | None:
    return jobs.get_latest_job(table, scope, prefix=JOB_ID_PREFIX)


def job_view(item: dict[str, Any]) -> dict[str, Any]:
    """The API's shape of a job (its cursor and worker token stay private)."""
    view: dict[str, Any] = {
        'job_id': item.get('sk'), 'status': item.get('status'), 'date_from': item.get('date_from'),
        'date_to': item.get('date_to'), 'days_total': as_count(item.get('days_total')),
        **{name: as_count(item.get(name)) for name in PROGRESS},
        'started_by': item.get('started_by', ''), 'created_at': item.get('created_at'),
        'updated_at': item.get('updated_at'),
    }
    for optional in ('finished_at', 'error', 'current_day'):
        if item.get(optional):
            view[optional] = item[optional]
    return view

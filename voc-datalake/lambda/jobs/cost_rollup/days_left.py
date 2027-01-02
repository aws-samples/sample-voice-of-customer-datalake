"""The deployment's cost days the migration's freeze left, rolled up again once it lifts (8.00.00).

While M3's freeze is set the rollup leaves ``DEPLOYMENT#COST`` (handler.py ``handle_event``). Until 8.00.00 a day left
was written by a later run only while it was still one of that run's two days back, so a freeze over more than a run
left a day to a manual backfill, and one that nobody ran within the log groups' 30 days was the deployment's cost
uncounted for good. Now each run that leaves the deployment's row records its days in one row,
``DEPLOYMENT#COST`` / ``DAYS_LEFT`` (``days``: ISO dates, sorted; ``updated_at``), and the first run that is not frozen
rolls them up beside its own and keeps only those it could not write. A day older than ``MAX_DAYS_BACK`` when it is
owed can no longer be read (its lines are gone): it is dropped, logged and counted (``CostRollupDaysLost``).

The row's sort key is no date, so the route's range reads (shared/platform_costs.py ``deployment_rows``) never meet
it. Read by one GetItem, written by one whole-item PutItem (the job's grants: lib/stacks/cost-rollup-worker.ts).
"""
from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from typing import Any, Final

from shared.logging import logger, metrics
from shared.platform_costs import DEPLOYMENT_COST_PARTITION

#: The row's key, in the deployment's cost partition.
DAYS_LEFT_KEY: Final = {'pk': DEPLOYMENT_COST_PARTITION, 'sk': 'DAYS_LEFT'}
DAYS_LOST_METRIC: Final = 'CostRollupDaysLost'


def read_days_left(aggregates: Any) -> list[date]:
    """The days the row lists (none: no row), sorted; a value that is no ISO date is dropped (logged). A read that
    fails raises (ClientError, BotoCoreError): the caller writes nothing of the row then."""
    item = aggregates.get_item(Key=dict(DAYS_LEFT_KEY), ConsistentRead=True).get('Item') or {}
    days: set[date] = set()
    for value in item.get('days') or []:
        try:
            days.add(date.fromisoformat(str(value)))
        except ValueError:
            logger.warning('A day the freeze left is not a date: dropped', extra={'value': str(value)[:32]})
    return sorted(days)


def owed_days(left: Iterable[date], today: date, max_days_back: int) -> tuple[list[date], list[date]]:
    """``left`` split into the days a run can still roll up (over, at most ``max_days_back`` back) and those it no
    longer can (their lines are past the log groups' retention)."""
    owed = [day for day in left if 1 <= (today - day).days <= max_days_back]
    lost = [day for day in left if (today - day).days > max_days_back]
    return owed, lost


def count_lost(lost: list[date]) -> None:
    """Log and count the days dropped for good (``DAYS_LOST_METRIC``): the deployment's cost of each is uncounted."""
    if not lost:
        return
    logger.warning("Days the freeze left are past the logs' retention: the deployment's cost of each is uncounted",
                   extra={'days': [day.isoformat() for day in lost]})
    metrics.add_metric(name=DAYS_LOST_METRIC, unit='Count', value=len(lost))


def write_days_left(aggregates: Any, days: Iterable[date], now_iso: str) -> None:
    """The row, whole: ``days`` sorted (an empty list once every day is written)."""
    aggregates.put_item(Item={**DAYS_LEFT_KEY, 'days': sorted({day.isoformat() for day in days}),
                              'updated_at': now_iso})

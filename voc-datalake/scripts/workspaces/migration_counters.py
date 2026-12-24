"""3h-M3, the opening's counters (7.603.00; docs/multi-workspace.md "What moves", the Counters row; migrate_opening.py
``OpeningSteps.counters``): default's counters rebuilt from its items, in the run's hold, after the routes and before
step 7's last check.

Default's counters are not copied and not counted from the stream (the aggregator skips a workspace that is not
active, and default stays ``migrating`` until the close). So the opening builds them, as Gold is rebuildable (TENETS.md
D2, D3), with scripts/retention/rebuild_aggregates.py's own bucketing (the aggregator's ``counter_dimensions``):

1. **The stream drained** (the rebuild's ``--allow-recent`` rule): the aggregator's stream mappings each
   ``Enabled`` with no failed last processing (``lambda:ListEventSourceMappings``: a disabled or failing mapping
   shows no ``IteratorAge`` while records still wait, ``stream_mapping_not_live``), and its ``IteratorAge`` (AWS/Lambda,
   its function's maximum over the last ``AGE_WINDOW``) under ``DRAINED_BELOW_MS`` at every point, or no datapoint
   (an enabled mapping with nothing to read invokes nothing). A caught-up stream reports a small age for each batch it
   reads (the delta's own copies included, which it skips), so the bound is seconds, not zero. Anything else refuses
   ``stream_not_drained``; a read that cannot be made refuses ``iterator_age_unread``, and no aggregator function
   among the stacks' refuses ``aggregator_not_found`` before either read (7.610.00). The step's two new reads
   (``cloudwatch:GetMetricData`` and ``lambda:ListEventSourceMappings``, neither scoped by resource in IAM) are named
   in TENETS.md tenet 6's row with the cut-over operator's other grants.
2. **One strongly consistent pass of voc-feedback**, bucketing default's items and the deployment's at once
   (``rebuild_aggregates.recompute_many``), the run's hold renewed every ``RENEW_EVERY`` items, and so through the
   read of default's stored rows and the writes after it (a lost hold stops ``lock_lost``).
3. **Every metric's totals equal to the deployment's at the mark** (the design's acceptance rule): default's counters,
   as its items give them, against the deployment's, as its items give them (the deployment's stored rows are not the
   yardstick: they are the stream's increments and may have drifted, which a rebuild exists to fix). Any difference
   refuses ``counters_differ`` (how many rows and which families; never a value).
4. **Written** as the rebuild writes them (absolute, conditional puts under ``WS#{d}#``; rows on a rebuilt date the
   items no longer give zeroed; the earliest-date watermark lowered). A row the aggregator wrote since the pass
   started refuses ``counters_conflicted`` (none is expected: default is not active).

5. **The deployment's drift, a note**: the deployment's own stored
   counter rows read (``rebuild.load_existing``, the same filtered Scan of voc-aggregates as default's: no new grant)
   and compared with its items' totals from the pass; every metric family where they differ is named in the answer
   (``drift``, the families' names as codes, and ``drift_rows``; a stored row not 0 on a date no item counts drifts
   too), so the owner sees it before default opens on rebuilt counters. It is read after default's writes and never
   refuses: default's counters are its items', which the step has already checked (a fault in its read leaves it
   unread, ``drift_unread``; only a lost hold stops, as anywhere in the step).

It never yields to an erasure waiting for the lock (the design: the rebuild runs inside the hold, which the erasure
waits out). Its answer is ``ready`` with a ``summary`` of counts, or the refusal by reason.
"""
from __future__ import annotations

import logging
import os
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))   # this folder

import migrate_hold_alarm as hold_alarm  # this folder: the stacks' resource lookup
from retention_tools import rebuild, scan_all  # this folder: scripts/retention/'s rebuild and Scan, typed

from shared.ws_repo import WorkspaceScope

LOGGER: Final = logging.getLogger(__name__)
READY: Final = 'ready'
REFUSED: Final = 'refused'
STREAM_NOT_DRAINED: Final = 'stream_not_drained'
STREAM_MAPPING_NOT_LIVE: Final = 'stream_mapping_not_live'
ITERATOR_AGE_UNREAD: Final = 'iterator_age_unread'
#: No function of the aggregator's construct among the stacks' (``aggregator_name``): nothing to read the stream of.
AGGREGATOR_NOT_FOUND: Final = 'aggregator_not_found'
COUNTERS_DIFFER: Final = 'counters_differ'
COUNTERS_CONFLICTED: Final = 'counters_conflicted'
LOCK_LOST: Final = 'lock_lost'
#: The aggregator's function in the stacks (lib/stacks/processing-stack-consolidated.ts ``AggregationProcessor``).
AGGREGATOR_LOGICAL_PREFIX: Final = 'AggregationProcessor'
#: How far back ``IteratorAge`` is read, its period, and the age (ms) under which a point reads as caught up.
AGE_WINDOW: Final = timedelta(minutes=15)
AGE_PERIOD_SECONDS: Final = 60
DRAINED_BELOW_MS: Final = 30_000
#: A stored counter row's attributes that are not its counters (every other number is one).
ROW_FIELDS: Final = frozenset({'pk', 'sk', 'updated_at', 'metric_type', 'ttl'})
#: The hold renewed once per this many items of the pass (about a Scan page).
RENEW_EVERY: Final = 1000


class LockLost(RuntimeError):
    """The run's hold was lost during the pass."""


def drained(points: Iterable[float] | None) -> bool | None:
    """The stream's state from ``IteratorAge``'s maxima (its mappings read live first): True when every point is under
    ``DRAINED_BELOW_MS`` (or there is none), False when any is not, None when it was not read."""
    if points is None:
        return None
    return all(point < DRAINED_BELOW_MS for point in points)


def mappings_live(lambda_client: Any, function_name: str) -> bool | None:
    """Whether every stream mapping of the aggregator is ``Enabled`` with no failed last processing (at least one):
    None on an AWS error (not read, so never drained)."""
    try:
        mappings = lambda_client.list_event_source_mappings(FunctionName=function_name).get('EventSourceMappings')
    except Exception as error:  # noqa: BLE001 - any error: not read, so never live (logged by its type, then None)
        LOGGER.warning('the stream mappings of %s could not be read (%s)', function_name, type(error).__name__)
        return None
    if not mappings:
        return False
    return all(mapping.get('State') == 'Enabled' and str(mapping.get('LastProcessingResult') or 'OK') in ('OK',
               'No records processed') for mapping in mappings)


def iterator_age_points(cloudwatch: Any, function_name: str, now: datetime) -> list[float] | None:
    """The aggregator's ``IteratorAge`` maxima over ``AGE_WINDOW`` (one GetMetricData call), or None on an AWS error
    or a partial answer."""
    try:
        answer = cloudwatch.get_metric_data(
            MetricDataQueries=[{'Id': 'age', 'ReturnData': True, 'MetricStat': {
                'Metric': {'Namespace': 'AWS/Lambda', 'MetricName': 'IteratorAge',
                           'Dimensions': [{'Name': 'FunctionName', 'Value': function_name}]},
                'Period': AGE_PERIOD_SECONDS, 'Stat': 'Maximum'}}],
            StartTime=now - AGE_WINDOW, EndTime=now)
    except Exception as error:  # noqa: BLE001 - any error: not read, so never drained (logged by its type, then None)
        LOGGER.warning('the IteratorAge of %s could not be read (%s)', function_name, type(error).__name__)
        return None
    results = answer.get('MetricDataResults') or []
    if len(results) != 1 or results[0].get('StatusCode') != 'Complete':
        return None
    return [float(value) for value in results[0].get('Values') or []]


class _Renewal:
    """The run's hold renewed once every ``RENEW_EVERY`` calls (a lost hold raises ``LockLost``)."""

    def __init__(self, renew: Callable[[], bool]) -> None:
        self.renew, self.count = renew, 0

    def __call__(self) -> None:
        self.count += 1
        if self.count % RENEW_EVERY == 0 and not self.renew():
            raise LockLost

    def page(self) -> None:
        """Before a Scan page: renewed at once (a filtered Scan can page far with few rows)."""
        if not self.renew():
            raise LockLost


def _renewing(items: Iterable[dict], tick: Callable[[], None]) -> Iterator[dict]:
    for item in items:
        tick()
        yield item


def _drift(deployment: rebuild.Plan) -> list[rebuild.RowKey]:
    """The deployment's rows whose stored values differ from its items' totals: a stored row on a counted date that
    the items no longer give counts as 0 (``deployment``'s stored rows loaded and zeroed first), a missing one as 0
    too, and a stored row not 0 on a date no item counts any more drifts as well."""
    keys = set(deployment.targets) | set(deployment.existing)
    return sorted(key for key in keys if _counters(deployment.existing.get(key) or {}) != _counters(
        deployment.targets.get(key) or {}))


def _counters(row: Mapping[str, Any]) -> dict[str, Any]:
    """A row's counter attributes (every number but ``ROW_FIELDS``, a bool never one), a 0 left out: one rule for a
    stored row and an items' total alike, so a missing attribute reads as 0."""
    return {name: value for name, value in row.items() if name not in ROW_FIELDS and not isinstance(value, bool)
            and isinstance(value, (int, Decimal)) and value != 0}


def drift_code(family: str) -> str:
    """A metric family's name as a code: ``METRIC#daily_source#*`` is ``daily_source``."""
    return family.removeprefix(rebuild.METRIC_PREFIX).removesuffix('#*')


def _noted(aggregates: Any, deployment: rebuild.Plan, tick: _Renewal) -> dict[str, Any]:
    """The drift's note (the module docstring's step 5), after default's writes: its stored rows read, the hold renewed
    as for the pass (a lost hold raises LockLost); any other fault leaves the note unread (``drift_unread``), never the
    step's stop."""
    try:
        rebuild.load_existing(aggregates, deployment, each=tick, page=tick.page)
    except LockLost:
        raise
    except Exception:  # noqa: BLE001 - a note: never the step's fault
        return {'drift_unread': True}
    rebuild.zero_targets(deployment)
    drift = _drift(deployment)
    if not drift:
        return {}
    return {'drift': sorted({drift_code(rebuild.family(pk)) for pk, _day in drift}), 'drift_rows': len(drift)}


def _differ(default: rebuild.Plan, deployment: rebuild.Plan) -> list[rebuild.RowKey]:
    """The rows whose totals differ between default and the deployment (a row in one only included)."""
    keys = set(default.targets) | set(deployment.targets)
    return sorted(key for key in keys if default.targets.get(key) != deployment.targets.get(key))


def rebuild_counters(feedback: Any, aggregates: Any, default: str, *, stream_drained: bool | None,
                     renew: Callable[[], bool], now: Callable[[], datetime],
                     mappings: bool | None = True) -> dict[str, Any]:
    """The module docstring's steps 1 to 4 for ``default``: its answer. ``mappings``: ``mappings_live``'s answer."""
    if stream_drained is None or mappings is None:
        return {'status': REFUSED, 'reason': ITERATOR_AGE_UNREAD}
    if not mappings:
        return {'status': REFUSED, 'reason': STREAM_MAPPING_NOT_LIVE}
    if not stream_drained:
        return {'status': REFUSED, 'reason': STREAM_NOT_DRAINED}
    started = now()
    ours, theirs = rebuild.Plan(scope=WorkspaceScope(default)), rebuild.Plan(scope=None)
    tick = _Renewal(renew)
    try:
        rebuild.recompute_many(_renewing(scan_all(feedback, ConsistentRead=True), tick), (ours, theirs),
                               (None, None), started.isoformat())
        differ = _differ(ours, theirs)
        if differ:
            return {'status': REFUSED, 'reason': COUNTERS_DIFFER, 'rows_differing': len(differ),
                    'families': sorted({rebuild.family(pk) for pk, _day in differ})[:20]}
        rebuild.load_existing(aggregates, ours, each=tick, page=tick.page)
        rebuild.zero_targets(ours)
        rebuild.write_rows(aggregates, ours, started.isoformat(), apply=True, each=tick)
    except LockLost:
        return {'status': REFUSED, 'reason': LOCK_LOST}
    if ours.conflicted:
        return {'status': REFUSED, 'reason': COUNTERS_CONFLICTED, 'rows_conflicted': len(ours.conflicted)}
    rebuild.write_watermark(aggregates, ours, started.isoformat(), apply=True)
    items = ours.feedback_scanned - ours.workspace_items - ours.unscoped_items   # default's own
    try:
        noted = _noted(aggregates, theirs, tick)
    except LockLost:
        return {'status': REFUSED, 'reason': LOCK_LOST}
    return {'status': READY, 'summary': {'items': items, 'rows': len(ours.targets),
                                         'rows_written': sum(ours.written.values()),
                                         'rows_zeroed': sum(ours.zeroed.values()), 'dates': len(ours.dates)},
            **noted}


def aggregator_name(resources: Iterable[Mapping[str, Any]]) -> str | None:
    """The aggregator's function name from the stacks' resources (the one Lambda of its construct), or None."""
    return hold_alarm.physical_id(list(resources), 'AWS::Lambda::Function', AGGREGATOR_LOGICAL_PREFIX)


def aggregator_environment(*, aggregates_table: str, workspaces_table: str) -> None:
    """What the aggregator's module reads at import (lambda/aggregator/handler.py): its two tables' names, set for
    this process (the caller's session gives the region, ``AWS_DEFAULT_REGION``)."""
    os.environ['AGGREGATES_TABLE'] = aggregates_table
    os.environ['WORKSPACES_TABLE'] = workspaces_table


def counters_for(aws: Any, resources: Iterable[Mapping[str, Any]], feedback: Any, aggregates: Any, holder: str,
                 now: Callable[[], datetime]) -> Callable[[Any, str], Mapping[str, Any]]:
    """``OpeningSteps.counters`` on boto3: given the held store and default's id, the rebuild above, the hold
    renewed as ``holder`` (the run's) during it. The caller sets ``aggregator_environment`` first."""
    resources = list(resources)

    def counters(held: Any, default: str) -> Mapping[str, Any]:
        name = aggregator_name(resources)
        if name is None:   # (7.610.00) said as such, not as an iterator age that could not be read
            return {'status': REFUSED, 'reason': AGGREGATOR_NOT_FOUND}
        live = mappings_live(aws.client('lambda'), name)
        points = None if not live else iterator_age_points(aws.client('cloudwatch'), name, now())
        return rebuild_counters(feedback, aggregates, default, stream_drained=drained(points) if live else True,
                                mappings=live, renew=lambda: bool(held.renew_lock(holder)), now=now)

    return counters

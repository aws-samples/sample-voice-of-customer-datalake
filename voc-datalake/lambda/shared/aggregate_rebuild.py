"""The counters' recount from the stored items, as absolute values: one home for the operator's rebuild, the daily
aggregates reconciliation and the admin-started rebuild (8.00.00, G134/G135; docs/processing-pipeline.md "Rebuilding
aggregates for a window").

Moved here from scripts/retention/rebuild_aggregates.py (which imports every name below from this module, so its CLI,
its callers, scripts/workspaces/migration_counters.py among them, and its tests are unchanged), so the two Lambdas that
recount (``voc-aggregates-check``, ``voc-aggregates-rebuild``: jobs/aggregates_check/) run exactly the script's
bucketing.

* RECOMPUTE FROM SOURCE: every item is bucketed by the aggregator's own ``counter_dimensions`` (shared/counter_dimensions.py,
  the one derivation the aggregator calls, never re-derived), so the rows land on exactly the pks the read paths query. The
  running average (``METRIC#daily_sentiment_avg``) gets ``sum`` and ``count`` from the items that carry a non-zero
  score, the aggregator's ``if sentiment_score:`` rule. One scope per plan: the deployment's counters from its items
  only, or one workspace's (``WS#{ws}#METRIC#…``) from its items only; an item of another scope is counted out, and a
  ``WS#`` key naming no workspace is counted in neither.
* ABSOLUTE ``put_item``, NEVER A DELTA (``write_rows``), each put conditional on the row being unchanged since the run
  started, so an aggregator write that lands meanwhile is reported, never overwritten.
* ZERO, NEVER DELETE (``zero_targets``): a stored row on a rebuilt date that the recount did not produce gets
  ``count: 0``. A persona row whose bucket is not an archetype (``PERSONA_ARCHETYPES``) is zeroed on every date of the
  plan's window, rebuilt or not: no item can produce one under the current axis, so it is a row the pre-6.x
  ``persona_name`` derivation wrote, which no reversal brings down since 8.00.00 (G132).
* The earliest-data watermark is lowered to the oldest rebuilt date (``write_watermark``), and, for a window that runs
  to the newest data (no end), the day the per-source category counters are whole from to its first day
  (``write_source_counters_from``, shared/source_counters_from.py; 8.00.00, the threshold trigger over sources).
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from shared.counter_dimensions import counter_dimensions, get_metric_type, image_score
from shared.dynamodb_errors import is_conditional_check_failure
from shared.earliest_date import lower_watermark_request, parse_iso_date
from shared.feedback import PERSONA_ARCHETYPES, PERSONA_PREFIX
from shared.feedback_rekey import is_moved_original
from shared.metric_keys import (
    DAILY_TOTAL_PK,
    METRIC_PARTITION_PREFIX,
    SENTIMENT_AVG_PK,
    WORKSPACE_COUNTER_ATTRIBUTE,
    counter_listing_partition,
    metric_partition,
    metric_type_partition,
)
from shared.source_counters_from import lower_request as lower_source_counters_from_request
from shared.ws_repo import WorkspaceScope, partition_scope, ws_table

#: Every counter partition's start (shared/metric_keys.py spells it).
METRIC_PREFIX = METRIC_PARTITION_PREFIX
TTL_ATTRIBUTE = 'ttl'

RowKey = tuple[str, str]  # (pk, sk): the deployment's spelling of the pk, a date


@dataclass
class CounterRewrite:
    """What a counter rebuild compares and what its conditional writes did, shared by the feedback aggregates'
    `Plan` and Radar's (scripts/retention/rebuild_radar_counters.py `RadarPlan`): each row's target and what the Scan
    read of it, then per counter family the rows written, already right, zeroed, and the rows a live write moved."""
    targets: dict[RowKey, dict[str, Any]] = field(default_factory=dict)
    existing: dict[RowKey, dict[str, Any]] = field(default_factory=dict)
    written: Counter = field(default_factory=Counter)
    unchanged: Counter = field(default_factory=Counter)
    zeroed: Counter = field(default_factory=Counter)
    conflicted: list[RowKey] = field(default_factory=list)


@dataclass
class Plan(CounterRewrite):
    """What the recount found, and what the writes did."""
    #: The counters recounted: the deployment's (None), or one workspace's.
    scope: WorkspaceScope | None = None
    #: `--from` / `--to` (None: open): the dates a persona row of the old axis is zeroed on (`zero_targets`).
    window: tuple[str | None, str | None] = (None, None)
    feedback_scanned: int = 0
    #: Items of another scope (a workspace's in a deployment run; the deployment's or another workspace's in a
    #: workspace run, docs/multi-workspace.md): never in this run's counters.
    workspace_items: int = 0
    #: Items whose key starts `WS#` but names no workspace: counted nowhere, as the aggregator skips them.
    unscoped_items: int = 0
    undated_items: int = 0
    #: (8.00.00) Originals the feedback re-key moved (shared/feedback_rekey.py): their copies are counted, not they.
    moved_originals: int = 0
    outside_window: int = 0
    recent_items: int = 0
    newest_processed_at: str | None = None
    dates: set[str] = field(default_factory=set)
    untouched_existing_dates: set[str] = field(default_factory=set)
    watermark_written: bool = False
    #: The day the per-source counters are whole from, when this run lowered it (`write_source_counters_from`).
    source_counters_from: str | None = None


def family(pk: str) -> str:
    """The dimension a pk belongs to, for a summary: `METRIC#daily_source#web` -> `METRIC#daily_source#*`."""
    head, sep, _ = pk[len(METRIC_PREFIX):].partition('#')
    return f'{METRIC_PREFIX}{head}{"#*" if sep else ""}'


def _in_scope(item: dict, plan: Plan) -> bool:
    """Whether `item` counts in this plan's counters (its `pk` names the plan's scope); the others are counted on
    the plan: another scope's item (the aggregator counts it in that scope), or a `WS#` key naming no workspace
    (the aggregator skips it too)."""
    try:
        scope = partition_scope(item.get('pk'))
    except ValueError:
        plan.unscoped_items += 1
        return False
    if scope != plan.scope:
        plan.workspace_items += 1
        return False
    return True


def recompute(items: Iterable[dict], plan: Plan, window: tuple[str | None, str | None],
              recent_cutoff: str) -> None:
    """Bucket every dated item exactly as the aggregator's INSERT path would."""
    recompute_many(items, (plan,), window, recent_cutoff)


@dataclass
class _Buckets:
    """One plan's running counts while the items pass (``recompute_many``)."""
    counts: dict[RowKey, Counter] = field(default_factory=lambda: defaultdict(Counter))
    averages: dict[str, list[Decimal]] = field(default_factory=dict)


def _bucket(item: dict, plan: Plan, buckets: _Buckets, window: tuple[str | None, str | None],
            recent_cutoff: str) -> None:
    """One item into one plan's buckets, as the aggregator's INSERT path would (or counted out of it)."""
    plan.feedback_scanned += 1
    if not _in_scope(item, plan):
        return
    if is_moved_original(item):
        # (8.00.00) its copy is the review, counted once by its own row, as the aggregator counts it
        plan.moved_originals += 1
        return
    processed_at = item.get('processed_at')
    if isinstance(processed_at, str):
        if processed_at >= recent_cutoff:
            plan.recent_items += 1
        if plan.newest_processed_at is None or processed_at > plan.newest_processed_at:
            plan.newest_processed_at = processed_at
    day = item.get('date')
    if not isinstance(day, str) or parse_iso_date(day) is None:
        plan.undated_items += 1
        return
    if not _in_window(day, window):
        plan.outside_window += 1
        return
    plan.dates.add(day)
    for pk, attribute in counter_dimensions(item):
        buckets.counts[(pk, day)][attribute] += 1
    score = image_score(item)
    if score:
        running = buckets.averages.setdefault(day, [Decimal('0'), Decimal('0')])
        running[0] += Decimal(str(score))
        running[1] += 1


def recompute_many(items: Iterable[dict], plans: Iterable[Plan], window: tuple[str | None, str | None],
                   recent_cutoff: str) -> None:
    """``recompute`` for several plans (each its own scope) in one pass of the items (7.603.00: M3's counters
    rebuild default's and reads the deployment's from the same scan)."""
    each = [(plan, _Buckets()) for plan in plans]
    for item in items:
        for plan, buckets in each:
            _bucket(item, plan, buckets, window, recent_cutoff)
    for plan, buckets in each:
        for (pk, day), attributes in buckets.counts.items():
            plan.targets[(pk, day)] = dict(attributes)
        for day, (total, scored) in buckets.averages.items():
            plan.targets[(SENTIMENT_AVG_PK, day)] = {'sum': total, 'count': scored}


def scope_prefix(plan: Plan) -> str:
    """What the plan's stored counter rows start with before `METRIC#`: '' deployment-wide, `WS#{ws}#`."""
    return plan.scope.prefix if plan.scope is not None else ''


def remember_existing(plan: Plan, row: dict[str, Any]) -> None:
    """One stored counter row of the plan's scope, keyed by the deployment's spelling of its pk (the workspace prefix
    taken off), as the recount names its targets."""
    key = (str(row['pk']).removeprefix(scope_prefix(plan)), str(row['sk']))
    plan.existing[key] = row
    if key[1] not in plan.dates:
        plan.untouched_existing_dates.add(key[1])


def is_old_axis_persona_row(pk: str) -> bool:
    """A persona row whose bucket no item can produce under the current axis (`persona_bucket` closes it to
    PERSONA_ARCHETYPES): one the pre-6.x `persona_name` derivation wrote. ``pk`` in the deployment's spelling."""
    return pk.startswith(PERSONA_PREFIX) and pk.removeprefix(PERSONA_PREFIX) not in PERSONA_ARCHETYPES


def _in_window(day: str, window: tuple[str | None, str | None]) -> bool:
    first, last = window
    return not ((first and day < first) or (last and day > last))


def zero_targets(plan: Plan) -> None:
    """A stored row on a rebuilt date that the recount did not produce: count 0. And a persona row of the old axis
    on any date of the plan's window, rebuilt or not (the module docstring's ZERO, NEVER DELETE)."""
    avg_pk = SENTIMENT_AVG_PK
    for pk, day in plan.existing:
        if (pk, day) in plan.targets:
            continue
        if day in plan.dates:
            plan.targets[(pk, day)] = (
                {'sum': Decimal('0'), 'count': 0} if pk == avg_pk else {'count': 0})
            plan.zeroed[family(pk)] += 1
        elif is_old_axis_persona_row(pk) and _in_window(day, plan.window):
            plan.targets[(pk, day)] = {'count': 0}
            plan.zeroed[family(pk)] += 1


def desired_item(pk: str, day: str, values: dict[str, Any], now_iso: str,
                 scope: WorkspaceScope | None = None) -> dict[str, Any]:
    """The full row a put writes: values, `updated_at`, `metric_type` where the GSI needs it, no ttl; `pk` (the
    deployment's spelling) and `metric_type` named in the workspace with `scope`, as the aggregator names them; and
    `ws_counter` (7.616.00, P3-3: the scope's counters partition, on every row the aggregator writes for it; the
    deployment's `COUNTERS` since 8.00.00), so a rebuilt or zeroed row stays on `gsi2-by-workspace-counter`: it goes with
    a workspace's delete, and the next rebuild lists it."""
    item: dict[str, Any] = {'pk': metric_partition(scope, pk), 'sk': day, **values, 'updated_at': now_iso}
    metric_type = get_metric_type(pk)
    if metric_type:
        item['metric_type'] = metric_type_partition(scope, metric_type)
    item[WORKSPACE_COUNTER_ATTRIBUTE] = counter_listing_partition(scope)
    return item


def already_holds(existing: dict[str, Any] | None, desired: dict[str, Any]) -> bool:
    """True when the stored row already carries every target value, and no ttl."""
    if existing is None or TTL_ATTRIBUTE in existing:
        return False
    return all(existing.get(name) == value for name, value in desired.items() if name != 'updated_at')


def write_rows(aggregates_table, plan: Plan, started_iso: str, apply: bool,
               each: Callable[[], None] | None = None) -> None:
    """Put every target row whose stored value differs, unless an aggregator write beat us to it. ``each``
    (7.603.00): called once per row, before its put."""
    for (pk, day), values in sorted(plan.targets.items()):
        if each is not None:
            each()
        desired = desired_item(pk, day, values, started_iso, plan.scope)
        if already_holds(plan.existing.get((pk, day)), desired):
            plan.unchanged[family(pk)] += 1
            continue
        plan.written[family(pk)] += 1
        if not apply:
            continue
        condition = {
            'ConditionExpression': (
                'attribute_not_exists(pk) OR attribute_not_exists(updated_at) '
                'OR updated_at < :started'),
            'ExpressionAttributeValues': {':started': started_iso},
        }
        try:
            if plan.scope is None:
                aggregates_table.put_item(Item=desired, **condition)
            else:
                ws_table(plan.scope, aggregates_table).put_item(desired, **condition)
        except Exception as error:  # botocore ClientError; imported lazily with boto3
            if not is_conditional_check_failure(error):
                raise
            plan.written[family(pk)] -= 1
            plan.conflicted.append((pk, day))


def _lower(aggregates_table, plan: Plan, request: dict[str, Any]) -> bool:
    """One conditional `update_item` in the plan's scope; False when its condition refused it (already as old)."""
    try:
        if plan.scope is None:
            aggregates_table.update_item(**request)
        else:
            key = request.pop('Key')
            ws_table(plan.scope, aggregates_table).update_item(key, **request)
    except Exception as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def write_watermark(aggregates_table, plan: Plan, now_iso: str, apply: bool) -> None:
    """Lower the earliest-date watermark to the oldest rebuilt date (conditional)."""
    if not apply or not plan.dates:
        return
    request = lower_watermark_request(min(plan.dates), now_iso, plan.scope)
    plan.watermark_written = _lower(aggregates_table, plan, request)


def write_source_counters_from(aggregates_table, plan: Plan, window: tuple[str | None, str | None], now_iso: str,
                               apply: bool) -> None:
    """Lower the day the per-source category counters are whole from to the window's first day, when the window runs
    to the newest data (no `--to`; conditional: never later than recorded)."""
    first, last = window
    if not apply or not plan.dates or last is not None:
        return
    day = first or min(plan.dates)
    if _lower(aggregates_table, plan, lower_source_counters_from_request(day, now_iso, plan.scope)):
        plan.source_counters_from = day


def daily_total_sum(plan: Plan) -> int:
    """Sum of the recomputed `METRIC#daily_total` counts — must equal the dated items in the window."""
    total_pk = DAILY_TOTAL_PK
    return sum(int(values.get('count', 0)) for (pk, _), values in plan.targets.items() if pk == total_pk)

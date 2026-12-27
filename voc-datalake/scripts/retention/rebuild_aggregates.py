#!/usr/bin/env python3
"""Rebuild the METRIC# aggregate rows from the feedback table, as absolute values.

The supported repair from docs/processing-pipeline.md ("Rebuilding aggregates for a
window"). Use it when the aggregate counters no longer match the feedback they
summarise — on a deployment migrated from the old 90-day TTL, the METRIC# rows of
every date older than ~90 days are simply gone, and `/metrics/*` reports an empty
workspace while `/feedback` still lists every item.

For each date D with dated feedback (optionally limited to `--from`/`--to`):

1. RECOMPUTE FROM SOURCE. Every feedback item is bucketed by the aggregator's own
   `counter_dimensions` (imported from `lambda/aggregator/handler.py`, not
   re-derived), so the rows land on exactly the pks the read paths query: the daily
   total, per source / category / sentiment / persona archetype, `METRIC#urgent`,
   category+sentiment, and per subcategory. The running average
   (`METRIC#daily_sentiment_avg`) gets `sum` and `count` from the items of D that
   carry a non-zero score — the same `if sentiment_score:` rule the aggregator uses.
   ONE SCOPE PER RUN (docs/multi-workspace.md): by default the deployment's counters,
   from the deployment's items only (an item of a workspace, a `WS#…` key, is left
   out, as the aggregator counts it in its workspace); with `--workspace ws_…` that
   workspace's counters (`WS#{ws}#METRIC#…`, `metric_type` `WS#{ws}#<type>`, its own
   watermark `WS#{ws}#METRIC#meta`), from that workspace's items only, every row put
   through the workspace layer (`ws_table`). A `WS#` key naming no workspace is
   counted in neither and reported.
2. ABSOLUTE `put_item`, NEVER A DELTA: `{pk, sk: D, count, updated_at}` plus
   `metric_type` on the source and persona partitions (the `gsi1-by-metric-type`
   index `/metrics/sources` and `/metrics/personas` read). No `ttl`: metric rows are
   kept indefinitely.
3. ZERO, NEVER DELETE: a METRIC# row already stored for a rebuilt date that the
   recompute did not produce is written with `count: 0` (and `sum: 0` for the
   average), so a bucket that legitimately emptied stops reporting its old count.
   A persona row whose bucket is not an archetype (`PERSONA_ARCHETYPES`) is zeroed on
   EVERY date of the window, rebuilt or not: no item can produce one under the current
   axis, so it is a row the pre-6.x `persona_name` derivation wrote, which no reversal
   brings down since 8.00.00 (run once after the upgrade: CHANGELOG 8.00.00, Upgrade
   notes).
4. The earliest-data watermark (`METRIC#meta / earliest_date`) is lowered to the
   oldest rebuilt date, so `days=0` (all time) reaches it.

SAFE NEXT TO THE LIVE AGGREGATOR, and why:

* The aggregator's dedupe claim is per STREAM RECORD (`aggregator#stream#{eventID}`
  in the idempotency table), not per feedback item, and it only guards a redelivered
  INSERT record. The rebuild consumes no stream records, so it has no claim to write;
  later events stay correct on top of absolute values — a new INSERT increments, a
  MODIFY reverses the item's old buckets (which the rebuild counted, being the
  item's current state) and applies the new ones, a REMOVE decrements a row that now
  exists. Rebuilt days also re-enable edits the aggregator was declining on aged-out
  days (`_day_has_aggregates` reads `METRIC#daily_total`).
* An item whose INSERT record is still IN FLIGHT when the rebuild scans it would be
  counted twice (once here, once when the aggregator catches up). Stream records
  live at most 24 hours, so `--apply` refuses to run while any feedback item was
  processed within the last `--settle-hours` (default 24); `--allow-recent`
  overrides after checking the aggregator's IteratorAge is zero.
* An aggregator write landing on a row between this scan and its put would be
  overwritten. Every put is therefore CONDITIONAL on the row being unchanged since
  the rebuild started (`updated_at` older than the start, or absent); a refused put is
  reported as `changed during rebuild` and a re-run recomputes it.

DRY RUN BY DEFAULT: scans and prints a per-dimension summary. `--apply` writes.
Idempotent and resumable: a row already holding its target value is skipped, so a
re-run after an interruption writes only what is still missing. Never deletes.

Usage:
    python scripts/retention/rebuild_aggregates.py [--stack VocCoreStack] [--region us-west-2]
    python scripts/retention/rebuild_aggregates.py --apply --feedback-table T1 --aggregates-table T2
    python scripts/retention/rebuild_aggregates.py --from 2026-02-01 --to 2026-02-28   (one window)
    python scripts/retention/rebuild_aggregates.py --workspace ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8   (one workspace)
"""
import argparse
import os
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

# `retention_common` puts `lambda/` on the path for shared.* and aggregator.*.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from retention_common import is_conditional_failure, resolve_tables, scan_all, table_parser

from shared.earliest_date import lower_watermark_request, meta_partition, parse_iso_date
from shared.feedback import PERSONA_ARCHETYPES, PERSONA_PREFIX
from shared.metric_keys import (
    WORKSPACE_COUNTER_ATTRIBUTE,
    metric_partition,
    metric_type_partition,
    workspace_counter_partition,
)
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WorkspaceScope, partition_scope, ws_table

METRIC_PREFIX = 'METRIC#'
TTL_ATTRIBUTE = 'ttl'
DEFAULT_SETTLE_HOURS = 24

RowKey = tuple[str, str]  # (pk, sk)


def _aggregator() -> ModuleType:
    """`lambda/aggregator/handler.py`, imported for its bucketing — never re-derived.

    Deferred because the module reads `AGGREGATES_TABLE` at import; `main` sets it
    to the table being rebuilt before the first call.
    """
    from aggregator import handler

    return handler


@dataclass
class Plan:
    """What the recompute found, and what the writes did."""
    #: The counters rebuilt: the deployment's (None), or one workspace's (`--workspace`).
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
    outside_window: int = 0
    recent_items: int = 0
    newest_processed_at: str | None = None
    dates: set[str] = field(default_factory=set)
    targets: dict[RowKey, dict[str, Any]] = field(default_factory=dict)
    existing: dict[RowKey, dict[str, Any]] = field(default_factory=dict)
    untouched_existing_dates: set[str] = field(default_factory=set)
    written: Counter = field(default_factory=Counter)
    unchanged: Counter = field(default_factory=Counter)
    zeroed: Counter = field(default_factory=Counter)
    conflicted: list[RowKey] = field(default_factory=list)
    watermark_written: bool = False


def family(pk: str) -> str:
    """The dimension a pk belongs to, for the summary: `METRIC#daily_source#web` -> `METRIC#daily_source#*`."""
    head, sep, _ = pk[len(METRIC_PREFIX):].partition('#')
    return f'{METRIC_PREFIX}{head}{"#*" if sep else ""}'


def _in_scope(item: dict, plan: Plan) -> bool:
    """Whether `item` counts in this run's counters (its `pk` names the run's scope); the others are counted on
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


def _bucket(agg: ModuleType, item: dict, plan: Plan, buckets: _Buckets, window: tuple[str | None, str | None],
            recent_cutoff: str) -> None:
    """One item into one plan's buckets, as the aggregator's INSERT path would (or counted out of it)."""
    plan.feedback_scanned += 1
    if not _in_scope(item, plan):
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
    for pk, attribute in agg.counter_dimensions(item):
        buckets.counts[(pk, day)][attribute] += 1
    score = agg._image_score(item)
    if score:
        running = buckets.averages.setdefault(day, [Decimal('0'), Decimal('0')])
        running[0] += Decimal(str(score))
        running[1] += 1


def recompute_many(items: Iterable[dict], plans: Iterable[Plan], window: tuple[str | None, str | None],
                   recent_cutoff: str) -> None:
    """``recompute`` for several plans (each its own scope) in one pass of the items (7.603.00: M3's counters
    rebuild default's and reads the deployment's from the same scan)."""
    agg = _aggregator()
    each = [(plan, _Buckets()) for plan in plans]
    for item in items:
        for plan, buckets in each:
            _bucket(agg, item, plan, buckets, window, recent_cutoff)
    for plan, buckets in each:
        for (pk, day), attributes in buckets.counts.items():
            plan.targets[(pk, day)] = dict(attributes)
        for day, (total, scored) in buckets.averages.items():
            plan.targets[(agg.SENTIMENT_AVG_PK, day)] = {'sum': total, 'count': scored}


def _scope_prefix(plan: Plan) -> str:
    """What the run's stored counter rows start with before `METRIC#`: '' deployment-wide, `WS#{ws}#`."""
    return plan.scope.prefix if plan.scope is not None else ''


def load_existing(aggregates_table, plan: Plan, each: Callable[[], None] | None = None,
                  page: Callable[[], None] | None = None) -> None:
    """Every stored METRIC# counter row of the run's scope (the watermark excluded), keyed by the deployment's
    spelling of its pk (the workspace prefix taken off), as the recompute names its targets. ``each`` and ``page``
    (7.603.00): called once per row read and once before each Scan page (M3's counters renew their hold through them:
    a filtered Scan can page a long way with few rows)."""
    prefix = _scope_prefix(plan)
    rows = scan_all(
        aggregates_table, on_page=page,
        FilterExpression='begins_with(pk, :metric) AND pk <> :meta',
        ExpressionAttributeValues={':metric': f'{prefix}{METRIC_PREFIX}', ':meta': meta_partition(plan.scope)},
    )
    for row in rows:
        if each is not None:
            each()
        key = (row['pk'].removeprefix(prefix), row['sk'])
        plan.existing[key] = row
        if row['sk'] not in plan.dates:
            plan.untouched_existing_dates.add(row['sk'])


def is_old_axis_persona_row(pk: str) -> bool:
    """A persona row whose bucket no item can produce under the current axis (`persona_bucket` closes it to
    PERSONA_ARCHETYPES): one the pre-6.x `persona_name` derivation wrote. ``pk`` in the deployment's spelling."""
    return pk.startswith(PERSONA_PREFIX) and pk.removeprefix(PERSONA_PREFIX) not in PERSONA_ARCHETYPES


def _in_window(day: str, window: tuple[str | None, str | None]) -> bool:
    first, last = window
    return not ((first and day < first) or (last and day > last))


def zero_targets(plan: Plan) -> None:
    """A stored row on a rebuilt date that the recompute did not produce: count 0. And a persona row of the old
    axis on any date of the run's window, rebuilt or not (the module docstring's step 3)."""
    avg_pk = _aggregator().SENTIMENT_AVG_PK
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
    with `scope`, `ws_counter` (7.616.00, P3-3: the workspace's counters partition, on every row the aggregator writes
    for it), so a rebuilt or zeroed row stays on `gsi2-by-workspace-counter` and goes with the workspace's delete."""
    item: dict[str, Any] = {'pk': metric_partition(scope, pk), 'sk': day, **values, 'updated_at': now_iso}
    metric_type = _aggregator().get_metric_type(pk)
    if metric_type:
        item['metric_type'] = metric_type_partition(scope, metric_type)
    if scope is not None:
        item[WORKSPACE_COUNTER_ATTRIBUTE] = workspace_counter_partition(scope)
    return item


def _already_holds(existing: dict[str, Any] | None, desired: dict[str, Any]) -> bool:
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
        if _already_holds(plan.existing.get((pk, day)), desired):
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
            if not is_conditional_failure(error):
                raise
            plan.written[family(pk)] -= 1
            plan.conflicted.append((pk, day))


def write_watermark(aggregates_table, plan: Plan, now_iso: str, apply: bool) -> None:
    """Lower the earliest-date watermark to the oldest rebuilt date (conditional)."""
    if not apply or not plan.dates:
        return
    request = lower_watermark_request(min(plan.dates), now_iso, plan.scope)
    try:
        if plan.scope is None:
            aggregates_table.update_item(**request)
        else:
            key = request.pop('Key')
            ws_table(plan.scope, aggregates_table).update_item(key, **request)
    except Exception as error:
        if is_conditional_failure(error):
            return  # already as old or older
        raise
    plan.watermark_written = True


class RecentFeedbackError(RuntimeError):
    """`--apply` refused: items processed inside the settle window may still be in the stream."""


def run(feedback_table, aggregates_table, apply: bool, *,
        window: tuple[str | None, str | None] = (None, None),
        settle_hours: int = DEFAULT_SETTLE_HOURS, allow_recent: bool = False,
        now: Callable[[], datetime] = lambda: datetime.now(UTC), scope: WorkspaceScope | None = None) -> Plan:
    """Recompute, then (with `apply`) write, the counters of `scope` (None: the deployment's). The start instant is
    taken BEFORE the scan."""
    started = now()
    started_iso = started.isoformat()
    recent_cutoff = (started - timedelta(hours=settle_hours)).isoformat()
    plan = Plan(scope=scope, window=window)
    recompute(scan_all(feedback_table), plan, window, recent_cutoff)
    if apply and plan.recent_items and not allow_recent:
        raise RecentFeedbackError(
            f'{plan.recent_items} feedback items were processed in the last {settle_hours}h; '
            'their stream records may not be aggregated yet (double count). Wait, or check '
            'the aggregator IteratorAge is 0 and pass --allow-recent.')
    load_existing(aggregates_table, plan)
    zero_targets(plan)
    write_rows(aggregates_table, plan, started_iso, apply)
    write_watermark(aggregates_table, plan, started_iso, apply)
    return plan


def daily_total_sum(plan: Plan) -> int:
    """Sum of the recomputed `METRIC#daily_total` counts — must equal the dated items in the window."""
    total_pk = _aggregator().DAILY_TOTAL_PK
    return sum(int(values.get('count', 0)) for (pk, _), values in plan.targets.items() if pk == total_pk)


def summary_lines(plan: Plan, apply: bool) -> list[str]:
    """The human report: totals, then one line per dimension."""
    families = sorted(set(plan.written) | set(plan.unchanged) | set(plan.zeroed))
    item_totals: Counter = Counter()
    for (pk, _), values in plan.targets.items():
        item_totals[family(pk)] += int(values.get('count', 0))
    dated = (plan.feedback_scanned - plan.workspace_items - plan.unscoped_items - plan.undated_items
             - plan.outside_window)
    totals_sum = daily_total_sum(plan)
    other_scope = 'other scopes' if plan.scope is not None else 'workspace items'
    lines = [
        'APPLIED' if apply else 'DRY RUN (pass --apply to write)',
        f'  counters rebuilt:              {plan.scope.ws if plan.scope is not None else "the deployment"}',
        f'  feedback items scanned:        {plan.feedback_scanned}',
        *([f'  {other_scope + " (not counted):":<31}{plan.workspace_items}'] if plan.workspace_items else []),
        *([f'  WS# keys naming no workspace:  {plan.unscoped_items}'] if plan.unscoped_items else []),
        f'  dated items rebuilt:           {dated}',
        f'  undated items (not bucketed):  {plan.undated_items}',
        f'  items outside --from/--to:     {plan.outside_window}',
        f'  items processed in settle win: {plan.recent_items} (newest processed_at {plan.newest_processed_at})',
        f'  dates rebuilt:                 {len(plan.dates)}'
        + (f' ({min(plan.dates)} .. {max(plan.dates)})' if plan.dates else ''),
        (f'  sum of daily totals:           {totals_sum}'
        f' ({"MATCHES" if totals_sum == dated else "DIFFERS FROM"} dated items)'),
        (f'  existing METRIC# rows:         {len(plan.existing)}'
        f' ({len(plan.untouched_existing_dates)} dates with no dated feedback, left untouched'
        ' but for old-axis persona rows)'),
        f'  rows written (dry run: would): {sum(plan.written.values())}',
        f'  rows already correct:          {sum(plan.unchanged.values())}',
        f'  rows zeroed (not deleted):     {sum(plan.zeroed.values())}',
        f'  changed during rebuild:        {len(plan.conflicted)}'
        + (' (re-run to recompute them)' if plan.conflicted else ''),
        f'  earliest-date watermark:       {min(plan.dates) if plan.dates else "none"}'
        + (' (lowered)' if plan.watermark_written else ''),
        '  per dimension (rows write/same/zeroed, sum of counts):',
    ]
    lines.extend(
        f'    {name:<40} {plan.written[name]:>6} /{plan.unchanged[name]:>6} /{plan.zeroed[name]:>5}'
        f'   count={item_totals[name]}'
        for name in families)
    return lines


def _iso_day(value: str) -> str:
    if parse_iso_date(value) is None:
        raise argparse.ArgumentTypeError(f'{value!r} is not YYYY-MM-DD')
    return value


def _workspace(value: str) -> WorkspaceScope:
    """The operator's `--workspace`: a workspace id (`ws_` and a ULID), as the scope itself checks it."""
    if not is_workspace_id(value):
        raise argparse.ArgumentTypeError(f'{value!r} is not a workspace id (ws_ and 26 characters)')
    return WorkspaceScope(value)


def prepare_aggregator_env(aggregates_table: str, region: str | None) -> None:
    """The environment the aggregator module reads at import, set before its first use (only its pure bucketing is
    used). ``WORKSPACES_TABLE`` (a workspace record's status read) is never read by a rebuild, but the module reads
    the variable at import (8.00.00: a bare run of the script stopped there with a KeyError)."""
    os.environ['AGGREGATES_TABLE'] = aggregates_table
    os.environ.setdefault('WORKSPACES_TABLE', 'not-read-by-a-rebuild')
    if region:
        os.environ['AWS_DEFAULT_REGION'] = region
    os.environ.setdefault('POWERTOOLS_LOG_LEVEL', 'ERROR')
    os.environ.setdefault('POWERTOOLS_METRICS_NAMESPACE', 'VoC-RebuildAggregates')


def main(argv: list[str] | None = None) -> int:
    parser = table_parser((__doc__ or '').split('\n\n')[0])
    parser.add_argument('--from', dest='first', type=_iso_day, help='first date to rebuild (default: oldest)')
    parser.add_argument('--to', dest='last', type=_iso_day, help='last date to rebuild (default: newest)')
    parser.add_argument('--settle-hours', type=int, default=DEFAULT_SETTLE_HOURS,
                        help='refuse --apply if feedback was processed this recently (default 24)')
    parser.add_argument('--allow-recent', action='store_true',
                        help='apply even with recent feedback (check the aggregator IteratorAge first)')
    parser.add_argument('--workspace', type=_workspace, default=None,
                        help="rebuild this workspace's counters (WS#{ws}#METRIC#...) from its items only "
                             "(default: the deployment's counters, from the deployment's items)")
    args = parser.parse_args(argv)
    session = resolve_tables(args)
    prepare_aggregator_env(args.aggregates_table, session.region_name)

    dynamodb = session.resource('dynamodb')
    print(f'feedback table:   {args.feedback_table}\naggregates table: {args.aggregates_table}')
    try:
        plan = run(dynamodb.Table(args.feedback_table), dynamodb.Table(args.aggregates_table), args.apply,
                   window=(args.first, args.last), settle_hours=args.settle_hours,
                   allow_recent=args.allow_recent, scope=args.workspace)
    except RecentFeedbackError as error:
        print(f'REFUSED: {error}', file=sys.stderr)
        return 2
    print('\n'.join(summary_lines(plan, args.apply)))
    return 1 if plan.conflicted else 0


if __name__ == '__main__':
    raise SystemExit(main())

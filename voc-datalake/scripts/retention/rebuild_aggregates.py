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
5. (8.00.00) With no `--to` (the window runs to the newest data), the day the per-source category counters are whole
   from (`METRIC#meta / source_counters_from`, shared/source_counters_from.py) is lowered to the window's first day
   (`--from`, else the oldest rebuilt date): every row from it on is now the stored reviews' count, so the agents
   heartbeat's threshold over `scope.sources` no longer says its count is partial there. A window with `--to` leaves it.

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

THE RECOUNT ITSELF lives in lambda/shared/aggregate_rebuild.py (8.00.00): the same code runs the daily aggregates
reconciliation (``voc-aggregates-check``, which only compares) and the rebuild an admin starts from Administration
(``voc-aggregates-rebuild``, one scope and date range at a time), docs/processing-pipeline.md. This script keeps the
whole-table Scan, the settle guard and the report; the recount's names stay importable from here.
"""
import argparse
import os
import sys
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

# `retention_common` puts `lambda/` on the path for shared.* and aggregator.*.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from retention_common import resolve_tables, table_parser

from operator_common import scan_all
from shared.aggregate_rebuild import (
    METRIC_PREFIX,
    Plan,
    daily_total_sum,
    family,
    recompute,
    remember_existing,
    scope_prefix,
    write_rows,
    write_source_counters_from,
    write_watermark,
    zero_targets,
)

# Re-exported (an explicit `X as X`): scripts/workspaces/migration_counters.py reads them from this module.
from shared.aggregate_rebuild import RowKey as RowKey
from shared.aggregate_rebuild import recompute_many as recompute_many
from shared.earliest_date import meta_partition, parse_iso_date
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WorkspaceScope

DEFAULT_SETTLE_HOURS = 24


def load_existing(aggregates_table, plan: Plan, each: Callable[[], None] | None = None,
                  page: Callable[[], None] | None = None) -> None:
    """Every stored METRIC# counter row of the run's scope (the watermark excluded), keyed by the deployment's
    spelling of its pk (the workspace prefix taken off), as the recompute names its targets. ``each`` and ``page``
    (7.603.00): called once per row read and once before each Scan page (M3's counters renew their hold through them:
    a filtered Scan can page a long way with few rows)."""
    rows = scan_all(
        aggregates_table, on_page=page,
        FilterExpression='begins_with(pk, :metric) AND pk <> :meta',
        ExpressionAttributeValues={':metric': f'{scope_prefix(plan)}{METRIC_PREFIX}',
                                   ':meta': meta_partition(plan.scope)},
    )
    for row in rows:
        if each is not None:
            each()
        remember_existing(plan, row)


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
    write_source_counters_from(aggregates_table, plan, window, started_iso, apply)
    return plan


def summary_lines(plan: Plan, apply: bool) -> list[str]:
    """The human report: totals, then one line per dimension."""
    families = sorted(set(plan.written) | set(plan.unchanged) | set(plan.zeroed))
    item_totals: Counter = Counter()
    for (pk, _), values in plan.targets.items():
        item_totals[family(pk)] += int(values.get('count', 0))
    dated = (plan.feedback_scanned - plan.workspace_items - plan.unscoped_items - plan.undated_items
             - plan.outside_window - plan.moved_originals)
    totals_sum = daily_total_sum(plan)
    other_scope = 'other scopes' if plan.scope is not None else 'workspace items'
    lines = [
        'APPLIED' if apply else 'DRY RUN (pass --apply to write)',
        f'  counters rebuilt:              {plan.scope.ws if plan.scope is not None else "the deployment"}',
        f'  feedback items scanned:        {plan.feedback_scanned}',
        *([f'  {other_scope + " (not counted):":<31}{plan.workspace_items}'] if plan.workspace_items else []),
        *([f'  WS# keys naming no workspace:  {plan.unscoped_items}'] if plan.unscoped_items else []),
        *([f'  moved originals (re-key):      {plan.moved_originals}'] if plan.moved_originals else []),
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
        f'  per-source counters from:      {plan.source_counters_from or "unchanged"}'
        + (' (lowered)' if plan.source_counters_from else ''),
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

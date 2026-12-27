#!/usr/bin/env python3
"""Rebuild Radar's daily counters from the Radar reviews themselves, as absolute values (TENETS.md D2).

Radar's counters (``RADAR#{brand}#{metric}`` / ``{day}`` in voc-radar, ``shared/radar_store.py``) move only when a
review is stored, in the same transaction as the review. Nothing ever brings them down: an erasure that deletes
another brand's review (``voc-retention``'s ``radar`` phase) leaves its counts, and a counter row damaged by hand stays
wrong. This is their repair, the Radar twin of ``rebuild_aggregates.py`` (docs/radar.md, "Rebuilding the counters").

1. RECOMPUTE FROM THE REVIEWS. Every stored review (``RADAR#{brand}#ITEMS#{YYYY-MM}`` / ``{day}#{id}``) is bucketed
   by the store's own rules, imported, never re-derived (``counter_day``, ``counter_metrics``, ``counter_score``): one
   count on ``daily_total`` (with its ``sentiment_sum``), its sentiment, its category and its category+sentiment row;
   a second stored copy of one review, which the store counted nowhere (its ``NOT_COUNTED_FIELD``, G227), none.
   ONE SCOPE PER RUN: by default the deployment's Radar; with ``--workspace ws_…`` that workspace's
   (``WS#{ws}#RADAR#…``), every write through the workspace layer (``ws_table``), each partition first named in the
   workspace's owner list (``owned_row``, as the store does), so its hard delete still finds it. ``--brand`` limits
   the run to one brand key.
2. ABSOLUTE ``put_item``, NEVER A DELTA: ``{pk, sk, count[, sentiment_sum]}``, the store's own row shape.
3. ZERO, NEVER DELETE: a counter row of the scope that no stored review produces is written with ``count: 0`` (and
   ``sentiment_sum: 0`` on ``daily_total``), so a day whose reviews were all erased stops reporting them. Unlike the
   feedback aggregates, a day with no review left is rebuilt too: a review and its counters land in one transaction,
   so no review can still be on its way to a counter.
4. SAFE NEXT TO LIVE WRITES. The Scans are strongly consistent, and every put is CONDITIONAL on the row holding
   exactly what the Scan read (absent stays absent), so a review stored meanwhile (its ``ADD`` moved the row) refuses
   the put; it is reported as ``changed during rebuild`` and a re-run recomputes it.
5. Radar's cached reads move on: one ``bump_radar_version`` of the scope after a run that wrote.

DRY RUN BY DEFAULT: scans and prints a summary. ``--apply`` writes. Idempotent: a row already holding its target is
skipped. Never deletes.

Usage:
    python scripts/retention/rebuild_radar_counters.py [--stack VocCoreStack] [--region us-west-2]
    python scripts/retention/rebuild_radar_counters.py --apply --radar-table T
    python scripts/retention/rebuild_radar_counters.py --workspace ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8 --brand example-air
"""
import argparse
import sys
from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

# `retention_common` puts `scripts/` (and through it `lambda/`) on the path for operator_common and shared.*.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from retention_common import is_conditional_failure, scan_all

from operator_common import stack_output
from shared.data_version import bump_radar_version
from shared.radar_keys import owned_row
from shared.radar_store import (
    DAILY_TOTAL_METRIC,
    ITEMS_METRIC_PREFIX,
    NOT_COUNTED_FIELD,
    counter_day,
    counter_metrics,
    counter_pk,
    counter_score,
)
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WorkspaceScope, ws_table

RADAR_PREFIX = 'RADAR#'
COUNT = 'count'
SENTIMENT_SUM = 'sentiment_sum'

RowKey = tuple[str, str]  # (the deployment's spelling of the counter's pk, day)


@dataclass
class RadarPlan:
    """What the recompute found, and what the writes did."""
    #: The counters rebuilt: the deployment's (None), or one workspace's (``--workspace``).
    scope: WorkspaceScope | None = None
    #: One brand key (``--brand``), or every brand of the scope.
    brand: str | None = None
    reviews: int = 0
    #: Reviews that name no day (no ``radar_day`` and no ``date``): counted nowhere.
    undated: int = 0
    #: (8.00.00) A second stored copy of one review, which the store counted nowhere (``NOT_COUNTED_FIELD``, G227).
    copies: int = 0
    targets: dict[RowKey, dict[str, Any]] = field(default_factory=dict)
    existing: dict[RowKey, dict[str, Any]] = field(default_factory=dict)
    written: Counter = field(default_factory=Counter)
    unchanged: Counter = field(default_factory=Counter)
    zeroed: Counter = field(default_factory=Counter)
    conflicted: list[RowKey] = field(default_factory=list)
    version_bumped: bool = False
    #: A workspace's partitions already named in its owner list this run (one put each, not one per row).
    named: set[str] = field(default_factory=set)


def _scope_prefix(plan: RadarPlan) -> str:
    return plan.scope.prefix if plan.scope is not None else ''


def _parse(pk: str, plan: RadarPlan) -> tuple[str, str] | None:
    """``(brand, metric)`` of a Radar row of the run's scope (``metric`` starts ``ITEMS#`` for a review month), or
    None for a row outside the run (another brand under ``--brand``)."""
    brand, _, metric = pk.removeprefix(_scope_prefix(plan)).removeprefix(RADAR_PREFIX).partition('#')
    if not brand or not metric or (plan.brand is not None and brand != plan.brand):
        return None
    return brand, metric


def _metric_of(pk: str) -> str:
    """The metric of a counter's pk in the deployment's spelling: ``RADAR#{brand}#{metric}``."""
    return pk.removeprefix(RADAR_PREFIX).partition('#')[2]


def family(metric: str) -> str:
    """The counter family, for the summary: ``daily_category#delivery`` -> ``daily_category#*``."""
    head, sep, _ = metric.partition('#')
    return f'{head}{"#*" if sep else ""}'


def _empty(with_sum: bool) -> dict[str, Any]:
    """A counter row's values before any review: ``count`` 0, and ``sentiment_sum`` 0 on ``daily_total``."""
    return {COUNT: 0, SENTIMENT_SUM: Decimal(0)} if with_sum else {COUNT: 0}


def _add(plan: RadarPlan, pk: str, day: str, score: Decimal | None = None) -> None:
    target = plan.targets.setdefault((pk, day), _empty(score is not None))
    target[COUNT] += 1
    if score is not None:
        target[SENTIMENT_SUM] += score


def _bucket(plan: RadarPlan, brand: str, review: dict[str, Any]) -> None:
    """One review into the targets, exactly as ``radar_store.store_item`` counted it."""
    plan.reviews += 1
    if review.get(NOT_COUNTED_FIELD) is True:
        plan.copies += 1
        return
    if not (review.get('radar_day') or review.get('date')):
        plan.undated += 1
        return
    day = counter_day(review)
    _add(plan, counter_pk(brand, DAILY_TOTAL_METRIC), day, counter_score(review))
    for metric in counter_metrics(review):
        _add(plan, counter_pk(brand, metric), day)


def recompute(radar_table, plan: RadarPlan) -> None:
    """Read every Radar row of the scope (strongly consistent): the reviews into targets, the counters as found."""
    prefix = _scope_prefix(plan)
    rows = scan_all(radar_table, ConsistentRead=True, FilterExpression='begins_with(pk, :radar)',
                    ExpressionAttributeValues={':radar': f'{prefix}{RADAR_PREFIX}'})
    for row in rows:
        parsed = _parse(str(row['pk']), plan)
        if parsed is None:
            continue
        brand, metric = parsed
        if metric.startswith(ITEMS_METRIC_PREFIX):
            _bucket(plan, brand, row)
        else:
            plan.existing[(str(row['pk']).removeprefix(prefix), str(row['sk']))] = row


def zero_targets(plan: RadarPlan) -> None:
    """A stored counter row no review produces: count 0 (and sentiment_sum 0 on daily_total)."""
    for pk, day in plan.existing:
        if (pk, day) in plan.targets:
            continue
        metric = _metric_of(pk)
        plan.targets[(pk, day)] = _empty(metric == DAILY_TOTAL_METRIC)
        plan.zeroed[family(metric)] += 1


def _already_holds(existing: dict[str, Any] | None, values: dict[str, Any]) -> bool:
    if existing is None:
        return False
    return all(Decimal(str(existing.get(name, 0))) == Decimal(str(value)) for name, value in values.items())


def unchanged_condition(existing: dict[str, Any] | None) -> dict[str, Any]:
    """The put's condition: the row still holds what the Scan read (absent stays absent)."""
    if existing is None:
        return {'ConditionExpression': 'attribute_not_exists(pk)'}
    names = {'#c': COUNT, '#s': SENTIMENT_SUM}
    values: dict[str, Any] = {}
    parts = []
    for alias, attribute in names.items():
        if attribute in existing:
            parts.append(f'{alias} = :{attribute}')
            values[f':{attribute}'] = existing[attribute]
        else:
            parts.append(f'attribute_not_exists({alias})')
    condition: dict[str, Any] = {'ConditionExpression': ' AND '.join(parts), 'ExpressionAttributeNames': names}
    if values:
        condition['ExpressionAttributeValues'] = values
    return condition


def _put(radar_table, plan: RadarPlan, item: dict[str, Any], condition: dict[str, Any]) -> None:
    if plan.scope is None:
        radar_table.put_item(Item=item, **condition)
        return
    view = ws_table(plan.scope, radar_table)
    if item['pk'] not in plan.named:
        view.put_item(owned_row(plan.scope, item['pk']))  # named first, as the store names it
        plan.named.add(item['pk'])
    view.put_item(item, **condition)


def write_rows(radar_table, plan: RadarPlan, apply: bool) -> None:
    """Put every target whose stored value differs, unless a review stored meanwhile moved the row."""
    prefix = _scope_prefix(plan)
    for (pk, day), values in sorted(plan.targets.items()):
        existing = plan.existing.get((pk, day))
        metric_family = family(_metric_of(pk))
        if _already_holds(existing, values):
            plan.unchanged[metric_family] += 1
            continue
        plan.written[metric_family] += 1
        if not apply:
            continue
        try:
            _put(radar_table, plan, {'pk': f'{prefix}{pk}', 'sk': day, **values}, unchanged_condition(existing))
        except Exception as error:  # botocore ClientError; boto3 is imported lazily
            if not is_conditional_failure(error):
                raise
            plan.written[metric_family] -= 1
            plan.conflicted.append((pk, day))


def run(radar_table, apply: bool, *, scope: WorkspaceScope | None = None, brand: str | None = None) -> RadarPlan:
    """Recompute, then (with ``apply``) write, the Radar counters of ``scope`` (None: the deployment's)."""
    plan = RadarPlan(scope=scope, brand=brand)
    recompute(radar_table, plan)
    zero_targets(plan)
    write_rows(radar_table, plan, apply)
    if apply and sum(plan.written.values()):
        plan.version_bumped = bump_radar_version(radar_table, scope)
    return plan


def summary_lines(plan: RadarPlan, apply: bool) -> list[str]:
    families = sorted(set(plan.written) | set(plan.unchanged) | set(plan.zeroed))
    lines = [
        'APPLIED' if apply else 'DRY RUN (pass --apply to write)',
        f'  counters rebuilt:              {plan.scope.ws if plan.scope is not None else "the deployment"}'
        + (f' (brand {plan.brand})' if plan.brand else ''),
        f'  reviews read:                  {plan.reviews}',
        f'  reviews naming no day:         {plan.undated}',
        f'  copies never counted:          {plan.copies}',
        f'  existing counter rows:         {len(plan.existing)}',
        f'  rows written (dry run: would): {sum(plan.written.values())}',
        f'  rows already correct:          {sum(plan.unchanged.values())}',
        f'  rows zeroed (not deleted):     {sum(plan.zeroed.values())}',
        f'  changed during rebuild:        {len(plan.conflicted)}'
        + (' (re-run to recompute them)' if plan.conflicted else ''),
        f'  Radar cache version bumped:    {"yes" if plan.version_bumped else "no"}',
        '  per counter (rows write/same/zeroed):',
    ]
    lines.extend(f'    {name:<40} {plan.written[name]:>6} /{plan.unchanged[name]:>6} /{plan.zeroed[name]:>5}'
                 for name in families)
    return lines


def _workspace(value: str) -> WorkspaceScope:
    if not is_workspace_id(value):
        raise argparse.ArgumentTypeError(f'{value!r} is not a workspace id (ws_ and 26 characters)')
    return WorkspaceScope(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n\n')[0])
    parser.add_argument('--stack', default='VocCoreStack', help='core stack to read the table name from')
    parser.add_argument('--radar-table', help='voc-radar table name (overrides --stack)')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    parser.add_argument('--apply', action='store_true', help='write the changes (default: dry run)')
    parser.add_argument('--workspace', type=_workspace, default=None,
                        help="rebuild this workspace's Radar counters (WS#{ws}#RADAR#...) from its reviews only")
    parser.add_argument('--brand', default=None, help='rebuild one brand key only (default: every brand)')
    args = parser.parse_args(argv)

    import boto3  # deferred so the script imports (and its tests run) without AWS config

    session = boto3.session.Session(region_name=args.region)
    if not args.radar_table:
        args.radar_table = stack_output(session.client('cloudformation'), args.stack, 'RadarTableName',
                                        'pass --radar-table')
    print(f'radar table: {args.radar_table}')
    plan = run(session.resource('dynamodb').Table(args.radar_table), args.apply, scope=args.workspace,
               brand=args.brand)
    print('\n'.join(summary_lines(plan, args.apply)))
    return 1 if plan.conflicted else 0


if __name__ == '__main__':
    raise SystemExit(main())

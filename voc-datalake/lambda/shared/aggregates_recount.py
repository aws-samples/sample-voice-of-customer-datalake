"""One scope's counters for one day, recounted from that day's stored items (8.00.00, G134/G135;
docs/processing-pipeline.md "The daily aggregates reconciliation" and "Rebuilding aggregates from Administration").

The bucketing is shared/aggregate_rebuild.py's, the operator script's own (the aggregator's ``counter_dimensions``):
this module only reads. A day's items come from voc-feedback's ``gsi1-by-date`` partition of the scope
(``DATE#{day}``, or ``WS#{ws}#DATE#{day}`` through the workspace layer), never a Scan of the feedback table; the stored
counter rows from voc-aggregates by their keys (BatchGetItem), or, for the rebuild's zeroing, every stored row of the
scope in a window: a workspace's through its counters index (``gsi2-by-workspace-counter``, keys only, then their
rows by key), the deployment's by a filtered Scan of voc-aggregates (the deployment's counters have no listing index;
the operator script reads them the same way).

Only the two figures a reader sums are compared: ``count`` and, on the average row, ``sum``. A counter of the day
that the recount does not produce (a bucket whose last item left that day) is not among the keys the check reads: the
check does not see it, a rebuild zeroes it.
"""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

from shared.aggregate_rebuild import METRIC_PREFIX, Plan, RowKey, recompute, remember_existing
from shared.earliest_date import meta_partition
from shared.feedback_partitions import date_partition
from shared.indexes import AGGREGATES_BY_WORKSPACE_COUNTER_INDEX, FEEDBACK_BY_DATE_INDEX
from shared.ingest_tables import table_view
from shared.metric_keys import WORKSPACE_COUNTER_ATTRIBUTE, metric_partition, workspace_counter_partition
from shared.scoped_query import iter_partition
from shared.ws_repo import WorkspaceScope, ws_table

#: The figures compared: what the metrics reads sum (a row's other fields, the app feedback sentinel among them,
#: are bookkeeping no reader adds up).
COMPARED_FIELDS: Final = ('count', 'sum')
#: What a stored row is read for.
_STORED_PROJECTION: Final = {'ProjectionExpression': '#pk, #sk, #count, #sum',
                             'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#count': 'count', '#sum': 'sum'}}


@dataclass(frozen=True)
class DayItems:
    """A scope's items of one day, at most ``limit`` (``truncated`` when the day holds more)."""

    items: list[dict[str, Any]]
    truncated: bool


def day_items(feedback: Any, scope: WorkspaceScope | None, day: str, limit: int) -> DayItems:
    """The scope's items dated ``day``, from its gsi1 day partition, at most ``limit`` (one more is read to know)."""
    rows = list(iter_partition(scope, feedback, 'gsi1pk', date_partition(scope, day), IndexName=FEEDBACK_BY_DATE_INDEX,
                               max_items=limit + 1))
    return DayItems(rows[:limit], len(rows) > limit)


def recount_day(items: list[dict[str, Any]], scope: WorkspaceScope | None, day: str, recent_cutoff: str) -> Plan:
    """The day's counters as the aggregator would have them, from ``items`` (its ``recent_items`` count the items
    processed at or after ``recent_cutoff``: their stream records may not be counted yet)."""
    plan = Plan(scope=scope)
    recompute(items, plan, (day, day), recent_cutoff)
    return plan


def stored_rows(aggregates: Any, plan: Plan) -> dict[RowKey, dict[str, Any]]:
    """The stored rows of the plan's targets, by the deployment's spelling of their keys (a missing row is absent)."""
    keys = [{'pk': metric_partition(plan.scope, pk), 'sk': day} for pk, day in sorted(plan.targets)]
    if not keys:
        return {}
    prefix = plan.scope.prefix if plan.scope is not None else ''
    rows = table_view(plan.scope, aggregates).batch_get_item(keys, **_STORED_PROJECTION)
    return {(str(row['pk']).removeprefix(prefix), str(row['sk'])): row for row in rows}


@dataclass(frozen=True)
class Mismatch:
    """One counter whose stored figure is not the recount's: its row (the deployment's spelling), the field and both
    numbers (a missing row stores 0)."""

    pk: str
    day: str
    field: str
    stored: Decimal
    expected: Decimal

    def view(self) -> dict[str, Any]:
        return {'pk': self.pk, 'day': self.day, 'field': self.field, 'stored': self.stored, 'expected': self.expected}


def _number(value: object) -> Decimal:
    if isinstance(value, bool):
        return Decimal(0)
    if isinstance(value, Decimal | int):
        return Decimal(value)
    return Decimal(0)


def mismatches(plan: Plan, stored: Mapping[RowKey, Mapping[str, Any]]) -> list[Mismatch]:
    """Every compared figure of the plan's targets the stored rows do not hold, in key order."""
    found: list[Mismatch] = []
    for (pk, day), values in sorted(plan.targets.items()):
        row = stored.get((pk, day)) or {}
        for name in COMPARED_FIELDS:
            if name not in values:
                continue
            expected, held = _number(values[name]), _number(row.get(name))
            if expected != held:
                found.append(Mismatch(pk, day, name, held, expected))
    return found


def _deployment_rows(aggregates: Any, first: str, last: str) -> Iterator[dict[str, Any]]:
    """Every stored counter row of the deployment dated ``first`` to ``last`` (the watermark row left out): a filtered
    Scan, page by page."""
    request: dict[str, Any] = {
        'FilterExpression': 'begins_with(#pk, :metric) AND #pk <> :meta AND #sk BETWEEN :first AND :last',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'},
        'ExpressionAttributeValues': {':metric': METRIC_PREFIX, ':meta': meta_partition(None), ':first': first,
                                      ':last': last},
    }
    while True:
        page = aggregates.scan(**request)
        yield from page.get('Items') or []
        following = page.get('LastEvaluatedKey')
        if not following:
            return
        request['ExclusiveStartKey'] = following


def _workspace_rows(aggregates: Any, scope: WorkspaceScope, first: str, last: str) -> list[dict[str, Any]]:
    """Every stored counter row of the workspace dated ``first`` to ``last``: its counters index (keys only, through
    the workspace layer), then the rows by key."""
    keys = [{'pk': row['pk'], 'sk': row['sk']} for row in iter_partition(
        scope, aggregates, WORKSPACE_COUNTER_ATTRIBUTE, workspace_counter_partition(scope),
        IndexName=AGGREGATES_BY_WORKSPACE_COUNTER_INDEX, FilterExpression='#day BETWEEN :first AND :last',
        ExpressionAttributeNames={'#day': 'sk'}, ExpressionAttributeValues={':first': first, ':last': last})]
    unique = list({(str(key['pk']), str(key['sk'])): key for key in keys}.values())
    return ws_table(scope, aggregates).batch_get_item(unique) if unique else []


def existing_rows(aggregates: Any, scope: WorkspaceScope | None, first: str, last: str) -> list[dict[str, Any]]:
    """Every stored counter row of ``scope`` dated ``first`` to ``last`` (the rebuild zeroes the ones its recount
    did not produce)."""
    if scope is None:
        return list(_deployment_rows(aggregates, first, last))
    return _workspace_rows(aggregates, scope, first, last)


def attach_existing(plan: Plan, rows: list[dict[str, Any]]) -> None:
    """The stored rows of the plan's one day, as the plan's ``existing`` (``zero_targets`` and ``write_rows`` read it).
    A row of another day of the window is left for that day's plan."""
    for row in rows:
        if str(row.get('sk')) in plan.dates:
            remember_existing(plan, row)

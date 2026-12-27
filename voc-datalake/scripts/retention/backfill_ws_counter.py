"""Backfill ``ws_counter`` on a deployment's workspace counter rows written before 7.616.00 (P3-3).

Since 7.616.00 the aggregator sets ``ws_counter`` = ``WS#{ws}#COUNTERS`` on every counter it writes for a workspace
(lambda/shared/metric_keys.py ``WORKSPACE_COUNTER_ATTRIBUTE``), and the sparse, keys-only
``gsi2-by-workspace-counter`` index lists them, so a workspace's hard delete removes every counter of it whatever
its items. A row written BEFORE the deploy carries no ``ws_counter``: until it is set, a workspace's hard delete would
keep such a counter when no stored item, setting or metric type names it any more (a free-text subcategory whose
items were erased, a category an item left, rows at 0), so since 8.01.00 it refuses until the mark below is written.

This script, for one deployment, sets ``ws_counter`` on every ``WS#{ws}#METRIC#…`` row of voc-aggregates that has
none, and touches nothing else (a deployment's ``METRIC#…`` rows, every other row).

DRY RUN BY DEFAULT: one keys-only Scan of voc-aggregates (``pk``, ``sk`` and ``ws_counter`` alone), counting what it
would set. Pass ``--apply`` to write. Each write is conditional (the row still there, no ``ws_counter`` yet), so it is
safe to re-run or to interrupt; it never deletes, and never creates a row.

Since 8.01.00 (G113) voc-retention runs this backfill on its own (lambda/jobs/retention/layout_backfills.py, the
``ws_counter`` step, started by every daily window until it writes its mark, ``plans_store.COUNTERS_BACKFILL_MARK``,
which a workspace's hard delete waits for): no operator needs to run this script. It stays usable by hand, for an
operator who wants the rows set before the job has run; it writes no mark (the job's step marks after its own passes).

Usage:
    python scripts/retention/backfill_ws_counter.py [--stack VocCoreStack] [--region us-east-1]
    python scripts/retention/backfill_ws_counter.py --aggregates-table T --apply
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

from botocore.exceptions import ClientError

sys.path.insert(0, str(Path(__file__).resolve().parent))

from retention_common import is_conditional_failure as _is_conditional_failure
from retention_common import resolve_tables, table_parser
from retention_common import scan_all as _scan

from shared.metric_keys import WORKSPACE_COUNTER_ATTRIBUTE

#: A workspace's counter partition, as the aggregator keys it (shared/metric_keys.py ``metric_partition``):
#: ``WS#{ws}#METRIC#…``; the workspace id is the part between the first two ``#``.
_WORKSPACE_COUNTER = re.compile(r'WS#(?P<ws>[^#]+)#METRIC#.+')


@dataclass
class Report:
    scanned: int = 0
    #: Workspace counter rows that carry no ``ws_counter`` yet: the ones this run sets (or, dry, would set).
    missing: int = 0
    updated: int = 0
    #: Rows gone or set by someone else between the Scan and the write (the condition refused them).
    skipped: int = 0


def counter_partition(pk: object) -> str | None:
    """The ``ws_counter`` value of a workspace counter row's ``pk``: ``WS#{ws}#COUNTERS``; None for any other row."""
    found = _WORKSPACE_COUNTER.fullmatch(pk) if isinstance(pk, str) else None
    return f'WS#{found.group("ws")}#COUNTERS' if found else None


def run(aggregates, *, apply: bool) -> Report:
    """One pass over voc-aggregates (the module docstring)."""
    report = Report()
    for row in _scan(aggregates, ProjectionExpression='pk, sk, #c', ExpressionAttributeNames={
            '#c': WORKSPACE_COUNTER_ATTRIBUTE}):
        report.scanned += 1
        value = counter_partition(row.get('pk'))
        if value is None or WORKSPACE_COUNTER_ATTRIBUTE in row:
            continue
        report.missing += 1
        if not apply:
            continue
        try:
            aggregates.update_item(
                Key={'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='SET #c = :c',
                ConditionExpression='attribute_exists(pk) AND attribute_not_exists(#c)',
                ExpressionAttributeNames={'#c': WORKSPACE_COUNTER_ATTRIBUTE}, ExpressionAttributeValues={':c': value})
            report.updated += 1
        except ClientError as error:
            if not _is_conditional_failure(error):
                raise
            report.skipped += 1
    return report


def main(argv: list[str] | None = None) -> int:
    args = table_parser('Backfill ws_counter on the workspace counter rows written before 7.616.00').parse_args(argv)
    session = resolve_tables(args)
    report = run(session.resource('dynamodb').Table(args.aggregates_table), apply=args.apply)
    mode = 'set' if args.apply else 'would set'
    print(f'{report.scanned} rows scanned; {report.missing} workspace counter rows without ws_counter; '
          f'{report.updated if args.apply else report.missing} {mode}; {report.skipped} skipped')
    return 0


if __name__ == '__main__':
    sys.exit(main())

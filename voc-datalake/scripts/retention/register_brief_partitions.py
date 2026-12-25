#!/usr/bin/env python3
"""Register the deployment's morning-brief partitions written before 8.00.00 (docs/briefing.md "Erasure").

Since 8.00.00 the brief worker puts ``BRIEFINDEX`` / ``{partition}`` before each write of cards to a deployment
brief partition (``BRIEF#{sub}``, ``BRIEFORG#{scope_hash}``: lambda/shared/briefing_store.py ``register_partition``),
and voc-retention's erasure finds the briefs that quote an erased review through that registry, by Query, never a
Scan (lambda/jobs/retention/briefs.py). A partition last written before 8.00.00 has no registry row, so an erasure
does not reach it. This one-off finds them with the operator's credentials, a Scan of voc-aggregates filtered on the
two prefixes (keys only, never in a Lambda), and with ``--apply`` puts each one's registry row. It writes nothing
else and deletes nothing; a re-run puts the same rows again.

Run it once after deploying 8.00.00 on a deployment that had briefs (a workspace's brief needs nothing: it is one
partition already, ``WS#{ws}#BRIEF``):

    .venv/bin/python scripts/retention/register_brief_partitions.py [--stack VocCoreStack] [--region us-east-1]
    .venv/bin/python scripts/retention/register_brief_partitions.py --aggregates-table T --apply
"""
from __future__ import annotations

import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# `retention_common` puts `lambda/` on the path, so the keys are the worker's own (shared/briefing_store.py).
sys.path.insert(0, str(Path(__file__).resolve().parent))

from retention_common import resolve_tables, table_parser
from retention_common import scan_all as _scan

from shared import briefing_store as store

PREFIXES = (store.BRIEF_PK_PREFIX, store.ORG_PK_PREFIX)


@dataclass
class Report:
    rows_scanned: int = 0
    partitions: list[str] = field(default_factory=list)
    registered: int = 0

    def summary(self, apply: bool) -> str:
        verb = 'registered' if apply else 'would register (dry run; pass --apply)'
        return (f'{self.rows_scanned} brief rows read, {len(self.partitions)} partitions: '
                f'{self.registered if apply else len(self.partitions)} {verb}')


def brief_partitions(keys: Iterable[dict[str, Any]], report: Report | None = None) -> list[str]:
    """The distinct deployment brief partitions among ``keys`` (the Scan's ``pk`` values), sorted; each key read is
    counted on ``report``. A set, not the rows: a partition holds a row a day."""
    found: set[str] = set()
    for key in keys:
        if report is not None:
            report.rows_scanned += 1
        pk = str(key.get('pk'))
        if pk.startswith(PREFIXES):
            found.add(pk)
    return sorted(found)


def run(aggregates_table: Any, apply: bool) -> Report:
    """Find every deployment brief partition (the Scan, keys only) and, with ``apply``, register each."""
    report = Report()
    keys = _scan(aggregates_table, ProjectionExpression='pk',
                 FilterExpression='begins_with(pk, :reader) OR begins_with(pk, :org)',
                 ExpressionAttributeValues={':reader': store.BRIEF_PK_PREFIX, ':org': store.ORG_PK_PREFIX})
    report.partitions = brief_partitions(keys, report)
    if apply:
        for partition in report.partitions:
            store.register_partition(aggregates_table, {'pk': partition}, workspace=None)
            report.registered += 1
    return report


def main(argv: list[str] | None = None) -> int:
    parser = table_parser(__doc__.splitlines()[0] if __doc__ else 'Register the brief partitions')
    args = parser.parse_args(argv)
    session = resolve_tables(args)
    table = session.resource('dynamodb').Table(args.aggregates_table)
    print(run(table, args.apply).summary(args.apply))
    return 0


if __name__ == '__main__':
    sys.exit(main())

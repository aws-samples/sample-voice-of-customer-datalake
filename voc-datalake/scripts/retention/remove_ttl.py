#!/usr/bin/env python3
"""Migrate an existing deployment to "nothing is ever deleted".

Before this change the processor stamped every voc-feedback item with
`ttl = now + 365 days` and the aggregator stamped every METRIC# aggregate row with
`ttl = now + 90 days`. New code stamps neither, and the CDK disables TTL on the
feedback table — but rows written BEFORE the deploy still carry the attribute,
and the aggregates table keeps TTL ENABLED (its operational rows still expire),
so those METRIC# rows would keep being deleted on schedule. The two audit trails
kept since 5.76.00 had the same 90-day `ttl` before then: the import history
(`IMPORT_RUN` / `IMPORT_RUN#{run_id}` in voc-aggregates, docs/import-history.md)
and the MCP token audit (`MCPAUDIT#{token_id}` in voc-jobs, docs/mcp.md), and the
last of those rows expires around 2027-01-31.

This script, for one deployment:

1. REMOVEs `ttl` from every voc-feedback item that has one;
2. REMOVEs `ttl` from every `METRIC#…` row and every import-history row in
   voc-aggregates that has one (other rows — processor logs, voting sessions — keep theirs);
3. REMOVEs `ttl` from every MCP token audit row in voc-jobs that has one (job rows keep theirs);
4. lowers the earliest-data watermark (`METRIC#meta / earliest_date`) to the oldest
   `date` found in step 1, so `days=0` (all time) covers the whole history.

DRY RUN BY DEFAULT: it scans and reports what it would change. Pass `--apply` to
write. Every write is conditional and idempotent, so it is safe to re-run or to
interrupt. It never deletes anything.

Run it promptly after deploying: until it has run, METRIC# rows older than the
deploy keep ageing out of voc-aggregates, and the older audit rows out of both tables.

Usage:
    python scripts/retention/remove_ttl.py [--stack VocCoreStack] [--region us-east-1]
    python scripts/retention/remove_ttl.py --feedback-table T1 --aggregates-table T2 --jobs-table T3 --apply
"""
from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

# `shared.earliest_date` owns the watermark's key and its conditional update; the
# aggregator uses the same module, so the two cannot disagree about either.
# `operator_common` (in `scripts/`) puts `lambda/` on the path for it; `retention_common` is beside this script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from operator_common import stack_output
from retention_common import is_conditional_failure as _is_conditional_failure
from retention_common import resolve_tables, table_parser
from retention_common import scan_all as _scan

from shared.earliest_date import METRIC_META_PK, lower_watermark_request, parse_iso_date
from shared.import_runs import LIST_PK as IMPORT_RUNS_PK
from shared.mcp_global_tokens import AUDIT_PK_PREFIX as MCP_AUDIT_PREFIX
from shared.ws_repo import is_workspace_key

TTL_ATTRIBUTE = 'ttl'
METRIC_PREFIX = 'METRIC#'
#: An import run's detail partition, `IMPORT_RUN#{run_id}` (shared/import_runs.py ``_rows``).
IMPORT_RUN_DETAIL_PREFIX = f'{IMPORT_RUNS_PK}#'


@dataclass
class Report:
    feedback_scanned: int = 0
    #: Items of a workspace (`WS#…` keys, docs/multi-workspace.md): left alone, never the deployment's earliest date.
    workspace_items: int = 0
    feedback_with_ttl: int = 0
    feedback_updated: int = 0
    aggregate_rows_with_ttl: int = 0
    aggregate_rows_updated: int = 0
    #: Import-history rows (summary and detail) written before 5.76.00, with their 90-day `ttl`.
    import_rows_with_ttl: int = 0
    import_rows_updated: int = 0
    #: MCP token audit rows written before 5.76.00, with their 90-day `ttl` (none counted without a jobs table).
    audit_rows_with_ttl: int = 0
    audit_rows_updated: int = 0
    earliest_date: str | None = None
    watermark_written: bool = False


def _remove_ttl(table, key: dict) -> bool:
    """REMOVE `ttl` from one existing row. False if the row vanished meanwhile
    (TTL may have deleted it between the scan and this write)."""
    try:
        table.update_item(
            Key=key,
            UpdateExpression='REMOVE #ttl',
            ConditionExpression='attribute_exists(pk)',
            ExpressionAttributeNames={'#ttl': TTL_ATTRIBUTE},
        )
    except Exception as error:  # botocore ClientError; imported lazily with boto3
        if _is_conditional_failure(error):
            return False
        raise
    return True


def migrate_feedback(feedback_table, report: Report, apply: bool) -> None:
    """Strip `ttl` from feedback items and find the oldest `date`. A workspace's item is skipped (as the aggregator
    and `rebuild_aggregates.py` skip it): it never lowers the deployment-wide earliest-date watermark, and a
    workspace's items never carry a `ttl` (the processor stamps none)."""
    items = _scan(
        feedback_table,
        ProjectionExpression='pk, sk, #ttl, #date',
        ExpressionAttributeNames={'#ttl': TTL_ATTRIBUTE, '#date': 'date'},
    )
    for item in items:
        report.feedback_scanned += 1
        if is_workspace_key(item.get('pk')):
            report.workspace_items += 1
            continue
        day = item.get('date')
        if (isinstance(day, str) and parse_iso_date(day) is not None
                and (report.earliest_date is None or day < report.earliest_date)):
            report.earliest_date = day
        if TTL_ATTRIBUTE not in item:
            continue
        report.feedback_with_ttl += 1
        if apply and _remove_ttl(feedback_table, {'pk': item['pk'], 'sk': item['sk']}):
            report.feedback_updated += 1


def _is_import_row(pk: object) -> bool:
    return pk == IMPORT_RUNS_PK or (isinstance(pk, str) and pk.startswith(IMPORT_RUN_DETAIL_PREFIX))


def migrate_aggregates(aggregates_table, report: Report, apply: bool) -> None:
    """Strip `ttl` from METRIC# aggregate rows and the deployment's import-history rows only (one Scan). A
    workspace's import runs (`WS#{ws}#IMPORT_RUN…`) were written after 5.76.00 and never carry one."""
    rows = _scan(
        aggregates_table,
        ProjectionExpression='pk, sk',
        FilterExpression=('attribute_exists(#ttl) AND pk <> :meta AND (begins_with(pk, :metric) '
                          'OR pk = :imports OR begins_with(pk, :import_detail))'),
        ExpressionAttributeNames={'#ttl': TTL_ATTRIBUTE},
        ExpressionAttributeValues={':metric': METRIC_PREFIX, ':meta': METRIC_META_PK, ':imports': IMPORT_RUNS_PK,
                                   ':import_detail': IMPORT_RUN_DETAIL_PREFIX},
    )
    for row in rows:
        updated = apply and _remove_ttl(aggregates_table, {'pk': row['pk'], 'sk': row['sk']})
        if _is_import_row(row['pk']):
            report.import_rows_with_ttl += 1
            report.import_rows_updated += int(updated)
        else:
            report.aggregate_rows_with_ttl += 1
            report.aggregate_rows_updated += int(updated)


def migrate_mcp_audit(jobs_table, report: Report, apply: bool) -> None:
    """Strip `ttl` from the MCP token audit rows (`MCPAUDIT#{token_id}`) in voc-jobs only: every other row there (a
    job, an OAuth relay or code) keeps its expiry."""
    rows = _scan(
        jobs_table,
        ProjectionExpression='pk, sk',
        FilterExpression='begins_with(pk, :audit) AND attribute_exists(#ttl)',
        ExpressionAttributeNames={'#ttl': TTL_ATTRIBUTE},
        ExpressionAttributeValues={':audit': MCP_AUDIT_PREFIX},
    )
    for row in rows:
        report.audit_rows_with_ttl += 1
        if apply and _remove_ttl(jobs_table, {'pk': row['pk'], 'sk': row['sk']}):
            report.audit_rows_updated += 1


def write_watermark(aggregates_table, report: Report, apply: bool,
                    now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
    """Lower the earliest-date watermark to the oldest feedback date (conditional)."""
    if not apply or report.earliest_date is None:
        return
    try:
        aggregates_table.update_item(**lower_watermark_request(report.earliest_date, now().isoformat()))
    except Exception as error:
        if _is_conditional_failure(error):
            return  # the stored watermark is already as old or older
        raise
    report.watermark_written = True


def run(feedback_table, aggregates_table, apply: bool, jobs_table=None) -> Report:
    report = Report()
    migrate_feedback(feedback_table, report, apply)
    migrate_aggregates(aggregates_table, report, apply)
    if jobs_table is not None:
        migrate_mcp_audit(jobs_table, report, apply)
    write_watermark(aggregates_table, report, apply)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = table_parser((__doc__ or '').split('\n\n')[0])
    parser.add_argument('--jobs-table', help='voc-jobs table name (overrides --stack)')
    args = parser.parse_args(argv)
    session = resolve_tables(args)
    jobs_table_name = args.jobs_table or stack_output(
        session.client('cloudformation'), args.stack, 'JobsTableName', 'pass --jobs-table explicitly')

    dynamodb = session.resource('dynamodb')
    report = run(dynamodb.Table(args.feedback_table), dynamodb.Table(args.aggregates_table), args.apply,
                 jobs_table=dynamodb.Table(jobs_table_name))

    mode = 'APPLIED' if args.apply else 'DRY RUN (pass --apply to write)'
    print(mode)
    print(f'  feedback items scanned:      {report.feedback_scanned}')
    print(f'  feedback items with ttl:     {report.feedback_with_ttl} (updated {report.feedback_updated})')
    print(f'  METRIC# rows with ttl:       {report.aggregate_rows_with_ttl} (updated {report.aggregate_rows_updated})')
    print(f'  import-history rows with ttl: {report.import_rows_with_ttl} (updated {report.import_rows_updated})')
    print(f'  MCP audit rows with ttl:     {report.audit_rows_with_ttl} (updated {report.audit_rows_updated})')
    print(f'  earliest feedback date:      {report.earliest_date or "none found"}'
          f'{" (watermark lowered)" if report.watermark_written else ""}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

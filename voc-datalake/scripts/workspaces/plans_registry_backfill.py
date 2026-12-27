"""List each plan approved in a workspace before 7.617.00 in that workspace's agents registry (W6b, 7.617.00).

Since 7.617.00 a plan approved in a workspace is listed in that workspace's agents registry in its create's own
transaction (``WS#{ws}#AGENT_REGISTRY`` / ``PLAN#{id}``, lambda/shared/plans_store.py ``registry_row``), and the
workspace's export and hard delete find its plans there. A plan approved BEFORE the deploy has no such row: until the
mark below is written, a workspace's export and hard delete refuse by name (since 8.01.00; before, they said so).

This script, for one deployment, puts the registry row of every plan whose ``META`` names a workspace
(``workspace_id``) and has none, and touches nothing else: the deployment's own plans (no ``workspace_id``) and every
other row are only read. At the end of a full ``--apply`` it writes the mark the export and the delete read
(``plans_store.BACKFILL_MARK``), so they stop refusing. It never deletes or updates a row: every
put, the mark's too, is create-only (``attribute_not_exists(pk)``), so a row already there stays byte for byte.

DRY RUN BY DEFAULT: one Scan of voc-agents for the plans' ``META`` rows (``pk``, ``sk`` and ``workspace_id`` alone),
counting what it would list: the count to post. Pass ``--apply`` to write. Each put is conditional (no row there yet),
so it is safe to re-run or to interrupt, and a second run writes nothing.

Since 8.01.00 (G113) voc-retention runs this backfill on its own (lambda/jobs/retention/layout_backfills.py, the
``plans_registry`` step, started by every daily window until it writes the same mark; until then the export and the
delete refuse by name, ``PlansBackfillPending``): no operator needs to run this script. It stays usable by hand, for
an operator who wants the mark before the job has written it; a mark it writes is taken as done. It costs one Scan of
voc-agents (filtered to the plans' ``META`` rows, read for three attributes) and one PutItem per plan it lists.

Usage (from voc-datalake/):
    .venv/bin/python scripts/workspaces/plans_registry_backfill.py --agents-table <voc-agents> [--region R] [--apply]
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from botocore.exceptions import ClientError

sys.path.insert(0, str(Path(__file__).resolve().parent))  # script_paths, beside this script

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts (7.605.00)

# isort: split
from shared import plans_store
from shared.plan_schema import is_plan_id
from shared.workspace_ids import is_workspace_id


@dataclass
class Report:
    #: The plans' META rows read.
    plans: int = 0
    #: Those naming a workspace: each one's registry row is put (or, dry, would be).
    in_workspaces: int = 0
    listed: int = 0
    #: Already listed (approved since 7.617.00, or listed by an earlier run): the condition refused the put.
    already: int = 0
    #: A ``workspace_id`` or plan id of another shape: left, counted, never listed.
    malformed: int = 0
    #: Whether this run wrote the mark (False on a dry run, and on an apply that found it there already).
    marked: bool = False


def _plan_metas(table: Any) -> Iterator[dict[str, Any]]:
    """Every plan's ``META`` row, its key and ``workspace_id`` alone, one Scan page at a time."""
    request: dict[str, Any] = {
        'FilterExpression': 'begins_with(#pk, :plan) AND #sk = :meta',
        'ProjectionExpression': '#pk, #sk, #ws', 'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk',
                                                                              '#ws': 'workspace_id'},
        'ExpressionAttributeValues': {':plan': plans_store.PLAN_PK_PREFIX, ':meta': plans_store.META_SK}}
    while True:
        page = table.scan(**request)
        yield from page.get('Items', [])
        if not page.get('LastEvaluatedKey'):
            return
        request['ExclusiveStartKey'] = page['LastEvaluatedKey']


def _put(table: Any, row: dict[str, Any]) -> bool:
    """The registry row put create-only; False when it is there already."""
    try:
        table.put_item(Item=row, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            raise
        return False
    return True


def run(table: Any, *, apply: bool, now: datetime) -> Report:
    """One pass over voc-agents' plans (the module docstring)."""
    report = Report()
    for meta in _plan_metas(table):
        report.plans += 1
        ws = meta.get('workspace_id')
        if ws is None:
            continue
        plan_id = str(meta['pk']).removeprefix(plans_store.PLAN_PK_PREFIX)
        if not (isinstance(ws, str) and is_workspace_id(ws) and is_plan_id(plan_id)):
            report.malformed += 1
            continue
        report.in_workspaces += 1
        if not apply:
            continue
        if _put(table, plans_store.registry_row(ws, plan_id, now.isoformat())):
            report.listed += 1
        else:
            report.already += 1
    if apply:
        # Create-only, like every registry row: a mark already there (an earlier full run's) is left as it is.
        report.marked = _put(table, {**plans_store.BACKFILL_MARK, 'at': now.isoformat()})
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='List the plans approved in a workspace before 7.617.00 in its '
                                                 'agents registry')
    parser.add_argument('--agents-table', required=True, help='the voc-agents table name')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    parser.add_argument('--apply', action='store_true', help='write the rows and the mark (default: dry run)')
    args = parser.parse_args(argv)
    import boto3  # deferred so the script imports (and its tests run) without AWS config

    table = boto3.session.Session(region_name=args.region).resource('dynamodb').Table(args.agents_table)
    report = run(table, apply=args.apply, now=datetime.now(UTC))
    if args.apply:
        print(f'{report.plans} plans read; {report.in_workspaces} approved in a workspace; {report.listed} listed, '
              f'{report.already} already listed; {report.malformed} malformed left; '
              f'{"the mark written" if report.marked else "the mark already there"}')
    else:
        print(f'{report.plans} plans read; {report.in_workspaces} approved in a workspace would be listed (if not '
              f'already); {report.malformed} malformed left; dry run, nothing written')
    return 0


if __name__ == '__main__':
    sys.exit(main())

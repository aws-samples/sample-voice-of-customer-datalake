"""List each plan taken off its approver's list before 8.01.00 under its approver's hidden listing (8.01.00, G69).

Since 8.01.00 a plan its approver or an admin takes off the list (``DELETE /agents/plans/{id}``,
lambda/shared/plans_store.py ``hide_plan``) moves to its approver's hidden listing (``gsi1pk`` ``PLANSHIDDEN#{sub}``)
instead of leaving the listing index, so an erasure by email of the approver finds it
(lambda/jobs/retention/plan_approvers.py). A plan hidden BEFORE the deploy has no listing key: until this script has
run, an erasure of its approver does not reach it (its ``approver_sub``, ``approver_username`` and ``hidden_by`` stay).

This script, for one deployment, sets ``gsi1pk`` to ``PLANSHIDDEN#{approver_sub}`` on every plan ``META`` that is hidden
(``hidden_at``), names an approver and has no listing key, each update conditioned on exactly that (so a plan changed
since its read is left), and touches nothing else. ``gsi1sk`` stays as the hide left it: a plan with none is set its
``created_at`` and id, the listing's own sort key (``create_plan``).

DRY RUN BY DEFAULT: one Scan of voc-agents for the plans' ``META`` rows (their key, ``hidden_at``, ``approver_sub``,
``gsi1pk``, ``created_at`` and ``plan_id`` alone), counting what it would list: the count to post. Pass ``--apply`` to
write. Safe to re-run or to interrupt: a listed plan has a listing key, so a second run writes nothing.

Run it once, right after deploying 8.01.00 (CHANGELOG, Upgrade notes). It costs one Scan of voc-agents (filtered to the
hidden plans' ``META`` rows) and one UpdateItem per plan it lists.

Usage (from voc-datalake/):
    .venv/bin/python scripts/workspaces/hidden_plans_listing_backfill.py --agents-table <voc-agents> [--region R] \\
        [--apply]
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from botocore.exceptions import ClientError

sys.path.insert(0, str(Path(__file__).resolve().parent))  # script_paths, beside this script

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts

# isort: split
from shared import plans_store
from shared.plan_schema import is_plan_id


@dataclass
class Report:
    #: The hidden plans' META rows read with no listing key.
    hidden: int = 0
    #: Those naming an approver: each one listed (or, dry, would be).
    listed: int = 0
    #: Changed since the read (listed or shown again meanwhile): the condition refused the update.
    changed: int = 0
    #: No approver left (an erasure took it off) or a plan id of another shape: left, counted.
    left: int = 0


def _hidden_metas(table: Any) -> Iterator[dict[str, Any]]:
    """Every hidden plan's ``META`` row with no listing key, its key and the fields the update needs, one Scan page at
    a time."""
    request: dict[str, Any] = {
        'FilterExpression': 'begins_with(#pk, :plan) AND #sk = :meta AND attribute_exists(#hid) '
                            'AND attribute_not_exists(#gpk)',
        'ProjectionExpression': '#pk, #sk, #hid, #sub, #gsk, #at',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#hid': 'hidden_at', '#sub': 'approver_sub',
                                     '#gpk': 'gsi1pk', '#gsk': 'gsi1sk', '#at': 'created_at'},
        'ExpressionAttributeValues': {':plan': plans_store.PLAN_PK_PREFIX, ':meta': plans_store.META_SK}}
    while True:
        page = table.scan(**request)
        yield from page.get('Items', [])
        if not page.get('LastEvaluatedKey'):
            return
        request['ExclusiveStartKey'] = page['LastEvaluatedKey']


def _list(table: Any, meta: dict[str, Any], plan_id: str, approver: str) -> bool:
    """The plan put on its approver's hidden listing while it is still hidden, unlisted and theirs; False otherwise."""
    sort_key = meta.get('gsi1sk') or f"{meta.get('created_at') or ''}#{plan_id}"
    try:
        table.update_item(
            Key={'pk': meta['pk'], 'sk': meta['sk']}, UpdateExpression='SET #gpk = :listed, #gsk = :sort',
            ConditionExpression='attribute_exists(#hid) AND attribute_not_exists(#gpk) AND #sub = :sub',
            ExpressionAttributeNames={'#gpk': 'gsi1pk', '#gsk': 'gsi1sk', '#hid': 'hidden_at', '#sub': 'approver_sub'},
            ExpressionAttributeValues={':listed': f'{plans_store.HIDDEN_INDEX_PREFIX}{approver}', ':sort': sort_key,
                                       ':sub': approver})
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            raise
        return False
    return True


def run(table: Any, *, apply: bool) -> Report:
    """One pass over voc-agents' hidden plans (the module docstring)."""
    report = Report()
    for meta in _hidden_metas(table):
        report.hidden += 1
        plan_id = str(meta['pk']).removeprefix(plans_store.PLAN_PK_PREFIX)
        approver = meta.get('approver_sub')
        if not (is_plan_id(plan_id) and isinstance(approver, str) and approver):
            report.left += 1
            continue
        if not apply:
            report.listed += 1
            continue
        if _list(table, meta, plan_id, approver):
            report.listed += 1
        else:
            report.changed += 1
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="List the plans hidden before 8.01.00 under their approver's hidden "
                                                 'listing')
    parser.add_argument('--agents-table', required=True, help='the voc-agents table name')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    parser.add_argument('--apply', action='store_true', help='write the listing keys (default: dry run)')
    args = parser.parse_args(argv)
    import boto3  # deferred so the script imports (and its tests run) without AWS config

    table = boto3.session.Session(region_name=args.region).resource('dynamodb').Table(args.agents_table)
    report = run(table, apply=args.apply)
    verb = 'listed' if args.apply else 'would be listed'
    print(f'{report.hidden} hidden plans with no listing key; {report.listed} {verb}; {report.changed} changed since '
          f'read; {report.left} left (no approver, or a malformed id)' + ('' if args.apply else '; dry run'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

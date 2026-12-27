"""Give each review link registry row written before 8.00.00 its ``ttl`` (8.00.00, G78).

Since 8.00.00 a review link's registry row (the deployment's ``DOCSHARE_IDS`` / ``{share id}``, a workspace's
``WS#{ws}#DOCSHARE_IDS``: lambda/shared/document_share.py) carries a ``ttl`` a month past its link's own
(``registry_ttl``), so with ``-c enableProjectsTtl=true`` the row, which holds the link's id (its URL's secret), goes a
month after the link instead of staying for good, and never before the link (an erasure and the hard delete reach the
link through it). A row written before has no ``ttl``.

This script, for one deployment, reads every registry row with no ``ttl`` and its link's row (``DOCSHARE#{id}`` /
``META``, a workspace's ``WS#{ws}#DOCSHARE#{id}``), and sets the registry row's ``ttl``:

- to ``registry_ttl`` of the link's ``ttl`` when the link row has one;
- to a month from now when the link row is gone (removed by its ``ttl`` or a delete that left the registry row);
- not at all when the link row has no ``ttl`` (no release writes one so): counted, left.

Each update is conditioned on the row still having no ``ttl``; nothing else is written. Without
``-c enableProjectsTtl=true`` a ``ttl`` removes nothing, as for every row of a link.

DRY RUN BY DEFAULT: one Scan of voc-projects filtered to the registry rows with no ``ttl`` (their keys alone) and one
GetItem per row, counting what it would set: the count to post. Pass ``--apply`` to write. Safe to re-run or to
interrupt: a row given its ``ttl`` is not read again.

Run it once, after deploying 8.00.00 (CHANGELOG, Upgrade notes).

Usage (from voc-datalake/):
    .venv/bin/python scripts/workspaces/review_link_registry_ttl_backfill.py --projects-table <voc-projects> \\
        [--region R] [--apply]
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from botocore.exceptions import ClientError

sys.path.insert(0, str(Path(__file__).resolve().parent))  # script_paths, beside this script

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts

# isort: split
from shared.document_share import REGISTRY_KEPT_AFTER_LINK_SECONDS, registry_ttl
from shared.project_keys import DEPLOYMENT_LINK_REGISTRY_PK, review_link_key
from shared.review_share_audience import is_stored_share_id
from shared.workspace_ids import WORKSPACE_ID_TEXT
from shared.ws_repo import WorkspaceScope

#: A registry partition: the deployment's ``DOCSHARE_IDS`` or one workspace's ``WS#{ws}#DOCSHARE_IDS``.
_REGISTRY = re.compile(rf'(?:WS#(?P<ws>{WORKSPACE_ID_TEXT})#)?{DEPLOYMENT_LINK_REGISTRY_PK}')


@dataclass
class Report:
    #: The registry rows of a link id read with no ``ttl``.
    rows: int = 0
    #: Given their link's ``ttl`` and a month (or, dry, that would be).
    from_link: int = 0
    #: Their link row gone: given a month from now (or, dry, that would be).
    link_gone: int = 0
    #: Their link row with no ``ttl``, or a ``ttl`` set meanwhile: left.
    left: int = 0


def _registry_rows(table: Any) -> Iterator[dict[str, Any]]:
    """Every registry row with no ``ttl``, its key alone, one Scan page at a time."""
    request: dict[str, Any] = {
        'FilterExpression': 'contains(#pk, :registry) AND attribute_not_exists(#ttl)',
        'ProjectionExpression': '#pk, #sk',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#ttl': 'ttl'},
        'ExpressionAttributeValues': {':registry': DEPLOYMENT_LINK_REGISTRY_PK}}
    while True:
        page = table.scan(**request)
        yield from page.get('Items', [])
        if not page.get('LastEvaluatedKey'):
            return
        request['ExclusiveStartKey'] = page['LastEvaluatedKey']


def _scope_of(partition: str) -> tuple[bool, WorkspaceScope | None]:
    """Whether the partition is a link registry, and its scope (None: the deployment's)."""
    match = _REGISTRY.fullmatch(partition)
    if match is None:
        return False, None
    return True, WorkspaceScope(match['ws']) if match['ws'] else None


def _ttl_for(table: Any, share_id: str, scope: WorkspaceScope | None, now: int) -> tuple[int | None, bool]:
    """The ``ttl`` the registry row gets and whether its link row is gone; None when the link row has none."""
    link = table.get_item(Key=review_link_key(share_id, workspace=scope), ConsistentRead=True,
                          ProjectionExpression='#ttl', ExpressionAttributeNames={'#ttl': 'ttl'}).get('Item')
    if link is None:
        return now + REGISTRY_KEPT_AFTER_LINK_SECONDS, True
    if link.get('ttl') is None:
        return None, False
    return registry_ttl(int(link['ttl'])), False


def _set(table: Any, row: dict[str, Any], ttl: int) -> bool:
    try:
        table.update_item(Key={'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='SET #ttl = :ttl',
                          ConditionExpression='attribute_exists(pk) AND attribute_not_exists(#ttl)',
                          ExpressionAttributeNames={'#ttl': 'ttl'}, ExpressionAttributeValues={':ttl': ttl})
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            raise
        return False
    return True


def run(table: Any, *, apply: bool, now: int | None = None) -> Report:
    """One pass over voc-projects' link registries (the module docstring)."""
    report = Report()
    moment = int(time.time()) if now is None else now
    for row in _registry_rows(table):
        registry, scope = _scope_of(str(row['pk']))
        share_id = row.get('sk')
        if not registry or not is_stored_share_id(share_id):
            continue   # (a registry's marker row, or a partition that only contains the name)
        report.rows += 1
        ttl, gone = _ttl_for(table, share_id, scope, moment)
        if ttl is None or (apply and not _set(table, row, ttl)):
            report.left += 1
        elif gone:
            report.link_gone += 1
        else:
            report.from_link += 1
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Give each review link registry row written before 8.00.00 its ttl')
    parser.add_argument('--projects-table', required=True, help='the voc-projects table name')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    parser.add_argument('--apply', action='store_true', help='write the ttl (default: dry run)')
    args = parser.parse_args(argv)
    import boto3  # deferred so the script imports (and its tests run) without AWS config

    table = boto3.session.Session(region_name=args.region).resource('dynamodb').Table(args.projects_table)
    report = run(table, apply=args.apply)
    verb = 'set' if args.apply else 'would be set'
    print(f'{report.rows} registry rows with no ttl; {report.from_link} {verb} from their link; {report.link_gone} '
          f'{verb} a month from now (link gone); {report.left} left' + ('' if args.apply else '; dry run'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

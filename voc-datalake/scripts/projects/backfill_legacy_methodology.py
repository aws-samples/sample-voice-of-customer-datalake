"""Mark each methodology document made before 6.04.00 as legacy (8.00.00, G175; TENETS.md tenet 2).

Since 6.04.00 every research report, PR/FAQ, PRD and prototype stores the methodology block its start reported
(lambda/shared/methodology.py: the upstream steps it skipped, its warnings, the evidence it read), and the project page
shows its gaps. A document made before then stores none, so the page shows nothing for it, which reads as "no gap".
This script, once, for one deployment, gives each such document the block ``methodology.legacy_block``: marked
``legacy: true``, nothing skipped, ``evidence`` unknown (None, never 0) and one ``legacy_document`` warning, which the
page shows as "made before the platform recorded its methodology". It invents nothing: what such a document skipped and
read was never recorded.

It reads voc-projects with one paged Scan (the keys and whether a block is there: ``PROJECTION``), keeps the document
rows (``DOCUMENT_PREFIXES``) of a project's own partition, the deployment's (``PROJECT#{id}``) or a workspace's
(``WS#{ws}#PROJECT#{id}``), with no block, and with ``--apply`` (and ``--operator``, named in the summary) sets the
block on each, conditional on the row being there and still having none (``attribute_not_exists``): a row a person
saved meanwhile, or an earlier run marked, is left byte for byte. It adds one attribute and changes nothing else: no
content, version, title or id, no delete.

DRY RUN BY DEFAULT: the count of documents it would mark, by kind, never an id. Idempotent: a second run marks none.
Usage (from voc-datalake/): ``.venv/bin/python scripts/projects/backfill_legacy_methodology.py`` (the dry run), then
``--apply --operator ID``; the table is named as scripts/projects/one_off_cli.py names it.
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

# one_off_cli (beside this script), which puts `scripts/` and `lambda/` on the path for the imports below.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import one_off_cli
from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.methodology import legacy_block
from shared.project_keys import project_id_of
from shared.ws_repo import partition_scope

DESCRIPTION: Final = 'Mark the methodology documents made before 6.04.00 as legacy (a dry run unless --apply)'
#: Each methodology document's sort-key prefix and the step its block names.
DOCUMENT_PREFIXES: Final[Mapping[str, str]] = {
    'RESEARCH#': 'research', 'PRFAQ#': 'prfaq', 'PRD#': 'prd', 'PROTOTYPE#': 'prototype',
}
PROJECTION: Final = 'pk, sk, #methodology'
FIELD: Final = 'methodology'


@dataclass
class Backfill:
    #: The documents without a block, by step, and their keys.
    found: dict[str, int] = field(default_factory=dict)
    keys: list[tuple[dict[str, str], str]] = field(default_factory=list)
    #: With --apply: marked, and left because a block was there by then (or the row was gone).
    marked: int = 0
    left: int = 0


def _rows(table: Any) -> Iterator[dict[str, Any]]:
    """Every row's key and whether it holds a block, one Scan page at a time."""
    request: dict[str, Any] = {'ProjectionExpression': PROJECTION, 'ExpressionAttributeNames': {'#methodology': FIELD}}
    while True:
        page = table.scan(**request)
        yield from page.get('Items', [])
        after = page.get('LastEvaluatedKey')
        if not after:
            return
        request['ExclusiveStartKey'] = after


def _in_a_project(partition_key: object) -> bool:
    """Whether ``partition_key`` is a project's own partition, the deployment's or a workspace's (the scope read from
    the key itself, shared/ws_repo.py ``partition_scope``); a malformed workspace key is none."""
    try:
        scope = partition_scope(partition_key)
    except ValueError:
        return False
    return project_id_of(partition_key, workspace=scope) is not None


def _step(row: Mapping[str, Any]) -> str | None:
    """The step of a project's methodology document without a block, else None."""
    if FIELD in row or not _in_a_project(row.get('pk')):
        return None
    sk = str(row.get('sk', ''))
    return next((step for prefix, step in DOCUMENT_PREFIXES.items() if sk.startswith(prefix)), None)


def find(table: Any) -> Backfill:
    """The documents a run would mark (the module docstring)."""
    backfill = Backfill()
    for row in _rows(table):
        step = _step(row)
        if step is not None:
            backfill.found[step] = backfill.found.get(step, 0) + 1
            backfill.keys.append(({'pk': str(row['pk']), 'sk': str(row['sk'])}, step))
    return backfill


def mark(table: Any, backfill: Backfill) -> None:
    """Each found document's legacy block, set only while the row is there and still has none."""
    for key, step in backfill.keys:
        try:
            table.update_item(
                Key=key, UpdateExpression='SET #methodology = :block',
                ConditionExpression='attribute_exists(pk) AND attribute_not_exists(#methodology)',
                ExpressionAttributeNames={'#methodology': FIELD},
                ExpressionAttributeValues={':block': legacy_block(step)})
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
            backfill.left += 1
            continue
        backfill.marked += 1


def summary(backfill: Backfill, *, operator: str | None) -> str:
    kinds = ', '.join(f'{count} {step}' for step, count in sorted(backfill.found.items())) or 'none'
    if operator is None:
        return f'{len(backfill.keys)} documents without a methodology block ({kinds}); dry run, nothing written'
    return (f'{len(backfill.keys)} documents without a methodology block ({kinds}); {backfill.marked} marked legacy, '
            f'{backfill.left} left (a block there by then, or the row gone); run by {operator}')


def act(table: Any, args: argparse.Namespace) -> str:
    """One run on voc-projects: found, and with --apply marked."""
    backfill = find(table)
    if not args.apply:
        return summary(backfill, operator=None)
    mark(table, backfill)
    return summary(backfill, operator=str(args.operator))


def main(argv: list[str] | None = None) -> int:
    return one_off_cli.main(DESCRIPTION, (('--apply', {'action': 'store_true', 'help': 'mark them (default: dry run)'}),),
                            argv, act)


if __name__ == '__main__':
    sys.exit(main())

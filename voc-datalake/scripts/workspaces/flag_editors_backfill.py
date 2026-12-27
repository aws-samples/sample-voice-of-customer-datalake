"""List who edited each person's flag rows before 8.00.00, so an erasure of the editor finds them (8.00.00, G69).

Since 8.00.00 an admin's write of another person's flags (``PUT /users/{username}/flags``: shared/user_flags.py
``set_flags``, shared/ai_mode.py ``set_ai_mode``) also puts the editor's row ``USERFLAGS#{editor}`` /
``EDITED#{person}#{flag row's sk}``, and an erasure by email of the editor walks those rows to take ``updated_by`` off
the flag rows they name (lambda/jobs/retention/flag_editors.py). A flag row saved BEFORE the deploy has no editor row:
until this script has run, an erasure of its editor does not reach it (its ``updated_by``, the editor's sub, stays).

This script, for one deployment, puts the editor row of every flag row (``USERFLAGS#{sub}`` / ``config`` or
``ai_mode``) that names an editor in ``updated_by``, each put conditioned on the row not being there yet, and touches
nothing else (the flag rows are only read).

DRY RUN BY DEFAULT: one Scan of voc-aggregates filtered to the flag rows that name an editor (their key and
``updated_by`` alone), counting what it would list: the count to post. Pass ``--apply`` to write. Safe to re-run or to
interrupt: a listed row's editor row exists, so a second run writes nothing.

Run it once, right after deploying 8.00.00 (CHANGELOG, Upgrade notes). It costs one Scan of voc-aggregates (filtered
to the flag rows) and one PutItem per flag row it lists.

Usage (from voc-datalake/):
    .venv/bin/python scripts/workspaces/flag_editors_backfill.py --aggregates-table <voc-aggregates> [--region R] \\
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
from shared.ai_mode import AI_MODE_SK
from shared.user_flags import CONFIG_SK, USERFLAGS_PREFIX, editor_row

#: The flag rows an admin's write stamps with ``updated_by`` (the module docstring).
FLAG_SORT_KEYS = (CONFIG_SK, AI_MODE_SK)


@dataclass
class Report:
    #: The flag rows read that name an editor.
    stamped: int = 0
    #: Each one's editor row put (or, dry, that would be).
    listed: int = 0
    #: Already listed (a write since 8.00.00, or an earlier run): the condition refused the put.
    present: int = 0
    #: A self-edit, or an ``updated_by`` that is not a sub: left, counted.
    left: int = 0


def _stamped_rows(table: Any) -> Iterator[dict[str, Any]]:
    """Every flag row naming an editor, its key and ``updated_by`` alone, one Scan page at a time."""
    request: dict[str, Any] = {
        'FilterExpression': 'begins_with(#pk, :flags) AND (#sk = :config OR #sk = :mode) AND attribute_exists(#by)',
        'ProjectionExpression': '#pk, #sk, #by',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#by': 'updated_by'},
        'ExpressionAttributeValues': {':flags': USERFLAGS_PREFIX, ':config': FLAG_SORT_KEYS[0],
                                      ':mode': FLAG_SORT_KEYS[1]}}
    while True:
        page = table.scan(**request)
        yield from page.get('Items', [])
        if not page.get('LastEvaluatedKey'):
            return
        request['ExclusiveStartKey'] = page['LastEvaluatedKey']


def _put(table: Any, row: dict[str, str]) -> bool:
    """The editor row put unless it is there; False when it was."""
    try:
        table.put_item(Item=row, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            raise
        return False
    return True


def _editor_of(row: dict[str, Any], sub: str) -> str | None:
    """The sub that edited ``sub``'s flag row, None for a self-edit or a value that cannot be a key part."""
    editor = row.get('updated_by')
    if not isinstance(editor, str) or not editor or editor == sub or '#' in editor or '#' in sub:
        return None
    return editor


def run(table: Any, *, apply: bool) -> Report:
    """One pass over voc-aggregates' flag rows (the module docstring)."""
    report = Report()
    for row in _stamped_rows(table):
        report.stamped += 1
        sub = str(row['pk']).removeprefix(USERFLAGS_PREFIX)
        editor = _editor_of(row, sub)
        if editor is None:
            report.left += 1
            continue
        if not apply:
            report.listed += 1
            continue
        if _put(table, editor_row(editor, sub, str(row['sk']))):
            report.listed += 1
        else:
            report.present += 1
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='List who edited each flag row before 8.00.00, for the erasure')
    parser.add_argument('--aggregates-table', required=True, help='the voc-aggregates table name')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    parser.add_argument('--apply', action='store_true', help='write the editor rows (default: dry run)')
    args = parser.parse_args(argv)
    import boto3  # deferred so the script imports (and its tests run) without AWS config

    table = boto3.session.Session(region_name=args.region).resource('dynamodb').Table(args.aggregates_table)
    report = run(table, apply=args.apply)
    verb = 'listed' if args.apply else 'would be listed'
    print(f'{report.stamped} flag rows naming an editor; {report.listed} {verb}; {report.present} already listed; '
          f'{report.left} left (a self-edit or not a sub)' + ('' if args.apply else '; dry run'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

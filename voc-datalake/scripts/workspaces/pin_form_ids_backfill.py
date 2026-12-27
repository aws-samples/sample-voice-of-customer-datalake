"""List every pin form that holds pins in its scope's pin form registry (8.00.00, G77).

Since 8.00.00 the public submit lists a prototype pin's form in its scope's registry before it stores the pin
(``PIN_FORM_IDS`` / ``{form}``, a workspace's ``WS#{ws}#PIN_FORM_IDS``: lambda/shared/prototype_pins.py
``list_pin_form``). An erasure (lambda/jobs/retention/pins.py), a workspace's export and its hard delete read the
registry to reach the pins of a form whose row the forms page deleted and whose prototype row is gone too, which no
other row names. A pin stored BEFORE the deploy has no registry row: until this script has run, such a form's pins
are reached by none of them.

This script, for one deployment, finds every pin (a ``PIN#`` row of a ``PINS#{form}`` or ``WS#{ws}#PINS#{form}``
partition, its key alone) and puts its form's registry row in the pin's own scope, each put conditioned on the row not
being there, and touches nothing else (the pins are only read).

DRY RUN BY DEFAULT: one Scan of voc-aggregates filtered to the pins (their keys alone), counting the forms it would
list: the count to post. Pass ``--apply`` to write. Safe to re-run or to interrupt: a listed form's row exists, so a
second run writes nothing.

Run it once, right after deploying 8.00.00 (CHANGELOG, Upgrade notes). It costs one Scan of voc-aggregates (filtered
to the pins) and one PutItem per pin form it lists.

Usage (from voc-datalake/):
    .venv/bin/python scripts/workspaces/pin_form_ids_backfill.py --aggregates-table <voc-aggregates> [--region R] \\
        [--apply]
"""
from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))  # script_paths, beside this script

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts

# isort: split
from shared.prototype_pins import PIN_SK_PREFIX, is_pin_form_id, list_pin_form
from shared.workspace_ids import WORKSPACE_ID_TEXT
from shared.ws_repo import WorkspaceScope

#: A pins partition: the deployment's ``PINS#{form}`` or one workspace's ``WS#{ws}#PINS#{form}``.
_PINS_PARTITION = re.compile(rf'(?:WS#(?P<ws>{WORKSPACE_ID_TEXT})#)?PINS#(?P<form>[^#]+)')


@dataclass
class Report:
    #: The distinct pin forms found holding pins.
    forms: int = 0
    #: Each one's registry row put (or, dry, that would be).
    listed: int = 0
    #: Already listed (a pin since 8.00.00, or an earlier run).
    present: int = 0
    #: A partition of no pin form's shape: left, counted.
    left: int = 0


def _pin_partitions(table: Any) -> Iterator[str]:
    """The partition of every pin, its key alone, one Scan page at a time (a partition once per pin)."""
    request: dict[str, Any] = {
        'FilterExpression': 'contains(#pk, :pins) AND begins_with(#sk, :pin)',
        'ProjectionExpression': '#pk, #sk',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'},
        'ExpressionAttributeValues': {':pins': 'PINS#', ':pin': PIN_SK_PREFIX}}
    while True:
        page = table.scan(**request)
        yield from (str(item['pk']) for item in page.get('Items', []))
        if not page.get('LastEvaluatedKey'):
            return
        request['ExclusiveStartKey'] = page['LastEvaluatedKey']


def _form_of(partition: str) -> tuple[WorkspaceScope | None, str] | None:
    """The scope and pin form a pins partition names; None for any other shape."""
    match = _PINS_PARTITION.fullmatch(partition)
    if match is None or not is_pin_form_id(match['form']):
        return None
    return (WorkspaceScope(match['ws']) if match['ws'] else None), match['form']


def run(table: Any, *, apply: bool) -> Report:
    """One pass over voc-aggregates' pins (the module docstring)."""
    report = Report()
    seen: set[str] = set()
    for partition in _pin_partitions(table):
        if partition in seen:
            continue
        seen.add(partition)
        found = _form_of(partition)
        if found is None:
            report.left += 1
            continue
        report.forms += 1
        if not apply:
            report.listed += 1
            continue
        scope, form = found
        if list_pin_form(table, form, workspace=scope):
            report.listed += 1
        else:
            report.present += 1
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="List every pin form holding pins in its scope's pin form registry")
    parser.add_argument('--aggregates-table', required=True, help='the voc-aggregates table name')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    parser.add_argument('--apply', action='store_true', help='write the registry rows (default: dry run)')
    args = parser.parse_args(argv)
    import boto3  # deferred so the script imports (and its tests run) without AWS config

    table = boto3.session.Session(region_name=args.region).resource('dynamodb').Table(args.aggregates_table)
    report = run(table, apply=args.apply)
    verb = 'listed' if args.apply else 'would be listed'
    print(f'{report.forms} pin forms holding pins; {report.listed} {verb}; {report.present} already listed; '
          f'{report.left} partitions of no pin form left' + ('' if args.apply else '; dry run'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

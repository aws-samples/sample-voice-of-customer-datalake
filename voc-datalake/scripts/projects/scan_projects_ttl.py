"""Count voc-projects' rows that carry a ``ttl``, by kind, before the deploy that turns the table's TTL on.

Once voc-projects expires rows on ``ttl`` (lib/stacks/core-stack.ts), DynamoDB deletes every item whose ``ttl`` has
passed. Every writer of a ``ttl`` there means it to expire (the test of ``ProjectsTable``'s TTL in
lib/stacks/core-stack.test.ts names them), but an item written by hand or by an old release would go too. This
script, run on the live table before that deploy, says what would: each kind of row with a ``ttl``
(``kind_of``: a review link, its routing row, its series' pointer (8.00.00), a reviewer's rate row, a verification
fixture's row, a workspace's of each), how many there are, how many have passed (DynamoDB will remove those first) and how many it never sweeps: a
``ttl`` that is no number, more than five years past, or zero or below (those stay). A row of any other kind is counted under the shape of its keys
alone (``other:{pk prefix}|{sk prefix}``, each an upper-case word or ``?``), so an unexpected kind is seen, and
told apart (a project's ``META`` from a document row), without naming an id. A ``ttl`` in milliseconds is counted
as not passed: its time is never reached.

READ ONLY: one Scan of the table, its projection the keys, the workspace attribute and the ``ttl`` (``PROJECTION``),
filtered to the rows that have one; it writes nothing and prints counts only, never a key, an id or a ``ttl``'s value.
Paged to the end, or ``--max-pages``' cap (then it says the count is partial). How to run it, and where its table
comes from: scripts/projects/one_off_cli.py (the dry run's form: this script has no ``--apply``).
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from collections.abc import Iterable, Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

# one_off_cli (beside this script), which puts lambda/ on the path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import one_off_cli
from boto3.dynamodb.conditions import Attr

from shared.project_writes import VERIFICATION_FIXTURE_PROJECT_PREFIX

#: A key segment shown for a row of another kind: an upper-case word (``PROJECT``, ``PRD``), else ``?`` (an id, an
#: address or anything else a key may hold is never printed).
SHOWN_SEGMENT: Final = re.compile(r'[A-Z][A-Z_]{0,31}')
#: What the script says it does (its ``--help``).
DESCRIPTION: Final = "Count voc-projects' rows that carry a ttl, by kind (read only)."
#: The attributes the Scan reads: the keys, the routing row's workspace and the ``ttl`` (a reserved word).
PROJECTION: Final = 'pk, sk, workspace_id, #ttl'
DEFAULT_MAX_PAGES: Final = 10_000
#: DynamoDB's TTL never deletes an item whose ``ttl`` is more than five years past.
SWEEP_WINDOW_SECONDS: Final = 5 * 365 * 86_400
WORKSPACE_PREFIX: Final = 'WS#'


def kind_of(item: Mapping[str, Any]) -> str:
    """The kind of a row with a ``ttl`` (a workspace's prefixed ``workspace_``), else ``other:`` and the
    shape of its key: its ``pk``'s first segment (``WS#`` kept, the workspace's id never)."""
    pk, sk = str(item.get('pk') or ''), str(item.get('sk') or '')
    scope = ''
    if pk.startswith(WORKSPACE_PREFIX):
        scope, pk = 'workspace_', pk[len(WORKSPACE_PREFIX):].partition('#')[2]
    if pk.startswith('DOCSHARE#') and sk == 'META':
        kind = 'review_link_route' if 'workspace_id' in item else 'review_link'
    elif pk.startswith('DCOMMENTS#') and sk == 'SHARE':
        kind = 'review_link_pointer'   # (8.00.00, G78) a series' pointer, expiring with its link
    elif pk.startswith('DCRATE#'):
        kind = 'reviewer_rate'
    elif pk.startswith(f'PROJECT#{VERIFICATION_FIXTURE_PROJECT_PREFIX}'):
        kind = 'verification_fixture'
    else:
        return f"other:{WORKSPACE_PREFIX if scope else ''}{_shape(pk)}|{_shape(sk)}"
    return f'{scope}{kind}'


def _shape(key: str) -> str:
    """A key's first segment when it is a word (``SHOWN_SEGMENT``) followed by ``#`` or alone, else ``?``."""
    head, mark, _rest = key.partition('#')
    return f'{head}{mark}' if SHOWN_SEGMENT.fullmatch(head) else '?'


def tally(items: Iterable[Mapping[str, Any]], now: float) -> dict[str, dict[str, int]]:
    """Each kind's rows (``rows``), of them those whose ``ttl`` has passed by ``now`` and the sweep may still take
    (``passed``, epoch seconds), and those it never sweeps (``never_swept``: a ``ttl`` that is no number, a string or
    a bool, a fraction, one zero or below, or one more than ``SWEEP_WINDOW_SECONDS`` past: migration_routes.py
    ``ttl_passed``'s rule)."""
    counts: dict[str, dict[str, int]] = {}
    for item in items:
        count = counts.setdefault(kind_of(item), {'rows': 0, 'passed': 0, 'never_swept': 0})
        count['rows'] += 1
        ttl = item.get('ttl')
        if (isinstance(ttl, bool) or not isinstance(ttl, (int, Decimal)) or ttl <= 0 or ttl != int(ttl)
                or ttl < now - SWEEP_WINDOW_SECONDS):
            count['never_swept'] += 1
        elif ttl <= now:
            count['passed'] += 1
    return dict(sorted(counts.items()))


def read_rows(table: Any, max_pages: int) -> tuple[list[dict[str, Any]], bool]:
    """The table's rows with a ``ttl`` (``PROJECTION`` only), page by page (each from the last one's end) to the end
    or ``max_pages``, and whether that cap stopped it."""
    request: dict[str, Any] = {'FilterExpression': Attr('ttl').exists(), 'ProjectionExpression': PROJECTION,
                               'ExpressionAttributeNames': {'#ttl': 'ttl'}}
    rows: list[dict[str, Any]] = []
    for _ in range(max_pages):
        page = table.scan(**request)
        rows.extend(page.get('Items', []))
        after = page.get('LastEvaluatedKey')
        if not after:
            return rows, False
        request['ExclusiveStartKey'] = after
    return rows, True


def report(counts: Mapping[str, Mapping[str, int]], partial: bool) -> str:
    """The counts as lines, one per kind, and the totals; no key, id or value."""
    lines = [f'{kind}: {c["rows"]} rows, {c["passed"]} passed, {c["never_swept"]} never swept'
             for kind, c in counts.items()]
    total = sum(c['rows'] for c in counts.values())
    lines.append(f'total: {total} rows with a ttl' + (' (partial: --max-pages reached)' if partial else ''))
    return '\n'.join(lines)


def scan(table: Any, options: argparse.Namespace, now: float | None = None) -> str:
    """The script's run on ``table``: every row with a ``ttl`` read and counted by kind, the report returned."""
    rows, capped = read_rows(table, options.max_pages)
    return report(tally(rows, time.time() if now is None else now), capped)


def _pages(value: str) -> int:
    """``--max-pages``: a whole number, at least 1."""
    pages = int(value)
    if pages < 1:
        raise argparse.ArgumentTypeError('--max-pages takes 1 or more')
    return pages


def main(argv: list[str] | None = None, table: Any = None) -> int:
    """The command line: the table named as one_off_cli names it (``table``: a test's), read and counted."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    for flag, settings in one_off_cli.COMMON_OPTIONS:
        if flag != '--operator':  # read only: no one's rows are written
            parser.add_argument(flag, **settings)
    parser.add_argument('--max-pages', type=_pages, default=DEFAULT_MAX_PAGES, help='the Scan\'s page cap')
    parser.set_defaults(projects_table=os.environ.get('PROJECTS_TABLE'))
    options = parser.parse_args(argv)
    print(scan(one_off_cli.projects_table(options) if table is None else table, options))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

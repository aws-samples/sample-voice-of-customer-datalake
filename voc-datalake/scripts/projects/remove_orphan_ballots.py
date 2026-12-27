#!/usr/bin/env python3
"""Remove the prioritization ballots no row describes (8.00.00; docs/prioritization.md "Orphaned ballots").

A board's partition in voc-aggregates (the deployment's ``PRIORITIZATION``, a workspace's ``WS#{ws}#PRIORITIZATION``,
shared/prioritization_keys.py) holds its rows (``ROW#{row_id}``) and their ballots (``BALLOT#{row_id}#{kind}:{id}``).
A row's delete takes its ballots in the same transaction, so a ballot with no row is one written before rows existed
(keyed by a document id, deliberately not migrated) or left by a defect. The board's read drops each such ballot and
logs a warning on every page load (api/projects_handler.py ``api_get_prioritization_scores``) until it is removed;
this script removes them, for one board:

1. reads the board's partition whole (strongly consistent Queries, paged): its row ids and its ballots; and (8.01.00,
   G164) the ballots' own partition (``PRIORITIZATION_BALLOTS``, shared/prioritization_ballots.py): its ballots, and
   while its done marker is missing (move_ballots.py writes it) the board's partition's ballots too;
2. lists every ballot whose row id names no row there (a verification fixture's row is a row: its ballots stay);
3. with ``--apply``, for each one: reads its row again (strongly consistent; a row made meanwhile keeps it), records
   the delete FIRST (``AUDIT#delete`` in voc-aggregates, kind ``prioritization_ballot``, ``record_delete_once``: the
   board's workspace, the row id and the reviewer's key segment, never the ballot's scores or notes; the actor is the
   operator ``--operator`` names, an id, never an email), then deletes the ballot only if it is still there.

DRY RUN BY DEFAULT: it reads and prints what it would remove. Idempotent: a second run finds nothing (each record is
put only if absent, so a run stopped midway writes no second row). It never touches a row, a ballot that has a row,
the scoring setup or another board.

Run from voc-datalake/: ``.venv/bin/python scripts/projects/remove_orphan_ballots.py [--workspace ws_…]`` (a dry
run), then ``--apply --operator ID``; the table is ``--aggregates-table``, else the core stack's
``AggregatesTableName`` output (``--stack``, ``--region``).
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

# one_off_cli (beside this script), which puts `scripts/` and `lambda/` on the path for the imports below.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import one_off_cli
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from operator_common import stack_output
from shared.aws import is_conditional_check_failure
from shared.delete_audit import delete_target, record_delete_once, scoped_record_id
from shared.prioritization_ballots import ballots_pk, is_moved_marker
from shared.prioritization_keys import PRIORITIZATION_PK, ROW_SK_PREFIX, parse_ballot_sk
from shared.scoped_keys import scoped_pk
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WorkspaceScope

#: The delete record's kind, and why the sweep deleted each ballot.
AUDIT_KIND: Final = 'prioritization_ballot'
SWEEP_REASON: Final = 'orphaned ballot: no row describes it (scripts/projects/remove_orphan_ballots.py)'
#: The core stack's output naming voc-aggregates (core-stack.ts).
TABLE_OUTPUT: Final = 'AggregatesTableName'


@dataclass(frozen=True)
class Ballot:
    sk: str
    row_id: str
    reviewer: str
    #: The partition it is in: the board's, or (8.01.00, G164) the ballots' own.
    pk: str = PRIORITIZATION_PK


@dataclass
class Sweep:
    rows: int = 0
    ballots: int = 0
    orphans: list[Ballot] = field(default_factory=list)
    deleted: int = 0
    #: Orphans whose row was made, or whose ballot went, between the read and the delete.
    kept: int = 0


def _partition(table: Any, pk: str) -> Iterator[dict]:
    """Every item of *pk*, strongly consistent, keys only."""
    request: dict[str, Any] = {'KeyConditionExpression': Key('pk').eq(pk), 'ConsistentRead': True,
                               'ProjectionExpression': 'pk, sk'}
    while True:
        page = table.query(**request)
        yield from page.get('Items', [])
        if not page.get('LastEvaluatedKey'):
            return
        request['ExclusiveStartKey'] = page['LastEvaluatedKey']


def find_orphans(table: Any, workspace: WorkspaceScope | None) -> Sweep:
    """The board's rows and ballots, and the ballots whose row id names no row (step 2)."""
    sweep = Sweep()
    row_ids: set[str] = set()
    board: list[Ballot] = []
    pk = scoped_pk(workspace, PRIORITIZATION_PK)
    for item in _partition(table, pk):
        sk = item.get('sk')
        if not isinstance(sk, str):
            continue
        if sk.startswith(ROW_SK_PREFIX):
            row_ids.add(sk[len(ROW_SK_PREFIX):])
            continue
        parsed = parse_ballot_sk(sk)
        if parsed is not None:
            board.append(Ballot(sk, *parsed, pk=pk))
    own, moved = _own_ballots(table, workspace)
    ballots = own if moved else [*board, *own]
    sweep.rows, sweep.ballots = len(row_ids), len(ballots)
    sweep.orphans = [ballot for ballot in ballots if ballot.row_id not in row_ids]
    return sweep


def _own_ballots(table: Any, workspace: WorkspaceScope | None) -> tuple[list[Ballot], bool]:
    """(8.01.00, G164) The ballots of the board's own ballot partition, and whether its done marker is there (the
    board's partition then holds no ballot: move_ballots.py)."""
    pk = ballots_pk(workspace)
    ballots: list[Ballot] = []
    moved = False
    for item in _partition(table, pk):
        sk = item.get('sk')
        if is_moved_marker(item):
            moved = True
        elif isinstance(sk, str) and (parsed := parse_ballot_sk(sk)) is not None:
            ballots.append(Ballot(sk, *parsed, pk=pk))
    return ballots, moved


def _row_exists(table: Any, pk: str, row_id: str) -> bool:
    key = {'pk': pk, 'sk': f'{ROW_SK_PREFIX}{row_id}'}
    return 'Item' in table.get_item(Key=key, ConsistentRead=True, ProjectionExpression='pk')


def remove_orphans(table: Any, workspace: WorkspaceScope | None, sweep: Sweep, actor: dict[str, str]) -> None:
    """Step 3: each orphan's delete recorded first, then the ballot deleted if it is still there."""
    pk = scoped_pk(workspace, PRIORITIZATION_PK)
    for orphan in sweep.orphans:
        if _row_exists(table, pk, orphan.row_id):
            sweep.kept += 1
            continue
        record_delete_once(table, kind=AUDIT_KIND, record_id=scoped_record_id(workspace, orphan.row_id, orphan.reviewer),
                           target=delete_target(workspace, row_id=orphan.row_id, reviewer=orphan.reviewer),
                           actor=actor, reason=SWEEP_REASON)
        try:
            table.delete_item(Key={'pk': orphan.pk, 'sk': orphan.sk}, ConditionExpression='attribute_exists(pk)')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
            sweep.kept += 1
            continue
        sweep.deleted += 1


def summary(sweep: Sweep, *, applied: bool) -> str:
    lines = [f'{"APPLIED" if applied else "DRY RUN (pass --apply --operator ID to delete)"}',
             f'  rows: {sweep.rows}, ballots: {sweep.ballots}, orphaned ballots: {len(sweep.orphans)}',
             *(f'    row {orphan.row_id}: {orphan.reviewer.partition(":")[0]} ballot' for orphan in sweep.orphans)]
    if applied:
        lines.append(f'  deleted: {sweep.deleted}, kept (a row or a change meanwhile): {sweep.kept}')
    return '\n'.join(lines)


def _workspace(value: str | None) -> WorkspaceScope | None:
    if value is None:
        return None
    if not is_workspace_id(value):
        raise argparse.ArgumentTypeError(f'{value!r} is not a workspace id')
    return WorkspaceScope(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n\n')[0])
    parser.add_argument('--region', help='the AWS region (else the configured one)')
    parser.add_argument('--stack', default='VocCoreStack', help=f'the core stack, whose {TABLE_OUTPUT} names the table')
    parser.add_argument('--aggregates-table', help='the voc-aggregates table (else the stack output)')
    parser.add_argument('--workspace', help="a workspace's board (its id, ws_…); else the deployment's")
    parser.add_argument('--apply', action='store_true', help='delete the orphaned ballots (default: dry run)')
    parser.add_argument('--operator', help='with --apply: who runs it, the records\' actor (an id, never an email)')
    args = parser.parse_args(argv)
    try:
        workspace = _workspace(args.workspace)
        actor = one_off_cli.operator_actor(args.operator) if args.apply else None
    except (argparse.ArgumentTypeError, ValueError) as error:
        parser.error(str(error))

    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    session = boto3.session.Session(region_name=args.region)
    name = args.aggregates_table or stack_output(
        session.client('cloudformation'), args.stack, TABLE_OUTPUT, 'pass --aggregates-table')
    table = session.resource('dynamodb').Table(name)
    sweep = find_orphans(table, workspace)
    if actor is not None:
        remove_orphans(table, workspace, sweep, actor)
    print(summary(sweep, applied=actor is not None))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

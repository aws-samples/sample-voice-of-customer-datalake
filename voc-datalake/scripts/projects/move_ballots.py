#!/usr/bin/env python3
"""Move the prioritization ballots written before 8.00.00 into their own partition (8.00.00, G164;
docs/prioritization.md "Storage", docs/deployment.md's upgrade step).

Since 8.00.00 every ballot is written to the ballots' own partition (``PRIORITIZATION_BALLOTS``, a workspace's
``WS#{ws}#PRIORITIZATION_BALLOTS``; shared/prioritization_ballots.py), and every reader and deleter reaches the board's
partition (``PRIORITIZATION``) too until the scope's done marker exists. This script moves each earlier ballot, for one
board (the deployment's, ``--workspace ws_…``'s, or with ``--all`` the deployment's and every workspace the platform
lists):

1. reads the board's partition whole (strongly consistent Queries, paged) and takes each ballot (``BALLOT#…``); a
   board whose marker is already there is done and skipped;
2. with ``--apply``, for each ballot:

   a. copies it into the ballots' partition: a conditional put (absent, or, when a save already landed there, the copy
      as read, unchanged), of the old ballot with the copy's fields over it (``merged_ballot``: what every reader
      reads), in one transaction with its row's ``ballot_writes`` moved (``ADD 1``, the row still there), so a row
      delete that listed the row's ballots before the copy is cancelled rather than leaving the copy behind; a ballot
      whose row is gone is copied alone (an orphan: remove_orphan_ballots.py takes it, in either partition);
   b. reads the copy back (strongly consistent) and compares it, attribute for attribute, with what it put;
   c. records the old ballot's removal FIRST (``AUDIT#delete`` in voc-aggregates, ``record_delete_once``, kind
      ``prioritization_ballot``, reason "moved: copy verified": the board's workspace, the row id, the reviewer's key
      segment and the partition it moved to, never its scores or notes; the actor is the operator ``--operator``
      names, an id, never an email), a workspace artifact's removal (TENETS.md D5);
   d. deletes the old ballot only if it is unchanged since it was read (every attribute as read);

3. once a fresh read of the board's partition finds no ballot left and none was refused, writes the done marker
   (``MOVED``, put only if absent, with when and by whom), after which the readers and deleters reach the ballots'
   partition only.

A ballot changed between the steps (a save, an erasure, a row delete) is left as it is and counted; the marker is not
written, and a second run takes it from where it stands. DRY RUN BY DEFAULT: it reads and prints what it would move.
Idempotent and resumable: a copy already verified is not written again, each record is put only if absent (a run
stopped between its record and its delete writes no second row), and a board already marked is skipped. It never
touches a row, the scoring setup, the legacy scores or another board.

Run from voc-datalake/ after the 8.00.00 deploy: ``.venv/bin/python scripts/projects/move_ballots.py [--workspace ws_…
| --all]`` (a dry run), then the same with ``--apply --operator ID``; the table is ``--aggregates-table``, else the
core stack's ``AggregatesTableName`` output (``--stack``, ``--region``); ``--workspaces-table`` names voc-workspaces,
which ``--all`` lists and where a workspace's records are copied (its ``AUDIT#WS#{ws}``). Not while the workspace
migration's board step runs (scripts/workspaces/migration_board.py).
"""
from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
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
from shared.platform_workspaces import listing_ids_by_id_page
from shared.prioritization_ballots import ballots_pk, is_ballot, merged_ballot, moved_key
from shared.prioritization_keys import PRIORITIZATION_PK, ROW_BALLOT_WRITES_FIELD, ROW_SK_PREFIX, parse_ballot_sk
from shared.scoped_keys import scoped_pk
from shared.timestamps import now_iso
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WorkspaceScope

#: The delete record's kind (remove_orphan_ballots.py's too), and why the move removed each old ballot.
AUDIT_KIND: Final = 'prioritization_ballot'
MOVE_REASON: Final = 'moved: copy verified'
#: The record id's first part, so a move's record never takes the key of an orphan's removal of the same ballot.
MOVE_RECORD: Final = 'moved'
#: The core stack's output naming voc-aggregates (core-stack.ts).
TABLE_OUTPUT: Final = 'AggregatesTableName'
_KEY: Final = ('pk', 'sk')


@dataclass
class Move:
    """One board's move: what it found and, with ``--apply``, what it did."""
    scope: str
    already_moved: bool = False
    ballots: int = 0
    #: Ballots that already have a copy in the ballots' partition (a save since the deploy, or an earlier run).
    with_copy: int = 0
    copied: int = 0
    removed: int = 0
    #: Ballots changed between the steps (left as they are: a second run takes them).
    changed: int = 0
    #: Copies that did not read back as put (left: a second run takes them).
    mismatched: int = 0
    marked: bool = False


def _partition(table: Any, pk: str) -> Iterator[dict[str, Any]]:
    """Every item of ``pk``, strongly consistent."""
    request: dict[str, Any] = {'KeyConditionExpression': Key('pk').eq(pk), 'ConsistentRead': True}
    while True:
        page = table.query(**request)
        yield from page.get('Items', [])
        if not page.get('LastEvaluatedKey'):
            return
        request['ExclusiveStartKey'] = page['LastEvaluatedKey']


def _stored(table: Any, pk: str, sk: str) -> dict[str, Any] | None:
    found = table.get_item(Key={'pk': pk, 'sk': sk}, ConsistentRead=True).get('Item')
    return dict(found) if isinstance(found, Mapping) else None


def unchanged(item: Mapping[str, Any]) -> dict[str, Any]:
    """The condition that ``item`` is stored exactly as read: it exists and each of its attributes holds the value
    read (every save changes ``updated_at`` at least)."""
    names: dict[str, str] = {}
    values: dict[str, Any] = {}
    parts = ['attribute_exists(pk)']
    for index, name in enumerate(sorted(name for name in item if name not in _KEY)):
        names[f'#a{index}'] = name
        values[f':a{index}'] = item[name]
        parts.append(f'#a{index} = :a{index}')
    condition: dict[str, Any] = {'ConditionExpression': ' AND '.join(parts)}
    if names:
        condition.update(ExpressionAttributeNames=names, ExpressionAttributeValues=values)
    return condition


def copy_of(old: Mapping[str, Any], copy: Mapping[str, Any] | None, pk: str) -> dict[str, Any]:
    """The ballot as it goes into the ballots' partition ``pk``: the old one with its copy's fields over it."""
    merged = merged_ballot(old, copy) or dict(old)
    return {**merged, 'pk': pk}


def _row_exists(table: Any, board: str, row_id: str) -> bool:
    key = {'pk': board, 'sk': f'{ROW_SK_PREFIX}{row_id}'}
    return 'Item' in table.get_item(Key=key, ConsistentRead=True, ProjectionExpression='pk')


def _put_copy(table: Any, board: str, row_id: str, item: dict[str, Any], copy: Mapping[str, Any] | None) -> bool:
    """Step 2a: the copy put while its key is as read (absent, or ``copy`` unchanged), with the row's fence moved in
    the same transaction while the row exists. False when anything changed meanwhile."""
    condition = unchanged(copy) if copy is not None else {'ConditionExpression': 'attribute_not_exists(pk)'}
    put = {'TableName': table.name, 'Item': item, **condition}
    try:
        if not _row_exists(table, board, row_id):
            table.put_item(Item=item, **condition)
            return True
        table.meta.client.transact_write_items(TransactItems=[
            {'Put': put},
            {'Update': {'TableName': table.name, 'Key': {'pk': board, 'sk': f'{ROW_SK_PREFIX}{row_id}'},
                        'ConditionExpression': 'attribute_exists(sk)', 'UpdateExpression': 'ADD #writes :one',
                        'ExpressionAttributeNames': {'#writes': ROW_BALLOT_WRITES_FIELD},
                        'ExpressionAttributeValues': {':one': 1}}},
        ])
    except ClientError as error:
        # A failed condition, or a transaction cancelled by a live write's contention: changed meanwhile, either way
        # left for a second run (nothing of the transaction was written).
        if is_conditional_check_failure(error) or _cancelled(error):
            return False
        raise
    return True


def _cancelled(error: ClientError) -> bool:
    return error.response.get('Error', {}).get('Code') == 'TransactionCanceledException'


def _move_one(table: Any, workspace: WorkspaceScope | None, old: dict[str, Any], move: Move,
              actor: Mapping[str, str]) -> None:
    """Steps 2a to 2d for one old ballot."""
    board, pk, sk = scoped_pk(workspace, PRIORITIZATION_PK), ballots_pk(workspace), str(old['sk'])
    parsed = parse_ballot_sk(sk)
    if parsed is None:
        return
    row_id, reviewer = parsed
    copy = _stored(table, pk, sk)
    wanted = copy_of(old, copy, pk)
    if copy != wanted:
        if not _put_copy(table, board, row_id, wanted, copy):
            move.changed += 1
            return
        move.copied += 1
    if _stored(table, pk, sk) != wanted:
        move.mismatched += 1
        return
    record_delete_once(table, kind=AUDIT_KIND, record_id=scoped_record_id(workspace, MOVE_RECORD, row_id, reviewer),
                       target=delete_target(workspace, row_id=row_id, reviewer=reviewer, moved_to=pk),
                       actor=actor, reason=MOVE_REASON)
    try:
        table.delete_item(Key={'pk': board, 'sk': sk}, **unchanged(old))
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        move.changed += 1
        return
    move.removed += 1


def _old_ballots(table: Any, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    return [item for item in _partition(table, scoped_pk(workspace, PRIORITIZATION_PK)) if is_ballot(item)]


def move_board(table: Any, workspace: WorkspaceScope | None, actor: Mapping[str, str] | None) -> Move:
    """One board's move (the module docstring); with ``actor`` None, a dry run that writes nothing."""
    move = Move(scope='deployment' if workspace is None else workspace.ws)
    if _stored(table, **moved_key(workspace)) is not None:
        move.already_moved = True
        return move
    pk = ballots_pk(workspace)
    old_ballots = _old_ballots(table, workspace)
    move.ballots = len(old_ballots)
    move.with_copy = sum(1 for old in old_ballots if _stored(table, pk, str(old['sk'])) is not None)
    if actor is None:
        return move
    for old in old_ballots:
        _move_one(table, workspace, old, move, actor)
    if move.changed or move.mismatched or _old_ballots(table, workspace):
        return move
    marker = {**moved_key(workspace), 'moved_at': now_iso(), 'moved_by': dict(actor)}
    try:
        table.put_item(Item=marker, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
    move.marked = True
    return move


def summary(moves: list[Move], *, applied: bool) -> str:
    lines = ['APPLIED' if applied else 'DRY RUN (pass --apply --operator ID to move)']
    for move in moves:
        if move.already_moved:
            lines.append(f'  {move.scope}: already moved')
            continue
        lines.append(f'  {move.scope}: old ballots {move.ballots} (with a copy already: {move.with_copy})')
        if applied:
            lines.append(f'    copied {move.copied}, removed {move.removed}, changed meanwhile {move.changed}, '
                         f'copy mismatched {move.mismatched}; '
                         + ('marked moved' if move.marked else 'NOT marked: run again'))
    return '\n'.join(lines)


def _workspace(value: str | None) -> WorkspaceScope | None:
    if value is None:
        return None
    if not is_workspace_id(value):
        raise argparse.ArgumentTypeError(f'{value!r} is not a workspace id')
    return WorkspaceScope(value)


def listed_workspaces(workspaces_table: Any) -> list[WorkspaceScope]:
    """Every workspace the platform lists (voc-workspaces' ``WORKSPACES``, by id, paged)."""
    scopes: list[WorkspaceScope] = []
    start: dict[str, Any] | None = None
    while True:
        rows, start = listing_ids_by_id_page(workspaces_table, limit=None, start=start)
        scopes.extend(WorkspaceScope(str(row['workspace_id'])) for row in rows
                      if is_workspace_id(row.get('workspace_id')))
        if start is None:
            return scopes


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n\n')[0])
    parser.add_argument('--region', help='the AWS region (else the configured one)')
    parser.add_argument('--stack', default='VocCoreStack', help=f'the core stack, whose {TABLE_OUTPUT} names the table')
    parser.add_argument('--aggregates-table', help='the voc-aggregates table (else the stack output)')
    parser.add_argument('--workspaces-table',
                        help='voc-workspaces: listed with --all; a workspace\'s records copied there')
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--workspace', help="a workspace's board (its id, ws_…); else the deployment's")
    scope.add_argument('--all', action='store_true', help="the deployment's board and every listed workspace's")
    parser.add_argument('--apply', action='store_true', help='move the ballots (default: dry run)')
    parser.add_argument('--operator', help='with --apply: who runs it, the records\' actor (an id, never an email)')
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        workspace = _workspace(args.workspace)
        actor = one_off_cli.operator_actor(args.operator) if args.apply else None
    except (argparse.ArgumentTypeError, ValueError) as error:
        parser.error(str(error))
    if args.all and not args.workspaces_table:
        parser.error('--all lists the workspaces from voc-workspaces: pass --workspaces-table')
    if args.workspaces_table:
        os.environ['WORKSPACES_TABLE'] = args.workspaces_table   # (shared/delete_audit.py: a record's workspace copy)

    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    session = boto3.session.Session(region_name=args.region)
    name = args.aggregates_table or stack_output(
        session.client('cloudformation'), args.stack, TABLE_OUTPUT, 'pass --aggregates-table')
    table = session.resource('dynamodb').Table(name)
    if args.all:
        scopes: list[WorkspaceScope | None] = [
            None, *listed_workspaces(session.resource('dynamodb').Table(args.workspaces_table))]
    else:
        scopes = [workspace]
    moves = [move_board(table, scope_of, actor) for scope_of in scopes]
    print(summary(moves, applied=actor is not None))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

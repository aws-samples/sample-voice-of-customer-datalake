"""List the owners of the workspace conversations kept before 7.19.00 (docs/multi-workspace.md, "Upgrading").

Since 7.19.00 every save of a conversation inside a workspace first lists its owner in the workspace's list of
conversation owners, ``WS#{ws}#CONVERSANTS`` / ``{sub}`` with ``first_at`` in voc-conversations
(``shared/conversations.py``), so the workspace's export and delete find every ``WS#{ws}#USER#{sub}`` partition with
one Query. Conversations kept inside a workspace from 7.15.00 to 7.18.00 have no such row. This script, once, for one
deployment:

1. scans voc-conversations for the conversation rows (``sk CONV#…``) of ``WS#{ws}#USER#{sub}`` partitions (one paged
   Scan, the only read of the whole table; the other partitions are not returned);
2. takes each owner's earliest ``created_at`` there as their ``first_at`` (the run's time when none is stored);
3. reads each owner's workspace status in voc-workspaces (``shared/ws_repo.py`` ``workspace_status``, one strongly
   consistent GetItem of its ``META`` per workspace, as every writer of a workspace's data asks): an owner of a
   workspace that is not ``active`` (``deleting``, gone) is left alone and counted, so the run never writes a row
   naming a person into a workspace whose hard delete is under way (TENETS.md D5, D8);
4. with ``--apply``, puts each owner's row if absent, through the same writer the chat routes use
   (``record_conversant``: a conditional PutItem, so a row a save wrote meanwhile, or an earlier run, is kept as it
   is and nothing is duplicated). It never changes or deletes a conversation.

DRY RUN BY DEFAULT: it reads, then prints each owner it would list and a summary. Idempotent: a second run lists
nobody. Needed only for a deployment that ran 7.15.00 to 7.18.00 with workspaces; a fresh deployment (decision 21)
has nothing to list.

Usage (from voc-datalake/):
    .venv/bin/python scripts/conversations/backfill_conversants.py [--stack VocCoreStack] [--region us-west-2]
    .venv/bin/python scripts/conversations/backfill_conversants.py --conversations-table NAME --workspaces-table NAME --apply
Table names: the flags, else the CONVERSATIONS_TABLE / WORKSPACES_TABLE environment, else the core stack's
ConversationsTableName output and its WorkspacesTable resource. The operator's credentials need voc-workspaces
GetItem of ``WS#*`` ``META`` besides the conversations table's Scan, GetItem and PutItem.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# `scripts/`, for `operator_common`, which puts `lambda/` on the path
# (so the keys and the writer are the ones the chat routes use).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from operator_common import stack_output
from shared.conversations import CONVERSATION_SK_PREFIX, conversant_key, conversation_partition, record_conversant
from shared.dynamo_paging import iter_query
from shared.workspace_ids import ACTIVE
from shared.ws_repo import WORKSPACE_KEY_PREFIX, WorkspaceScope, partition_scope, workspace_status, ws_table


@dataclass
class Report:
    #: Conversation rows of workspace partitions the scan returned.
    conversations: int = 0
    #: Distinct (workspace, person) pairs among them.
    owners: int = 0
    listed: int = 0
    already_listed: int = 0
    #: Rows under ``WS#`` that are not a member's conversation partition (or name no workspace): left alone.
    skipped: int = 0
    #: Owners of a workspace that is not ``active`` (deleting, or gone): left alone, never listed.
    inactive: int = 0


@dataclass(frozen=True)
class Owner:
    scope: WorkspaceScope
    sub: str


def owner_of(partition: object) -> Owner | None:
    """The owner a ``WS#{ws}#USER#{sub}`` partition belongs to, else None (another row, or a malformed key)."""
    try:
        scope = partition_scope(partition)
    except ValueError:
        return None
    if scope is None or not isinstance(partition, str):
        return None
    prefix = f'{scope.prefix}USER#'
    sub = partition[len(prefix):] if partition.startswith(prefix) else ''
    if not sub or conversation_partition(sub, scope) != partition:
        return None
    return Owner(scope, sub)


def workspace_conversations(table: Any) -> Iterator[dict]:
    """Every conversation row (``CONV#…``) of a ``WS#…`` partition, every page of one Scan (paged by the layer's
    ``iter_query``, which follows ``LastEvaluatedKey`` the same way for a Scan)."""
    from boto3.dynamodb.conditions import Attr  # deferred: importable without AWS config

    return iter_query(_ScanPages(table), {
        'FilterExpression': Attr('pk').begins_with(WORKSPACE_KEY_PREFIX) & Attr('sk').begins_with(CONVERSATION_SK_PREFIX),
        'ProjectionExpression': '#pk, #sk, #created',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#created': 'created_at'},
    })


class _ScanPages:
    """A table whose ``query`` is its ``scan``, for ``iter_query``'s paging."""

    def __init__(self, table: Any) -> None:
        self.query = table.scan


def find_owners(table: Any, report: Report) -> dict[Owner, str | None]:
    """Each owner with the earliest ``created_at`` of their conversations there (None when none stores one)."""
    owners: dict[Owner, str | None] = {}
    for row in workspace_conversations(table):
        owner = owner_of(row.get('pk'))
        if owner is None:
            report.skipped += 1
            continue
        report.conversations += 1
        earliest = owners.setdefault(owner, None)
        created = row.get('created_at')
        if isinstance(created, str) and created and (earliest is None or created < earliest):
            owners[owner] = created
    report.owners = len(owners)
    return owners


def is_listed(table: Any, owner: Owner) -> bool:
    """Whether the owner's row is already there (the dry run's report; ``--apply`` relies on the put's condition)."""
    view = ws_table(owner.scope, table)
    return 'Item' in view.get_item(conversant_key(owner.scope, owner.sub), ConsistentRead=True,
                                   ProjectionExpression='#pk', ExpressionAttributeNames={'#pk': 'pk'})


def active_check(workspaces_table: Any) -> Callable[[WorkspaceScope], bool]:
    """Whether a workspace is ``active`` now, read once per workspace a run (a failed read raises: the run stops)."""
    seen: dict[str, bool] = {}

    def active(scope: WorkspaceScope) -> bool:
        if scope.ws not in seen:
            seen[scope.ws] = workspace_status(workspaces_table, scope) == ACTIVE
        return seen[scope.ws]
    return active


def run(table: Any, *, apply: bool, workspace_active: Callable[[WorkspaceScope], bool],
        now: Callable[[], str] = lambda: datetime.now(UTC).isoformat(),
        out: Callable[[str], None] = print) -> Report:
    """One pass: each owner of an active workspace listed (``--apply``) or reported; the others left alone."""
    report = Report()
    owners = find_owners(table, report)
    for owner, first_at in sorted(owners.items(), key=lambda entry: (entry[0].scope.ws, entry[0].sub)):
        if not workspace_active(owner.scope):
            report.inactive += 1
            continue
        stamp = first_at or now()
        if apply:
            written = record_conversant(ws_table(owner.scope, table), owner.sub, stamp)
        else:
            written = not is_listed(table, owner)
        if written:
            report.listed += 1
            out(f'{owner.scope.ws}  {owner.sub}  first_at {stamp}')
        else:
            report.already_listed += 1
    return report


#: The core stack's output naming voc-conversations (core-stack.ts).
TABLE_OUTPUT = 'ConversationsTableName'


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """The command line: a dry run unless ``--apply``."""
    parser = argparse.ArgumentParser(description='List the owners of workspace conversations kept before 7.19.00.')
    parser.add_argument('--apply', action='store_true', help='write the missing owner rows (default: dry run)')
    parser.add_argument('--conversations-table', default=os.environ.get('CONVERSATIONS_TABLE'),
                        help=f'table name (default: CONVERSATIONS_TABLE, else the stack output {TABLE_OUTPUT})')
    parser.add_argument('--workspaces-table', default=os.environ.get('WORKSPACES_TABLE'),
                        help='voc-workspaces table name (default: WORKSPACES_TABLE, else the stack\'s WorkspacesTable)')
    parser.add_argument('--stack', default='VocCoreStack', help='core stack holding that output')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    return parser.parse_args(argv)


def table_name(args: argparse.Namespace, cloudformation: Any) -> str:
    """The flag or the environment, else the core stack's output; exits when none names the table."""
    if args.conversations_table:
        return str(args.conversations_table)
    return stack_output(cloudformation, args.stack, TABLE_OUTPUT, 'pass --conversations-table')


#: The core stack's voc-workspaces (lib/stacks/core-stack.ts `createEncryptedTable('WorkspacesTable', …)`): its
#: logical id is the construct's id and CloudFormation's eight-character hash (as scripts/project_bundle/deployment.py).
_WORKSPACES_TABLE_ID = re.compile(r'WorkspacesTable[0-9A-F]{8}')


def workspaces_table_name(args: argparse.Namespace, cloudformation: Any) -> str:
    """The flag or the environment, else the core stack's WorkspacesTable resource; exits when none names it."""
    if args.workspaces_table:
        return str(args.workspaces_table)
    for page in cloudformation.get_paginator('list_stack_resources').paginate(StackName=args.stack):
        for resource in page.get('StackResourceSummaries', []):
            if (resource.get('ResourceType') == 'AWS::DynamoDB::Table'
                    and _WORKSPACES_TABLE_ID.fullmatch(str(resource.get('LogicalResourceId', '')))):
                return str(resource['PhysicalResourceId'])
    raise SystemExit(f'{args.stack} has no WorkspacesTable: pass --workspaces-table')


def summary(report: Report, apply: bool) -> str:
    """One line for the end of the run."""
    verb = 'listed' if apply else 'would list (dry run; --apply writes)'
    return (f'{report.conversations} workspace conversations, {report.owners} owners: {verb} {report.listed}, '
            f'{report.already_listed} already listed, {report.inactive} of a workspace not active left alone, '
            f'{report.skipped} other WS# rows left alone')


def main(argv: list[str] | None = None) -> int:
    """Resolve the table, run once, print the summary."""
    options = parse_args(argv)
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    aws = boto3.session.Session(region_name=options.region)
    cloudformation = aws.client('cloudformation')
    dynamodb = aws.resource('dynamodb')
    conversations = dynamodb.Table(table_name(options, cloudformation))
    workspaces = dynamodb.Table(workspaces_table_name(options, cloudformation))
    print(summary(run(conversations, apply=options.apply, workspace_active=active_check(workspaces)), options.apply))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

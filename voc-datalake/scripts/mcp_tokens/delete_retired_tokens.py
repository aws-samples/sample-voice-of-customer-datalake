#!/usr/bin/env python3
"""Delete the per-project MCP tokens 3.00.00 retired (8.00.00; CHANGELOG 8.00.00, "Upgrade notes"; docs/mcp.md).

The per-project MCP server (``POST /mcp``) was removed in 3.00.00. Its tokens stayed in voc-projects, unused: the
``MCPTOKEN`` partition (and any ``MCPTOKEN#…`` partition of that design), each row a token's id and the hash of its
secret. Nothing reads them: the global server's role can read only ``MCPGTOKEN`` and answers such a token with a 401
(lambda/shared/mcp_global_tokens.py). They are credentials, not customer data, so keeping them protects no one and
leaves secret hashes in the table. This script, once, for one deployment:

1. finds every retired token row: one strongly consistent Scan of voc-projects, filtered to the partitions
   ``MCPTOKEN`` and ``MCPTOKEN#…``, and a workspace's ``WS#{ws}#MCPTOKEN`` and ``WS#{ws}#MCPTOKEN#…`` (no release
   writes those, but a deployment's data copied into a workspace could hold them), projected to ``pk``, ``sk`` and
   ``token_id`` (a row's secret hash is never read). The workspace is read from the key by the workspace layer
   (lambda/shared/ws_repo.py ``partition_scope``); a key that starts ``WS#`` but names no workspace is skipped and
   counted, never treated as the deployment's;
2. with ``--apply``, for each row, first writes its delete record, ``AUDIT#delete`` kind ``mcp_token_retired``
   (lambda/shared/delete_audit.py ``record_delete_once``: put if absent, so a run stopped midway and run again writes
   no second row; it raises, and nothing is deleted, when it cannot be written), with ids only: the row's
   ``token_id``, or, for a row with no usable id, a digest of its key (never its key, which could hold a hash, and
   never the secret's hash), and the workspace's id for a workspace's row; the actor is the operator ``--apply``
   names with ``--operator`` (an id, never an email). Then it deletes the row.

DRY RUN BY DEFAULT: it reads, then prints what it would delete, by scope; it writes nothing. Idempotent: a second run
finds nothing. It never touches a global token (``MCPGTOKEN``), its creator index, or anything else.

How to run it (a dry run; then ``--apply --operator ID``), and where its table comes from: the shared command line's
docstring (scripts/projects/one_off_cli.py).
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import Any, Final

# voc-datalake/, for scripts/projects/one_off_cli.py (by its path from here, as the type checker reads it), which
# puts lambda/ on the path for the imports below.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from boto3.dynamodb.conditions import Attr
from scripts.projects import one_off_cli

from shared.delete_audit import delete_target, record_delete_once, scoped_record_id
from shared.mcp_global_tokens import is_path_id
from shared.ws_repo import WORKSPACE_KEY_PREFIX, WorkspaceScope, partition_scope

#: The retired design's partition, and the prefix of any other partition it had.
RETIRED_PARTITION: Final = 'MCPTOKEN'
RETIRED_PREFIX: Final = f'{RETIRED_PARTITION}#'
#: The delete record's kind and the reason every record gives.
RECORD_KIND: Final = 'mcp_token_retired'
RECORD_REASON: Final = ('retired: a per-project MCP token, refused since 3.00.00 '
                        '(scripts/mcp_tokens/delete_retired_tokens.py)')
DEPLOYMENT: Final = 'deployment'


@dataclass(frozen=True)
class RetiredRow:
    """One retired token row: its key, its scope (None: the deployment's) and its ``token_id`` when usable."""

    key: dict[str, str]
    scope: WorkspaceScope | None
    token_id: str | None


@dataclass
class Report:
    found: dict[str, int] = field(default_factory=dict)
    skipped_malformed: int = 0
    records_written: int = 0
    already_recorded: int = 0
    deleted: int = 0


def _retired_part(partition: str) -> bool:
    return partition == RETIRED_PARTITION or partition.startswith(RETIRED_PREFIX)


def retired_scope(partition: object) -> tuple[bool, WorkspaceScope | None]:
    """``(retired, scope)`` of a partition key: whether it is a retired token partition, the deployment's (scope
    None) or a workspace's. ValueError for a ``WS#`` key that names no workspace (``partition_scope``)."""
    if not isinstance(partition, str):
        return False, None
    scope = partition_scope(partition)
    if scope is None:
        return _retired_part(partition), None
    return _retired_part(partition[len(scope.prefix):]), scope


def _scan(table: Any) -> Iterator[dict]:
    """The candidate rows, keys and ``token_id`` only, every page (a Scan's page may hold no match)."""
    request: dict[str, Any] = {
        'FilterExpression': Attr('pk').begins_with(RETIRED_PARTITION)
        | (Attr('pk').begins_with(WORKSPACE_KEY_PREFIX) & Attr('pk').contains(f'#{RETIRED_PARTITION}')),
        'ProjectionExpression': 'pk, sk, token_id',
        'ConsistentRead': True,
    }
    while True:
        response = table.scan(**request)
        yield from (item for item in response.get('Items', []) if isinstance(item, dict))
        cursor = response.get('LastEvaluatedKey')
        if not cursor:
            return
        request['ExclusiveStartKey'] = cursor


def find(table: Any, report: Report) -> list[RetiredRow]:
    """Every retired token row, counted by scope in ``report`` (a malformed workspace key skipped and counted)."""
    rows: list[RetiredRow] = []
    for item in _scan(table):
        pk, sk = item.get('pk'), item.get('sk')
        if not isinstance(pk, str) or not isinstance(sk, str):
            continue
        try:
            retired, scope = retired_scope(pk)
        except ValueError:
            report.skipped_malformed += 1
            continue
        if not retired:
            continue
        token_id = item.get('token_id')
        rows.append(RetiredRow({'pk': pk, 'sk': sk}, scope, str(token_id) if is_path_id(token_id) else None))
        name = DEPLOYMENT if scope is None else scope.ws
        report.found[name] = report.found.get(name, 0) + 1
    return rows


def _record_ids(row: RetiredRow) -> dict[str, str]:
    """What the record names of the row: its ``token_id``, else a digest of its key (never the key or a hash)."""
    if row.token_id is not None:
        return {'token_id': row.token_id}
    digest = hashlib.sha256(f"{row.key['pk']}\n{row.key['sk']}".encode()).hexdigest()[:32]
    return {'row_digest': digest}


def delete(table: Any, rows: list[RetiredRow], actor: dict[str, str], report: Report) -> None:
    """Each row's record first (raising when it cannot be written: then nothing more is deleted), then the row; none
    at all while a workspace's row is among them and no voc-workspaces is named (its record's copy into the
    workspace's own audit, one_off_cli ``require_workspace_copies``)."""
    one_off_cli.require_workspace_copies(any(row.scope is not None for row in rows))
    for row in rows:
        ids = _record_ids(row)
        written = record_delete_once(table, kind=RECORD_KIND, record_id=scoped_record_id(row.scope, *ids.values()),
                                     target=delete_target(row.scope, **ids), actor=actor, reason=RECORD_REASON)
        if written:
            report.records_written += 1
        else:
            report.already_recorded += 1
        table.delete_item(Key=row.key)
        report.deleted += 1


def run(table: Any, *, apply: bool, operator: str | None = None) -> Report:
    """Find, and with ``apply`` delete, the retired token rows; answers the counts."""
    actor = one_off_cli.operator_actor(operator) if apply else None
    report = Report()
    rows = find(table, report)
    if actor:
        delete(table, rows, actor, report)
    return report


def summary(report: Report, apply: bool) -> str:
    lines = ['APPLIED' if apply else 'DRY RUN (pass --apply --operator ID to delete)']
    for name, count in sorted(report.found.items()):
        lines.append(f'  retired token rows in {name}: {count}')
    if not report.found:
        lines.append('  retired token rows: none')
    lines.append(f'  skipped (a WS# key naming no workspace): {report.skipped_malformed}')
    if apply:
        lines.append(f'  records written: {report.records_written} (already recorded: {report.already_recorded})')
        lines.append(f'  rows deleted: {report.deleted}')
    return '\n'.join(lines)


OPTIONS: Final[tuple[tuple[str, dict[str, Any]], ...]] = (
    one_off_cli.apply_option('delete what the dry run lists, each recorded first'),
    one_off_cli.WORKSPACES_TABLE_OPTION,
)
DESCRIPTION: Final = 'Delete the per-project MCP tokens 3.00.00 retired, each recorded.'
#: The command line (one_off_cli ``parse``: ``--apply`` needs a valid ``--operator``): the tests' handle on it.
parse_args: Callable[[list[str] | None], argparse.Namespace] = partial(one_off_cli.parse, DESCRIPTION, OPTIONS)


def _act(table: Any, options: argparse.Namespace) -> str:
    one_off_cli.name_workspaces_table(options.workspaces_table)
    return summary(run(table, apply=options.apply, operator=options.operator), options.apply)


def main(argv: list[str] | None = None) -> int:
    """Find, and with ``--apply`` delete, on the table the options name (one_off_cli ``main``)."""
    return one_off_cli.main(DESCRIPTION, OPTIONS, argv, _act)


if __name__ == '__main__':
    raise SystemExit(main())

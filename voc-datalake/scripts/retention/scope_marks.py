"""What the 8.00.00 one-off feedback scripts (`backfill_review_dates.py`, `rekey_feedback.py`) share: the ``--scope``
values and CLI, a feedback item's scope, the run's per-scope report, the scope mark's conditional write and the two
tables a run opens.

Both scripts put this directory on `sys.path` before importing it, because `scripts/` is not a package (as
`retention_common.py`, which this module imports after it).
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from typing import Any

from botocore.exceptions import ClientError
from retention_common import is_conditional_failure, resolve_tables, table_parser

from shared.ws_repo import WorkspaceScope, scope_from_key

#: ``--scope`` values besides a workspace id.
ALL, DEPLOYMENT = 'all', 'deployment'
_SOURCE_PK = 'SOURCE#'


@dataclass
class ScopeReport[CountT]:
    #: By scope: ``deployment`` or the workspace id.
    scopes: dict[str, CountT] = field(default_factory=dict)
    marked: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)


def scope_args(description: str, argv: list[str] | None) -> argparse.Namespace:
    """The scripts' CLI: retention_common's table arguments and ``--scope``, parsed from ``argv``."""
    parser = table_parser(description)
    parser.add_argument('--scope', default=ALL, help="'all' (default), 'deployment' or one workspace id")
    return parser.parse_args(argv)


def run_tables(args: argparse.Namespace) -> tuple[Any, Any]:
    """voc-feedback and voc-aggregates, as ``args`` name them (or the core stack's outputs)."""
    resource = resolve_tables(args).resource('dynamodb')
    return resource.Table(args.feedback_table), resource.Table(args.aggregates_table)


def first_scope(only: str) -> str:
    """The report's first scope for ``--scope`` ``only``: ``deployment`` for ``all``, else ``only``. A malformed
    workspace id is a ValueError, before anything is read."""
    if only not in (ALL, DEPLOYMENT):
        WorkspaceScope(only)
    return DEPLOYMENT if only == ALL else only


def item_scope(pk: object) -> tuple[bool, WorkspaceScope | None]:
    """``(is a feedback partition, its scope)`` for an item's ``pk``: the deployment's ``SOURCE#…`` (None), a
    workspace's ``WS#{ws}#SOURCE#…``, or ``(False, None)`` for any other row (an audit row, a malformed key)."""
    if isinstance(pk, str) and pk.startswith(_SOURCE_PK):
        return True, None
    try:
        scope = scope_from_key(pk)
    except ValueError:
        return False, None
    return (True, scope) if str(pk).startswith(scope.prefix + _SOURCE_PK) else (False, None)


def scope_name(scope: WorkspaceScope | None) -> str:
    """The report's name of ``scope``: its workspace id, or ``deployment``."""
    return scope.ws if scope is not None else DEPLOYMENT


def named_scope(name: str) -> WorkspaceScope | None:
    """The scope a report names (``scope_name``'s inverse)."""
    return None if name == DEPLOYMENT else WorkspaceScope(name)


def wanted(scope: WorkspaceScope | None, only: str) -> bool:
    """Whether a run of ``--scope`` ``only`` takes an item of ``scope``."""
    return only == ALL or scope_name(scope) == only


def put_mark(aggregates: Any, key: dict[str, str], *, by: str, all_scopes: bool, now: str) -> bool:
    """The scope's mark at ``key``, written by the script ``by``; True when written, False when one was there (a full
    run adds ``all_scopes`` to it)."""
    try:
        aggregates.put_item(Item={**key, 'at': now, 'by': by, 'all_scopes': all_scopes},
                            ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_failure(error):
            raise
    else:
        return True
    if all_scopes:
        aggregates.update_item(Key=key, UpdateExpression='SET all_scopes = :t, all_scopes_at = :at',
                               ExpressionAttributeValues={':t': True, ':at': now})
    return False

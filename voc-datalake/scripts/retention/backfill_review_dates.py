"""Backfill the review-date index keys (``gsi6pk`` / ``gsi6sk``) on feedback stored before 8.00.00, then mark each
scope done (docs/data-lake-structure.md, "Feedback table indexes"; docs/categories.md, "Review date windows").

Since 8.00.00 the processor keys every review it stores by the day the customer wrote it
(lambda/shared/review_date_index.py), and ``gsi6-by-review-date`` lists them. An item stored BEFORE the deploy carries
no such key, so a review-date window would miss it: until a scope's mark exists, its review-date readers walk the
import days instead, as before. This script sets the keys on every ``FEEDBACK#`` item of the scope that has none
(computed from its ``source_created_at``, ``date``, ``processed_at`` and ``feedback_id`` exactly as the processor
computes them) and then writes the scope's mark (``REVIEW_INDEX`` / ``MARK`` in voc-aggregates, a workspace's
``WS#{ws}#REVIEW_INDEX`` / ``MARK``). It touches no other attribute and no other row.

``--scope all`` (the default) reads the whole table once and marks the deployment and every workspace it met; the
deployment's mark then says ``all_scopes``, so a workspace with no item yet, or created later, is ready too (all its
reviews come from the new processor). ``--scope deployment`` or ``--scope <workspace id>`` backfills one scope and
marks it alone. Run it after the deploy of 8.00.00 has finished (VocProcessingStack included), and not while a
workspace's hard delete is running. A deployment created on 8.00.00 or later does not need it: its creation writes the
deployment's mark with ``all_scopes`` (lib/stacks/review-index-seed.ts); a run there finds nothing to key and keeps it.

DRY RUN BY DEFAULT: one Scan of voc-feedback (keys and the four dates and id alone), counting what it would set.
Pass ``--apply`` to write. Each write is conditional (the item still there, no ``gsi6pk`` yet), so it is safe to
re-run or to interrupt; it never deletes and never creates an item. The marks are written only once the whole read
ended with every write done; a mark already there is kept (the full run's ``all_scopes`` is added to it).

It costs one Scan of voc-feedback and one UpdateItem per item it sets, plus one PutItem per mark.

Usage:
    python scripts/retention/backfill_review_dates.py [--scope all|deployment|<ws id>] [--stack VocCoreStack]
    python scripts/retention/backfill_review_dates.py --feedback-table F --aggregates-table A --apply
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from botocore.exceptions import ClientError

sys.path.insert(0, str(Path(__file__).resolve().parent))

from retention_common import is_conditional_failure as _is_conditional_failure
from retention_common import resolve_tables, table_parser

from operator_common import scan_all as _scan
from shared.aws import update_unless_condition_fails
from shared.feedback_partitions import REVIEW_DATE_INDEX_PARTITION, REVIEW_DATE_INDEX_SORT
from shared.feedback_rekey import REKEYED_TO
from shared.review_date_index import item_index_keys, mark_key
from shared.ws_repo import WorkspaceScope, scope_from_key

#: ``--scope`` values besides a workspace id.
ALL, DEPLOYMENT = 'all', 'deployment'
#: What the Scan reads of each item.
_FIELDS = ('pk', 'sk', 'feedback_id', 'source_created_at', 'date', 'processed_at', REVIEW_DATE_INDEX_PARTITION,
           REKEYED_TO)
_FEEDBACK_SK = 'FEEDBACK#'
_SOURCE_PK = 'SOURCE#'


@dataclass
class ScopeCount:
    scanned: int = 0
    #: Items with no ``gsi6pk`` yet: the ones this run sets (or, dry, would set).
    missing: int = 0
    updated: int = 0
    #: Items gone or keyed by the processor between the Scan and the write (the condition refused them).
    skipped: int = 0
    #: Items with no processing day (``date``) or id: no key can be computed; no review-date read admits them either.
    unkeyed: int = 0


@dataclass
class Report:
    #: By scope: ``deployment`` or the workspace id.
    scopes: dict[str, ScopeCount] = field(default_factory=dict)
    marked: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)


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


def _scope_name(scope: WorkspaceScope | None) -> str:
    return scope.ws if scope is not None else DEPLOYMENT


def _wanted(scope: WorkspaceScope | None, only: str) -> bool:
    return only == ALL or _scope_name(scope) == only


def _set_keys(feedback: Any, row: dict, keys: dict[str, str]) -> bool:
    """One conditional UpdateItem: True when it set the keys, False when the condition refused it."""
    return update_unless_condition_fails(
        feedback, Key={'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='SET #p = :p, #s = :s',
        ConditionExpression='attribute_exists(pk) AND attribute_not_exists(#p) AND attribute_not_exists(#moved)',
        ExpressionAttributeNames={'#p': REVIEW_DATE_INDEX_PARTITION, '#s': REVIEW_DATE_INDEX_SORT, '#moved': REKEYED_TO},
        ExpressionAttributeValues={':p': keys[REVIEW_DATE_INDEX_PARTITION], ':s': keys[REVIEW_DATE_INDEX_SORT]})


def _visit(feedback: Any, row: dict, count: ScopeCount, scope: WorkspaceScope | None, *, apply: bool) -> None:
    count.scanned += 1
    # Keyed already, or (8.00.00) an original the feedback re-key moved: its copy holds the index keys, never it.
    if REVIEW_DATE_INDEX_PARTITION in row or REKEYED_TO in row:
        return
    keys = item_index_keys(row, scope)
    if not keys:
        count.unkeyed += 1
        return
    count.missing += 1
    if not apply:
        return
    if _set_keys(feedback, row, keys):
        count.updated += 1
    else:
        count.skipped += 1


def _put_mark(aggregates: Any, scope: WorkspaceScope | None, *, all_scopes: bool, now: str) -> bool:
    """The scope's mark; True when written, False when one was there (a full run adds ``all_scopes`` to it)."""
    key = mark_key(scope)
    try:
        aggregates.put_item(Item={**key, 'at': now, 'by': 'backfill_review_dates', 'all_scopes': all_scopes},
                            ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not _is_conditional_failure(error):
            raise
    else:
        return True
    if all_scopes:
        aggregates.update_item(Key=key, UpdateExpression='SET all_scopes = :t, all_scopes_at = :at',
                               ExpressionAttributeValues={':t': True, ':at': now})
    return False


def run(feedback: Any, aggregates: Any, *, apply: bool, only: str = ALL) -> Report:
    """One pass over voc-feedback, then the marks (the module docstring)."""
    if only not in (ALL, DEPLOYMENT):
        WorkspaceScope(only)  # ValueError for a malformed workspace id, before anything is read
    report = Report(scopes={DEPLOYMENT if only == ALL else only: ScopeCount()})
    names = {f'#f{index}': name for index, name in enumerate(_FIELDS)}
    for row in _scan(feedback, ProjectionExpression=', '.join(names), ExpressionAttributeNames=names):
        is_feedback, scope = item_scope(row.get('pk'))
        if not is_feedback or not str(row.get('sk', '')).startswith(_FEEDBACK_SK) or not _wanted(scope, only):
            continue
        count = report.scopes.setdefault(_scope_name(scope), ScopeCount())
        _visit(feedback, row, count, scope, apply=apply)
    if apply:
        now = datetime.now(UTC).isoformat()
        for name in report.scopes:
            scope = None if name == DEPLOYMENT else WorkspaceScope(name)
            written = _put_mark(aggregates, scope, all_scopes=only == ALL and scope is None, now=now)
            (report.marked if written else report.kept).append(name)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = table_parser('Backfill the review-date index keys on feedback stored before 8.00.00, then mark each scope')
    parser.add_argument('--scope', default=ALL, help="'all' (default), 'deployment' or one workspace id")
    args = parser.parse_args(argv)
    session = resolve_tables(args)
    resource = session.resource('dynamodb')
    report = run(resource.Table(args.feedback_table), resource.Table(args.aggregates_table), apply=args.apply,
                 only=args.scope)
    mode = 'set' if args.apply else 'would set'
    for name, count in sorted(report.scopes.items()):
        done = count.updated if args.apply else count.missing
        print(f'{name}: {count.scanned} items; {count.missing} without the review-date keys; {done} {mode}; '
              f'{count.skipped} skipped; {count.unkeyed} with no processing day or id')
    if args.apply:
        print(f'marked: {", ".join(report.marked) or "none"}; already marked: {", ".join(report.kept) or "none"}')
    else:
        print('dry run: nothing written, no scope marked (pass --apply)')
    return 0


if __name__ == '__main__':
    sys.exit(main())

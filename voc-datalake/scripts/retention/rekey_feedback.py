"""Copy every stored feedback item to its 8.00.00 key, scope by scope, then mark each scope done
(docs/data-lake-structure.md, "The feedback key"; lambda/shared/feedback_rekey.py).

Before 8.00.00 an item was keyed ``SOURCE#{brand_name, else source_platform}`` (a workspace's ``WS#{ws}#SOURCE#…``);
since 8.00.00 the processor keys it ``SOURCE#{source_platform}`` (shared/feedback_partitions.py ``item_key``). For each
``FEEDBACK#`` item whose key is not its new one, this script makes ONE transaction:

* the copy: the item with its new ``pk`` (the same ``sk``), every attribute kept, plus ``rekey_of`` (the original's
  key) and ``rekeyed_at``, put only if no item is there;
* the original: its index keys removed (they moved with the copy, so no index lists the review twice), ``rekeyed_to``
  (the copy's key) and ``rekeyed_at`` set, only if it is still as read (no ``rekeyed_to`` yet, the same ``updated_at``
  and ``enriched_at``, the same number of linked files).

Nothing is deleted (TENETS.md D1); the aggregator counts neither write (``is_rekey_write``). Then each scope whose items
are all at their new key gets its mark (``FEEDBACK_REKEY`` / ``MARK`` in voc-aggregates, a workspace's
``WS#{ws}#FEEDBACK_REKEY`` / ``MARK``); ``--scope all`` (the default) gives the deployment's mark ``all_scopes`` once
every scope it met is done, so a workspace with no item, or created later, is done too. A scope with a collision (its
new key holds another item of the same id: a review stored twice, under two brands) or an item that changed between
the read and the write is NOT marked: its readers keep reading both keys, which is always right. The report names each
collided key: they are the owner's to resolve; a changed item is copied by a re-run.

DRY RUN BY DEFAULT: one strongly consistent Scan of voc-feedback, counting what it would copy. ``--apply`` writes.
Safe to re-run or interrupt: a copied item is never copied again, a mark already there is kept. Run it after the
8.00.00 deploy has finished (VocProcessingStack included: the processor writing new keys, the aggregator skipping the
re-key's writes), not while a workspace's hard delete runs. Cost: the Scan, and per copied item one transaction of two
writes (four write units for an item up to 1 KB, more for a larger one), plus one PutItem per mark.

Usage:
    python scripts/retention/rekey_feedback.py [--scope all|deployment|<ws id>] [--stack VocCoreStack] [--apply]
"""
from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from botocore.exceptions import ClientError

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backfill_review_dates import ALL, DEPLOYMENT, item_scope
from retention_common import is_conditional_failure as _is_conditional_failure
from retention_common import resolve_tables, table_parser

from operator_common import scan_all as _scan
from shared.feedback_partitions import source_partition
from shared.feedback_rekey import (
    INDEX_ATTRIBUTES,
    REKEY_OF,
    REKEYED_AT,
    REKEYED_TO,
    is_moved_original,
    is_rekey_copy,
    mark_key,
)
from shared.ws_repo import WorkspaceScope

_FEEDBACK_SK = 'FEEDBACK#'
#: The attributes whose change since the read refuses the original's update (every in-place change stamps one of the
#: first two; a linked file adds to one of the sets).
_STAMPS = ('updated_at', 'enriched_at')
_LINK_SETS = ('also_in_files', 'also_archived_on')


@dataclass
class ScopeCount:
    scanned: int = 0
    #: At their new key already (no brand was sent, or stored since 8.00.00).
    in_place: int = 0
    #: Copies the re-key made, and originals it moved (an earlier run's).
    copies: int = 0
    moved: int = 0
    #: Items to copy (dry run: would copy), copied, and those whose new key held another item.
    to_copy: int = 0
    copied: int = 0
    collided: list[str] = field(default_factory=list)
    #: Items that changed (or went) between the Scan and the transaction: a re-run copies them.
    changed: int = 0
    #: Items with no ``source_platform``: no new key; left as they are (their index keys still list them).
    unplaced: int = 0

    @property
    def clean(self) -> bool:
        return not self.collided and not self.changed


@dataclass
class Report:
    scopes: dict[str, ScopeCount] = field(default_factory=dict)
    marked: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    unmarked: list[str] = field(default_factory=list)


def _scope_name(scope: WorkspaceScope | None) -> str:
    return scope.ws if scope is not None else DEPLOYMENT


def new_key(item: Mapping[str, Any], scope: WorkspaceScope | None) -> dict[str, str] | None:
    """The item's 8.00.00 key (its ``source_platform``'s partition, the same ``sk``), None without a source."""
    source = item.get('source_platform')
    if not isinstance(source, str) or not source:
        return None
    return {'pk': source_partition(scope, source), 'sk': str(item['sk'])}


def copy_item(item: Mapping[str, Any], key: Mapping[str, str], at: str) -> dict[str, Any]:
    """The copy: every attribute of ``item`` at ``key``, naming its original."""
    return {**item, **key, REKEY_OF: {'pk': item['pk'], 'sk': item['sk']}, REKEYED_AT: at}


def _unchanged_condition(item: Mapping[str, Any]) -> tuple[list[str], dict[str, str], dict[str, Any]]:
    """The original's condition: still there, not moved, and as read (its stamps and its linked files' count)."""
    parts = ['attribute_exists(pk)', 'attribute_not_exists(#to)']
    names: dict[str, str] = {'#to': REKEYED_TO}
    values: dict[str, Any] = {}
    for index, name in enumerate((*_STAMPS, *_LINK_SETS)):
        alias = f'#c{index}'
        names[alias] = name
        if name not in item:
            parts.append(f'attribute_not_exists({alias})')
        elif name in _LINK_SETS:
            parts.append(f'size({alias}) = :c{index}')
            values[f':c{index}'] = len(item[name])
        else:
            parts.append(f'{alias} = :c{index}')
            values[f':c{index}'] = item[name]
    return parts, names, values


def original_update(item: Mapping[str, Any], key: Mapping[str, str], at: str) -> dict[str, Any]:
    """The original's update: its index keys removed, ``rekeyed_to`` and ``rekeyed_at`` set, if unchanged."""
    parts, names, values = _unchanged_condition(item)
    removed = [name for name in INDEX_ATTRIBUTES if name in item]
    for index, name in enumerate(removed):
        names[f'#i{index}'] = name
    names['#at'] = REKEYED_AT
    values.update({':to': dict(key), ':at': at})
    expression = 'SET #to = :to, #at = :at'
    if removed:
        expression += ' REMOVE ' + ', '.join(f'#i{index}' for index in range(len(removed)))
    return {'Key': {'pk': item['pk'], 'sk': item['sk']}, 'UpdateExpression': expression,
            'ConditionExpression': ' AND '.join(parts), 'ExpressionAttributeNames': names,
            'ExpressionAttributeValues': values}


def _cancellation_codes(error: ClientError) -> list[str]:
    reasons = error.response.get('CancellationReasons') or []
    return [str(reason.get('Code') or 'None') for reason in reasons if isinstance(reason, Mapping)]


def _occupant_is_copy_of(feedback: Any, key: Mapping[str, str], item: Mapping[str, Any]) -> bool:
    """Whether the item at ``key`` is this original's own copy (an interrupted earlier run's, or a concurrent one)."""
    occupant = feedback.get_item(Key=dict(key), ConsistentRead=True).get('Item') or {}
    return occupant.get(REKEY_OF) == {'pk': item['pk'], 'sk': item['sk']}


def copy_one(feedback: Any, item: Mapping[str, Any], key: Mapping[str, str], count: ScopeCount, at: str) -> None:
    """One item's transaction (the module docstring), its outcome counted on ``count``."""
    table = feedback.table_name
    put = {'TableName': table, 'Item': copy_item(item, key, at), 'ConditionExpression': 'attribute_not_exists(pk)'}
    try:
        feedback.meta.client.transact_write_items(TransactItems=[
            {'Put': put}, {'Update': {'TableName': table, **original_update(item, key, at)}}])
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'TransactionCanceledException':
            raise
        codes = _cancellation_codes(error)
        if codes[:1] == ['ConditionalCheckFailed'] and not _occupant_is_copy_of(feedback, key, item):
            count.collided.append(f"{item['pk']} / {item['sk']} -> {key['pk']}")
        else:
            count.changed += 1
        return
    count.copied += 1


def _visit(feedback: Any, item: Mapping[str, Any], scope: WorkspaceScope | None, count: ScopeCount, *,
           apply: bool, at: str) -> None:
    count.scanned += 1
    if is_rekey_copy(item):
        count.copies += 1
        return
    if is_moved_original(item):
        count.moved += 1
        return
    key = new_key(item, scope)
    if key is None:
        count.unplaced += 1
        return
    if key['pk'] == item['pk']:
        count.in_place += 1
        return
    count.to_copy += 1
    if apply:
        copy_one(feedback, item, key, count, at)


def _put_mark(aggregates: Any, scope: WorkspaceScope | None, *, all_scopes: bool, now: str) -> bool:
    """The scope's mark; True when written, False when one was there (a full run adds ``all_scopes`` to it)."""
    key = mark_key(scope)
    try:
        aggregates.put_item(Item={**key, 'at': now, 'by': 'rekey_feedback', 'all_scopes': all_scopes},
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


def _mark_scopes(aggregates: Any, report: Report, only: str) -> None:
    now = datetime.now(UTC).isoformat()
    every_scope_clean = all(count.clean for count in report.scopes.values())
    for name, count in report.scopes.items():
        if not count.clean:
            report.unmarked.append(name)
            continue
        scope = None if name == DEPLOYMENT else WorkspaceScope(name)
        all_scopes = only == ALL and scope is None and every_scope_clean
        (report.marked if _put_mark(aggregates, scope, all_scopes=all_scopes, now=now) else report.kept).append(name)


def run(feedback: Any, aggregates: Any, *, apply: bool, only: str = ALL) -> Report:
    """One pass over voc-feedback, then the marks (the module docstring)."""
    if only not in (ALL, DEPLOYMENT):
        WorkspaceScope(only)  # ValueError for a malformed workspace id, before anything is read
    report = Report(scopes={DEPLOYMENT if only == ALL else only: ScopeCount()})
    at = datetime.now(UTC).isoformat()
    for item in _scan(feedback, ConsistentRead=True):
        is_feedback, scope = item_scope(item.get('pk'))
        if not is_feedback or not str(item.get('sk', '')).startswith(_FEEDBACK_SK):
            continue
        if only != ALL and _scope_name(scope) != only:
            continue
        _visit(feedback, item, scope, report.scopes.setdefault(_scope_name(scope), ScopeCount()), apply=apply, at=at)
    if apply:
        _mark_scopes(aggregates, report, only)
    return report


def _print(report: Report, *, apply: bool) -> None:
    mode = 'copied' if apply else 'would copy'
    for name, count in sorted(report.scopes.items()):
        done = count.copied if apply else count.to_copy
        print(f'{name}: {count.scanned} items; {count.in_place} at their new key; {count.to_copy} under an old key, '
              f'{done} {mode}; {count.copies} copies and {count.moved} moved originals from earlier runs; '
              f'{len(count.collided)} collided; {count.changed} changed meanwhile; {count.unplaced} without a source')
        for line in count.collided:
            print(f'  collided: {line}')
    if apply:
        print(f'marked: {", ".join(report.marked) or "none"}; already marked: {", ".join(report.kept) or "none"}; '
              f'not marked (collisions or changes; re-run): {", ".join(report.unmarked) or "none"}')
    else:
        print('dry run: nothing written, no scope marked (pass --apply)')


def main(argv: list[str] | None = None) -> int:
    parser = table_parser('Copy stored feedback to its 8.00.00 key (SOURCE#<source_platform>), then mark each scope')
    parser.add_argument('--scope', default=ALL, help="'all' (default), 'deployment' or one workspace id")
    args = parser.parse_args(argv)
    session = resolve_tables(args)
    resource = session.resource('dynamodb')
    report = run(resource.Table(args.feedback_table), resource.Table(args.aggregates_table), apply=args.apply,
                 only=args.scope)
    _print(report, apply=args.apply)
    return 1 if report.unmarked else 0


if __name__ == '__main__':
    sys.exit(main())

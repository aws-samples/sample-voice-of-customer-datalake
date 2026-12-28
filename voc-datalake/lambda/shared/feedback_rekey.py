"""The feedback key's re-key (8.00.00, G22/G23; docs/data-lake-structure.md, "The feedback key").

Before 8.00.00 a processed item was keyed ``SOURCE#{brand_name, else source_platform}`` (a workspace's
``WS#{ws}#SOURCE#…``), and the producers sent the deployment's CDK ``brandName``, a workspace's included: most items
of a deployment shared one partition, and a workspace's carried the deployment's brand in their key. Since 8.00.00
the processor keys every new item by its source alone (shared/feedback_partitions.py ``item_key``), and
scripts/retention/rekey_feedback.py copies each stored item to that key, scope by scope:

* the copy carries every attribute of the original with its new ``pk``, and ``rekey_of`` (the original's
  ``{pk, sk}``) and ``rekeyed_at``;
* the original keeps every attribute but its index keys (``INDEX_ATTRIBUTES``), which moved to the copy, so no index
  lists a review twice, and gains ``rekeyed_to`` (the copy's ``{pk, sk}``) and ``rekeyed_at``. Nothing is deleted
  (TENETS.md D1): removing the originals is the owner's later decision, not this;
* the aggregator counts neither write (``is_rekey_write``): the copy's insert, the original's change and its removal
  move no counter, the original having been counted once already;
* once every item of a scope is copied, the script writes the scope's mark (``mark_key``: ``FEEDBACK_REKEY`` /
  ``MARK`` in voc-aggregates, a workspace's ``WS#{ws}#FEEDBACK_REKEY`` / ``MARK``).

Until a scope's mark exists (``rekey_done``) its readers read both keys: a point read that finds nothing at the new
key looks the review up by its id (gsi4, ``live_key``, which lists only the copy once copied), a partition reader
reads the old partition beside the new one and keeps one row per ``feedback_id`` (``one_per_review``), and an in-place
change of a copy is written onto its original too (``mirror_original``). Every Scan reader and every rebuild skips a
moved original (``is_moved_original``): its copy is the review. After the mark only the new partitions are read and
nothing is mirrored; ``voc-retention`` erases both copies (a Scan reaches both; jobs/retention).

A deployment created on 8.00.00 or later stored every item under its new key: its review-date index mark says
``born`` (lib/stacks/review-index-seed.ts), which ``rekey_done`` reads as every scope done.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.dynamodb_errors import is_conditional_check_failure
from shared.feedback_partitions import FEEDBACK_ID_INDEX_PARTITION, feedback_id_partition, item_key, source_partition
from shared.indexes import FEEDBACK_BY_ID_INDEX
from shared.logging import logger
from shared.review_date_index import mark_key as review_index_mark_key
from shared.scoped_query import query_partition
from shared.tables import get_aggregates_table
from shared.ws_repo import WorkspaceScope, ws_table

__all__ = [
    'INDEX_ATTRIBUTES',
    'MARK_PARTITION',
    'MARK_SORT',
    'REKEYED_AT',
    'REKEYED_TO',
    'REKEY_OF',
    'copy_of',
    'first_of_review',
    'is_moved_original',
    'is_rekey_copy',
    'is_rekey_write',
    'live_key',
    'mark_key',
    'mirror_original',
    'mirror_quietly',
    'mirror_update',
    'moved_original_of',
    'one_per_review',
    'read_partitions',
    'rekey_done',
    'reset_cache',
    'scope_partitions',
    'unmoved_query',
]

#: On a copy: the original's ``{pk, sk}``.
REKEY_OF: Final = 'rekey_of'
#: On an original: its copy's ``{pk, sk}``.
REKEYED_TO: Final = 'rekeyed_to'
#: On both: when the copy was made.
REKEYED_AT: Final = 'rekeyed_at'
#: Every index key a feedback item can carry (lib/stacks/core-stack.ts's six indexes): the copy takes them, the
#: original keeps none.
INDEX_ATTRIBUTES: Final = ('gsi1pk', 'gsi1sk', 'gsi2pk', 'gsi2sk', 'gsi3pk', 'gsi3sk', 'gsi4pk', 'gsi5pk', 'gsi6pk',
                           'gsi6sk')
#: The scope's mark in voc-aggregates (a workspace's under its own ``WS#{ws}#`` prefix).
MARK_PARTITION: Final = 'FEEDBACK_REKEY'
MARK_SORT: Final = 'MARK'
#: How long a warm container keeps "not done yet" (a run that ends is seen within this); "done" is kept for the
#: container's life (a mark is never removed while its scope exists).
NOT_DONE_TTL_SECONDS: Final = 300
#: Rows of one gsi4 lookup: one review is listed once (a collision, two items of one id, at most a few).
_LOOKUP_LIMIT: Final = 10

#: What this container read of the marks, by scope ('' the deployment's): ``(not-done-until, done)``.
_done: dict[str, tuple[float, bool]] = {}


def reset_cache() -> None:
    """Forget what this container read of the marks (tests; a container never needs it)."""
    _done.clear()


def mark_key(scope: WorkspaceScope | None) -> dict[str, str]:
    """The scope's mark: ``FEEDBACK_REKEY`` / ``MARK``, or ``WS#{ws}#FEEDBACK_REKEY`` / ``MARK``."""
    return {'pk': scope.key(MARK_PARTITION) if scope is not None else MARK_PARTITION, 'sk': MARK_SORT}


def _read(table: Any, scope: WorkspaceScope | None, key: Mapping[str, str], names: Mapping[str, str]) -> dict | None:
    """The projected row at ``key`` (``names``: its aliases), None when there is none."""
    return _view_get(table, scope, key, ProjectionExpression=', '.join(names), ExpressionAttributeNames=dict(names))


def _scope_done(table: Any, scope: WorkspaceScope | None) -> bool:
    if _read(table, scope, mark_key(scope), {'#pk': 'pk'}) is not None:
        return True
    deployment = _read(table, None, mark_key(None), {'#pk': 'pk', '#all': 'all_scopes'})
    if scope is not None and deployment is not None and deployment.get('all_scopes') is True:
        return True
    # A deployment born on 8.00.00 or later (its review-date index mark says so) never stored an item under its old key.
    born = _read(table, None, review_index_mark_key(None), {'#pk': 'pk', '#born': 'born'})
    return born is not None and born.get('born') is True


def rekey_done(scope: WorkspaceScope | None, *, table: Any = None, clock: Callable[[], float] = time.monotonic) -> bool:
    """Whether ``scope``'s items are all under their new key: its own mark, the deployment's with ``all_scopes``, or a
    deployment born on 8.00.00 or later. Read once per container while done, every ``NOT_DONE_TTL_SECONDS`` while not;
    a failed read is "not done" (logged): the readers then read both keys, which is always right, only slower."""
    cache_key = scope.ws if scope is not None else ''
    now = clock()
    cached = _done.get(cache_key)
    if cached is not None and (cached[1] or now < cached[0]):
        return cached[1]
    aggregates = table if table is not None else get_aggregates_table()
    if aggregates is None:
        return False
    try:
        done = _scope_done(aggregates, scope)
    except (ClientError, BotoCoreError) as error:
        logger.warning('[FEEDBACK REKEY] could not read the mark; reading both keys',
                       extra={'error': type(error).__name__})
        done = False
    _done[cache_key] = (now + NOT_DONE_TTL_SECONDS, done)
    return done


def is_moved_original(item: Mapping[str, Any] | None) -> bool:
    """Whether ``item`` is an original the re-key copied (its copy is the review every reader takes)."""
    return isinstance(item, Mapping) and REKEYED_TO in item


def is_rekey_copy(item: Mapping[str, Any] | None) -> bool:
    """Whether ``item`` is the re-key's copy of an original (``rekey_of`` names it)."""
    return isinstance(item, Mapping) and REKEY_OF in item


def _key_of(value: object) -> dict[str, str] | None:
    if not isinstance(value, Mapping):
        return None
    pk, sk = value.get('pk'), value.get('sk')
    return {'pk': pk, 'sk': sk} if isinstance(pk, str) and isinstance(sk, str) and pk and sk else None


def moved_original_of(copy: Mapping[str, Any]) -> dict[str, str] | None:
    """The key of the original a copy was made from (its ``rekey_of``), None for any other item."""
    return _key_of(copy.get(REKEY_OF))


def copy_of(original: Mapping[str, Any]) -> dict[str, str] | None:
    """The key of a moved original's copy (its ``rekeyed_to``), None for any other item."""
    return _key_of(original.get(REKEYED_TO))


def is_rekey_write(event_name: object, new_image: object, old_image: object) -> bool:
    """Whether a voc-feedback stream record is the re-key's own bookkeeping, which moves no counter: a copy's insert
    (its new image carries ``rekey_of``), an original's change (its new image carries ``rekeyed_to``: the copy
    script's, and every mirror onto it), and an original's removal (its old image carries ``rekeyed_to``: the copy
    holds the count). The images may be the stream's own (DynamoDB JSON) or deserialized: only the names are read."""
    new = new_image if isinstance(new_image, Mapping) else {}
    old = old_image if isinstance(old_image, Mapping) else {}
    if event_name == 'INSERT':
        return REKEY_OF in new
    if event_name == 'MODIFY':
        return REKEYED_TO in new
    if event_name == 'REMOVE':
        return REKEYED_TO in old
    return False


def one_per_review(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """``rows`` read from both keys of a scope, one per review: moved originals left out (their copies are read), then
    one row per ``feedback_id`` (the first met), in the order read. A row without an id is kept as it is."""
    seen: set[str] = set()
    kept: list[dict[str, Any]] = []
    for row in rows:
        if is_moved_original(row):
            continue
        feedback_id = row.get('feedback_id')
        if isinstance(feedback_id, str) and feedback_id:
            if feedback_id in seen:
                continue
            seen.add(feedback_id)
        kept.append(dict(row))
    return kept


def scope_partitions(scope: WorkspaceScope | None, source_platform: str, *old_sources: str,
                     aggregates: Any = None) -> list[str]:
    """The base-table partitions a reader of ``source_platform``'s items in ``scope`` reads: its new one
    (``SOURCE#{source_platform}``) once the scope is done; until then also each old one an item may still be keyed
    under (``old_sources``: the brands it was filed under before 8.00.00), new first, each once."""
    new = source_partition(scope, source_platform)
    if rekey_done(scope, table=aggregates):
        return [new]
    return list(dict.fromkeys([new, *(source_partition(scope, old) for old in old_sources if old)]))


def unmoved_query(query_kwargs: Mapping[str, Any]) -> dict[str, Any]:
    """``query_kwargs`` reading no moved original: its string ``FilterExpression`` (if any) ANDed with
    ``attribute_not_exists(rekeyed_to)``."""
    kwargs = dict(query_kwargs)
    unmoved = 'attribute_not_exists(#rekey_moved)'
    existing = kwargs.get('FilterExpression')
    kwargs['FilterExpression'] = f'({existing}) AND {unmoved}' if existing else unmoved
    kwargs['ExpressionAttributeNames'] = {**(kwargs.get('ExpressionAttributeNames') or {}), '#rekey_moved': REKEYED_TO}
    return kwargs


def first_of_review(row: Mapping[str, Any], seen: set[str]) -> bool:
    """Whether ``row`` is the first met of its review (``feedback_id``, added to ``seen``); a row with no id is."""
    feedback_id = row.get('feedback_id')
    if not isinstance(feedback_id, str) or not feedback_id:
        return True
    if feedback_id in seen:
        return False
    seen.add(feedback_id)
    return True


def read_partitions(partitions: list[str], read: Callable[[str, dict[str, Any]], Iterable[Mapping[str, Any]]],
                    query_kwargs: dict[str, Any]) -> Iterator[Mapping[str, Any]]:
    """Every row ``read(partition, query_kwargs)`` gives for ``partitions``, one per review: a single partition read as
    it is; several with no moved original (``unmoved_query``) and one row per ``feedback_id`` (which the projection
    must name), the first met (``first_of_review``)."""
    if len(partitions) == 1:
        yield from read(partitions[0], query_kwargs)
        return
    kwargs, seen = unmoved_query(query_kwargs), set[str]()
    for partition in partitions:
        yield from (row for row in read(partition, kwargs) if first_of_review(row, seen))


def _view_get(table: Any, scope: WorkspaceScope | None, key: Mapping[str, str], **kwargs: Any) -> dict | None:
    response = ws_table(scope, table).get_item(key, **kwargs) if scope is not None \
        else table.get_item(Key=dict(key), **kwargs)
    item = response.get('Item')
    return item if isinstance(item, dict) else None


def live_key(table: Any, scope: WorkspaceScope | None, source_platform: str, feedback_id: str, *,
             aggregates: Any = None) -> dict[str, str] | None:
    """The key the review ``feedback_id`` of ``source_platform`` lives under in ``scope``: its new key when an item is
    there (a strongly consistent read); else, until the scope is done, the item gsi4 lists for the id (an item stored
    under its old key, or its copy); None when there is none. A moved original is never answered: its copy is."""
    key = item_key(scope, source_platform, feedback_id)
    found = _view_get(table, scope, key, ConsistentRead=True,
                      ProjectionExpression='#pk, #sk, #to', ExpressionAttributeNames={
                          '#pk': 'pk', '#sk': 'sk', '#to': REKEYED_TO})
    if found is not None:
        return copy_of(found) or key
    if rekey_done(scope, table=aggregates):
        return None
    try:
        page = query_partition(scope, table, FEEDBACK_ID_INDEX_PARTITION, feedback_id_partition(scope, feedback_id),
                               IndexName=FEEDBACK_BY_ID_INDEX, Limit=_LOOKUP_LIMIT)
    except ClientError as error:
        if not _index_missing(error):
            raise
        return None  # a table without gsi4 (a test's) holds no review under another key either
    for row in page.get('Items', []):
        if isinstance(row, Mapping) and not is_moved_original(row) and row.get('feedback_id') == feedback_id:
            return {'pk': str(row['pk']), 'sk': str(row['sk'])}
    return None


def _index_missing(error: ClientError) -> bool:
    """Whether ``error`` says the table has no gsi4: DynamoDB's ``ValidationException``, or a ``ResourceNotFound``
    naming the index (moto's), as shared/review_date_index.py reads its own index's absence."""
    details = error.response.get('Error', {})
    code = details.get('Code')
    return code == 'ValidationException' or (
        code == 'ResourceNotFoundException' and FEEDBACK_BY_ID_INDEX in str(details.get('Message', '')))


#: What a mirror never writes onto an original: its key, the index keys (the copy's alone) and the two re-key marks
#: (``rekey_of`` is the copy's; the original keeps its own ``rekeyed_to`` and ``rekeyed_at``).
_NOT_MIRRORED: Final = frozenset({'pk', 'sk', *INDEX_ATTRIBUTES, REKEY_OF, REKEYED_TO, REKEYED_AT})


def mirror_update(original_key: Mapping[str, str], copy: Mapping[str, Any],
                  original: Mapping[str, Any]) -> dict[str, Any]:
    """The ``update_item`` (boto3 shape) that makes ``original`` hold what ``copy`` holds: every attribute of the copy
    but ``_NOT_MIRRORED`` SET, every other attribute the original has and the copy does not REMOVEd; only while the
    original is still the copy's (its ``rekeyed_to``). An UpdateItem, never a put: no writer needs a PutItem for it."""
    names: dict[str, str] = {'#to': REKEYED_TO, '#tpk': 'pk'}
    values: dict[str, Any] = {':tpk': copy['pk']}
    sets: list[str] = []
    for index, (name, value) in enumerate(sorted((n, v) for n, v in copy.items() if n not in _NOT_MIRRORED)):
        names[f'#m{index}'], values[f':m{index}'] = name, value
        sets.append(f'#m{index} = :m{index}')
    removed = sorted(name for name in original if name not in _NOT_MIRRORED and name not in copy)
    for index, name in enumerate(removed):
        names[f'#r{index}'] = name
    expression = ' '.join(part for part in (
        f"SET {', '.join(sets)}" if sets else '',
        f"REMOVE {', '.join(f'#r{index}' for index in range(len(removed)))}" if removed else '') if part)
    return {'Key': dict(original_key), 'UpdateExpression': expression,
            'ConditionExpression': 'attribute_exists(pk) AND #to.#tpk = :tpk',
            'ExpressionAttributeNames': names, 'ExpressionAttributeValues': values}


def mirror_original(table: Any, scope: WorkspaceScope | None, copy_key: Mapping[str, str], *,
                    aggregates: Any = None, read: Mapping[str, Any] | None = None) -> bool:
    """An in-place change of a copy written onto its original too, until the scope is done (the module docstring):
    the copy and its original read again (strongly consistent) and the original updated to hold every attribute of
    the copy but its key, its index keys and the copy's ``rekey_of`` (``mirror_update``); only while that original is
    still the copy's (a condition), never creating one. True when written; False for an item that is no copy, a scope
    done, or an original gone or moved elsewhere. ``read``: the item as its writer read it, when it holds it: no
    copy, nothing read (the common case). Idempotent: a writer may call it again after a failure."""
    if read is not None and not is_rekey_copy(read):
        return False
    if rekey_done(scope, table=aggregates):
        return False
    key = {'pk': str(copy_key['pk']), 'sk': str(copy_key['sk'])}
    copy = _view_get(table, scope, key, ConsistentRead=True)
    original_key = moved_original_of(copy) if copy is not None else None
    if copy is None or original_key is None:
        return False
    original = _view_get(table, scope, original_key, ConsistentRead=True)
    if original is None:
        return False
    update = mirror_update(original_key, copy, original)
    if not update['UpdateExpression']:
        return False
    try:
        if scope is not None:
            ws_table(scope, table).update_item(update.pop('Key'), **update)
        else:
            table.update_item(**update)
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def mirror_quietly(table: Any, scope: WorkspaceScope | None, copy_key: Mapping[str, str], *, aggregates: Any = None,
                   read: Mapping[str, Any] | None = None) -> bool:
    """``mirror_original`` for a writer whose own change has landed and must stand (a person's edit, a linked file): a
    failure is logged, never raised; the original then holds the change from before (no reader takes it: its copy is
    the review), and the next change of the copy, or the scope's done mark, closes it."""
    try:
        return mirror_original(table, scope, copy_key, aggregates=aggregates, read=read)
    except (ClientError, BotoCoreError) as error:
        logger.warning('[FEEDBACK REKEY] a change of a copy was not written onto its original',
                       extra={'error': type(error).__name__})
        return False

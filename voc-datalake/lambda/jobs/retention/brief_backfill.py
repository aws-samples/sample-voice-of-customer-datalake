"""voc-retention: the ``brief_citations`` phase, the citation index of the briefs written before 8.00.00 (W7b;
docs/briefing.md "Erasure").

Since 8.00.00 every write of a morning-brief row indexes the reviews it cites (shared/briefing_citations.py), and an
erasure reaches the rows citing a review through that index alone (briefs.py). A deployment brief row written before
8.00.00 (``BRIEF#{sub}`` / ``{day}``, ``BRIEFORG#{hash}`` / ``{day}``) has no index rows and no
``citations_indexed`` mark: the worker indexes an org layer it reuses (briefing/build.py); this phase indexes the rest,
once per deployment, with no operator step:

- it is the first phase of every run of the deployment's scope (an erasure, a retention window; handler.py
  ``_phases``), so no erasure deletes a review before every older brief is indexed; a retention window with nothing to
  retain still starts it (``MODE``, an async invoke of the worker itself), so a deployment with no erasure finishes it
  within a day of the upgrade;
- each step is one page of a keys-only Scan of voc-aggregates (its IAM grant: the keys alone, ``Select``
  ``SPECIFIC_ATTRIBUTES``), filtered on the key to the deployment's brief partitions (a workspace's briefs were all
  written by 8.00.00: ``WS#{ws}#…`` is never read); each row found is read by key, strongly consistent, and one that
  holds cards and carries no mark is indexed (shared/brief_index_writes.py ``index_existing``: its index rows, its mark, then
  any erasure meanwhile applied);
- where the walk is lives in one row, ``BRIEFINDEX`` / ``CITATIONS`` (``start``: the Scan's next key; ``done``, once its
  last page is read; ``indexed``, the rows it indexed), moved conditionally on the step it read (``step_no``), so two
  runners never move it back; a run that meets ``done`` reads that one row and moves on.

Cost: the Scan reads voc-aggregates once, whole (a Scan is billed by the size of what it reads, the projection only
shrinks the answer), one page a step; then one GetItem per deployment brief row, and for each row indexed one PutItem
per cited review, one UpdateItem and one BatchGetItem of the erasure marks. Nothing is deleted.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import briefing_citations as citations
from shared import briefing_store as store
from shared.aws import is_conditional_check_failure
from shared.brief_index_writes import index_existing
from shared.logging import logger
from shared.project_walk import StuckQuery, checked_key

PHASE: Final = 'brief_citations'
#: The worker's own mode that runs the phase alone (a retention window with nothing to retain starts it).
MODE: Final = 'brief_citations'
PROGRESS_KEY: Final = citations.BACKFILL_KEY
DONE: Final = citations.BACKFILL_DONE
START: Final = 'start'
STEP_NO: Final = 'step_no'
INDEXED: Final = 'indexed'
#: The rows one Scan page evaluates (its 1 MB read limit applies first).
SCAN_PAGE: Final = 500
#: On the key alone: the role's Scan may name no other attribute (lib/stacks/retention-worker.ts).
_FILTER: Final = 'begins_with(#p, :reader) OR begins_with(#p, :org)'
_NAMES: Final = {'#p': 'pk', '#s': 'sk'}
_VALUES: Final = {':reader': store.BRIEF_PK_PREFIX, ':org': store.ORG_PK_PREFIX}
_ROW_NAMES: Final = {'#p': 'pk', '#s': 'sk', '#c': 'cards', '#g': citations.GENERATED_AT, '#i': citations.INDEXED_FIELD}


def progress(aggregates_table: Any) -> dict[str, Any]:
    """The backfill's row (strongly consistent; ``{}`` before its first step)."""
    item = aggregates_table.get_item(Key=dict(PROGRESS_KEY), ConsistentRead=True).get('Item')
    return dict(item) if isinstance(item, Mapping) else {}


def is_done(aggregates_table: Any) -> bool:
    return citations.backfill_done(aggregates_table)


def _is_brief_row(key: Mapping[str, Any]) -> bool:
    pk = key.get('pk')
    return isinstance(pk, str) and pk.startswith((store.BRIEF_PK_PREFIX, store.ORG_PK_PREFIX)) \
        and isinstance(key.get('sk'), str)


def _index_one(aggregates_table: Any, key: Mapping[str, Any], now: datetime) -> bool:
    """Index the row at ``key`` once read again (it may have been written since the Scan read it)."""
    row = aggregates_table.get_item(Key={'pk': key['pk'], 'sk': key['sk']}, ConsistentRead=True,
                                    ProjectionExpression='#p, #s, #c, #g, #i',
                                    ExpressionAttributeNames=dict(_ROW_NAMES)).get('Item')
    if not isinstance(row, Mapping) or not isinstance(row.get('cards'), list) or row.get(citations.INDEXED_FIELD):
        return False
    return index_existing(aggregates_table, row, now, workspace=None)


def _save(aggregates_table: Any, read: Mapping[str, Any], moved: Mapping[str, Any]) -> bool:
    """Write the walk's next state, conditional on the step read; False when another runner moved it first."""
    condition = 'attribute_not_exists(#n)' if read.get(STEP_NO) is None else '#n = :n'
    values = {} if read.get(STEP_NO) is None else {':n': read[STEP_NO]}
    try:
        aggregates_table.put_item(Item={**PROGRESS_KEY, **moved}, ConditionExpression=condition,
                                  ExpressionAttributeNames={'#n': STEP_NO},
                                  **({'ExpressionAttributeValues': values} if values else {}))
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def _scan_page(aggregates_table: Any, start: Mapping[str, Any] | None) -> tuple[list[Any], dict[str, Any] | None]:
    """One keys-only page of the Scan from ``start``: the keys it found and the key the next page starts from."""
    request: dict[str, Any] = {'ProjectionExpression': '#p, #s', 'Select': 'SPECIFIC_ATTRIBUTES',
                               'FilterExpression': _FILTER, 'Limit': SCAN_PAGE,
                               'ExpressionAttributeNames': dict(_NAMES), 'ExpressionAttributeValues': dict(_VALUES)}
    if start:
        request['ExclusiveStartKey'] = dict(start)
    page = aggregates_table.scan(**request)
    following = page.get('LastEvaluatedKey') or None
    if following is not None and start and dict(following) == dict(start):
        raise StuckQuery('the brief backfill Scan answered with the key it started from')
    return list(page.get('Items') or []), dict(following) if following else None


def step(aggregates_table: Any, now: datetime | None = None) -> bool:
    """One page of the backfill (the module docstring); True once it is done. A runner that loses the race to save
    its step (another moved the walk from the same state, so it read the same page) leaves the walk to that one."""
    read = progress(aggregates_table)
    if read.get(DONE) is True:
        return True
    keys, following = _scan_page(aggregates_table, checked_key(read.get(START)))
    at = now or datetime.now(UTC)
    indexed = sum(_index_one(aggregates_table, key, at) for key in keys if _is_brief_row(key))
    _save(aggregates_table, read, {START: following, DONE: following is None,
                                   STEP_NO: int(read.get(STEP_NO) or 0) + 1,
                                   INDEXED: int(read.get(INDEXED) or 0) + indexed, 'updated_at': at.isoformat()})
    return following is None


#: The worker's own invocations one backfill chain may take (each up to the function's timeout) before it stops; the
#: next window or erasure carries on from where it is.
MAX_GENERATIONS: Final = 2000
GENERATION: Final = 'generation'
Reinvoke = Callable[[dict[str, Any]], Any]


def start_if_pending(aggregates_table: Any, reinvoke: Reinvoke) -> bool:
    """Start the backfill on its own (``MODE``) unless it is done: what a retention window with nothing to retain does
    (handler.py ``_run``). Best effort: a start that fails is logged and the window goes on (the next window starts it
    again, and every erasure runs the phase first). True when it was started."""
    try:
        if is_done(aggregates_table):
            return False
        reinvoke({'mode': MODE, GENERATION: 0})
    except (ClientError, BotoCoreError) as error:
        logger.warning('Could not start the brief citations backfill', extra={'error_type': type(error).__name__})
        return False
    return True


def run_alone(aggregates_table: Any, event: Mapping[str, Any], has_time: Callable[[], bool],
              reinvoke: Reinvoke) -> dict[str, Any]:
    """The backfill as its own invocation: steps while time is left, then the next invocation (at most
    ``MAX_GENERATIONS``)."""
    generation = event.get(GENERATION, 0)
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise ValueError('a brief backfill generation is not one')
    while not step(aggregates_table):
        if not has_time():
            if generation + 1 >= MAX_GENERATIONS:
                logger.warning('The brief citations backfill stopped at its invocation cap; the next run resumes it')
                return {'status': 'stopped'}
            reinvoke({'mode': MODE, GENERATION: generation + 1})
            return {'status': 'continued'}
    return {'status': 'completed'}

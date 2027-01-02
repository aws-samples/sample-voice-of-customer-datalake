"""voc-retention: the ``scope_kinds`` part of the ``review_citations`` phase (8.00.00, decision #4; review_backfill.py
``step``; docs/leadership-view.md "How it is counted").

Since 8.00.00 both conversation writers store ``scope_kind`` on every assistant conversation (shared/conversations.py
``SCOPE_KIND``: ``assistant`` for the deployment's, ``WS#{ws}#assistant`` in a workspace), the partition key of
voc-conversations' ``gsi2-by-scope-kind-updated-at``, so the leadership view's daily count reads one scope's
conversations (jobs/adoption_rollup/handler.py). The conversations saved before carry none. This part gives each its
``scope_kind``, from its partition alone (``stored_scope_kind``), and then marks the walk done (``DONE_FIELD`` on the
phase's state row); the rollup counts from the new index only once the mark is there, and reads the kind index as
before until then. Nothing else of a conversation is read or written: no message, no title, no person's field.

Passes over the kind index's ``assistant`` partition (keys only, one Query page a step, where the state row keeps it,
``STATE_FIELD``), each conversation updated with one conditional UpdateItem (``SET scope_kind``, only while it is
still an ``assistant`` conversation with none; a conversation saved since has one and is left):

1. the first pass reads the whole partition: every assistant conversation written before the new writers;
2. then trailing passes, each at least ``TRAIL_WAIT`` after the last one began, of the conversations updated since that
   one began (less ``SKEW``): a writer older than 8.00.00 may still save one while the release deploys (VocApiStack
   deploys after VocProcessingStack, and a stream run lasts up to 16 minutes). The walk is done once a trailing pass
   finds no conversation without one.

The part never holds the phase up: while a trailing pass may not begin yet it does nothing (``page`` answers None) and
the phase goes on. Cost, once: one Query page per 100 assistant conversations and one UpdateItem each (a refused one
is billed too); each trailing pass, the same for the conversations updated in its window (a day's).
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.conversations import ASSISTANT_KIND, SCOPE_KIND, stored_scope_kind
from shared.indexes import CONVERSATIONS_BY_KIND_INDEX, REGISTRY_KEYS_READ
from shared.ingest_tables import table_view
from shared.project_walk import checked_key, query_page
from shared.review_citations import WALK_SCOPE_KINDS_DONE
from shared.timestamps import now_iso, parse_iso
from shared.ws_repo import partition_scope

#: The part's cursor on the phase's state row (review_backfill.py ``STATE_KEY``).
STATE_FIELD: Final = 'scope_kinds'
#: When the walk was done, on the same row: the one attribute the adoption rollup reads of it.
DONE_FIELD: Final = WALK_SCOPE_KINDS_DONE
#: How long after a pass began the next may begin: past any writer older than 8.00.00.
TRAIL_WAIT: Final = timedelta(hours=24)
#: How far before a pass began the next reads: the writers' clocks and the index's lag.
SKEW: Final = timedelta(minutes=15)
PAGE: Final = 100
_KEYS: Final = REGISTRY_KEYS_READ
_BAD_STATE: Final = 'a carried scope kinds walk is not one'


def done(state: Mapping[str, Any]) -> bool:
    """Whether the walk is done on the phase's state row (``state``): every assistant conversation has its
    ``scope_kind``."""
    return isinstance(state.get(DONE_FIELD), str) and bool(state[DONE_FIELD])


def _carried(state: Mapping[str, Any]) -> dict[str, Any]:
    """The part's cursor on ``state`` (a fresh one before its first step), checked (ValueError otherwise)."""
    here = state.get(STATE_FIELD)
    if here is None:
        return {'after': '', 'begun': None, 'from': None, 'stamped': 0}
    if not isinstance(here, Mapping):
        raise ValueError(_BAD_STATE)
    after, begun, stamped = here.get('after'), here.get('begun'), here.get('stamped')
    count = int(stamped) if isinstance(stamped, Decimal) and stamped == int(stamped) else stamped
    if (not isinstance(after, str) or (after and parse_iso(after) is None)
            or (begun is not None and parse_iso(begun) is None)
            or isinstance(count, bool) or not isinstance(count, int) or count < 0):
        raise ValueError(_BAD_STATE)
    return {'after': after, 'begun': begun, 'from': checked_key(here.get('from')), 'stamped': count}


def _window(after: str) -> dict[str, Any]:
    """A pass's read of the kind index: the whole partition on the first (``after`` empty), else the conversations
    updated since ``after`` less ``SKEW``."""
    names = dict(_KEYS['ExpressionAttributeNames'])
    read: dict[str, Any] = {'ProjectionExpression': _KEYS['ProjectionExpression']}
    moment = parse_iso(after)
    if moment is None:
        return {**read, 'ExpressionAttributeNames': names}
    return {**read, 'sort_condition': '#u > :u', 'ExpressionAttributeNames': {**names, '#u': 'updated_at'},
            'ExpressionAttributeValues': {':u': now_iso(moment - SKEW)}}


def _stamp(conversations: Any, row: Mapping[str, Any]) -> bool:
    """Give the assistant conversation at ``row``'s key its ``scope_kind``, through the workspace layer of its own
    scope; False when it is no person's conversation, is gone, is no longer an assistant one or has one already."""
    kind = stored_scope_kind(row.get('pk'))
    if kind is None:
        return False
    try:
        table_view(partition_scope(row['pk']), conversations).update_item(
            {'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='SET #s = :s',
            ConditionExpression='attribute_exists(#p) AND #k = :a AND attribute_not_exists(#s)',
            ExpressionAttributeNames={'#s': SCOPE_KIND, '#p': 'pk', '#k': 'kind'},
            ExpressionAttributeValues={':s': kind, ':a': ASSISTANT_KIND})
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def page(conversations: Any, state: Mapping[str, Any], now: datetime) -> dict[str, Any] | None:
    """One Query page of the walk (the module docstring); the state row's moved fields, or None when it has nothing to
    do now (done, or the next trailing pass may not begin yet)."""
    if done(state):
        return None
    here = _carried(state)
    after = here['after']
    if here['begun'] is None and after:
        last = parse_iso(after)
        if last is not None and now < last + TRAIL_WAIT:
            return None
    begun = here['begun'] or now_iso(now)
    rows, following = query_page(table_view(None, conversations), ASSISTANT_KIND, here['from'],
                                 partition_attribute='kind', IndexName=CONVERSATIONS_BY_KIND_INDEX, Limit=PAGE,
                                 **_window(after))
    stamped = here['stamped'] + sum(_stamp(conversations, row) for row in rows)
    if following is not None:
        return {STATE_FIELD: {**here, 'from': following, 'begun': begun, 'stamped': stamped}}
    ended = {STATE_FIELD: {'after': begun, 'begun': None, 'from': None, 'stamped': 0}}
    return {**ended, DONE_FIELD: now_iso(now)} if after and stamped == 0 else ended

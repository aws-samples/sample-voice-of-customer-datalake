"""voc-retention: the ``review_citations`` phase, the citation index of the assistant's conversations and the memories
(8.00.00, W7b item 6; docs/source-policies.md "Erasure", docs/memory.md "Erasure"; shared/review_citations.py).

An erasure reaches the conversations and memories citing a review through the index alone (review_reach.py), and
by Query only. The phase keeps the index whole, with no operator step, in three parts, each a page a step, where it is
kept in one row (``STATE_KEY``, voc-aggregates ``CITEINDEX`` / ``review_copies``), moved conditionally on the step it
read (``step_no``), so two runners never move it back:

1. ``chat_kinds``, once: the chat-page records saved before 8.00.00 carry no ``kind`` and so are not on
   voc-conversations' ``gsi1-by-kind-updated-at``; a keys-only Scan (the keys alone, ``Select``
   ``SPECIFIC_ATTRIBUTES``, filtered on ``kind`` absent and a ``CONV#`` sort key) finds them and each is stamped
   ``kind: chat`` (shared/conversations.py ``CHAT_KIND``; its one UpdateItem, only while it still has none). The chat
   API stores the kind of every record it saves since (api/chat_handler.py). The only Scan; the erasure never Scans;
   then (8.00.00, decision #4) ``scope_kinds``, until done: each assistant conversation saved before 8.00.00 given its
   ``scope_kind``, the leadership view's per-scope index key (scope_kinds.py: passes of the kind index, one page a
   step; a pass that may not begin yet holds nothing up);
2. ``conversations``, always: for each kind (``CONVERSATION_KINDS``) a pass over the index from where the last pass
   began (``after``, less ``SKEW`` for the writers' clocks and the index's lag), one Query page a step: each
   conversation updated since is read by key (strongly consistent), its cited reviews indexed in its own scope
   (``index_conversation``), and any review an erasure has marked taken out at once (shared/review_copies.py
   ``settle``). The phase ends once each kind's pass that began within it has ended (``since``, its cursor), so every
   conversation saved before the run began is indexed before the run ends. The first pass (``after`` empty) reads the
   whole index: the conversations written before 8.00.00;
3. ``memories``, once: every memory of the deployment and of each workspace the platform lists (by id, shared/
   platform_workspaces.py ``listing_ids_by_id_page``; a workspace made later indexes its memories as they are
   written), found by Query of each status partition of the scope's ``gsi1-by-memory-status`` (``MEMSTATUS#{scope}#
   {status}``, keys only), each read by key; one with no ``citations_indexed`` is indexed by what it was learned from
   (memory_sources.py), marked, and settled the same way.

It is a phase of every run of the deployment's scope (handler.py ``_phases``), and a retention window with nothing to
retain starts it on its own (``MODE``), so it runs at least daily. A workspace's own erasure (8.00.00, G98) runs the
same phase in its own scope only (``workspace_step``), never the kind index, which reads every scope's conversations:

4. ``owners``: the workspace's list of conversation owners (``WS#{ws}#CONVERSANTS``, keys only) a page a step, then
   each owner's own partition in the workspace (``WS#{ws}#USER#{sub}``, its ``CONV#`` rows, keys and ``updated_at``
   only), each conversation updated since the kinds' last finished passes began (``indexed_until``: every one when a
   kind never had one) indexed and settled as in part 2 (``index_conversation``);
5. ``memories``, while the deployment's memory walk (part 3) has not ended: the workspace's own status partitions, each
   memory indexed as in part 3.

So the workspace's conversations saved since the last pass are on the index before the erasure deletes anything, and
its item deletes find them by Query (review_reach.py). It moves no state row: the deployment's passes carry on as
before.

Cost: per pass, one Query page per 100 conversations updated since the last pass and one GetItem each, then one PutItem
per cited review and one BatchGetItem of the marks per conversation; once, the Scan of voc-conversations (billed by the
table's size) and per memory one GetItem, the reads of its sources (memory_sources.py), one PutItem per cited review
and one UpdateItem. Nothing is deleted but the index rows of a review taken out.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import memory_sources, scope_kinds
from jobs.retention.brief_backfill import GENERATION
from jobs.retention.members import STORE_MEMBERS
from shared import review_citations as citations
from shared.aws import is_conditional_check_failure
from shared.conversations import CHAT_KIND, CONVERSATION_KINDS, CONVERSATION_SK_PREFIX, conversation_partition
from shared.indexes import CONVERSATIONS_BY_KIND_INDEX, MEMORY_BY_STATUS_INDEX, REGISTRY_KEYS_READ
from shared.ingest_tables import table_view
from shared.memory_policy import SCOPE_COMPANY, SCOPE_PERSONAL, STATUSES
from shared.memory_store import status_partition
from shared.platform_workspaces import listing_ids_by_id_page
from shared.project_walk import ID_PAGE, checked_key, merged, query_page, scan_page, sort_key
from shared.retention import STORE_CONVERSATIONS
from shared.review_citations import CITATIONS_INDEXED
from shared.review_copies import CONVERSATION_FIELDS, index_memory, settle
from shared.review_quotes import cited_ids
from shared.scoped_query import SK_BEGINS
from shared.timestamps import now_iso
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, conversants_pk, partition_scope, scope_from_message

PHASE: Final = 'review_citations'
MODE: Final = 'review_citations'
STATE_KEY: Final = citations.WALK_STATE_KEY
STEP_NO: Final = citations.WALK_STEP_NO
SKEW: Final = timedelta(minutes=15)
PAGE: Final = 100
#: What a memory carries once indexed (the extractor's too: memory/extractor/handler.py).
INDEXED_FIELD: Final = CITATIONS_INDEXED
#: Every status partition of a scope (shared/memory_store.py ``status_partition``).
MEMORY_SCOPES: Final = (SCOPE_COMPANY, SCOPE_PERSONAL)
# A Query's keys alone (not ``#p``: the layer's key condition names the partition so, shared/ws_repo.py
# ``partition_query``).
_KEYS: Final = REGISTRY_KEYS_READ
_CONVERSATION: Final = {f'#c{n}': name for n, name in enumerate(('pk', 'sk', *CONVERSATION_FIELDS))}
_MEMORY: Final = {'#p': 'pk', '#s': 'sk', '#o': 'sources', '#i': INDEXED_FIELD}
Clock = Callable[[], datetime]


# ── The state row ──────────────────────────────────────────────────────────────────────────────────────────────

def read_state(aggregates: Any) -> dict[str, Any]:
    """The phase's row (strongly consistent; ``{}`` before its first step)."""
    item = aggregates.get_item(Key=dict(STATE_KEY), ConsistentRead=True).get('Item')
    return dict(item) if isinstance(item, Mapping) else {}


def _save(aggregates: Any, read: Mapping[str, Any], moved: Mapping[str, Any]) -> bool:
    """Write the next state, conditional on the step read; False when another runner moved it first."""
    first = read.get(STEP_NO) is None
    try:
        aggregates.put_item(Item={**read, **moved, **STATE_KEY, STEP_NO: int(read.get(STEP_NO) or 0) + 1},
                            ConditionExpression='attribute_not_exists(#n)' if first else '#n = :n',
                            ExpressionAttributeNames={'#n': STEP_NO},
                            **({} if first else {'ExpressionAttributeValues': {':n': read[STEP_NO]}}))
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


# ── 1. The chat-page records' kind ─────────────────────────────────────────────────────────────────────────────

def _stamp_page(conversations: Any, start: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """One page of the keys-only Scan: each record with no kind stamped ``chat``; the next page's start."""
    rows, following = scan_page(
        conversations, start, ProjectionExpression='#p, #s', Select='SPECIFIC_ATTRIBUTES', Limit=500,
        FilterExpression='attribute_not_exists(#k) AND begins_with(#s, :c)',
        ExpressionAttributeNames={'#p': 'pk', '#s': 'sk', '#k': 'kind'},
        ExpressionAttributeValues={':c': CONVERSATION_SK_PREFIX})
    for row in rows:
        _stamp(conversations, row)
    return following


def _stamp(conversations: Any, row: Mapping[str, Any]) -> None:
    scope = partition_scope(row.get('pk'))
    try:
        table_view(scope, conversations).update_item(
            {'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='SET #k = :k',
            ConditionExpression='attribute_exists(#p) AND attribute_not_exists(#k)',
            ExpressionAttributeNames={'#k': 'kind', '#p': 'pk'}, ExpressionAttributeValues={':k': CHAT_KIND})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


# ── 2. The conversations ───────────────────────────────────────────────────────────────────────────────────────

def index_conversation(aggregates: Any, conversations: Any, key: Mapping[str, Any]) -> int:
    """Index the conversation at ``key`` by the reviews it cites, in its own scope, then take out any an erasure
    marked; the reviews it cites (0 for a row that is no conversation of a person)."""
    scope = partition_scope(key.get('pk'))
    if not citations.CONVERSATIONS.owns(key, scope):
        return 0
    item = table_view(scope, conversations).get_item(
        {'pk': key['pk'], 'sk': key['sk']}, ConsistentRead=True, ProjectionExpression=', '.join(_CONVERSATION),
        ExpressionAttributeNames=dict(_CONVERSATION)).get('Item')
    if not isinstance(item, Mapping):
        return 0
    ids = citations.index(aggregates, citations.CONVERSATIONS, key,
                          cited_ids([item.get(name) for name in CONVERSATION_FIELDS]), scope=scope)
    settle(aggregates, conversations, citations.CONVERSATIONS, key, ids, scope=scope)
    return len(ids)


def _kind_state(state: Mapping[str, Any], kind: str) -> dict[str, Any]:
    kinds = state.get('kinds')
    found = kinds.get(kind) if isinstance(kinds, Mapping) else None
    return dict(found) if isinstance(found, Mapping) else {'after': ''}


def _current(here: Mapping[str, Any], since: str) -> bool:
    """Whether the kind's last pass began within the phase and has ended: its start, less ``SKEW`` (``after``), is no
    earlier than the phase's, less ``SKEW`` (``since``), so it read every conversation saved before the phase began."""
    return here.get('from') is None and here.get('begun') is None and str(here.get('after') or '') >= since


def _updated_since(after: str) -> dict[str, Any]:
    """The pass's read of the kind index from ``after``: the whole kind on the first pass (``after`` empty: a key
    condition may not compare with an empty string), else the rows updated since."""
    names = dict(_KEYS['ExpressionAttributeNames'])
    if not after:
        return {'ExpressionAttributeNames': names}
    return {'sort_condition': '#u > :u', 'ExpressionAttributeNames': {**names, '#u': 'updated_at'},
            'ExpressionAttributeValues': {':u': after}}


def _kind_page(conversations: Any, aggregates: Any, kind: str, here: dict[str, Any], now: datetime) -> dict[str, Any]:
    """One Query page of the kind's pass; the kind's next state."""
    begun = str(here.get('begun') or now_iso(now - SKEW))
    rows, following = query_page(
        table_view(None, conversations), kind, checked_key(here.get('from')), partition_attribute='kind',
        IndexName=CONVERSATIONS_BY_KIND_INDEX, Limit=PAGE, ProjectionExpression=_KEYS['ProjectionExpression'],
        **_updated_since(str(here.get('after') or '')))
    for row in rows:
        index_conversation(aggregates, conversations, row)
    if following is not None:
        return {**here, 'from': following, 'begun': begun}
    return {'after': begun, 'from': None, 'begun': None, 'done_at': now_iso(now)}


# ── 3. The memories ────────────────────────────────────────────────────────────────────────────────────────────

def _memory_partitions(scope: WorkspaceScope | None) -> list[str]:
    return [status_partition(kind, status, workspace=scope) for kind in MEMORY_SCOPES for status in STATUSES]


def index_memory_row(tables: Mapping[str, Any], key: Mapping[str, Any], scope: WorkspaceScope | None) -> bool:
    """Index the memory at ``key`` by what it was learned from, mark it, settle it; False when already indexed."""
    view = table_view(scope, tables['memory'])
    row = view.get_item({'pk': key['pk'], 'sk': key['sk']}, ConsistentRead=True,
                        ProjectionExpression=', '.join(_MEMORY), ExpressionAttributeNames=dict(_MEMORY)).get('Item')
    if not isinstance(row, Mapping) or row.get(INDEXED_FIELD) or not citations.MEMORIES.owns(row, scope):
        return False
    index_memory(tables['aggregates'], tables['memory'], row, memory_sources.memory_cited_ids(tables, row, scope),
                 scope=scope, drop_marked=True)
    return True


def _next_scope(tables: Mapping[str, Any], here: dict[str, Any]) -> dict[str, Any] | None:
    """The memory walk at its next scope's first partition, None once every listed workspace is done."""
    page = [ws for ws in here.get('page') or [] if is_workspace_id(ws)]
    listing = tables.get(STORE_MEMBERS)
    while not page and listing is not None and not here.get('listing_done'):
        rows, following = listing_ids_by_id_page(listing, limit=ID_PAGE, start=checked_key(here.get('listing')))
        page = [str(row['workspace_id']) for row in rows if is_workspace_id(row.get('workspace_id'))]
        here = {**here, 'listing': following, 'listing_done': following is None}
    if not page:
        return None
    return {**here, 'ws': page[0], 'page': page[1:], 'part': 0, 'from': None}


def _carried_part(carried: object, count: int, refusal: str) -> int:
    """A carried part number (the state row brings it back as a Decimal) under ``count``; ValueError otherwise."""
    part = int(carried) if isinstance(carried, Decimal) and carried == int(carried) else carried
    if isinstance(part, bool) or not isinstance(part, int) or not 0 <= part < count:
        raise ValueError(refusal)
    return part


def _index_memory_page(tables: Mapping[str, Any], scope: WorkspaceScope | None, partition: str,
                       start: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """One Query page of a memory status partition from ``start``, each memory indexed; where the next starts."""
    rows, following = query_page(table_view(scope, tables['memory']), partition, start, partition_attribute='gsi1pk',
                                 IndexName=MEMORY_BY_STATUS_INDEX, Limit=PAGE, **_KEYS)
    for row in rows:
        index_memory_row(tables, row, scope)
    return following


def _memory_page(tables: Mapping[str, Any], here: dict[str, Any]) -> dict[str, Any] | None:
    """One Query page of the memory walk; its next state, None once done."""
    ws = here.get('ws')
    scope = scope_from_message({WORKSPACE_FIELD: ws}) if ws else None
    parts = _memory_partitions(scope)
    part = _carried_part(here.get('part', 0), len(parts), 'a carried memory walk is not one')
    following = _index_memory_page(tables, scope, parts[part], checked_key(here.get('from')))
    if following is not None:
        return {**here, 'from': following}
    if part + 1 < len(parts):
        return {**here, 'part': part + 1, 'from': None}
    return _next_scope(tables, here)


# ── The phase ──────────────────────────────────────────────────────────────────────────────────────────────────

def start(clock: Clock) -> dict[str, Any]:
    """The phase's cursor as it begins: when (``since``)."""
    return {'since': now_iso(clock() - SKEW)}


def step(tables: Mapping[str, Any], cursor: Mapping[str, Any] | None, clock: Clock) -> dict[str, Any] | None:
    """One page of the phase (the module docstring); its next cursor, None once it is done. A runner that loses the
    race to save its step leaves that page to the one that won."""
    here = dict(cursor) if isinstance(cursor, Mapping) and isinstance(cursor.get('since'), str) else start(clock)
    conversations, aggregates = tables.get(STORE_CONVERSATIONS), tables['aggregates']
    if conversations is None:
        return None
    state = read_state(aggregates)
    now = clock()
    if not state.get('chat_kinds_done'):
        following = _stamp_page(conversations, checked_key(state.get('chat_kinds_from')))
        _save(aggregates, state, {'chat_kinds_from': following, 'chat_kinds_done': following is None})
        return here
    scoped = scope_kinds.page(conversations, state, now)
    if scoped is not None:
        _save(aggregates, state, scoped)
        return here
    for kind in CONVERSATION_KINDS:
        kind_here = _kind_state(state, kind)
        if not _current(kind_here, here['since']):
            kinds = dict(state.get('kinds') or {})
            kinds[kind] = _kind_page(conversations, aggregates, kind, kind_here, now)
            _save(aggregates, state, {'kinds': kinds})
            return here
    if 'memory' in tables and not state.get('memories_done'):
        memory = state.get('memory')
        moved = _memory_page(tables, dict(memory) if isinstance(memory, Mapping) else {'ws': None, 'part': 0})
        _save(aggregates, state, {'memory': moved, 'memories_done': moved is None})
        return here
    return None


# ── 4 and 5. A workspace's own erasure (8.00.00, G98) ─────────────────────────────────────────────────────────────

_OWNERS: Final = 'owners'
_MEMORIES: Final = 'memories'
_BAD_WORKSPACE_PART: Final = 'a carried workspace citation walk is not one'


def indexed_until(state: Mapping[str, Any]) -> str:
    """The start of the oldest of the kinds' last finished passes (``after``): a conversation updated since may not be
    on the index yet; '' (every conversation) while a kind never finished one."""
    afters = [str(_kind_state(state, kind).get('after') or '') for kind in CONVERSATION_KINDS]
    return min(afters) if all(afters) else ''


def workspace_start(aggregates: Any) -> dict[str, Any]:
    """The workspace pass's first cursor: its owners' list from the top, and the time it indexes from."""
    return {'part': _OWNERS, 'from': None, 'listed': False, 'subs': [], 'at': None,
            'after': indexed_until(read_state(aggregates))}


def _checked_workspace_part(carried: Mapping[str, Any]) -> dict[str, Any]:
    """A carried workspace pass cursor, checked (ValueError otherwise: the walk made it)."""
    part, subs, after = carried.get('part'), carried.get('subs'), carried.get('after')
    if (part not in (_OWNERS, _MEMORIES) or not isinstance(subs, list)
            or not all(isinstance(sub, str) and sub for sub in subs) or not isinstance(after, str)
            or not isinstance(carried.get('listed'), bool)):
        raise ValueError(_BAD_WORKSPACE_PART)
    return {'part': part, 'from': checked_key(carried.get('from')), 'listed': carried['listed'], 'subs': list(subs),
            'at': checked_key(carried.get('at')), 'after': after, 'mpart': carried.get('mpart', 0)}


def _updated_from(after: str) -> dict[str, Any]:
    """An owner's partition read: its conversations, keys and ``updated_at`` only, those updated since ``after``."""
    names = {**_KEYS['ExpressionAttributeNames'], '#u': 'updated_at'}
    read = merged(sort_key(SK_BEGINS, {':sk': CONVERSATION_SK_PREFIX}),
                  {'ProjectionExpression': f"{_KEYS['ProjectionExpression']}, #u", 'ExpressionAttributeNames': names})
    if not after:
        return read
    return merged(read, {'FilterExpression': '#u >= :u', 'ExpressionAttributeValues': {':u': after}})


def _owners_page(tables: Mapping[str, Any], scope: WorkspaceScope, here: dict[str, Any]) -> dict[str, Any] | None:
    """One page of the owners' list, or of the first owner's conversations (each indexed); the next cursor."""
    conversations, aggregates = tables[STORE_CONVERSATIONS], tables['aggregates']
    view = table_view(scope, conversations)
    if here['subs']:
        rows, following = query_page(view, conversation_partition(here['subs'][0], scope), here['at'], Limit=PAGE,
                                     ConsistentRead=True, **_updated_from(here['after']))
        for row in rows:
            index_conversation(aggregates, conversations, row)
        return ({**here, 'at': following} if following is not None
                else {**here, 'subs': here['subs'][1:], 'at': None})
    if not here['listed']:
        rows, following = query_page(view, conversants_pk(scope), here['from'], Limit=PAGE, ConsistentRead=True,
                                     **_KEYS)
        subs = [str(row['sk']) for row in rows if isinstance(row.get('sk'), str) and row['sk']]
        return {**here, 'subs': subs, 'from': following, 'listed': following is None}
    return None


def _workspace_memory_page(tables: Mapping[str, Any], scope: WorkspaceScope, here: dict[str, Any]) -> dict | None:
    """One Query page of the workspace's own memory status partitions (each memory indexed); None once done."""
    parts = _memory_partitions(scope)
    part = _carried_part(here['mpart'], len(parts), _BAD_WORKSPACE_PART)
    following = _index_memory_page(tables, scope, parts[part], here['from'])
    if following is not None:
        return {**here, 'mpart': part, 'from': following}
    return {**here, 'mpart': part + 1, 'from': None} if part + 1 < len(parts) else None


def workspace_step(tables: Mapping[str, Any], scope: WorkspaceScope,
                   cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """One page of a workspace erasure's own pass (the module docstring, parts 4 and 5); its next cursor, None once
    done. Reads only the workspace's own partitions, through the workspace layer."""
    aggregates = tables['aggregates']
    here = _checked_workspace_part(cursor) if isinstance(cursor, Mapping) and cursor else workspace_start(aggregates)
    if here['part'] == _OWNERS:
        moved = _owners_page(tables, scope, here) if STORE_CONVERSATIONS in tables else None
        if moved is not None:
            return moved
        if 'memory' not in tables or read_state(aggregates).get('memories_done'):
            return None
        return {**here, 'part': _MEMORIES, 'from': None, 'mpart': 0}
    return _workspace_memory_page(tables, scope, here)


#: The worker's own invocations one standalone chain may take before it stops (the next window carries on).
MAX_GENERATIONS: Final = 2000
Reinvoke = Callable[[dict[str, Any]], Any]


def start_alone(reinvoke: Reinvoke, clock: Clock) -> None:
    """Start the phase on its own (``MODE``): what a retention window with nothing to retain does (handler.py), so
    the index is kept at least daily. Its failure is the window's (the next window starts it again)."""
    reinvoke({'mode': MODE, GENERATION: 0, 'cursor': start(clock)})


def run_alone(tables: Mapping[str, Any], event: Mapping[str, Any], has_time: Callable[[], bool], reinvoke: Reinvoke,
              clock: Clock) -> dict[str, Any]:
    """The phase as its own invocation: steps while time is left, then the next invocation with its cursor (at most
    ``MAX_GENERATIONS``)."""
    generation = event.get(GENERATION, 0)
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise ValueError('a review citations generation is not one')
    carried = event.get('cursor')
    cursor: dict[str, Any] | None = dict(carried) if isinstance(carried, Mapping) else start(clock)
    while cursor is not None:
        if not has_time():
            if generation + 1 >= MAX_GENERATIONS:
                return {'status': 'stopped'}
            reinvoke({'mode': MODE, GENERATION: generation + 1, 'cursor': cursor})
            return {'status': 'continued'}
        cursor = step(tables, cursor, clock)
    return {'status': 'completed'}

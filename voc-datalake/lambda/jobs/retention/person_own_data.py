"""voc-retention: an erasure by email deletes the erased person's own assistant conversations and personal memories
(8.00.00, W7b item 5; TENETS.md D5 and D8; docs/source-policies.md "What erasure does not reach", docs/memory.md).

Whose: the person the address names in the user directory, resolved as every person phase resolves it
(directory.py ``resolve``: one ``AdminGetUser`` of the address, then lower-cased; an account is taken only when its
``email`` equals the address, compared lower-cased, and is VERIFIED, and only one such account; never a partial or an
unverified match), saved under the job before anything is erased (board_ballots.py resolves and saves them; this walk
is one of the person walks it runs in each scope, person_walks.py ``OWN_PART``).

What, in each scope the job walks (D8: the deployment's erasure walks the deployment's own scope and every workspace the
platform lists; a workspace's own erasure only that workspace):

- the person's conversations, their partition in voc-conversations (shared/conversations.py ``conversation_partition``:
  ``USER#{sub}``, a workspace's ``WS#{ws}#USER#{sub}``), every row of it (the conversations, a run's cancel marker),
  and in a workspace the person's row in its list of conversation owners (``WS#{ws}#CONVERSANTS`` / ``{sub}``);
- the person's personal memories, their partition in voc-memory (shared/memory_store.py ``scope_pk``:
  ``MEM#user#{sub}``, a workspace's ``WS#{ws}#MEM#user#{sub}``), every row (each memory, its embedding with it). A
  memory's audit events (``MEMEVT#``) hold no content and no subject and stay (D4); the company memory is the
  workspace's, never the person's, and stays.

How: a page of the partition a step (strongly consistent: the keys, and what names the reviews a row cites), and for
each row FIRST its tombstone in
voc-aggregates (copies.py ``tombstone_record``: ``AUDIT#tombstone#conversations`` / ``AUDIT#tombstone#memory``, the item
id the sha256 of the sub then the row's sort key, never the sub itself; the job's legal basis, mode, run and time; a
workspace's in its form, ``{ws}#…``), then its rows in the citation index (W7b item 6, shared/review_citations.py: the reviews a conversation's fields
cite, a memory's ``cited_feedback_ids``; each unlinked by its key, so the index keeps no pointer to it), then the row's
delete. The job's audit record is put before the first change
(``started``, board_ballots.py). Counted: ``person_conversations_erased``, ``person_memories_erased``. A step cut short
meets the rows left in the next generation (a tombstone written twice keeps the same key).

Not reached: a conversation or memory of an account the directory holds unverified, or no longer names and the users
API never remembered for the address (8.01.00, directory.py ``with_identities``: a deleted account, or one whose address
changed, is found by its remembered ``sub``); erase by the account's current, verified address. Other people's conversations
and memories that cite or quote a review the erasure deletes are redacted, never deleted (review_reach.py).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, Final

from jobs.retention.copies import tombstone_record
from shared.conversations import conversant_key, conversation_partition
from shared.digests import sha256_hex
from shared.ingest_tables import table_view
from shared.memory_policy import SCOPE_PERSONAL
from shared.memory_store import scope_pk
from shared.project_walk import checked_key, query_page
from shared.retention import (
    PERSON_CONVERSATIONS_COUNTER,
    PERSON_MEMORIES_COUNTER,
    STORE_CONVERSATIONS,
    STORE_MEMORY,
)
from shared.review_citations import CONVERSATIONS, MEMORIES, citation_key, unlink
from shared.review_copies import CONVERSATION_FIELDS, MEMORY_CITED
from shared.review_quotes import cited_ids
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

__all__ = ['STORE_CONVERSATIONS', 'STORE_MEMORY', 'own_start', 'own_step']

#: The tables (handler.py ``_tables``), each with the tombstone source its rows go under and the counter it adds to.
_STORES: Final = ((STORE_CONVERSATIONS, PERSON_CONVERSATIONS_COUNTER), (STORE_MEMORY, PERSON_MEMORIES_COUNTER))
PAGE: Final = 100
_CITING: Final = {STORE_CONVERSATIONS: CONVERSATION_FIELDS, STORE_MEMORY: (MEMORY_CITED,)}


def _projection(store: str) -> dict[str, Any]:
    """A page's projection: the keys, and the fields that name what the row cites (``_CITING``)."""
    names = {'#pk': 'pk', '#sk': 'sk', **{f'#f{n}': name for n, name in enumerate(_CITING[store])}}
    return {'ProjectionExpression': ', '.join(names), 'ExpressionAttributeNames': names, 'ConsistentRead': True}

_BAD_PART: Final = 'a carried own-data walk is not one'


def own_start(tables: Mapping[str, Any]) -> dict[str, Any] | None:
    """The walk's first part (its first person's first store), None when neither table is configured."""
    first = _next_store(tables, -1)
    return None if first is None else {'person': 0, 'store': first, 'from': None}


def _next_store(tables: Mapping[str, Any], after: int) -> int | None:
    return next((index for index in range(after + 1, len(_STORES)) if _STORES[index][0] in tables), None)


def _partition(store: str, sub: str, scope: WorkspaceScope | None) -> str:
    """The person's partition of ``store`` in ``scope`` (the module docstring)."""
    if store == STORE_CONVERSATIONS:
        return conversation_partition(sub, scope)
    return scope_pk(SCOPE_PERSONAL, sub, workspace=scope)


def _checked(carried: object, people: int) -> dict[str, Any]:
    """A carried part, checked (ValueError otherwise: the walk made it)."""
    if not isinstance(carried, Mapping):
        raise ValueError(_BAD_PART)
    person, store = carried.get('person'), carried.get('store')
    if (isinstance(person, bool) or not isinstance(person, int) or not 0 <= person < people
            or isinstance(store, bool) or store not in range(len(_STORES))):
        raise ValueError(_BAD_PART)
    return {'person': person, 'store': store, 'from': checked_key(carried.get('from'))}


def own_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
             people: Collection[str], started: Callable[[], None]) -> dict[str, Any] | None:
    """One page of the current person's current store in ``scope``, each row tombstoned then deleted; the next part,
    None once every person's every store is done."""
    subs = sorted(people)
    if not subs:
        return None
    here = _checked(carried, len(subs))
    name, counter = _STORES[here['store']]
    sub = subs[here['person']]
    view = table_view(scope, tables[name])
    rows, following = query_page(view, _partition(name, sub, scope), here['from'], Limit=PAGE, **_projection(name))
    for row in rows:
        started()
        _erase_row(run, tables['aggregates'], view, scope, name, sub, row)
        run[counter] = int(run.get(counter) or 0) + 1
    if following is not None:
        return {**here, 'from': following}
    if name == STORE_CONVERSATIONS and scope is not None:
        started()
        view.delete_item(conversant_key(scope, sub))
    return _advance(tables, here, len(subs))


def _advance(tables: Mapping[str, Any], here: Mapping[str, Any], people: int) -> dict[str, Any] | None:
    """The part after ``here``'s store is done: the person's next store, else the next person's first, else None."""
    store = _next_store(tables, here['store'])
    if store is not None:
        return {'person': here['person'], 'store': store, 'from': None}
    first = _next_store(tables, -1)
    if here['person'] + 1 >= people or first is None:
        return None
    return {'person': here['person'] + 1, 'store': first, 'from': None}


def _erase_row(run: Mapping[str, Any], aggregates: Any, view: Any, scope: WorkspaceScope | None, store: str,
               sub: str, row: Mapping[str, Any]) -> None:
    """The row's tombstone (no content, never the sub), its citation index rows, then the row."""
    item_id = f"{sha256_hex(sub)}#{row['sk']}"
    aggregates.put_item(Item=tombstone_record(run, store, item_id, store, now_iso(), scope))
    key = {'pk': row['pk'], 'sk': row['sk']}
    if store == STORE_CONVERSATIONS:
        family, ids = CONVERSATIONS, cited_ids([row.get(name) for name in CONVERSATION_FIELDS])
    else:
        listed = row.get(MEMORY_CITED)
        family, ids = MEMORIES, [one for one in listed or () if isinstance(one, str)]
    unlink(aggregates, (citation_key(family, feedback_id, key, scope) for feedback_id in ids), scope=scope)
    view.delete_item(key)

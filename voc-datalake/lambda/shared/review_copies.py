"""An erased review taken out of a person's assistant conversation or memory (8.00.00, W7b item 6; TENETS.md D5:
never another person's artifact deleted; docs/source-policies.md "Erasure", docs/memory.md "Erasure").

- A conversation (voc-conversations, ``USER#{sub}`` / ``CONV#{id}``, a workspace's ``WS#{ws}#USER#{sub}``): its
  messages (an assistant session's ``messages_json``, a chat-page record's ``messages``), its ``title`` and its page
  (``page_json``) lose the review (shared/review_quotes.py ``redact``); written only when something was removed, with
  ``erased_evidence`` (``count`` adding up), conditional on its ``updated_at`` as read (a save meanwhile: read again,
  at most ``MAX_ATTEMPTS`` times, then ``CopyKeptChanging``). Its ``revision`` is kept: the next save of the session
  by the stream or the browser is not refused, and if that client still held the review, the save is indexed again
  and meets the erasure's mark (shared/review_citations.py).
- A memory (voc-memory, ``MEM#…`` / ``MEM#{id}``): its ``statement`` loses the review's quotes and citations; when it
  did, ``search_text`` follows and its ``embedding`` (made from the old words) is removed, and (8.00.00, G101) its
  re-embedding is queued (shared/memory_reembed.py: the memory extractor embeds the new words, so the memory is
  recalled again). Either way the memory gets ``erased_evidence``: it was learned from what cited the review.
  Conditional on its ``statement`` as read.

A memory's audit events hold no words (shared/memory_store.py ``append_event``): nothing to change there.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import memory_reembed
from shared import review_citations as citations
from shared.aws import is_conditional_check_failure
from shared.human_documents import CITED_FIELD
from shared.ingest_tables import table_view
from shared.review_quotes import QuoteGrams, redact
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

MAX_ATTEMPTS: Final = 3
#: A conversation's fields that may hold a review (the stream's record.ts ``itemFor``, chat_handler's legacy save).
CONVERSATION_FIELDS: Final = ('messages_json', 'messages', 'title', 'page_json')
MEMORY_FIELDS: Final = ('statement',)
#: The reviews a memory was indexed by (a string set: its index rows' keys, so the erasure of its owner's own memories
#: deletes them too, jobs/retention/person_own_data.py).
MEMORY_CITED: Final = CITED_FIELD
_UPDATED: Final = 'updated_at'
#: ``mark(previous erased_evidence, removed)``: the artifact's next ``erased_evidence``.
Mark = Callable[[object, int], dict[str, Any]]


class CopyKeptChanging(RuntimeError):
    """An artifact changed ``MAX_ATTEMPTS`` times while it was being redacted: the run fails named and a rerun
    reaches it again (every step is idempotent)."""


def _read(view: Any, key: Mapping[str, Any], fields: Sequence[str]) -> dict[str, Any] | None:
    names = {f'#r{n}': name for n, name in enumerate(('pk', 'sk', _UPDATED, citations.MARK_FIELD, *fields))}
    item = view.get_item({'pk': key['pk'], 'sk': key['sk']}, ProjectionExpression=', '.join(names),
                         ExpressionAttributeNames=names, ConsistentRead=True).get('Item')
    return dict(item) if isinstance(item, Mapping) else None


def _write(view: Any, key: Mapping[str, Any], sets: Mapping[str, Any], removes: Sequence[str],
           guard: tuple[str, object]) -> bool:
    """SET ``sets``, REMOVE ``removes``, conditional on ``guard`` (a field and its value as read, absent when None);
    False when it changed meanwhile, or the artifact is gone."""
    names = {f'#s{n}': name for n, name in enumerate(sets)}
    values = {f':s{n}': value for n, value in enumerate(sets.values())}
    removed = {f'#x{n}': name for n, name in enumerate(removes)}
    expression = 'SET ' + ', '.join(f'#s{n} = :s{n}' for n in range(len(names)))
    if removed:
        expression += ' REMOVE ' + ', '.join(removed)
    field, read = guard
    condition = 'attribute_exists(#gk) AND ' + ('attribute_not_exists(#g)' if read is None else '#g = :g')
    try:
        view.update_item({'pk': key['pk'], 'sk': key['sk']}, UpdateExpression=expression, ConditionExpression=condition,
                         ExpressionAttributeNames={**names, **removed, '#g': field, '#gk': 'pk'},
                         ExpressionAttributeValues={**values, **({} if read is None else {':g': read})})
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def _redacted(row: Mapping[str, Any], fields: Sequence[str], review: QuoteGrams) -> tuple[dict[str, Any], int]:
    changed: dict[str, Any] = {}
    hits = 0
    for name in fields:
        if name in row:
            value, found = redact(row[name], review)
            if found:
                changed[name], hits = value, hits + found
    return changed, hits


def redact_conversation(conversations: Any, key: Mapping[str, Any], review: QuoteGrams, mark: Mark, *,
                        scope: WorkspaceScope | None) -> bool:
    """Take ``review`` out of the conversation at ``key`` (the module docstring); True when it was written."""
    view = table_view(scope, conversations)
    for _attempt in range(MAX_ATTEMPTS):
        row = _read(view, key, CONVERSATION_FIELDS)
        if row is None:
            return False
        changed, hits = _redacted(row, CONVERSATION_FIELDS, review)
        if not hits:
            return False
        sets = {**changed, citations.MARK_FIELD: mark(row.get(citations.MARK_FIELD), hits)}
        if _write(view, key, sets, (), (_UPDATED, row.get(_UPDATED))):
            return True
    raise CopyKeptChanging(f'a conversation changed {MAX_ATTEMPTS} times while it was being redacted')


def redact_memory(memory: Any, key: Mapping[str, Any], review: QuoteGrams, mark: Mark, *,
                  scope: WorkspaceScope | None) -> bool:
    """Take ``review`` out of the memory at ``key`` and mark it (the module docstring); True when it was written."""
    view = table_view(scope, memory)
    for _attempt in range(MAX_ATTEMPTS):
        row = _read(view, key, MEMORY_FIELDS)
        if row is None or not isinstance(row.get('statement'), str):
            return False
        changed, hits = _redacted(row, MEMORY_FIELDS, review)
        sets: dict[str, Any] = {citations.MARK_FIELD: mark(row.get(citations.MARK_FIELD), max(hits, 1))}
        if hits:
            sets.update(statement=changed['statement'], search_text=str(changed['statement']).lower())
        if _write(view, key, sets, ('embedding',) if hits else (), ('statement', row['statement'])):
            if hits:
                memory_reembed.request(key, workspace=scope)
            return True
    raise CopyKeptChanging(f'a memory changed {MAX_ATTEMPTS} times while it was being redacted')


def index_memory(aggregates: Any, memory: Any, key: Mapping[str, Any], ids: Sequence[str], *,
                 scope: WorkspaceScope | None, drop_marked: bool) -> int:
    """Index the memory at ``key`` by ``ids`` (its index rows, then the memory's ``citations_indexed`` and
    ``cited_feedback_ids``), then ``settle`` it; the reviews taken out."""
    indexed = citations.index(aggregates, citations.MEMORIES, key, ids, scope=scope)
    names = {'#i': citations.CITATIONS_INDEXED, '#gk': 'pk'}
    values: dict[str, Any] = {':i': now_iso()}
    expression = 'SET #i = :i'
    if indexed:
        names['#c'] = MEMORY_CITED
        values[':c'] = set(indexed)
        expression += ' ADD #c :c'
    try:
        table_view(scope, memory).update_item({'pk': key['pk'], 'sk': key['sk']}, UpdateExpression=expression,
                                              ConditionExpression='attribute_exists(#gk)',
                                              ExpressionAttributeNames=names, ExpressionAttributeValues=values)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
    return settle(aggregates, memory, citations.MEMORIES, key, indexed, scope=scope, drop_marked=drop_marked)


#: The remover of each family (``settle``, the erasure's reach: jobs/retention/review_reach.py).
REDACTORS: Final = {citations.CONVERSATIONS.part: redact_conversation, citations.MEMORIES.part: redact_memory}


def settle(aggregates: Any, artifacts: Any, family: citations.Family, artifact: Mapping[str, Any],
           ids: Sequence[str], *, scope: WorkspaceScope | None, drop_marked: bool = True) -> int:
    """After ``artifact``'s index rows for ``ids`` were written: of ``ids``, those an erasure marked are taken out of
    it, marked with that erasure's job, and (``drop_marked``) their index rows unlinked: voc-retention's; the memory
    extractor leaves them (an index row of a review already taken out leads a later erasure to nothing). The reviews
    it took out (0: none was marked)."""
    marked = citations.marks(aggregates, family, ids, scope=scope)
    redactor = REDACTORS[family.part]
    for mark_row in marked.values():
        redactor(artifacts, artifact, citations.review_of(mark_row),
                 lambda previous, removed, named=mark_row: citations.evidence_mark(previous, removed, named),
                 scope=scope)
    if drop_marked:
        citations.unlink(aggregates, (citations.citation_key(family, one, artifact, scope) for one in marked),
                         scope=scope)
    return len(marked)

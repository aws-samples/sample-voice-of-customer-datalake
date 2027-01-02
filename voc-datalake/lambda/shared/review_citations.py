"""The citation index of the assistant's conversations and the memories (8.00.00, W7b item 6; TENETS.md D5 and D8;
docs/source-policies.md "Erasure", docs/memory.md "Erasure").

A person's assistant conversation (voc-conversations) or memory (voc-memory) may quote or cite a review
(shared/review_quotes.py). So that an erasure reaches every one that does by Query, never by reading every
conversation or memory, each is indexed by the reviews it cites, in voc-aggregates, one partition a scope a family
(``Family``), so IAM pins the memory extractor's puts to exactly its partitions (lib/stacks/retention-review-copies.ts):

- conversations: the deployment's ``CONVCITE``, a workspace's ``WS#{ws}#CONVCITE``;
- memories: the deployment's ``MEMCITE``, a workspace's ``WS#{ws}#MEMCITE``;

each row ``{feedback_id}#{key digest}`` (the sha256 of the artifact's key, cut to 32 hex characters: the key itself,
which names a person's sub, is an attribute the row can lose), naming the artifact (``artifact_pk``, ``artifact_sk``),
the review (``feedback_id``) and when it was indexed (``indexed_at``); no text. A row is never deleted (no role holds a
delete there): it is unlinked (``unlink``), put again with its key and review alone, once the review is erased or the
artifact goes (the erased person's own, jobs/retention/person_own_data.py), so no pointer to the artifact is kept. An artifact of the scope only: a workspace's
index names that workspace's conversations (``WS#{ws}#USER#{sub}``) and memories (``WS#{ws}#MEM#…``) alone, and is
written and read through the workspace layer (shared/ws_repo.py), which refuses any other key. A workspace's hard delete
sweeps both partitions whole (jobs/workspace_delete/sweeps.py).

An erasure marks each review it erases in both families of its scope (``{feedback_id}#ERASED``, with its job, its mode
and the hashed runs of the review's text, shared/review_quotes.py ``quote_grams``; no ``ttl``: a client that still holds
a conversation may save it again a week later), BEFORE it Queries the index. Every writer of index rows reads the marks
right after its write (``marks``, strongly consistent) and removes the marked reviews from its own artifact. So an
artifact indexed beside an erasure never keeps the review: either the erasure's Query sees its index row, or its own
read sees the erasure's mark. An index row may outlive its citation (an artifact rewritten since): the erasure then
finds nothing to remove there, and unlinks the row.

Load: one PutItem per (artifact, cited review) when indexed, one BatchGetItem of the marks per artifact indexed; an
erasure's one strongly consistent Query a family per review. A Scale note: one partition a scope a family, written by
voc-retention's walks and the memory extractor (at most its queue's concurrency), far below a partition's limits.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from shared.briefing_store import ERASED_FIELD
from shared.digests import sha256_hex
from shared.ingest_tables import table_view
from shared.review_quotes import MAX_ID_CHARS, QuoteGrams
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

FEEDBACK_ID: Final = 'feedback_id'
#: A row an index has indexed (a brief row, a memory): when (shared/briefing_citations.py, shared/memory_store.py).
CITATIONS_INDEXED: Final = 'citations_indexed'
ARTIFACT_PK: Final = 'artifact_pk'
ARTIFACT_SK: Final = 'artifact_sk'
INDEXED_AT: Final = 'indexed_at'
ERASED_SK: Final = 'ERASED'
ERASED_AT: Final = 'erased_at'
#: When an index row was unlinked (``unlink``): it names no artifact from then on.
UNLINKED_AT: Final = 'unlinked_at'
#: The key digest's length in a row's sort key (hex characters of the sha256 of ``{pk}\0{sk}``).
DIGEST_CHARS: Final = 32
GRAMS: Final = 'quote_grams'
#: The mark's own fields an artifact's ``erased_evidence`` repeats (jobs/retention/runs.py ``erased_mark``).
MARK_FIELDS: Final = ('job_id', 'mode')
#: voc-retention's walk that keeps the index (jobs/retention/review_backfill.py): where it is, and its step counter.
WALK_STATE_KEY: Final = {'pk': 'CITEINDEX', 'sk': 'review_copies'}
WALK_STEP_NO: Final = 'step_no'
#: (8.00.00, decision #4) On the walk's row, when it gave every assistant conversation its ``scope_kind``
#: (jobs/retention/scope_kinds.py): the one attribute the leadership view's rollup reads of it (``scope_kinds_done``).
WALK_SCOPE_KINDS_DONE: Final = 'scope_kinds_done_at'
#: An artifact's ``erased_evidence`` (as every lineage mark: jobs/retention/runs.py ``MARK_FIELD``).
MARK_FIELD: Final = ERASED_FIELD


CONVCITE: Final = 'CONVCITE'
MEMCITE: Final = 'MEMCITE'


def conversation_citations_partition(scope: WorkspaceScope | None) -> str:
    """The conversations' index of ``scope``: the deployment's ``CONVCITE``, a workspace's ``WS#{ws}#CONVCITE``."""
    return CONVCITE if scope is None else scope.key(CONVCITE)


def memory_citations_partition(scope: WorkspaceScope | None) -> str:
    """The memories' index of ``scope``: the deployment's ``MEMCITE``, a workspace's ``WS#{ws}#MEMCITE``."""
    return MEMCITE if scope is None else scope.key(MEMCITE)


@dataclass(frozen=True)
class Family:
    """One indexed kind of artifact: its index partition's name and builder, and the partition prefix and sort-key
    prefix its artifacts have (a workspace's under its own ``WS#{ws}#``)."""

    part: str
    partition: Callable[[WorkspaceScope | None], str]
    artifact_pk_prefix: str
    artifact_sk_prefix: str

    def owns(self, key: Mapping[str, Any], scope: WorkspaceScope | None) -> bool:
        """Whether ``key`` is an artifact of the family in ``scope`` (a deployment key never starts with ``WS#``)."""
        pk, sk = key.get('pk'), key.get('sk')
        if not isinstance(pk, str) or not isinstance(sk, str) or not sk.startswith(self.artifact_sk_prefix):
            return False
        if scope is None and pk.startswith('WS#'):
            return False
        prefix = ('' if scope is None else scope.prefix) + self.artifact_pk_prefix
        return pk.startswith(prefix) and len(pk) > len(prefix)


#: The assistant's conversations (shared/conversations.py: ``USER#{sub}`` / ``CONV#{id}``) and the memories
#: (shared/memory_store.py: ``MEM#company``, ``MEM#user#{sub}`` / ``MEM#{id}``; its prefixes held equal by
#: shared/test/test_review_citations.py, so this module, which the hard delete imports, needs no memory store).
CONVERSATIONS: Final = Family(CONVCITE, conversation_citations_partition, 'USER#', 'CONV#')
MEMORIES: Final = Family(MEMCITE, memory_citations_partition, 'MEM#', 'MEM#')
FAMILIES: Final = (CONVERSATIONS, MEMORIES)


def _row_key(family: Family, feedback_id: str, tail: str, scope: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': family.partition(scope), 'sk': f'{feedback_id}#{tail}'}


def citation_key(family: Family, feedback_id: str, artifact: Mapping[str, Any],
                 scope: WorkspaceScope | None) -> dict[str, str]:
    """The index row of ``feedback_id`` cited by the artifact at ``artifact`` (its key's digest, never the key)."""
    digest = sha256_hex(f"{artifact['pk']}\u0000{artifact['sk']}")[:DIGEST_CHARS]
    return _row_key(family, feedback_id, digest, scope)


def erased_key(family: Family, feedback_id: str, scope: WorkspaceScope | None) -> dict[str, str]:
    return _row_key(family, feedback_id, ERASED_SK, scope)


def _checked(family: Family, artifact: Mapping[str, Any], scope: WorkspaceScope | None) -> None:
    if not family.owns(artifact, scope):
        raise ValueError(f'not an artifact of {family.part} in the scope')


def index(table: Any, family: Family, artifact: Mapping[str, Any], ids: Iterable[str], *,
          scope: WorkspaceScope | None) -> list[str]:
    """Put the index row of each of ``ids`` for ``artifact`` (idempotent); the ids indexed. ValueError for an
    artifact that is not the family's in ``scope``."""
    _checked(family, artifact, scope)
    view = table_view(scope, table)
    kept = list(dict.fromkeys(one for one in ids if 0 < len(one) <= MAX_ID_CHARS))
    for feedback_id in kept:
        view.put_item({**citation_key(family, feedback_id, artifact, scope), FEEDBACK_ID: feedback_id,
                       ARTIFACT_PK: str(artifact['pk']), ARTIFACT_SK: str(artifact['sk']), INDEXED_AT: now_iso()})
    return kept


def review_rows(table: Any, partition: str, feedback_id: str, names: tuple[str, str],
                keep: Callable[[Mapping[str, Any], WorkspaceScope | None], bool], *,
                scope: WorkspaceScope | None) -> list[dict[str, Any]]:
    """Every row of an index ``partition`` of ``scope`` keyed ``{feedback_id}#…`` that names ``feedback_id`` (one
    strongly consistent Query of the sort key's prefix, every page; the filter keeps out an id that is another's
    prefix) and whose artifact, the key its ``names`` hold, ``keep`` admits in ``scope``. The briefs' index reads its
    rows so too (shared/briefing_citations.py)."""
    rows = table_view(scope, table).iter_query(
        'pk', partition, sort_condition='begins_with(#s, :s)', ConsistentRead=True,
        FilterExpression='#f = :f', ExpressionAttributeNames={'#f': FEEDBACK_ID, '#s': 'sk'},
        ExpressionAttributeValues={':f': feedback_id, ':s': f'{feedback_id}#'})
    pk_name, sk_name = names
    return [dict(row) for row in rows if keep({'pk': row.get(pk_name), 'sk': row.get(sk_name)}, scope)]


def citations(table: Any, family: Family, feedback_id: str, *, scope: WorkspaceScope | None) -> list[dict[str, Any]]:
    """Every index row of ``feedback_id`` in the family's partition of ``scope``, its erasure mark, an unlinked row
    and any row naming no artifact of the scope left out."""
    return review_rows(table, family.partition(scope), feedback_id, (ARTIFACT_PK, ARTIFACT_SK), family.owns,
                       scope=scope)


def artifact_of(row: Mapping[str, Any]) -> dict[str, str]:
    """The artifact key an index row names."""
    return {'pk': str(row[ARTIFACT_PK]), 'sk': str(row[ARTIFACT_SK])}


def unlink(table: Any, keys: Iterable[Mapping[str, Any]], *, scope: WorkspaceScope | None) -> None:
    """Put these index rows again with their key, their review and when, and nothing else: they name no artifact
    from then on (an erasure's, of the review it erased; the erased person's own artifacts', as they go)."""
    view = table_view(scope, table)
    for key in keys:
        feedback_id = str(key['sk']).rsplit('#', 1)[0]
        view.put_item({'pk': key['pk'], 'sk': key['sk'], FEEDBACK_ID: feedback_id, UNLINKED_AT: now_iso()})


def put_erased(table: Any, feedback_id: str, mark: Mapping[str, Any], grams: Sequence[str], *,
               scope: WorkspaceScope | None) -> None:
    """Mark ``feedback_id`` erased in both families of ``scope`` (``mark``: the run's ``job_id`` and ``mode``;
    ``grams``: the review's hashed runs), before the erasure reads its index rows. Kept: no ``ttl``."""
    view = table_view(scope, table)
    named = {name: mark[name] for name in MARK_FIELDS if isinstance(mark.get(name), str)}
    for family in FAMILIES:
        view.put_item({**erased_key(family, feedback_id, scope), FEEDBACK_ID: feedback_id, ERASED_AT: now_iso(),
                       GRAMS: list(grams), **named})


def marks(table: Any, family: Family, ids: Sequence[str], *, scope: WorkspaceScope | None) -> dict[str, dict[str, Any]]:
    """Of ``ids``, those an erasure marked in the family of ``scope``, each with its mark (one strongly consistent
    BatchGetItem; nothing read for no ids)."""
    if not ids:
        return {}
    rows = table_view(scope, table).batch_get_item(
        [erased_key(family, one, scope) for one in dict.fromkeys(ids)], ConsistentRead=True)
    return {str(row[FEEDBACK_ID]): dict(row) for row in rows if isinstance(row.get(FEEDBACK_ID), str)}


def review_of(mark: Mapping[str, Any]) -> QuoteGrams:
    """The erased review a mark describes, as a remover needs it (shared/review_quotes.py)."""
    grams = mark.get(GRAMS)
    return QuoteGrams.of(str(mark[FEEDBACK_ID]), grams if isinstance(grams, list) else [])


def evidence_mark(previous: object, removed: int, mark: Mapping[str, Any]) -> dict[str, Any]:
    """An artifact's ``erased_evidence`` once ``removed`` more of a review's citations went, naming the erasure's
    ``mark`` (its job and mode), the ``count`` adding up across runs."""
    before = previous.get('count') if isinstance(previous, Mapping) else 0
    named = {name: mark[name] for name in MARK_FIELDS if isinstance(mark.get(name), str)}
    return {'count': int(before or 0) + removed, **named, 'at': now_iso()}


def scope_kinds_done(aggregates: Any) -> bool:
    """Whether every assistant conversation carries its ``scope_kind`` (the walk's mark, ``WALK_SCOPE_KINDS_DONE``):
    from then on a scope's conversations are counted on ``gsi2-by-scope-kind-updated-at`` (jobs/adoption_rollup/
    handler.py). Reads that one attribute of the walk's row, nothing else (the row's cursors hold conversation keys)."""
    item = aggregates.get_item(Key=dict(WALK_STATE_KEY), ProjectionExpression='#d',
                               ExpressionAttributeNames={'#d': WALK_SCOPE_KINDS_DONE}).get('Item')
    done = item.get(WALK_SCOPE_KINDS_DONE) if isinstance(item, Mapping) else None
    return isinstance(done, str) and bool(done)

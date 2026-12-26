"""The morning brief's citation index (8.00.00, W7b; docs/briefing.md "Erasure"; TENETS.md D5, D8).

A brief row quotes or cites reviews (shared/brief_cards.py: a trending topic's ``facts.quotes``, every card's
``feedback_ids``) and carries no ``ttl``. So that an erasure reaches the rows citing a review by Query, never by
reading every brief, each brief row is indexed by the reviews it cites, in its own scope and table (voc-aggregates):

- the deployment's: one partition, ``BRIEFCITE`` / ``{feedback_id}#{brief pk}#{brief sk}``;
- a workspace's: its one partition ``WS#{ws}#BRIEFCITE`` / ``{feedback_id}#{brief sk}`` (its hard delete sweeps it
  whole, as it does ``WS#{ws}#BRIEF``: jobs/workspace_delete/sweeps.py).

One partition a scope, so every delete of the index is pinned by IAM to exactly those partitions (lib/stacks/
briefing-worker.ts ``BRIEFCITE_PARTITIONS``). Its load: a build puts one row per review its row cites (at most ten a
card) and deletes the stale ones, at most two builds at once (the worker's concurrency); an erasure reads one review's
rows by one Query of the sort key's prefix (``{feedback_id}#``, the filter on ``feedback_id`` keeps an id that is
another's prefix out). A Scale note: one hot key a scope, far below a partition's limits at that rate.

Each index row names its brief row (``brief_pk``, ``brief_sk``), the review (``feedback_id``) and the build that wrote
it (``generated_at``, the row's own). It holds no text. The writer of a brief row (briefing/build.py) puts its index
rows FIRST, then the row, reading the row it replaced back (``ALL_OLD`` / ``UPDATED_OLD``), and deletes the index rows
of the reviews the new row no longer cites, each only when it was written by that old row's build or an earlier one
(``generated_at`` not newer), so a build running beside it keeps its own. An indexed row says so
(``citations_indexed``); a row written before 8.00.00 has none until the worker reuses it or voc-retention's backfill
indexes it (jobs/retention/briefs.py).

An erasure marks each review it erases in the same partition (``erased_key``: ``{feedback_id}#ERASED``), with its job and a one-hour ``ttl``, before it Queries the index. Every writer of index rows reads those
marks right after its write (``erased_marks``, strongly consistent) and takes the review out of its own row
(shared/brief_redaction.py ``settle``). So a build that read a review before its erasure and wrote after the erasure's
Query never keeps it: either the erasure's Query sees its index row, or its own read sees the erasure's mark.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import briefing_store as store
from shared.aws import is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.timestamps import now_iso, parse_iso
from shared.ws_repo import WorkspaceScope

CITE_PK: Final = 'BRIEFCITE'
WORKSPACE_CITE_PART: Final = 'BRIEFCITE'
ERASED_SK: Final = 'ERASED'
FEEDBACK_ID: Final = 'feedback_id'
BRIEF_PK: Final = 'brief_pk'
BRIEF_SK: Final = 'brief_sk'
GENERATED_AT: Final = 'generated_at'
#: The marker an indexed brief row carries (its every cited review has an index row).
INDEXED_FIELD: Final = 'citations_indexed'
#: How long an erasure's mark is read as one (its ``ttl`` lets DynamoDB remove it later): longer than any build.
ERASED_LIFETIME: Final = timedelta(hours=1)
ERASED_AT: Final = 'erased_at'
#: The mark's own fields an erased row's ``erased_evidence`` repeats (lineage.py ``erased_mark``).
MARK_FIELDS: Final = ('job_id', 'mode')
#: voc-retention's backfill of the index for the rows written before 8.00.00 (jobs/retention/brief_backfill.py): its
#: one row, and the field that says it is done (M2's ``briefs`` step waits for it: scripts/workspaces/migrate_copy.py).
BACKFILL_KEY: Final = {'pk': store.INDEX_PK, 'sk': 'CITATIONS'}
BACKFILL_DONE: Final = 'done'
#: The longest review id an index row is written for (a key's sort key holds it with a brief key).
MAX_ID_CHARS: Final = 256


def workspace_partition(workspace: WorkspaceScope) -> str:
    """``WS#{ws}#BRIEFCITE``: the workspace's whole index (its hard delete sweeps it with its briefs)."""
    return workspace.key(WORKSPACE_CITE_PART)


def citation_partition(workspace: WorkspaceScope | None) -> str:
    """The scope's index partition: the deployment's ``BRIEFCITE``, a workspace's ``WS#{ws}#BRIEFCITE``."""
    return CITE_PK if workspace is None else workspace_partition(workspace)


def _sort_prefix(feedback_id: str) -> str:
    """The review's rows' sort-key prefix in its scope's partition."""
    return f'{feedback_id}#'


def _index_key(feedback_id: str, tail: str, workspace: WorkspaceScope | None) -> dict[str, str]:
    """A key of ``feedback_id``'s rows: the scope's partition, ``tail`` after the review's prefix."""
    return {'pk': citation_partition(workspace), 'sk': f'{_sort_prefix(feedback_id)}{tail}'}


def citation_key(feedback_id: str, brief_key: Mapping[str, Any], workspace: WorkspaceScope | None) -> dict[str, str]:
    """The index row of ``feedback_id`` cited by the brief row ``brief_key``."""
    pk, sk = str(brief_key['pk']), str(brief_key['sk'])
    return _index_key(feedback_id, f'{pk}#{sk}' if workspace is None else sk, workspace)


def erased_key(feedback_id: str, workspace: WorkspaceScope | None) -> dict[str, str]:
    """An erasure's mark of ``feedback_id`` in its scope's index."""
    return _index_key(feedback_id, ERASED_SK, workspace)


def is_scope_brief(brief_key: Mapping[str, Any], workspace: WorkspaceScope | None) -> bool:
    """Whether ``brief_key`` is a brief row of the scope: a deployment brief or org partition, or the workspace's one
    brief partition holding a reader's brief or an org layer."""
    pk, sk = brief_key.get('pk'), brief_key.get('sk')
    if not isinstance(pk, str) or not isinstance(sk, str) or not sk:
        return False
    if workspace is None:
        return pk.startswith((store.BRIEF_PK_PREFIX, store.ORG_PK_PREFIX))
    return pk == store.brief_partition(workspace) and sk.startswith((store.READER_SK_PREFIX, store.ORG_SK_PREFIX))


def backfill_done(table: Any) -> bool:
    """Whether the backfill has indexed every brief row written before 8.00.00 (one strongly consistent GetItem)."""
    item = table.get_item(Key=dict(BACKFILL_KEY), ConsistentRead=True).get('Item')
    return isinstance(item, Mapping) and item.get(BACKFILL_DONE) is True


# ── What a row cites ───────────────────────────────────────────────────────────────────────────────────────────

def card_quotes(card: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """A card's quotes (``facts.quotes``), the well-formed ones."""
    facts = card.get('facts')
    quotes = facts.get('quotes') if isinstance(facts, Mapping) else None
    return [q for q in quotes if isinstance(q, Mapping)] if isinstance(quotes, list) else []


def card_cited(card: Mapping[str, Any]) -> list[str]:
    """Every id a card cites: its ``feedback_ids`` and its quotes'."""
    ids = [one for one in card.get('feedback_ids') or [] if isinstance(one, str)]
    return ids + [str(q['feedback_id']) for q in card_quotes(card) if isinstance(q.get('feedback_id'), str)]


def row_cards(row: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    cards = row.get('cards') if isinstance(row, Mapping) else None
    return [card for card in cards if isinstance(card, Mapping)] if isinstance(cards, list) else []


def cited_ids(cards: Iterable[Mapping[str, Any]]) -> list[str]:
    """Every review id the cards cite, once each, that an index row can be keyed by (not empty, not too long)."""
    return list(dict.fromkeys(one for card in cards for one in card_cited(card) if 0 < len(one) <= MAX_ID_CHARS))


# ── Writing the index ──────────────────────────────────────────────────────────────────────────────────────────

def index_rows(table: Any, brief_key: Mapping[str, Any], ids: Sequence[str], generated_at: str, *,
               workspace: WorkspaceScope | None) -> None:
    """Put the index row of each of ``ids`` for the brief row ``brief_key`` (idempotent: the same key again);
    ValueError for a key that is not a brief row of the scope (an index row never names another scope's row)."""
    if not is_scope_brief(brief_key, workspace):
        raise ValueError('not a brief row of the scope')
    view = table_view(workspace, table)
    for feedback_id in ids:
        view.put_item({**citation_key(feedback_id, brief_key, workspace), FEEDBACK_ID: feedback_id,
                       BRIEF_PK: str(brief_key['pk']), BRIEF_SK: str(brief_key['sk']), GENERATED_AT: generated_at})


def drop_stale(table: Any, brief_key: Mapping[str, Any], ids: Iterable[str], up_to: str, *,
               workspace: WorkspaceScope | None) -> None:
    """Delete the index rows of ``ids`` for ``brief_key`` written by a build no newer than ``up_to`` (the replaced
    row's); a newer one (a build beside this one) is kept."""
    view = table_view(workspace, table)
    for feedback_id in ids:
        try:
            view.delete_item(citation_key(feedback_id, brief_key, workspace),
                             ConditionExpression='attribute_not_exists(#g) OR #g <= :up',
                             ExpressionAttributeNames={'#g': GENERATED_AT}, ExpressionAttributeValues={':up': up_to})
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise


def drop_all(table: Any, keys: Iterable[Mapping[str, Any]], *, workspace: WorkspaceScope | None) -> None:
    """Delete these index rows (an erasure's, of the reviews it erased)."""
    view = table_view(workspace, table)
    for key in keys:
        view.delete_item({'pk': key['pk'], 'sk': key['sk']})


def citations(table: Any, feedback_id: str, *, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """Every index row of ``feedback_id`` in the scope (strongly consistent, every page), its erasure mark left out."""
    rows = table_view(workspace, table).iter_query(
        'pk', citation_partition(workspace), sort_condition='begins_with(#s, :s)', ConsistentRead=True,
        FilterExpression='#f = :f', ExpressionAttributeNames={'#f': FEEDBACK_ID, '#s': 'sk'},
        ExpressionAttributeValues={':f': feedback_id, ':s': _sort_prefix(feedback_id)})
    return [dict(row) for row in rows if is_scope_brief({'pk': row.get(BRIEF_PK), 'sk': row.get(BRIEF_SK)}, workspace)]


# ── An erasure's marks ─────────────────────────────────────────────────────────────────────────────────────────

def put_erased(table: Any, feedback_id: str, mark: Mapping[str, Any], now: datetime, *,
               workspace: WorkspaceScope | None) -> None:
    """Mark ``feedback_id`` erased in the scope's index for ``ERASED_LIFETIME`` (``mark``: the run's ``job_id`` and
    ``mode``), before the erasure reads its index rows."""
    expires = now + ERASED_LIFETIME
    table_view(workspace, table).put_item({
        **erased_key(feedback_id, workspace), FEEDBACK_ID: feedback_id, ERASED_AT: now_iso(now),
        **{name: mark[name] for name in MARK_FIELDS if isinstance(mark.get(name), str)},
        'ttl': int(expires.timestamp())})


def erased_marks(table: Any, ids: Sequence[str], now: datetime, *,
                 workspace: WorkspaceScope | None) -> dict[str, dict[str, Any]]:
    """Of ``ids``, those an erasure marked within ``ERASED_LIFETIME``, each with its mark (one strongly consistent
    BatchGetItem; nothing read for no ids)."""
    if not ids:
        return {}
    rows = table_view(workspace, table).batch_get_item([erased_key(one, workspace) for one in dict.fromkeys(ids)],
                                                       ConsistentRead=True)
    found: dict[str, dict[str, Any]] = {}
    for row in rows:
        at = parse_iso(row.get(ERASED_AT))
        if isinstance(row.get(FEEDBACK_ID), str) and at is not None and now - at <= ERASED_LIFETIME:
            found[str(row[FEEDBACK_ID])] = dict(row)
    return found

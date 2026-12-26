"""voc-retention: which reviews a memory written before 8.00.00 cites, from what it was learned from (W7b item 6;
docs/memory.md "Erasure").

Since 8.00.00 the memory extractor indexes every memory it writes or reinforces by the reviews the text it read cites
(memory/extractor/handler.py). A memory written before has no index rows and no ``citations_indexed`` mark; the
``review_citations`` phase (review_backfill.py) finds each by Query of its scope's status index and reads what it was
learned from, its ``sources`` (shared/memory_store.py: ``{type, ref, at}``, the newest ``MAX_SOURCES_KEPT``):

- ``session``: the assistant session ``ref`` of its owner, in the memory's own scope: a personal memory's owner is its
  partition's (``MEM#user#{sub}``), a company memory's is the session's extraction cursor's ``owner_sub``
  (``MEMCURSOR`` / ``SESSION#{ref}``); the session's fields as shared/review_copies.py reads them. A project chat's
  ``session`` ref names no stored session: nothing read;
- ``agent_run``: the run's journal summaries (voc-agents ``RUN#{ref}``, the deployment's: no workspace run is
  learned from), the text the extractor read;
- ``import``: a document its importer uploaded, which is theirs, not the lake's: nothing read.

The reviews they cite (shared/review_quotes.py ``cited_ids``) are the memory's. A source the worker cannot read (gone,
trimmed) cites nothing it can know.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.conversations import CONVERSATION_SK_PREFIX, conversation_partition
from shared.ingest_tables import table_view
from shared.memory_store import PERSONAL_PK_PREFIX, cursor_key
from shared.project_walk import query_page
from shared.review_copies import CONVERSATION_FIELDS
from shared.review_quotes import cited_ids
from shared.ws_repo import WorkspaceScope

#: A run's journal partition (agents/store.py): its events carry the ``summary`` the extractor read.
RUN_PK_PREFIX: Final = 'RUN#'
# (Not ``#p``: the layer's key condition names the partition so, shared/ws_repo.py ``partition_query``.)
_JOURNAL: Final = {'ProjectionExpression': '#rk, #rs, #k, #m', 'ConsistentRead': True,
                   'ExpressionAttributeNames': {'#rk': 'pk', '#rs': 'sk', '#k': 'kind', '#m': 'summary'}}
_FIELDS: Final = {f'#c{n}': name for n, name in enumerate(CONVERSATION_FIELDS)}


def _owner(memory: Any, row: Mapping[str, Any], ref: str, scope: WorkspaceScope | None) -> str | None:
    """Whose session ``ref`` is: a personal memory's own owner, else its extraction cursor's."""
    personal = ('' if scope is None else scope.prefix) + PERSONAL_PK_PREFIX
    pk = str(row.get('pk') or '')
    if pk.startswith(personal):
        return pk[len(personal):] or None
    cursor = table_view(scope, memory).get_item(cursor_key(ref, workspace=scope), ConsistentRead=True,
                                                ProjectionExpression='#o', ExpressionAttributeNames={'#o': 'owner_sub'})
    owner = (cursor.get('Item') or {}).get('owner_sub')
    return owner if isinstance(owner, str) and owner else None


def _session_ids(tables: Mapping[str, Any], row: Mapping[str, Any], ref: str, scope: WorkspaceScope | None) -> list[str]:
    conversations = tables.get('conversations')
    owner = _owner(tables['memory'], row, ref, scope) if conversations is not None else None
    if owner is None:
        return []
    key = {'pk': conversation_partition(owner, scope), 'sk': f'{CONVERSATION_SK_PREFIX}{ref}'}
    item = table_view(scope, conversations).get_item(key, ConsistentRead=True, ProjectionExpression=', '.join(_FIELDS),
                                                     ExpressionAttributeNames=dict(_FIELDS)).get('Item')
    return cited_ids([item.get(name) for name in CONVERSATION_FIELDS]) if isinstance(item, Mapping) else []


def _run_ids(tables: Mapping[str, Any], ref: str, scope: WorkspaceScope | None) -> list[str]:
    agents = tables.get('agents')
    if agents is None or scope is not None:
        return []
    found: list[str] = []
    start: dict[str, Any] | None = None
    while True:
        rows, start = query_page(table_view(None, agents), f'{RUN_PK_PREFIX}{ref}', start, **_JOURNAL)
        found.extend(cited_ids([row.get('summary') for row in rows]))
        if start is None:
            return list(dict.fromkeys(found))


def memory_cited_ids(tables: Mapping[str, Any], row: Mapping[str, Any], scope: WorkspaceScope | None) -> list[str]:
    """The reviews the memory ``row`` (with its ``sources``) was learned from cite (the module docstring)."""
    sources = row.get('sources')
    found: list[str] = []
    for source in sources if isinstance(sources, list) else []:
        ref = source.get('ref') if isinstance(source, Mapping) else None
        if not isinstance(ref, str) or not ref:
            continue
        if source.get('type') == 'session':
            found.extend(_session_ids(tables, row, ref, scope))
        elif source.get('type') == 'agent_run':
            found.extend(_run_ids(tables, ref, scope))
    return list(dict.fromkeys(found))

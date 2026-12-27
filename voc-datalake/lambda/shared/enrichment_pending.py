"""Feedback stored unenriched when Bedrock is out (8.00.00, G177; TENETS.md tenet 1, D1).

A review whose enrichment meets an outage (Bedrock throttled or unavailable, a model not ready, a read timeout, the
model check's ``NoModelAvailable``) is retried by SQS as before. On its LAST receive (``ApproximateReceiveCount`` at
the queue's ``maxReceiveCount``, ``MAX_RECEIVE_COUNT`` on the processor) it is stored instead of going to the DLQ:
through the processor's normal write path (the source policy and its PII handling applied), with
``enrichment: 'pending'`` and no category, sentiment, urgency or persona, so it counts in no category, sentiment or
persona aggregate (lambda/aggregator/handler.py ``counter_dimensions``) while its day's total still counts it.

Each pending item has one row in voc-aggregates, ``ENRICH_PENDING`` (a workspace's ``WS#{ws}#ENRICH_PENDING``, built
with the workspace key builders, shared/ws_repo.py) / ``FEEDBACK#{feedback_id}``, holding the item's key, its source
and the outage's cause: what the re-enrich pass reads. No ``ttl``: the row goes when the item is enriched.

The row is deleted by the re-enrich pass (jobs/category_reprocess/pending.py) once the item is enriched or gone, by
voc-retention with the item it deletes (jobs/retention/copies.py), and by a workspace's hard delete with the
workspace's partition (jobs/workspace_delete/sweeps.py, family ``enrichment_pending``). A workspace's export leaves
the registry out (operational: jobs/workspace_export/entities.py ``NOT_EXPORTED`` ``enrichment_pending``); the
pending reviews themselves are exported with the feedback.

Light on purpose (the aggregator imports it): which errors are an outage, and the last receive, are
shared/enrichment_outage.py's, the processor's alone.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.ws_repo import WorkspaceScope

#: The item attribute that marks it, and its one value.
ENRICHMENT_FIELD: Final = 'enrichment'
PENDING: Final = 'pending'
#: The registry's partition in voc-aggregates (a workspace's: ``WS#{ws}#ENRICH_PENDING``).
REGISTRY_PARTITION: Final = 'ENRICH_PENDING'
#: A registry row's sort key: ``FEEDBACK#{feedback_id}`` (the item's own key is on the row, ``item_pk`` / ``item_sk``).
REGISTRY_SORT_PREFIX: Final = 'FEEDBACK#'
#: The re-enrich pass's lease, in the deployment's partition (jobs/category_reprocess/pending_lease.py): no registry row.
LEASE_SK: Final = 'LEASE'

THROTTLED: Final = 'ThrottlingException'
UNAVAILABLE: Final = 'ServiceUnavailableException'
NOT_READY: Final = 'ModelNotReadyException'
READ_TIMEOUT: Final = 'ReadTimeout'
NO_MODEL_AVAILABLE: Final = 'NoModelAvailable'
#: The Bedrock error codes that are an outage (any other failed call is stored with the fallback values, as before).
OUTAGE_CODES: Final = frozenset({THROTTLED, UNAVAILABLE, NOT_READY})
#: Every cause a pending item may name.
CAUSES: Final = frozenset({*OUTAGE_CODES, READ_TIMEOUT, NO_MODEL_AVAILABLE})

#: The attributes the enrichment decides: a pending item holds none of them.
UNENRICHED_FIELDS: Final = (
    'original_language', 'normalized_text', 'category', 'subcategory', 'journey_stage', 'sentiment_label',
    'sentiment_score', 'urgency', 'impact_area', 'problem_summary', 'problem_root_cause_hypothesis',
    'direct_customer_quote', 'persona_name', 'persona_type', 'persona_attributes',
)


def is_pending(item: Mapping[str, Any]) -> bool:
    """Whether a stored feedback item waits for its enrichment."""
    return item.get(ENRICHMENT_FIELD) == PENDING


def registry_partition(scope: WorkspaceScope | None) -> str:
    """``ENRICH_PENDING``, or the workspace's ``WS#{ws}#ENRICH_PENDING``."""
    return REGISTRY_PARTITION if scope is None else scope.key(REGISTRY_PARTITION)


def registry_key(scope: WorkspaceScope | None, feedback_id: str) -> dict[str, str]:
    """The registry row's key of one pending item."""
    if not feedback_id:
        raise ValueError('a pending item needs its feedback id')
    return {'pk': registry_partition(scope), 'sk': f'{REGISTRY_SORT_PREFIX}{feedback_id}'}


def registry_row(scope: WorkspaceScope | None, item: Mapping[str, Any], cause: str, at: str) -> dict[str, Any]:
    """The registry row of the pending ``item`` (stored as written: its key, source and date), ``cause`` its
    outage. Holds no customer text."""
    return {
        **registry_key(scope, str(item.get('feedback_id') or '')),
        'item_pk': item['pk'],
        'item_sk': item['sk'],
        'feedback_id': item['feedback_id'],
        'source_platform': item.get('source_platform', 'unknown'),
        'date': item.get('date'),
        'cause': cause if cause in CAUSES else 'unknown',
        'pending_at': at,
    }


#: A registry partition's rows, never the lease: the sort condition of every Query of them (``registry_query``).
REGISTRY_ROWS_CONDITION: Final = 'begins_with(#sk, :prefix)'


def registry_query(start: Mapping[str, Any] | None = None, **options: Any) -> dict[str, Any]:
    """The keyword arguments of a Query of a registry partition's rows (``WorkspaceTable.query`` /
    ``DeploymentTable.query``, with ``'pk'`` and ``registry_partition``): its sort condition's names and values,
    ``options`` (``Limit``, ``Select``…), and ``start`` as the page's ``ExclusiveStartKey``."""
    query: dict[str, Any] = {'sort_condition': REGISTRY_ROWS_CONDITION, 'ExpressionAttributeNames': {'#sk': 'sk'},
                             'ExpressionAttributeValues': {':prefix': REGISTRY_SORT_PREFIX}, **options}
    if start:
        query['ExclusiveStartKey'] = dict(start)
    return query


def delete_registry_row(view: Any, scope: WorkspaceScope | None, feedback_id: str) -> None:
    """Delete one pending item's registry row through ``view`` (voc-aggregates in ``scope``: shared/ingest_tables.py
    ``table_view``): the re-enrich pass once the item is enriched or gone, voc-retention once it deleted the item.
    Absent already: nothing happens."""
    view.delete_item(registry_key(scope, feedback_id))


def pending_cause(item: Mapping[str, Any]) -> str:
    """The outage a pending item records (its ``llm_metadata.error``)."""
    metadata = item.get('llm_metadata')
    cause = metadata.get('error') if isinstance(metadata, Mapping) else None
    return cause if isinstance(cause, str) and cause in CAUSES else 'unknown'

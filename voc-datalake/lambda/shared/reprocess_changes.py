"""What a category reprocess changed, item by item: its old/new comparison (8.00.00, G135; docs/categories.md
"What a reprocess changed"; read by ``GET /settings/categories/reprocess/{job_id}/changes``).

The worker (jobs/category_reprocess/handler.py) records each review it rewrites, after the update landed: its id, its
source and, per changed field, the value before and after. Bounded: the first ``MAX_ITEMS`` reviews a job rewrites
are listed (every one is counted, ``total``), each value cut to ``MAX_VALUE_CHARS``, and the listing stops once its
entries would pass ``MAX_ENTRIES_BYTES`` (well under DynamoDB's 400 KB item limit, whatever the labels' lengths).

No customer text is copied: a field whose value is a review's words (its translated text, summary, quote, root cause,
a persona's name) is listed as changed with no values (``values_kept: false``); only the labels a reprocess derives
(category, subcategory, sentiment, urgency, persona archetype, language, the usefulness band, the dimensions) are
kept before and after. So the comparison holds nothing an erasure would have to find, beyond the review's id, which
its tombstone keeps too (TENETS.md D5). Bookkeeping attributes (index keys, stamps, provenance, the model's metadata)
are not compared.

Stored with the job, in its own row of the job's partition: ``JOB#category_reprocess`` (or the workspace's
``WS#{ws}#JOB#category_reprocess``) / ``CHANGES#{job_id}``, written whole by UpdateItem at each checkpoint and at the
end (the worker's grant on voc-aggregates is UpdateItem), swept with the partition by a workspace's delete.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Final

from shared import reprocess_jobs as jobs
from shared.dynamo_values import as_count, plain
from shared.ingest_tables import table_view
from shared.timestamps import now_iso
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

CHANGES_PREFIX: Final = 'CHANGES#'
MAX_ITEMS: Final = 200
MAX_VALUE_CHARS: Final = 120
#: A dimensions map's entries kept per value (the configured dimensions are few).
MAX_MAP_ENTRIES: Final = 20
#: (8.00.00 review) The listed entries' size, as JSON, at most: 200 entries of long labels and two full dimensions maps
#: could pass the 400 KB item limit, and the checkpoint's UpdateItem would then stop the job.
MAX_ENTRIES_BYTES: Final = 300_000
#: The labels kept before and after.
VALUE_FIELDS: Final = frozenset({
    'category', 'subcategory', 'sentiment_label', 'sentiment_score', 'urgency', 'persona_type', 'original_language',
    'language', 'usefulness', 'feedback_type', 'impact_area', 'dimensions', 'dimension_sources',
})
#: Written beside a change and never compared: index keys, stamps, provenance, the model's own metadata.
BOOKKEEPING_FIELDS: Final = frozenset({
    'gsi2pk', 'gsi3pk', 'llm_metadata', 'category_source', 'category_reprocessed_at', 'dimensions_reprocessed_at',
    'updated_at', 'updated_by', 'change_reason', 'provenance', 'pipeline_version', 'enrichment_mode',
})


def changes_key(job_id: str, scope: WorkspaceScope | None = None) -> dict[str, str]:
    """The job's comparison row, beside the job in its partition."""
    return {'pk': jobs.job_partition(scope), 'sk': f'{CHANGES_PREFIX}{job_id}'}


def _bounded(value: object) -> object:
    """A label as kept: text cut to ``MAX_VALUE_CHARS``, a map to ``MAX_MAP_ENTRIES`` entries of bounded values, a
    float as the Decimal DynamoDB stores."""
    if isinstance(value, str):
        return value[:MAX_VALUE_CHARS]
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, Mapping):
        entries = sorted(value.items(), key=lambda entry: str(entry[0]))[:MAX_MAP_ENTRIES]
        return {str(key)[:MAX_VALUE_CHARS]: _bounded(inner) for key, inner in entries}
    return value


def item_change(before: Mapping[str, Any], changed: Mapping[str, Any]) -> dict[str, Any] | None:
    """One review's comparison: each field of ``changed`` whose value differs from ``before``; None when none does."""
    fields = []
    for name in sorted(changed):
        if name in BOOKKEEPING_FIELDS or before.get(name) == changed[name]:
            continue
        if name in VALUE_FIELDS:
            fields.append({'field': name, 'values_kept': True, 'before': _bounded(before.get(name)),
                           'after': _bounded(changed[name])})
        else:
            fields.append({'field': name, 'values_kept': False})
    if not fields:
        return None
    return {'feedback_id': str(before.get('feedback_id') or ''), 'source_platform': str(before.get('source_platform')
            or ''), 'fields': fields}


def entry_bytes(entry: Mapping[str, Any]) -> int:
    """An entry's size as compact JSON (a Decimal as its text): close to, and above, what DynamoDB counts for it."""
    return len(json.dumps(plain(entry), default=str, separators=(',', ':')).encode())


@dataclass
class ChangeLog:
    """One invocation's view of a job's comparison: what is stored, plus what it recorded since."""

    job_id: str
    scope: WorkspaceScope | None = None
    entries: list[dict[str, Any]] = field(default_factory=list)
    total: int = 0
    dirty: bool = False
    #: The listed entries' size as JSON (``entry_bytes``), against ``MAX_ENTRIES_BYTES``.
    size: int = field(init=False, default=0)

    def __post_init__(self) -> None:
        self.size = sum(entry_bytes(entry) for entry in self.entries)

    def add(self, before: Mapping[str, Any], changed: Mapping[str, Any]) -> None:
        entry = item_change(before, changed)
        if entry is None:
            return
        self.total += 1
        self.dirty = True
        if len(self.entries) >= MAX_ITEMS:
            return
        grown = self.size + entry_bytes(entry)
        if grown <= MAX_ENTRIES_BYTES:
            self.entries.append(entry)
            self.size = grown

    def flush(self, table: Any) -> None:
        """Write the row whole when anything was recorded since the last flush."""
        if not self.dirty:
            return
        values: dict[str, Any] = {':entries': self.entries, ':total': self.total, ':limit': MAX_ITEMS,
                                  ':job': self.job_id, ':at': now_iso()}
        names = {'#entries': 'entries', '#total': 'total', '#limit': 'kept_limit', '#job': 'job_id', '#at': 'updated_at'}
        sets = '#entries = :entries, #total = :total, #limit = :limit, #job = :job, #at = :at'
        if self.scope is not None:
            names['#ws'] = WORKSPACE_FIELD
            values[':ws'] = self.scope.ws
            sets += ', #ws = :ws'
        table_view(self.scope, table).update_item(changes_key(self.job_id, self.scope), UpdateExpression=f'SET {sets}',
                                                  ExpressionAttributeNames=names, ExpressionAttributeValues=values)
        self.dirty = False


def load(table: Any, job_id: str, scope: WorkspaceScope | None = None) -> ChangeLog:
    """The job's comparison as stored (a hand-over's next invocation goes on from it); empty for a new job."""
    row = table_view(scope, table).get_item(changes_key(job_id, scope), ConsistentRead=True).get('Item') or {}
    stored = row.get('entries')
    entries = [entry for entry in stored if isinstance(entry, dict)] if isinstance(stored, list) else []
    return ChangeLog(job_id, scope, entries, as_count(row.get('total')) or len(entries))


def changes_view(table: Any, job_id: str, scope: WorkspaceScope | None = None) -> dict[str, Any]:
    """What the route answers: the listed reviews, how many changed in all, and the listing's limit."""
    log = load(table, job_id, scope)
    return {'job_id': job_id, 'items': plain(log.entries), 'total': log.total, 'kept_limit': MAX_ITEMS,
            'truncated': log.total > len(log.entries)}

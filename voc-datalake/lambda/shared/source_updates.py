"""
In-place refresh of an issue-tracker item that is already stored (today: github_issues).

An issue is a living record: labels, state, milestone, reactions and even its text
change after the first ingest, and the plugin re-sends it whenever GitHub's
``updated_at`` moves (the poller lists by ``since=``, the webhook pushes
``labeled`` / ``closed`` / ``edited`` …). Every other source sends an item once,
so "already stored" means "duplicate" for them and only for them.

A record is UPDATE-CAPABLE only when its source's plugin declares the capability
(``"capabilities": {"updatesItems": true}`` in its ``manifest.json``, rendered into
the processor's ``UPDATE_CAPABLE_SOURCES`` env at synth; TENETS.md tenet 5) AND it carries
``issue_attributes``. ``issue_attributes`` alone is not enough: any other producer
(manual import, a feedback form, another plugin) that happens to send the key is
a normal new item / duplicate skip, never an in-place overwrite. For those:

* ``update_decision`` orders the incoming copy against the stored one by
  ``issue_attributes.updated_at``: older is ``stale`` (out-of-order delivery), the
  same stamp with the same content is ``unchanged``, a newer stamp — or the same
  stamp with different content, or no stored stamp with different content — is
  ``apply``. An incoming copy with no stamp cannot be ordered and changes nothing.
* ``attributes_update`` refreshes ``issue_attributes`` alone; ``reenrichment_update``
  also replaces the text and the enriched fields when the text changed. Both are
  conditional ``update_item`` kwargs: the item must exist and its
  ``issue_attributes`` must still be what was read (a concurrent refresh makes the
  second one fail and retry), so nothing is ever created or deleted here.
* A person's corrections win: a ``category_source == 'manual'`` category (and its
  subcategory and by-category index) is never moved, and dimensions go through
  ``reinfer_dimensions``, which keeps every manual / source / profile value.
  ``tags`` are never touched (a person may have edited them).

Each refresh stamps ``updated_by`` (the system actor), ``updated_at`` and ``change_reason``
``'source_update'``; a re-enrichment also writes the provenance fields (``enrichment_mode``
``'source_update'``, ``shared/silver_provenance.py``). The processor keeps the item as it was
(``keep_silver_version``) before the update, and makes no update without that version (8.00.00).

The keys and the date index stay: ``pk``/``sk``, ``gsi1*`` and ``date`` are the
item's first ingest, so the aggregator re-buckets a MODIFY on the same day. Only
``gsi2pk`` (category), ``gsi2sk``'s sentiment half and ``gsi3pk`` (urgency) follow
a re-enrichment.
"""
import hashlib
import json
import os
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from functools import cache
from typing import Any, Final

from shared.categorization import Enrichment
from shared.csv_datasets import is_csv_replace
from shared.feedback_category import CATEGORY_SOURCE_MANUAL
from shared.feedback_partitions import category_partition, urgency_partition
from shared.silver_provenance import REASON_SOURCE_UPDATE, SYSTEM_ACTOR, change_stamp, provenance
from shared.source_profiles import PII_SUMMARY_ONLY
from shared.usefulness import USEFULNESS_FIELD, item_usefulness
from shared.ws_repo import WorkspaceScope

UPDATE_APPLY = 'apply'
UPDATE_STALE = 'stale'
UPDATE_UNCHANGED = 'unchanged'

#: Hex characters of the content fingerprint appended to an update-capable
#: record's idempotency key (Powertools hashes the whole key again before storing it).
FINGERPRINT_LENGTH = 16
ISSUE_ATTRIBUTES = 'issue_attributes'
#: The most members ``ItemUpdate.add_to_set`` lets a string set hold (follow-up d: an item's ``also_in_files``, the
#: whole files it was also in). Each member is an S3 URI of at most about 1 KiB, so a full set stays far under
#: DynamoDB's 400 KB item limit, and one item's links can never fill an erasure's review list (200 keys).
MAX_SET_MEMBERS: Final = 20


#: The processor env var naming the update-capable sources, a JSON array the CDK renders from the
#: plugins whose ``manifest.json`` declares ``capabilities.updatesItems`` (UPDATE_CAPABLE_SOURCES_ENV,
#: lib/stacks/processing-stack-consolidated.ts). Unset or malformed = no source is update-capable
#: (fails closed: every resend is a duplicate, never an in-place overwrite).
UPDATE_CAPABLE_SOURCES_ENV = 'UPDATE_CAPABLE_SOURCES'


def update_capable_sources() -> frozenset[str]:
    """The source ids the deployment's manifests declare ``updatesItems`` for (read per call: tests set it)."""
    return _parsed_sources(os.environ.get(UPDATE_CAPABLE_SOURCES_ENV) or '[]')


@cache
def _parsed_sources(raw: str) -> frozenset[str]:
    try:
        parsed = json.loads(raw)
    except ValueError:
        return frozenset()
    if not isinstance(parsed, list):
        return frozenset()
    return frozenset(source for source in parsed if isinstance(source, str) and source)


def is_update_capable(raw_record: Mapping[str, Any]) -> bool:
    """True for a record its source may legitimately send again with newer content (an issue)."""
    return (raw_record.get('source_platform') in update_capable_sources()
            and isinstance(raw_record.get(ISSUE_ATTRIBUTES), Mapping))


def content_fingerprint(raw_record: Mapping[str, Any]) -> str:
    """A stable digest of what an update can change: the attributes and the text."""
    payload = json.dumps(
        {'attributes': raw_record.get(ISSUE_ATTRIBUTES), 'text': raw_record.get('text', '')},
        sort_keys=True, default=str,
    )
    return hashlib.sha256(payload.encode()).hexdigest()[:FINGERPRINT_LENGTH]


def idempotency_key_for(raw_record: Mapping[str, Any]) -> str:
    """``<source>:<id>``, plus the content fingerprint for update-capable records and CSV corrections.

    So an identical resend of an issue is still answered by the idempotency store,
    while a genuinely changed copy of it gets a key of its own and is processed.
    """
    base = f"{raw_record.get('source_platform', 'unknown')}:{raw_record.get('id', 'unknown')}"
    if is_csv_replace(raw_record):
        # A confirmed CSV correction (shared/csv_datasets.py): the row's first import holds
        # the bare key, so the correction is keyed by its content digest too.
        return f"{base}:csv:{raw_record['csv_content_hash']}"
    return f"{base}:{content_fingerprint(raw_record)}" if is_update_capable(raw_record) else base


def _stamp(attributes: object) -> datetime | None:
    value = attributes.get('updated_at') if isinstance(attributes, Mapping) else None
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def text_changed(stored: Mapping[str, Any], raw_record: Mapping[str, Any], pii_policy: str) -> bool:
    """Whether the incoming text differs from the stored ``original_text``.

    A summary-only source stores no text to compare with (``original_text`` is the
    model's summary), so its items are never re-enriched by an update.
    """
    if PII_SUMMARY_ONLY in (pii_policy, stored.get('pii_policy')):
        return False
    return stored.get('original_text') != raw_record.get('text', '')


def _content_differs(stored: Mapping[str, Any], raw_record: Mapping[str, Any], pii_policy: str) -> bool:
    # DynamoDB hands numbers back as Decimal; Decimal(3) == 3, so plain equality holds.
    return stored.get(ISSUE_ATTRIBUTES) != raw_record.get(ISSUE_ATTRIBUTES) \
        or text_changed(stored, raw_record, pii_policy)


def update_decision(stored: Mapping[str, Any], raw_record: Mapping[str, Any], pii_policy: str) -> str:
    """``apply`` / ``stale`` / ``unchanged`` for an incoming copy of a stored item."""
    incoming = _stamp(raw_record.get(ISSUE_ATTRIBUTES))
    if incoming is None:
        return UPDATE_UNCHANGED
    current = _stamp(stored.get(ISSUE_ATTRIBUTES))
    if current is not None and incoming < current:
        return UPDATE_STALE
    if current is not None and incoming > current:
        return UPDATE_APPLY
    return UPDATE_APPLY if _content_differs(stored, raw_record, pii_policy) else UPDATE_UNCHANGED


# ============================================
# update_item kwargs
# ============================================

class ItemUpdate:
    """Accumulates one ``update_item`` call's expression, names, values and conditions."""

    def __init__(self, stored: Mapping[str, Any]):
        self.key = {'pk': stored['pk'], 'sk': stored['sk']}
        self.names: dict[str, str] = {'#pk': 'pk'}
        self.values: dict[str, Any] = {}
        self.sets: list[str] = []
        self.removes: list[str] = []
        self.adds: list[str] = []
        self.conditions: list[str] = ['attribute_exists(#pk)']

    def assign(self, fields: Mapping[str, Any]) -> None:
        """SET each field; a None value REMOVEs it (the processor never stores nulls)."""
        for field, value in fields.items():
            alias = f'#f{len(self.names)}'
            self.names[alias] = field
            if value is None:
                self.removes.append(alias)
                continue
            placeholder = f':f{len(self.values)}'
            self.values[placeholder] = value
            self.sets.append(f'{alias} = {placeholder}')

    def add_to_set(self, field: str, values: Iterable[str]) -> None:
        """ADD ``values`` to the string set ``field`` (follow-up d), the update held by its condition to a set of
        at most ``MAX_SET_MEMBERS`` members afterwards (counting each value as new: a value already there only makes the bound
        tighter): an update that could pass the cap fails its condition, as a concurrent one's would. Nothing for no
        (non-empty) values."""
        members = {value for value in values if value}
        if not members:
            return
        alias = f'#a{len(self.names)}'
        self.names[alias] = field
        placeholder, bound = f':a{len(self.values)}', f':b{len(self.values)}'
        self.values[placeholder] = members
        self.values[bound] = MAX_SET_MEMBERS - len(members) + 1
        self.adds.append(f'{alias} {placeholder}')
        self.conditions.append(f'(attribute_not_exists({alias}) OR size({alias}) < {bound})')

    def require_unchanged(self, stored: Mapping[str, Any], field: str) -> None:
        """The update only lands if ``field`` is still what was read (absent stays absent)."""
        if field in stored:
            self.require_equal(field, stored[field])
            return
        alias = f'#g{len(self.names)}'
        self.names[alias] = field
        self.conditions.append(f'attribute_not_exists({alias})')

    def require_equal(self, field: str, value: Any) -> None:
        """The update only lands if ``field`` is stored and equal to ``value`` (absent fails)."""
        alias = f'#g{len(self.names)}'
        self.names[alias] = field
        placeholder = f':g{len(self.values)}'
        self.values[placeholder] = value
        self.conditions.append(f'{alias} = {placeholder}')

    def require_not_manual_category(self) -> None:
        self.names['#category_source'] = 'category_source'
        self.values[':manual'] = CATEGORY_SOURCE_MANUAL
        self.conditions.append('(attribute_not_exists(#category_source) OR #category_source <> :manual)')

    def kwargs(self) -> dict:
        clauses = [f'SET {", ".join(self.sets)}'] if self.sets else []
        if self.removes:
            clauses.append(f"REMOVE {', '.join(self.removes)}")
        if self.adds:
            clauses.append(f"ADD {', '.join(self.adds)}")
        expression = ' '.join(clauses)
        return {
            'Key': self.key,
            'UpdateExpression': expression,
            'ConditionExpression': ' AND '.join(self.conditions),
            'ExpressionAttributeNames': self.names,
            'ExpressionAttributeValues': self.values,
        }


def attributes_update(stored: Mapping[str, Any], raw_record: Mapping[str, Any], now_iso: str) -> dict:
    """Refresh ``issue_attributes`` only (labels, state, milestone, reactions, …)."""
    update = ItemUpdate(stored)
    update.assign({ISSUE_ATTRIBUTES: raw_record[ISSUE_ATTRIBUTES], 'source_refreshed_at': now_iso,
                   **change_stamp(SYSTEM_ACTOR, REASON_SOURCE_UPDATE, now_iso)})
    update.require_unchanged(stored, ISSUE_ATTRIBUTES)
    return update.kwargs()


def keeps_stored_category(stored: Mapping[str, Any], enrichment: Enrichment) -> bool:
    """A person's correction, or a model answer outside the configured categories, keeps the stored one."""
    return stored.get('category_source') == CATEGORY_SOURCE_MANUAL or not enrichment.category_valid


def _sentiment_index_key(stored: Mapping[str, Any], score: object) -> str:
    """``gsi2sk`` with the new score and the item's original timestamp half."""
    previous = stored.get('gsi2sk')
    if isinstance(previous, str) and '#' in previous:
        return f"{score}#{previous.partition('#')[2]}"
    return f"{score}#{stored.get('processed_at', '')}"


def reenriched_fields(
    stored: Mapping[str, Any], raw_record: Mapping[str, Any], enrichment: Enrichment,
    dimensions: tuple[dict, dict], scope: WorkspaceScope | None = None,
) -> dict:
    """The stored fields a re-enrichment replaces (None = REMOVE); the index partitions in ``scope``'s workspace
    for an item of one (shared/feedback_partitions.py)."""
    enriched = dict(enrichment.attributes)
    keep_category = keeps_stored_category(stored, enrichment)
    if keep_category:
        enriched.pop('category', None)
        enriched.pop('subcategory', None)
    resolved, sources = dimensions
    fields = {
        'original_text': raw_record.get('text', ''),
        'title': raw_record.get('title'),
        **enriched,
        # How the new enrichment was made (TENETS.md D2, shared/silver_provenance.py).
        **provenance('source_update', llm_metadata=enrichment.llm_result.get('metadata', {})),
        'dimensions': resolved or None,
        'dimension_sources': sources or None,
        'gsi2sk': _sentiment_index_key(stored, enriched['sentiment_score']),
        'gsi3pk': urgency_partition(scope, enriched['urgency']),
    }
    if not keep_category:
        fields['gsi2pk'] = category_partition(scope, enriched['category'])
    # The text changed, so its usefulness band may have (the aggregator re-buckets the MODIFY).
    # Rated from the fields being written, like the processor rates the item it builds: never the
    # stored item, whose translation or summary may belong to the old text.
    fields[USEFULNESS_FIELD] = item_usefulness(fields)
    return fields


def reenrichment_update(
    stored: Mapping[str, Any], raw_record: Mapping[str, Any], enrichment: Enrichment,
    dimensions: tuple[dict, dict], now_iso: str, scope: WorkspaceScope | None = None,
) -> dict:
    """Refresh ``issue_attributes``, the text and the enriched fields after a text edit (an item of the workspace
    ``scope``: its index partitions there).

    Besides the attributes guard, the update is conditional on the dimensions being
    what was read and — when the category is being moved — on nobody having
    corrected it by hand meanwhile: a correction landing mid-flight fails this
    update, the record is retried, and the retry keeps the correction.
    """
    update = ItemUpdate(stored)
    update.assign({
        ISSUE_ATTRIBUTES: raw_record[ISSUE_ATTRIBUTES],
        'source_refreshed_at': now_iso,
        **reenriched_fields(stored, raw_record, enrichment, dimensions, scope),
        **change_stamp(SYSTEM_ACTOR, REASON_SOURCE_UPDATE, now_iso),
    })
    update.require_unchanged(stored, ISSUE_ATTRIBUTES)
    update.require_unchanged(stored, 'dimensions')
    if not keeps_stored_category(stored, enrichment):
        update.require_not_manual_category()
    return update.kwargs()

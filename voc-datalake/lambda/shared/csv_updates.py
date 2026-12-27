"""In-place update of a stored CSV row the uploader confirmed as corrected (issue #411).

A ``csv_replace`` record (``shared.csv_datasets.is_csv_replace``) names an item stored by an
earlier upload of the same dataset. The processor updates that item instead of skipping it
as a duplicate, so a corrected spreadsheet amends its rows rather than doubling them.

* The decision is the content digest: the stored ``csv_content_hash`` equal to the incoming
  one is ``unchanged`` (a redelivery, or a second confirm of the same file) and writes nothing.
* The row's own fields are replaced: rating, author, title, link, review date, channel,
  metadata, the lookup id, the digest. The text and every enriched field are replaced only
  when the text changed (``reenriched`` from the processor, enriched exactly like a new row).
* What a person did in the app wins, as for an issue refresh (``shared.source_updates``):
  a manual category is never moved, locked dimensions are kept, ``tags`` are never touched,
  and dimension / tag COLUMNS of the file are not applied to a stored row.
* The keys and the import date stay (``pk``/``sk``, ``gsi1*``, ``date``), so the aggregator
  rebuckets the stream's MODIFY on the item's own day (category, sentiment, urgency, channel);
  ``gsi5pk`` follows the corrected channel (in the item's workspace for an item of one).
* Conditional on the stored ``csv_dataset`` being the record's (a replace never touches an item
  another dataset, or no dataset, stored), on the digest still being what was read (and, when
  re-enriched, on the dimensions and on nobody having corrected the category meanwhile): a
  failed condition fails the update and SQS retries it against the new state. Nothing is
  created or deleted.
* A failed model call (``enrichment_failed``) writes the row's own fields only and keeps the
  stored text, enrichment and digest, as an issue refresh keeps them.
* Stamped ``updated_by`` (the system actor: the queue applies the correction the uploader
  confirmed, and the import run records who that was), ``updated_at``, ``change_reason``
  ``'csv_correction'``; the processor keeps the item as it was before the update (``keep_silver_version``; none, no update).
* ``s3_raw_uri`` follows the newest archive and is never removed: the API writes the
  correction as a NEW object in the stored item's own folder (``shared/raw_versions.py``;
  the old version stays next to it, never overwritten), so retention still finds the
  folder and deletes every version with the item.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from shared.feedback_partitions import CHANNEL_INDEX_PARTITION, channel_partition
from shared.raw_file_links import keep_earlier_file
from shared.review_date_index import index_keys
from shared.silver_people import replaced_people_marker
from shared.silver_provenance import REASON_CSV_CORRECTION, SYSTEM_ACTOR, change_stamp
from shared.source_profiles import PII_ALLOW, PII_SUMMARY_ONLY
from shared.source_updates import UPDATE_APPLY, UPDATE_UNCHANGED, ItemUpdate, text_changed
from shared.ws_repo import WorkspaceScope

__all__ = ['csv_update', 'csv_update_decision', 'needs_reenrichment']

def csv_update_decision(stored: Mapping[str, Any], raw_record: Mapping[str, Any]) -> str:
    """``apply`` unless the stored digest already is the incoming one."""
    same = stored.get('csv_content_hash') == raw_record.get('csv_content_hash')
    return UPDATE_UNCHANGED if same else UPDATE_APPLY


def needs_reenrichment(stored: Mapping[str, Any], raw_record: Mapping[str, Any], pii_policy: str) -> bool:
    """Whether the text (and so the enrichment) is replaced.

    A summary-only item stores no text to compare with, so a changed digest re-enriches it.
    """
    if PII_SUMMARY_ONLY in (pii_policy, stored.get('pii_policy')):
        return True
    return text_changed(stored, raw_record, pii_policy)


def _row_fields(raw_record: Mapping[str, Any], pii_policy: str, now_iso: str,
                scope: WorkspaceScope | None = None) -> dict[str, Any]:
    """The stored fields a CSV row itself carries (None = REMOVE), under ``pii_policy``; the channel moves the item's
    ``gsi5pk`` with it (in ``scope``'s workspace for an item of one), so the channel index never keeps it under the
    old channel."""
    rating = raw_record.get('rating')
    channel = raw_record.get('source_channel') or 'unknown'
    fields: dict[str, Any] = {
        'csv_content_hash': raw_record['csv_content_hash'],
        'csv_dataset': raw_record['csv_dataset'],
        'csv_row_id': raw_record.get('csv_row_id'),
        'rating': Decimal(str(rating)) if rating is not None else None,
        'source_url': raw_record.get('url'),
        'source_created_at': raw_record.get('created_at'),
        'source_channel': channel,
        CHANNEL_INDEX_PARTITION: channel_partition(scope, channel),
        'pii_policy': None if pii_policy == PII_ALLOW else pii_policy,
        'source_refreshed_at': now_iso,
        **change_stamp(SYSTEM_ACTOR, REASON_CSV_CORRECTION, now_iso),
    }
    if raw_record.get('s3_raw_uri'):
        fields['s3_raw_uri'] = raw_record['s3_raw_uri']
    summary_only = pii_policy == PII_SUMMARY_ONLY
    fields['author'] = None if summary_only else raw_record.get('author') or None
    fields['title'] = None if summary_only else raw_record.get('title') or None
    fields['metadata'] = None if summary_only else raw_record.get('metadata') or None
    return fields


def _review_index_keys(stored: Mapping[str, Any], raw_record: Mapping[str, Any],
                       scope: WorkspaceScope | None) -> dict[str, str]:
    """``gsi6pk`` / ``gsi6sk`` for the row's new ``created_at`` on the stored item's processing day and id
    (shared/review_date_index.py); {} for a stored item without them, which the index never held."""
    feedback_id = stored.get('feedback_id')
    return index_keys(scope, source_created_at=raw_record.get('created_at'), processing_day=stored.get('date'),
                      processed_at=stored.get('processed_at'),
                      feedback_id=feedback_id if isinstance(feedback_id, str) else '')


def csv_update(
    stored: Mapping[str, Any], raw_record: Mapping[str, Any], pii_policy: str, now_iso: str,
    reenriched: Mapping[str, Any] | None = None, moves_category: bool = False,
    enrichment_failed: bool = False, scope: WorkspaceScope | None = None,
) -> dict:
    """``update_item`` kwargs for a confirmed CSV correction (``scope``: the item's workspace, None deployment-wide).

    ``reenriched`` are the text + enrichment fields when the text changed (they win over
    the row's own ``title``); ``moves_category`` guards the move against a manual correction.
    ``enrichment_failed`` (the text changed but the model call failed): only the row's own
    fields are written and the STORED digest is kept, so the stored text and enrichment stay
    as they were and the row still previews as changed (a later confirmed upload retries it).
    """
    update = ItemUpdate(stored)
    fields = _row_fields(raw_record, pii_policy, now_iso, scope)
    # (8.01.00, G95) A replaced author, address or CSV row id then lives only in the version kept before this change:
    # the item names the field, so an erasure of the old value reads that version (shared/silver_people.py).
    fields.update(replaced_people_marker(stored, fields))
    # The review's day moves with its date, so the review-date index never keeps it under the old day.
    fields.update(_review_index_keys(stored, raw_record, scope))
    if enrichment_failed:
        fields.pop('csv_content_hash')
    update.assign({**fields, **(reenriched or {})})
    update.require_unchanged(stored, 'csv_content_hash')
    # Only an item the same dataset stored: a replace that merely shares a key with a
    # non-CSV item (no csv_dataset) or another dataset's row fails the condition, writing nothing.
    update.require_equal('csv_dataset', raw_record['csv_dataset'])
    if reenriched is not None:
        update.require_unchanged(stored, 'dimensions')
        if moves_category:
            update.require_not_manual_category()
    # (Follow-up d) A correction from another upload file moves ``s3_raw_uri`` to it: the earlier file still holds
    # the row's older version, so it joins ``also_in_files`` in this same update, and an erasure lists it.
    keep_earlier_file(update, stored, fields.get('s3_raw_uri'), os.environ.get('RAW_DATA_BUCKET', ''))
    return update.kwargs()

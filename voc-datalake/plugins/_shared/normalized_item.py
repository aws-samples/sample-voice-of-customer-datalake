"""
The common raw-item schema every plugin hands to the processing queue.

``BaseIngestor.normalize_item`` and ``BaseWebhook.normalize_item`` build the
same core record and then add their own transport-specific fields (S3 raw
pointer vs. ``is_webhook``). The shared core lives here so the two cannot
drift apart.
"""


from shared.producer_labels import message_labels
from shared.timestamps import now_iso


def is_refresh_only(item: dict) -> bool:
    """An issue tracker's item that left its source's filter (8.00.00): it refreshes a stored copy, never stores one."""
    return bool(item.get("issue_attributes")) and item.get("refresh_only") is True


def inline_raw(item: dict, raw_content: str | None) -> dict:
    """What a producer would archive of ``item`` (``_shared/raw_archive.py``'s ``raw_content`` and ``raw_item``), sent
    inline as ``raw_data`` instead. A ``refresh_only`` item travels so (ingestion-plugins-04/-05): the processor
    archives it only once a stored item takes it (processor/handler.py ``_with_inline_archived``), so an issue that
    never matched the filter, or a maintainer's comment on one, is never kept in the raw lake."""
    return {"raw_content": raw_content, "raw_item": item}


def normalized_item_fields(
    item: dict, *, source_platform: str, default_channel: str, brand_name: str
) -> dict:
    """Return the core normalized fields shared by ingestors and webhooks.

    ``issue_attributes`` (issue-tracker sources, see ``schemas.IssueAttributes``)
    is carried only when the item has it, so every other source's message keeps
    exactly the shape it had.
    """
    issue_attributes = item.get("issue_attributes")
    return {
        "id": item.get("id", ""),
        "source_platform": source_platform,
        "source_channel": item.get("channel", default_channel),
        "url": item.get("url", ""),
        "text": item.get("text", ""),
        "rating": item.get("rating"),
        "created_at": item.get(
            "created_at", now_iso()
        ),
        "ingested_at": now_iso(),
        "brand_name": brand_name,
        "brand_handles_matched": item.get("brand_handles_matched", []),
        **({"issue_attributes": issue_attributes} if issue_attributes else {}),
        # (8.00.00: an issue that left its source's filter refreshes its stored copy, never stores a new one)
        **({"refresh_only": True} if is_refresh_only(item) else {}),
        **_optional_fields(item),
    }


# Optional producer fields carried only when the item has them (string values
# bounded to the queue schema's limits), so a source that sets none keeps
# exactly the message shape it had.
_OPTIONAL_TEXT_LIMITS = {"author": 256, "title": 500}


def _optional_fields(item: dict) -> dict:
    out: dict = {}
    for key, limit in _OPTIONAL_TEXT_LIMITS.items():
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            out[key] = value.strip()[:limit]
    # The Radar brand the source's config names (shared.radar_brands.radar_stamp), carried
    # unaltered: a malformed one must fail the queue schema, never be dropped into our feedback.
    radar = item.get("radar_brand_key")
    if radar:
        out["radar_brand_key"] = radar
    # The other ids the same item is known by (a Web Reviews review), checked by the processor's duplicate check;
    # carried unaltered, so a malformed list fails the queue schema.
    aliases = item.get("alias_ids")
    if aliases:
        out["alias_ids"] = aliases
    return {**out, **message_labels(item.get("dimensions"), item.get("tags"))}

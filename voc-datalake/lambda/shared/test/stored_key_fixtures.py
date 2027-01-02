"""The `source_platform` an ingest message stores for a raw value, read from `IngestMessage` itself (or None when the
message is refused): what `shared/source_platforms.py` and the app-review plugins are pinned to."""
from shared.ingest_schemas import MessageValidationError, validate_message


def stored_key(raw: str) -> str | None:
    """`IngestMessage`'s stored `source_platform` for a message carrying *raw*, or None when it refuses the message."""
    message = {'id': 'm1', 'source_platform': raw, 'text': 'Hi', 'created_at': '2026-01-01T00:00:00Z'}
    try:
        return validate_message(message).source_platform
    except MessageValidationError:
        return None

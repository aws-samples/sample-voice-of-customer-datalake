"""The quarantine: a redacted message kept before a plugin ingestor drops it (8.00.00, G210; TENETS.md D1, D5).

A message SQS refuses as malformed, from a source that keeps no raw copy, holds its source back for two runs and is
dropped on the third refused run in a row (plugins/_shared/base_ingestor.py ``_send_or_set_aside``). Since 8.00.00 a
``redact`` source's message is first written here, as the policy left it (already redacted: the only copy that ever
existed), so it is not lost for good. A ``summary_only`` source's never is: that policy stores derived fields only,
and a kept message would be the text it promises not to keep.

Where, write-once like ``raw/`` (the bucket's policy denies a write there without ``If-None-Match``,
lib/stacks/core-buckets.ts ``APPEND_ONLY_PREFIXES``; no lifecycle rule expires it)::

    quarantine/{source}/{YYYY}/{MM}/{DD}/{stem}/{sha16}.json          (a deployment-wide run)
    ws/{ws}/quarantine/{source}/{YYYY}/{MM}/{DD}/{stem}/{sha16}.json  (a run in a workspace: its own root)

``{source}`` is the source's collision-free stem (shared/archive_keys.py ``archive_key_stem``), ``{stem}`` the item
id's, the date the day it was quarantined (the processing day an item's ``date`` would have been, which the retention
windows judge), ``{sha16}`` the digest of the kept body (shared/raw_versions.py ``content_digest``): the same message
dropped again maps to the same key and writes nothing.

Who deletes it: only voc-retention (its ``quarantine`` phase, jobs/retention/quarantine.py: a source's window, an
erasure by any field, a whole-source erasure) and, under a deleted workspace's ``ws/{ws}/``, voc-workspace-delete. A
workspace's export carries its own (every object under ``ws/{ws}/`` but its exports and scratch). Data explorer shows
it, read-only.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any, Final

from shared.archive_keys import archive_key_stem
from shared.raw_versions import Connector, content_digest, put_raw_version
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, s3_key

__all__ = ['QUARANTINE_PREFIX', 'QuarantineKey', 'parse_key', 'quarantine_message', 'quarantine_root']

#: The deployment's quarantine (lib/stacks/core-buckets.ts ``QUARANTINE_PREFIX``, LOCKSTEP:
#: lib/stacks/retention-quarantine.test.ts).
QUARANTINE_PREFIX: Final = 'quarantine/'
#: The tier's folder under a workspace's root.
QUARANTINE_TIER: Final = 'quarantine'
#: The envelope's version.
ENVELOPE_VERSION: Final = 1
#: The segments after the root: source, year, month, day, item stem, file.
_PARTS: Final = 6
_FILE_RE: Final = re.compile(r'\A[0-9a-f]{16}\.json\Z')


def quarantine_root(scope: WorkspaceScope | None) -> str:
    """``quarantine/`` deployment-wide, ``ws/{ws}/quarantine/`` in ``scope`` (``s3_key``)."""
    return QUARANTINE_PREFIX if scope is None else s3_key(scope, QUARANTINE_TIER) + '/'


def _key(scope: WorkspaceScope | None, source: str, day: date, item_id: str, digest: str) -> str:
    return (f'{quarantine_root(scope)}{archive_key_stem(source)}/{day.year}/{day.month:02d}/{day.day:02d}/'
            f'{archive_key_stem(item_id)}/{digest}.json')


@dataclass(frozen=True)
class QuarantineKey:
    """What a quarantine key says: its source's and item's stems and the day it was quarantined."""

    source_stem: str
    day: date
    item_stem: str


def parse_key(key: str, root: str) -> QuarantineKey | None:
    """The parts of ``key`` under ``root`` (``quarantine_root``), or None for a key of no quarantine's shape."""
    if not key.startswith(root):
        return None
    parts = key[len(root):].split('/')
    if len(parts) != _PARTS or any(part in ('', '.', '..') for part in parts) or not _FILE_RE.match(parts[-1]):
        return None
    source_stem, year, month, day, item_stem, _file = parts
    try:
        on = date(int(year), int(month), int(day))
    except ValueError:
        return None
    if f'{on.year}/{on.month:02d}/{on.day:02d}' != f'{year}/{month}/{day}':
        return None
    return QuarantineKey(source_stem, on, item_stem)


def quarantine_message(s3: Any, bucket: str, message: dict[str, Any], code: str, connector: Connector,
                       scope: WorkspaceScope | None, now: datetime | None = None) -> str:
    """Keep ``message`` (as the source policy left it; its ``workspace_id`` left out, the path names the workspace)
    under ``scope``'s quarantine with the SQS ``code`` that refused it; the key. Write-once (``put_raw_version``: a
    key already there is a success). Raises the S3 error, or ValueError for a message with no id or source: the
    caller keeps the item held back rather than drop it unkept."""
    item_id, source = message.get('id'), message.get('source_platform')
    if not isinstance(item_id, str) or not item_id or not isinstance(source, str) or not source:
        raise ValueError('a quarantined message names its id and its source')
    kept = {name: value for name, value in message.items() if name != WORKSPACE_FIELD}
    at = (now or datetime.now(UTC)).astimezone(UTC)
    digest = content_digest({'message': kept, 'code': code})
    key = _key(scope, source, at.date(), item_id, digest)
    body = {'version': ENVELOPE_VERSION, 'quarantined_at': at.isoformat(), 'source_platform': source,
            'item_id': item_id, 'refused_code': code, 'message': kept}
    put_raw_version(s3, bucket, key, json.dumps(body, default=str), connector)
    return key

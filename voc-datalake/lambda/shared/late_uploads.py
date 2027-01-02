"""The event by which an S3-triggered ingestor hands a workspace's late upload to its hard delete (8.00.00, G108;
docs/multi-workspace.md, "Export and delete" step 4).

An upload link minted just before a workspace's delete (15 minutes in a workspace; S3 checks the expiry when the PUT
starts, so a long upload begun in time completes later) can land its file after the delete's ``import_objects`` sweep
and its verify. The import trigger refuses to ingest it (the workspace is not active), and hands it to the delete:
the ingestor (plugins/_shared/late_uploads.py) invokes ``voc-workspace-delete`` with ``late_upload_event``, and the
job (lambda/jobs/workspace_delete/late_uploads.py) sweeps the workspace's ``ws/{ws}/`` of the import bucket again once
the delete has begun deleting. Both read the event's shape here, so they cannot drift apart.

The event names the workspace (``workspace_id``) and how many objects the trigger named (``late_uploads``, at least 1,
at most ``MAX_LATE_UPLOADS``); never a key, so no file name reaches the job's logs. It carries no ``run``: it never
claims a generation of the job.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.ws_repo import WORKSPACE_FIELD

#: The field that makes a delete event a late upload's.
LATE_UPLOADS_FIELD: Final = 'late_uploads'
#: The most objects one event counts (an S3 notification holds one record in practice); more are counted as this.
MAX_LATE_UPLOADS: Final = 1000


def late_upload_event(ws: str, count: int) -> dict[str, Any]:
    """The delete's event for ``count`` objects that landed in ``ws`` (clamped to 1..``MAX_LATE_UPLOADS``)."""
    return {WORKSPACE_FIELD: ws, LATE_UPLOADS_FIELD: max(1, min(int(count), MAX_LATE_UPLOADS))}


def late_upload_count(event: Mapping[str, Any]) -> int | None:
    """How many objects a late upload's event counts, or None for any other delete event (no ``late_uploads``).
    ValueError for a field that is not a whole number from 1 to ``MAX_LATE_UPLOADS``."""
    if LATE_UPLOADS_FIELD not in event:
        return None
    count = event[LATE_UPLOADS_FIELD]
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= MAX_LATE_UPLOADS:
        raise ValueError('not a late upload count')
    return count

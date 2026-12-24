"""A workspace's copy of a deployment-wide key: the same key inside its partitions (docs/multi-workspace.md).

Radar's and memory's rows (shared/radar_reads.py, shared/memory_store.py), like the metrics the data path keeps
(shared/ws_repo.py ``metric_pk``), are the deployment's keys with the workspace's prefix. A project's objects
(prototypes, product documents; since 7.37.00) are the deployment's object keys under the workspace's ``ws/{ws}/``
(``scoped_object_key``), and a signed link to one lasts at most ``WORKSPACE_LINK_SECONDS`` (``link_seconds``).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

__all__ = ['WORKSPACE_LINK_SECONDS', 'link_seconds', 'named_in', 'scoped_object_key', 'scoped_pk']

#: How every workspace's object key starts (shared/ws_repo.py ``s3_prefix``, ``ws/{ws}/``).
_WORKSPACE_OBJECTS: Final = 'ws/'
#: The longest a signed link (an S3 presigned URL, a CDN signed URL) to one of a workspace's objects lasts
#: (7.615.00), the export's download link's own. The API still signs links for up to its membership window after
#: a delete's mark (shared/workspace.py ``MEMBERSHIP_TTL_SECONDS``, 30 s), so the last one stops working within this
#: plus that: 15.5 minutes, which the delete dialog rounds up to 16 (frontend src/api/workspaceDeleteApi.ts
#: ``WORKSPACE_LINK_MINUTES``, LOCKSTEP), under the delete's fence (shared/workspace_deletes.py ``FENCE``), so none
#: outlives the objects either; tests pin all three. A view that keeps such links in its cache drops them sooner
#: (frontend src/api/queryPolicies.ts, LOCKSTEP).
WORKSPACE_LINK_SECONDS: Final = 15 * 60


def scoped_pk(workspace: WorkspaceScope | None, pk: str) -> str:
    """``pk`` itself without a workspace, else the workspace's copy of it (``WS#{ws}#{pk}``)."""
    return pk if workspace is None else workspace.key(pk)


def scoped_object_key(workspace: WorkspaceScope | None, key: str) -> str:
    """The object key ``key`` itself without a workspace, else under the workspace's own prefix (shared/ws_repo.py
    ``s3_prefix``, ``ws/{ws}/``), which no other workspace's key starts with."""
    if workspace is None:
        return key
    # Imported here: this module stays standard library only for the deployment's callers (boto3-free bundles).
    from shared.ws_repo import s3_prefix

    return f'{s3_prefix(workspace)}{key}'


def link_seconds(key: str, seconds: int) -> int:
    """How long a signed link to object ``key`` lasts: ``seconds``, at most ``WORKSPACE_LINK_SECONDS`` for a
    workspace's object (a key under ``ws/``); the deployment's keep theirs."""
    return min(seconds, WORKSPACE_LINK_SECONDS) if key.startswith(_WORKSPACE_OBJECTS) else seconds


def named_in(message: dict[str, Any], workspace: WorkspaceScope | None) -> dict[str, Any]:
    """An asynchronous message as it goes out: ``message`` itself for the deployment's, and for a workspace's the
    workspace named (``workspace_id``, from its verified scope; the receiver reads it with ``message_scope``)."""
    if workspace is None:
        return message
    from shared.ws_repo import WORKSPACE_FIELD

    return {**message, WORKSPACE_FIELD: workspace.ws}

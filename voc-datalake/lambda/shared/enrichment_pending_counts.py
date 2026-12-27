"""How many reviews wait for their enrichment (8.00.00, G177; shared/enrichment_pending.py), for the System
environment (``GET /logs/system/environment``, shared/system_environment.py ``pending_enrichment``).

Counts only: one ``Select: COUNT`` Query of the deployment's registry partition (``ENRICH_PENDING``) and of each active
workspace's (``WS#{ws}#ENRICH_PENDING``, through the workspace layer), the ``FEEDBACK#`` rows alone (never the re-enrich
pass's lease). The answer names no workspace: how many reviews in all, in the deployment, and in how many workspaces.
At most ``MAX_WORKSPACES`` workspaces are counted per read (``workspaces_truncated`` past them).
"""
from __future__ import annotations

from typing import Any, Final

from shared.enrichment_pending import registry_partition, registry_query
from shared.ingest_tables import table_view
from shared.workspace_listing import active_workspaces
from shared.ws_repo import WorkspaceScope

#: Workspaces counted per read: one COUNT Query (a page per 1 MB of rows) each.
MAX_WORKSPACES: Final = 500


def count_pending(aggregates: Any, scope: WorkspaceScope | None) -> int:
    """The scope's pending reviews: its registry's ``FEEDBACK#`` rows, counted (no row read back)."""
    view = table_view(scope, aggregates)
    total, start = 0, None
    while True:
        page = view.query('pk', registry_partition(scope), **registry_query(start, Select='COUNT'))
        total += int(page.get('Count') or 0)
        start = page.get('LastEvaluatedKey')
        if not start:
            return total


def pending_counts(aggregates: Any, workspaces: Any | None) -> dict[str, Any]:
    """``{total, deployment, workspaces_with_pending, workspaces_truncated}``; the workspaces are left out (counted as
    none) without voc-workspaces."""
    deployment = count_pending(aggregates, None)
    listed = active_workspaces(workspaces) if workspaces is not None else []
    per_workspace = [count_pending(aggregates, scope) for scope in listed[:MAX_WORKSPACES]]
    return {
        'total': deployment + sum(per_workspace),
        'deployment': deployment,
        'workspaces_with_pending': sum(1 for count in per_workspace if count),
        'workspaces_truncated': len(listed) > MAX_WORKSPACES,
    }

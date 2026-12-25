"""The PRD an engineering run builds: its project must stand in the run's own scope (8.00.00, W4).

A feature agent's Run now and a run request name a PRD by its ids alone (``{project_id, document_id}``, the run's goal
only: shared/engineering_agent_runs.py ``prd_sentence``). The project is read in the scope the run starts in: the
deployment's (``PROJECT#{id}``) for a run naming no workspace, the workspace's own (``WS#{ws}#PROJECT#{id}``) for a run
inside one, so a workspace's run never builds another workspace's PRD, nor the deployment's (D8). One strongly
consistent GetItem of the project's ``META``, projected to whether it stands (shared/project_writes.py
``LIVE_PROJECTION``; lib/stacks/api-engineering-prd-check.ts grants exactly that read).
"""
from __future__ import annotations

from typing import Any

from shared.gate_reads import read_gate_item
from shared.project_writes import (
    LIVE_PROJECTION,
    PROJECT_DELETION_ATTRIBUTE,
    deployment_project_live,
    is_project_tombstone,
    project_meta_key,
)
from shared.ws_repo import WorkspaceScope

__all__ = ['prd_project_live']


def prd_project_live(table: Any, project_id: str, *, workspace: WorkspaceScope | None) -> bool:
    """Whether ``project_id`` stands in ``workspace`` (None: the deployment's): its ``META`` there, not being
    deleted. A failed read is a ServiceError, never an answer."""
    if workspace is None:
        return deployment_project_live(table, project_id)
    meta = read_gate_item(
        table, log_message='Project read failed', error_message='Could not check the PRD. Please retry.',
        Key=project_meta_key(project_id, workspace=workspace), ConsistentRead=True,
        ProjectionExpression=LIVE_PROJECTION,
        ExpressionAttributeNames={'#status': 'status', '#deleting': PROJECT_DELETION_ATTRIBUTE})
    return meta is not None and not is_project_tombstone(meta)

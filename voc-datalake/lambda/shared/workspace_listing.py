"""Every active workspace, for a scheduled worker that serves each one (docs/multi-workspace.md): memory retention's
sweep, Radar's scan fan-out.

One Query a page of the platform's listing partition (shared/platform_workspaces.py ``list_workspaces``), never a
Scan; a workspace whose status is not ``active`` (being deleted, paused) is left out. Each id comes back as a
``WorkspaceScope`` (shared/ws_repo.py ``scope_from_message``: the listing's row is our own code's, written from a
scope).
"""
from __future__ import annotations

from typing import Any, Final

from boto3.dynamodb.conditions import Key

from shared.dynamo_paging import iter_query
from shared.platform_workspaces import LISTING_PK, list_workspaces
from shared.workspace_ids import ACTIVE, is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['active_listed_ids', 'active_workspaces']

#: A page of the platform's listing of workspaces.
LISTING_PAGE: Final = 100


def active_workspaces(workspaces_table: Any) -> list[WorkspaceScope]:
    """Every active workspace, from the platform's listing (one Query a page; never a Scan)."""
    found: list[WorkspaceScope] = []
    cursor = None
    while True:
        page, cursor = list_workspaces(workspaces_table, limit=LISTING_PAGE, cursor=cursor)
        found += [scope_from_message({'workspace_id': row['id']}) for row in page if row.get('status') == 'active']
        if not cursor:
            return found


def active_listed_ids(workspaces_table: Any) -> list[WorkspaceScope]:
    """Every active workspace, from the listing partition read for its id and status alone (a role whose Query of
    voc-workspaces is held to those attributes: the aggregates check, the adoption rollup), in the listing's order."""
    rows = iter_query(workspaces_table, {'KeyConditionExpression': Key('pk').eq(LISTING_PK),
                                         'ProjectionExpression': '#ws, #status', 'Select': 'SPECIFIC_ATTRIBUTES',
                                         'ExpressionAttributeNames': {'#ws': WORKSPACE_FIELD, '#status': 'status'}})
    return [scope_from_message({WORKSPACE_FIELD: row[WORKSPACE_FIELD]}) for row in rows
            if row.get('status') == ACTIVE and is_workspace_id(row.get(WORKSPACE_FIELD))]

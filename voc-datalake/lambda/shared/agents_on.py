"""(W1, 7.617.00) The registry of workspaces with an agent turned on: the heartbeat's walk of the workspaces whose
product agents it wakes, a read of one small partition per tick, never a scan of the agents table.

voc-agents ``AGENTS_ON`` / ``WS#{ws}`` (``workspace_id``, ``since``): put, idempotent, by every Agents API write that
turns one of the workspace's agents on (a create or update with ``enabled``, an enable, a resume of a paused one:
shared/agents_store.py ``_mark_on``), before the agent's own write (a row whose write then failed rests at a later tick, as below). The
heartbeat lists the active rows (``listed``), wakes each workspace's agents, and rests the row of a workspace with no
agent on (``rest_if_unchanged``: ``idle_since`` set, only while it still holds the ``since`` the tick read, so an
enable meanwhile keeps it active; an UpdateItem, as no memory or agents role may delete), and only once its ``since``
is older than one tick's interval (the heartbeat's ``REST_AFTER``): a tick that listed the agents before an enable's
agent write landed saw none on, so a freshly marked row is walked again by the next tick. The next enable's put makes it
active again. A workspace's hard delete removes its row (jobs/workspace_delete). ``AGENTS_ON`` / ``CURSOR`` (``next``: a workspace id) is where a tick out of time stopped; the
next tick starts there and wraps round, so no workspace waits behind the others for long.
"""
from __future__ import annotations

from typing import Any, Final

from shared.aws import is_conditional_check_failure
from shared.dynamo_paging import iter_query
from shared.workspace_ids import is_workspace_id

__all__ = ['MAX_LISTED', 'listed', 'mark_on', 'release', 'rest_if_unchanged', 'save_cursor', 'walk_order']

REGISTRY_PK: Final = 'AGENTS_ON'
#: The sort key prefix of a workspace's row; the cursor's sort key sorts apart from every one.
WORKSPACE_PREFIX: Final = 'WS#'
CURSOR_SK: Final = 'CURSOR'
#: At most this many rows read a tick (a deployment's workspaces with an agent on; past it, warned by the heartbeat).
MAX_LISTED: Final = 10_000

Listed = tuple[str, str]   # (a workspace id, the ``since`` its row held when read)


def registry_key(ws: str) -> dict[str, str]:
    return {'pk': REGISTRY_PK, 'sk': f'{WORKSPACE_PREFIX}{ws}'}


def mark_on(table: Any, ws: str, now_iso: str) -> None:
    """The workspace ``ws`` has an agent turned on: its row put (again), ``since`` now."""
    table.put_item(Item={**registry_key(ws), 'workspace_id': ws, 'since': now_iso})


def listed(table: Any) -> tuple[list[Listed], str | None]:
    """Every active workspace row (a workspace id each, with its ``since``), in sort order, and the cursor's ``next``
    (None: none). One Query of the one partition, paged; a resting row, and one naming no workspace id, are left out."""
    rows: list[Listed] = []
    cursor: str | None = None
    request = {'KeyConditionExpression': 'pk = :pk', 'ExpressionAttributeValues': {':pk': REGISTRY_PK},
               'ConsistentRead': True}
    for item in iter_query(table, request, max_items=MAX_LISTED + 1):
        if item.get('sk') == CURSOR_SK:
            cursor = str(item['next']) if is_workspace_id(item.get('next')) else None
            continue
        ws = item.get('workspace_id')
        if is_workspace_id(ws) and item.get('sk') == f'{WORKSPACE_PREFIX}{ws}' and 'idle_since' not in item:
            rows.append((str(ws), str(item.get('since') or '')))
    return rows, cursor


def walk_order(rows: list[Listed], cursor: str | None) -> list[Listed]:
    """``rows`` rotated to start at the cursor's workspace (or the first after it, once it left), then wrapping round:
    every workspace once, the one a tick stopped at first."""
    if cursor is None:
        return list(rows)
    start = next((index for index, (ws, _since) in enumerate(rows) if ws >= cursor), 0)
    return rows[start:] + rows[:start]


def save_cursor(table: Any, next_ws: str | None) -> None:
    """Where the next tick starts: ``next_ws``, or none (the cursor's ``next`` removed, never the row deleted) after a
    whole walk."""
    if next_ws is None:
        table.update_item(Key={'pk': REGISTRY_PK, 'sk': CURSOR_SK}, UpdateExpression='REMOVE #next',
                          ExpressionAttributeNames={'#next': 'next'})
    else:
        table.put_item(Item={'pk': REGISTRY_PK, 'sk': CURSOR_SK, 'next': next_ws})


def rest_if_unchanged(table: Any, ws: str, since: str, now_iso: str) -> bool:
    """The row of ``ws`` rested (``idle_since`` now) while it still holds ``since`` (no enable since the tick read
    it); False when one came meanwhile and the row stays active."""
    try:
        table.update_item(Key=registry_key(ws), UpdateExpression='SET idle_since = :now',
                          ConditionExpression='since = :since',
                          ExpressionAttributeValues={':since': since, ':now': now_iso})
    except Exception as error:  # botocore ClientError, imported lazily with boto3
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def release(table: Any, ws: str) -> bool:
    """(W6) The workspace's hard delete: its row deleted only while it names ``ws`` (jobs/workspace_delete's
    ``agents_on`` entry; the key names no workspace's own partition, so this condition keeps the delete to its own).
    False when none is there, or one that names another."""
    try:
        table.delete_item(Key=registry_key(ws), ConditionExpression='workspace_id = :ws',
                          ExpressionAttributeValues={':ws': ws})
    except Exception as error:  # botocore ClientError, imported lazily with boto3
        if is_conditional_check_failure(error):
            return False
        raise
    return True

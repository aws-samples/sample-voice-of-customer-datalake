"""voc-retention: a job that names a workspace reads its own Radar reviews through its owner list (7.337.00, R2).

Every partition a workspace's Radar writes is first named in its owner list, ``WS#{ws}#RADAR_OWNED`` / ``{partition}``
(shared/radar_keys.py ``owned_row``, written by shared/radar_store.py before each review). So the job never Scans
voc-radar, a table of every brand of every workspace and the deployment: it reads the owner list for its keys, in
order, and Queries each of the workspace's own review partitions (``WS#{ws}#RADAR#{brand}#ITEMS#{month}``,
``retention.is_workspace_review_partition``) with the erasure's filter, all through the workspace's view (every key
checked in the scope). A workspace with no Radar review reads one empty page of its owner list. The owner list is read
by its `RADAR#` prefix (``begins_with``, 7.453.00), so the walk holds whatever letters a brand key may hold.

The walk's cursor is a row's table key (``{'pk', 'sk'}``: resume after it in its partition, as a Scan's), or a
partition alone (``{'pk'}``: start that partition from its first row), so a hand-over resumes where it stopped. A
carried cursor naming a partition that is not one of the workspace's review partitions fails the job (ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from boto3.dynamodb.conditions import ConditionBase

from shared.dynamo_paging import KEYS_ONLY
from shared.radar_keys import radar_owned_pk
from shared.retention import is_workspace_review_partition, workspace_radar_prefix
from shared.ws_repo import WorkspaceScope, ws_table


def owned_review_pages(radar_table: Any, scope: WorkspaceScope, condition: ConditionBase,
                       page_size: int) -> Callable[[dict | None], dict]:
    """``page(cursor)``: one page of the workspace's own Radar reviews matching ``condition`` from ``cursor``, its
    ``LastEvaluatedKey`` the next cursor (absent after the last review partition)."""
    view = ws_table(scope, radar_table)

    def next_partition(after: str | None) -> str | None:
        """The first of the workspace's review partitions its owner list names after ``after`` (None: from the
        start); None when there is none."""
        # The owner list's rows are read for their keys alone, and only those of the workspace's own `RADAR#` partitions
        # (its reviews' and counters'), after `after` (the start key, exclusive): the rows named after them (markers,
        # scans) are never read. The prefix itself bounds the read (begins_with), not a top character, so the walk
        # does not depend on which letters a brand key holds (shared/radar_brands.py ``is_brand_key``).
        prefix = workspace_radar_prefix(scope)
        kwargs: dict[str, Any] = {**KEYS_ONLY, 'ExpressionAttributeNames': dict(KEYS_ONLY['ExpressionAttributeNames']),
                                  'ExpressionAttributeValues': {':prefix': prefix}}
        if after is not None:
            kwargs['ExclusiveStartKey'] = {'pk': radar_owned_pk(scope), 'sk': after}
        for row in view.iter_query('pk', radar_owned_pk(scope), sort_condition='begins_with(#sk, :prefix)', **kwargs):
            partition = str(row.get('sk') or '')
            if is_workspace_review_partition(scope, partition):
                return partition
        return None

    def page(cursor: dict | None) -> dict:
        if cursor is None:
            partition, start = next_partition(None), None
        else:
            partition, start = _resumed(scope, cursor)
        if partition is None:
            return {'Items': [], 'ScannedCount': 0}
        kwargs: dict[str, Any] = {'Limit': page_size, 'FilterExpression': condition}
        if start is not None:
            kwargs['ExclusiveStartKey'] = start
        response = view.query('pk', partition, **kwargs)
        following = response.get('LastEvaluatedKey') or None
        if following is None:
            later = next_partition(partition)
            following = None if later is None else {'pk': later}
        result = {'Items': list(response.get('Items') or []), 'ScannedCount': int(response.get('ScannedCount') or 0)}
        return result if following is None else {**result, 'LastEvaluatedKey': following}

    return page


def _resumed(scope: WorkspaceScope, cursor: Mapping[str, Any]) -> tuple[str, dict | None]:
    """A carried cursor's partition and the row to resume after (None: the partition's start)."""
    partition = cursor.get('pk')
    if not isinstance(partition, str) or not is_workspace_review_partition(scope, partition):
        raise ValueError("a Radar cursor outside the workspace's review partitions")
    if set(cursor) == {'pk'}:
        return partition, None
    sort_key = cursor.get('sk')
    if not isinstance(sort_key, str) or set(cursor) != {'pk', 'sk'}:
        raise ValueError('a malformed Radar cursor')
    return partition, {'pk': partition, 'sk': sort_key}

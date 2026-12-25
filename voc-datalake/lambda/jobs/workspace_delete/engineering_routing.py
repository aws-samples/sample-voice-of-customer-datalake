"""A deleted workspace's engineering runs' routing rows (8.00.00; shared/engineering_run_scopes.py).

A workspace's run start writes, in the one transaction that writes its ``WS#{ws}#RUN#<run>`` / ``META``, two rows in
voc-engineering keyed by no workspace: ``RUN_SCOPE#<run>`` / ``META`` (its routing row, ``scope`` the workspace's id)
and, while the supervisor watches it, ``RUN_SCOPES`` / ``{ws}#RUN#<run>``. They are routing data, never customer data,
and the workspace's ``engineering`` sweep (sweeps.py ``delete_engineering``) removes them with its runs: each page of
its rows names the runs whose ``META`` it is about to delete (``run_ids``), and their routing rows go first, so a page
cut short never leaves a routing row whose run can no longer be found. Each is a DeleteItem conditional on the row
naming this workspace (``scope``), so a run id of another workspace's is never touched (TENETS.md D8; IAM's
``dynamodb:LeadingKeys`` cannot bind these keys to a workspace); a row absent (already gone, or a run the supervisor
no longer watches) or another workspace's is counted apart (``ROUTING_NOT_ITS``). What is deleted is counted (``ROUTING_ROWS``), with the job's other counts.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

#: The routing rows' keys. LOCKSTEP with lambda/shared/engineering_run_scopes.py ``ROUTE_PREFIX``, ``ROUTE_SK``,
#: ``ACTIVE_PK`` and ``active_key`` (test_engineering_routing.py holds them equal once that module is in the tree).
ROUTE_PREFIX: Final = 'RUN_SCOPE#'
ROUTE_SK: Final = 'META'
ACTIVE_PK: Final = 'RUN_SCOPES'
#: A run's own row: the one key of a run the workspace's rows hold exactly once (engineering/runtime/runs.py
#: ``run_pk``, ``META``).
RUN_META_SK: Final = 'META'
#: The counts of the job (handler.py's counts).
ROUTING_ROWS: Final = 'engineering_routing_rows'
ROUTING_NOT_ITS: Final = 'engineering_routing_not_its'
_RUN_ID: Final = re.compile(r'^[^#]{1,128}$')


def run_ids(ws: str, keys: Iterable[Mapping[str, Any]]) -> list[str]:
    """The ids of the runs whose ``META`` is among ``keys`` (the workspace's own keys, already checked), in order."""
    prefix = f'WS#{ws}#RUN#'
    found: list[str] = []
    for one in keys:
        pk, sk = one.get('pk'), one.get('sk')
        if sk == RUN_META_SK and isinstance(pk, str) and pk.startswith(prefix):
            run = pk[len(prefix):]
            if _RUN_ID.fullmatch(run) and run not in found:
                found.append(run)
    return found


def routing_keys(ws: str, run: str) -> list[dict[str, str]]:
    """Run ``run``'s two routing rows' keys in workspace ``ws``: its routing row, then its watched row."""
    return [{'pk': f'{ROUTE_PREFIX}{run}', 'sk': ROUTE_SK}, {'pk': ACTIVE_PK, 'sk': f'{ws}#RUN#{run}'}]


def delete_routing(table: Any, ws: str, runs: Iterable[str], count: Callable[[str, int], None],
                   retried: Callable[[Callable[[], Any]], Any]) -> int:
    """Each run's routing rows deleted from voc-engineering (``table``, a boto3 Table), only where the row names ``ws``;
    how many were deleted. Each call goes through ``retried`` (sweeps.py ``unthrottled``: a throttled call backs off and
    is sent again). Any error but a failed condition is raised (the page is then retried whole)."""
    deleted = 0
    for run in runs:
        for one in routing_keys(ws, run):
            try:
                retried(lambda one=one: table.delete_item(
                    Key=one, ConditionExpression='#scope = :ws', ExpressionAttributeNames={'#scope': 'scope'},
                    ExpressionAttributeValues={':ws': ws}))
                deleted += 1
            except ClientError as error:
                if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
                    raise
                count(ROUTING_NOT_ITS, 1)
    count(ROUTING_ROWS, deleted)
    return deleted

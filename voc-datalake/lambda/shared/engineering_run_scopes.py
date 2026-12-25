"""Where an engineering run lives (8.00.00, W4): its scope by its id alone, and the scopes the supervisor walks.

Every workspace has its own engineering agents (shared/engineering_scope.py): a run's rows are under
``WS#<scope>#RUN#<run>``. Most of the run chain carries the scope with the request (``scoped_request`` /
``scope_of_event``); four readers get a run id and nothing else: the board API and the connector broker (an agent's
caller identity names its run, never its workspace), the report builder and the bus router (a run id, a message). They
look the scope up here. Two kinds of rows in voc-engineering, both written by a workspace's run's start in the one
transaction that writes its ``META`` (engineering/runtime/runs.py ``RunStore.start``); the deployment's own scope's runs
write neither (keys and grants as before):

* ``RUN_SCOPE#<run>`` / ``META`` ``{run_id, scope, created_at}``: the run's routing row, create-only and never changed
  (the routing-row pattern of ``DOCSHARE#`` and ``FORM#``), kept as long as the run's rows are. A run with none is the
  deployment's own scope's (``ENGINEERING_SCOPE``): one started there, or before the row existed (when that was the
  only scope). A row whose scope is off its shape raises (fail closed: never a guess).
* ``RUN_SCOPES`` / ``<scope>#RUN#<run>`` ``{scope, run_id}``: one per run the supervisor still watches, beside the
  scope's own ``WS#<scope>#RUNS`` row, removed with it at the run's release (``RunStore.release``). The supervisor's
  tick lists the scopes from it (one Query of one partition) and works each scope in its own (``scopes_with_runs``,
  the deployment's own always first).

The rows are routing data, never customer data; reading one is a ``GetItem`` (consistent) or a ``Query`` of one
partition. A routing row never changes, so a warm container keeps what it read (at most ``MAX_CACHED`` runs).
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from typing import Any, Final

from shared.engineering_scope import ENGINEERING_SCOPE, is_scope

#: The routing row's partition prefix and sort key.
ROUTE_PREFIX: Final = 'RUN_SCOPE#'
ROUTE_SK: Final = 'META'
#: The partition of the runs the supervisor watches, every scope's.
ACTIVE_PK: Final = 'RUN_SCOPES'
#: How many runs' scopes a warm container keeps.
MAX_CACHED: Final = 2000
#: A run id as the run chain spells one (a ULID; the bus's id shape at most): never a ``#``, so no key reads as another.
_RUN_ID: Final = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z')

_cache: dict[str, str] = {}


class RunScopeError(ValueError):
    """A run id off its shape, or a stored scope that is neither ``default`` nor a workspace id."""


def _run_id(run_id: object) -> str:
    if not isinstance(run_id, str) or not _RUN_ID.match(run_id):
        raise RunScopeError('a run id is a ULID')
    return run_id


def route_key(run_id: str) -> dict[str, str]:
    """The run's routing row's key (native values)."""
    return {'pk': f'{ROUTE_PREFIX}{_run_id(run_id)}', 'sk': ROUTE_SK}


def route_item(run_id: str, scope: str, at: str) -> dict[str, str]:
    """The run's routing row (native values), as its start writes it, create-only."""
    if not is_scope(scope):
        raise RunScopeError('a run\'s scope is default or a workspace id')
    return {**route_key(run_id), 'kind': 'run_scope', 'run_id': run_id, 'scope': scope, 'created_at': at}


def active_key(scope: str, run_id: str) -> dict[str, str]:
    """The run's row in the supervisor's list of every scope's watched runs (native values)."""
    if not is_scope(scope):
        raise RunScopeError('a run\'s scope is default or a workspace id')
    return {'pk': ACTIVE_PK, 'sk': f'{scope}#RUN#{_run_id(run_id)}'}


def active_item(scope: str, run_id: str) -> dict[str, str]:
    return {**active_key(scope, run_id), 'scope': scope, 'run_id': run_id}


def _scope_of_item(item: Mapping[str, Any]) -> str:
    """A low-level item's ``scope``, or ``RunScopeError`` when it is off its shape (fail closed)."""
    stored = item.get('scope')
    value = stored.get('S') if isinstance(stored, Mapping) else None
    if not isinstance(value, str) or not is_scope(value):
        raise RunScopeError('the run\'s routing row names no scope of the right shape')
    return value


def scope_of_run(client: Any, table: str, run_id: str) -> str:
    """The scope of run ``run_id`` from its routing row (a low-level DynamoDB ``client``, one consistent GetItem the
    first time), the deployment's own when it has none (a run started before the row existed)."""
    cached = _cache.get(run_id)
    if cached is not None:
        return cached
    key = route_key(run_id)
    item = client.get_item(TableName=table, Key={name: {'S': value} for name, value in key.items()},
                           ConsistentRead=True, ProjectionExpression='#scope',
                           ExpressionAttributeNames={'#scope': 'scope'}).get('Item')
    if item is None:
        return ENGINEERING_SCOPE   # (not kept: nothing is cached that a later start could still write)
    scope = _scope_of_item(item)
    if len(_cache) >= MAX_CACHED:
        _cache.clear()
    _cache[run_id] = scope
    return scope


#: The variable every engineering Lambda names voc-engineering with.
TABLE_ENV: Final = 'ENGINEERING_TABLE'


def scope_of_run_here(run_id: str) -> str:
    """``scope_of_run`` on this Lambda's own voc-engineering (``TABLE_ENV``) and its shared DynamoDB client."""
    from shared.aws import get_dynamodb_client
    return scope_of_run(get_dynamodb_client(), os.environ[TABLE_ENV], run_id)


def scopes_with_runs(client: Any, table: str) -> list[str]:
    """Every scope with a run the supervisor watches, the deployment's own first and always (its runs of before the
    list existed are only in its ``WS#<scope>#RUNS``), then the others in key order; a row whose scope is off its
    shape raises."""
    found: dict[str, None] = {ENGINEERING_SCOPE: None}
    request: dict[str, Any] = {'TableName': table, 'KeyConditionExpression': 'pk = :pk', 'ConsistentRead': True,
                               'ExpressionAttributeValues': {':pk': {'S': ACTIVE_PK}},
                               'ProjectionExpression': '#scope', 'ExpressionAttributeNames': {'#scope': 'scope'}}
    while True:
        page = client.query(**request)
        for item in page.get('Items', []):
            found[_scope_of_item(item)] = None
        last = page.get('LastEvaluatedKey')
        if not last:
            return list(found)
        request['ExclusiveStartKey'] = last


def forget_cached() -> None:
    """Drop the warm container's routing rows (the tests' fresh start)."""
    _cache.clear()

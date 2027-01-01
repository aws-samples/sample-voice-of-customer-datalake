"""A workspace's engineering agents' own rows in voc-agents, in its export (8.00.00, W7d).

The engineering module keys these families by the workspace's id outside ``WS#{ws}#`` (so the workspace's view of
voc-agents refuses them by design): its repository connections, their audit and its GitHub Apps
(``CONNECTIONS#{ws}``: ``CONNECTION#``, ``GITHUB_APP#``, ``ISSUES#`` rows, and the ``LOG#`` audit rows written before
8.00.00, and since stream R3A the ``NOTE#`` rows of the audit rows' typed reasons; since 8.00.00 the audit's own
partition, ``WS#{ws}#AUDIT#engineering#connections``, read after it), each
connection's CI
attestations (``CONNECTIONS#{ws}#CI#<connection id>``), its issue claims (``ISSUE_RUN#{ws}``) and its trusted triage
rows (``ISSUE_TRIAGE#{ws}``). Until 8.00.00 an export left them out ("a connection names credentials"); a row holds
no credential, only whether one is set (the secrets are SSM parameters, never read by the export), so they are
exported, each row whole but its index keys and ``ttl``, then scanned (secret_scan.py ``scanned_row`` with
``secret_names``: every key named like a secret's left out, every text redacted). Left out: the App setup's
one-time states (``CONNECTIONS#{ws}#SETUP``, a day's ``ttl``: operational) and the Kiro key's models listings
(``KIRO_LISTING#{ws}``, with the key's state: entities.py ``NOT_EXPORTED`` ``engineering_kiro_key``).

The partitions are built from the workspace's id and each is checked before its Query
(shared/engineering_agents_partitions.py ``checked_partition``: a fixed one, or an attestations partition of a
well-formed connection id), so no other scope's row is read. The
fixed ones first; a page of ``CONNECTIONS#{ws}`` queues the attestations partitions its connection rows name. The
cursor carries the partitions still to read (``todo``) and the Query's key (``start``); a malformed one fails the job
as a malformed run state (``ValueError``).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from jobs.workspace_export.pages import TABLE_KEY, Page, Row, items, key, last_key, start
from jobs.workspace_export.secret_scan import scanned_row
from shared.agents_store import CONNECTION_ID_RE
from shared.engineering_agent_runs import CONNECTION_ROW_PREFIX
from shared.engineering_agents_partitions import (
    ENGINEERING_AGENTS,
    attestations_pk,
    checked_partition,
    connections_audit_pk,
    connections_pk,
)
from shared.ws_repo import WorkspaceScope

__all__ = ['ENTITY', 'agents_rows_page']

ENTITY: Final = ENGINEERING_AGENTS
#: The rows one Query page reads at most.
PAGE_LIMIT: Final = 100
#: The partitions one cursor carries at most: the four fixed ones and one per connection (a deployment keeps at most
#: 20 live ones, engineering/connectors/connections.py ``MAX_CONNECTIONS``; removed ones keep their attestations).
MAX_TODO: Final = 1000
#: What a row keeps out of the export: its index keys and its expiry.
_LEFT_OUT_PREFIX: Final = 'gsi'
_LEFT_OUT: Final = frozenset({'ttl'})


def own_partitions(ws: str) -> tuple[str, ...]:
    """The workspace's fixed engineering partitions in voc-agents, in the order they are read (the connections' audit
    rows: the old ones in ``connections_pk``, the new ones in ``connections_audit_pk``)."""
    return connections_pk(ws), connections_audit_pk(ws), f'ISSUE_RUN#{ws}', f'ISSUE_TRIAGE#{ws}'


def _todo(scope: WorkspaceScope, cursor: Mapping[str, Any]) -> list[str]:
    """The partitions still to read: the fixed ones at the entity's start, else the cursor's, each checked."""
    todo = cursor.get('todo')
    if todo is None:
        return list(own_partitions(scope.ws))
    if not isinstance(todo, list) or len(todo) > MAX_TODO:
        raise ValueError('an engineering agents cursor carries no list of partitions')
    return [checked_partition(scope.ws, partition, own_partitions(scope.ws)) for partition in todo]


def _queued(scope: WorkspaceScope, partition: str, found: list[dict[str, Any]], todo: list[str]) -> list[str]:
    """``todo`` with the attestations partitions a page of ``CONNECTIONS#{ws}`` names (its connection rows), once."""
    if partition != connections_pk(scope.ws):
        return todo
    ids = (str(item.get('sk', '')).removeprefix(CONNECTION_ROW_PREFIX) for item in found
           if str(item.get('sk', '')).startswith(CONNECTION_ROW_PREFIX))
    named = [attestations_pk(scope.ws, one) for one in sorted(set(ids)) if CONNECTION_ID_RE.fullmatch(one)]
    return [*todo, *(one for one in named if one not in todo)]


def _shown(item: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
    whole = {name: value for name, value in item.items()
             if not name.startswith(_LEFT_OUT_PREFIX) and name not in _LEFT_OUT}
    return scanned_row(whole, secret_names=True)


def agents_rows_page(table: Any, scope: WorkspaceScope, cursor: Mapping[str, Any]) -> Page:
    """One Query page (strongly consistent) of the first partition still to read, each row as ``_shown`` writes it,
    resuming right after it; then the partition's next page, the next partition, or the entity's end."""
    todo = _todo(scope, cursor)
    if not todo:
        return Page([], None)
    partition = todo[0]
    page = table.query(KeyConditionExpression='#pk = :pk', ExpressionAttributeNames={'#pk': 'pk'},
                       ExpressionAttributeValues={':pk': partition}, ConsistentRead=True, Limit=PAGE_LIMIT,
                       **start(cursor.get('start')))
    found = items(page)
    todo = _queued(scope, partition, found, todo)
    rows = [Row(*_row(item, todo)) for item in found]
    following = last_key(page)
    if following is not None:
        return Page(rows, {'todo': todo, 'start': following})
    rest = todo[1:]
    return Page(rows, {'todo': rest, 'start': None} if rest else None)


def _row(item: Mapping[str, Any], todo: list[str]) -> tuple[dict[str, Any], dict[str, Any], dict[str, int]]:
    shown, tally = _shown(item)
    return shown, {'todo': todo, 'start': key(item, TABLE_KEY)}, tally

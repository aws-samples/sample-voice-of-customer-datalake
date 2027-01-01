"""A scope's engineering partitions in voc-agents, keyed by its id outside ``WS#{ws}#`` (3g3-c part 4; 8.00.00 W7d):
the one check the workspace's hard delete (lambda/jobs/workspace_delete/sweeps.py) and its export
(lambda/jobs/workspace_export/engineering_agents.py) make before each Query, since the workspace's view of voc-agents
refuses these keys by design.

The keys are the engineering module's own (engineering/connectors/connections.py ``partition``, attestations.py
``attestation_pk``; held to them by lambda/jobs/workspace_delete/test/test_engineering_agents_sweep.py): the
connections' ``CONNECTIONS#{ws}`` and each connection's attestations ``CONNECTIONS#{ws}#CI#<connection id>``. Beside
them (8.00.00) the connections' audit partition, ``WS#{ws}#AUDIT#engineering#connections`` (connections.py
``audit_partition``), which only the export reads: the hard delete keeps it, as every audit partition of a workspace.
Standard library and shared/agents_store.py's id pattern only (both jobs' bundles ship ``shared/``).
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Final

from shared.agents_store import CONNECTION_ID_RE
from shared.ws_repo import OutOfScopeError

__all__ = ['ENGINEERING_AGENTS', 'attestations_pk', 'checked_partition', 'connections_audit_pk', 'connections_pk']

#: What both jobs call these families: the delete's inventory kind and the export's entity (the zip's folder).
ENGINEERING_AGENTS: Final = 'engineering_agents'
#: Between the connections' partition and a connection id: its attestations' partition.
_ATTESTATIONS: Final = '#CI#'


def connections_pk(ws: str) -> str:
    """The connections' partition: each connection (``CONNECTION#``), the GitHub Apps (``GITHUB_APP#``), the issues'
    rows (``ISSUES#``) and, written before 8.00.00, their audit (``LOG#``)."""
    return f'CONNECTIONS#{ws}'


def connections_audit_pk(ws: str) -> str:
    """(8.00.00) A workspace's connections' audit rows (``LOG#``): an audit partition of its own, create-only, which the
    audit-row guard covers (lib/utils/audit-row-guard.ts)."""
    return f'WS#{ws}#AUDIT#engineering#connections'


def attestations_pk(ws: str, connection_id: str) -> str:
    """One connection's CI attestations (``V#<version>``)."""
    return f'{connections_pk(ws)}{_ATTESTATIONS}{connection_id}'


def checked_partition(ws: str, partition: object, fixed: Iterable[str]) -> str:
    """``partition`` when it is one of ``fixed`` (the caller's own list of the scope's partitions) or an attestations
    partition of the scope and a well-formed connection id; ``OutOfScopeError`` for any other, before anything is
    sent."""
    if isinstance(partition, str):
        if partition in fixed:
            return partition
        connection = partition.removeprefix(f'{connections_pk(ws)}{_ATTESTATIONS}')
        if connection != partition and CONNECTION_ID_RE.fullmatch(connection):
            return partition
    raise OutOfScopeError('a voc-agents partition outside the engineering scope')

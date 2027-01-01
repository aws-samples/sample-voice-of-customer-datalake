"""The engineering agents' settings rows in voc-agents, the deployment's or a workspace's (docs/multi-workspace.md, the
project plan 3g3-c; slice c1).

Two settings, each one partition: the hard cap's (``engineering``, engineering/settings.py) and the setup guide's
(``engineering_setup``, shared/agents_engineering_setup_routes.py). Each change's create-only history row (``LOG#``,
``history_put``) goes since 8.00.00 (stream A3) to an audit partition of its own, ``AUDIT#engineering#settings#{which}``
(a workspace's ``WS#{ws}#AUDIT#engineering#settings#{which}``), which the audit-row guard covers
(lib/utils/audit-row-guard.ts: only the Agents API may put a row there, and no role may change or remove one), naming
who made the change by their ``sub`` alone (stream R3A); the history written before it stays in the setting's partition
(no migration, D1; its ``by`` a username, where the hard delete still removes it) and the export reads both.
Without a workspace, the deployment's ``SETTINGS#engineering`` and ``SETTINGS#engineering_setup``, every request as
before. In a workspace, ``WS#{ws}#SETTINGS#engineering`` and ``WS#{ws}#SETTINGS#engineering_setup``
(shared/ws_repo.py ``engineering_settings_pk``), every call through the workspace's view (a key outside it refused
before DynamoDB), and each save's transaction also writes the partition's registry row, ``ENGINEERING#{which}`` in
``WS#{ws}#AGENT_REGISTRY``, so the hard delete's ``agents`` sweep and the export find the partition.

Light on purpose: the runtime imports engineering/settings.py, which imports this, so nothing here reaches the request
resolution (shared/engineering_workspace.py does); shared/agents_store.py, whose transaction send it uses, does not
either.
"""
from __future__ import annotations

import secrets
from collections.abc import Mapping, Sequence
from typing import Any, Final

from shared import agents_store
from shared.ws_repo import (
    WorkspaceScope,
    agent_registry_pk,
    engineering_settings_history_pk,
    engineering_settings_pk,
    ws_table,
)

__all__ = ['history_put', 'read_setting', 'setting_key', 'transact_setting']

#: The deployment's partition of each setting.
_DEPLOYMENT_PARTITIONS: Final = {'engineering': 'SETTINGS#engineering',
                                 'engineering_setup': 'SETTINGS#engineering_setup'}
#: (8.00.00, stream A3) The deployment's history partitions, before the setting's name (``history_partition``).
HISTORY_PREFIX: Final = 'AUDIT#engineering#settings#'
#: The registry row's kind, before the setting's name (``ENGINEERING#engineering``).
REGISTRY_PREFIX: Final = 'ENGINEERING#'


def setting_partition(which: str, workspace: WorkspaceScope | None) -> str:
    """The partition of setting ``which``: the deployment's without a workspace, the workspace's own in one;
    ValueError for any other setting."""
    if which not in _DEPLOYMENT_PARTITIONS:
        raise ValueError('not an engineering settings partition')
    if workspace is None:
        return _DEPLOYMENT_PARTITIONS[which]
    return engineering_settings_pk(workspace, which)


def history_partition(which: str, workspace: WorkspaceScope | None) -> str:
    """(8.00.00, stream A3) Where setting ``which``'s new history rows go: ``AUDIT#engineering#settings#{which}``
    without a workspace, the workspace's ``WS#{ws}#AUDIT#engineering#settings#{which}`` in one; ValueError for any
    other setting."""
    if which not in _DEPLOYMENT_PARTITIONS:
        raise ValueError('not an engineering settings partition')
    if workspace is None:
        return f'{HISTORY_PREFIX}{which}'
    return engineering_settings_history_pk(workspace, which)


#: (8.00.00, stream R3A) What a history row never holds from its ``fields``: who made the change is ``by``, the
#: caller's Cognito ``sub`` alone (``history_put``), never a username (the pool signs in by email too, so a username can
#: be an address), a display name or an address: the row is an audit row no erasure can rewrite (TENETS.md D1, D5).
_PERSON_FIELDS: Final = frozenset({'by', 'by_name', 'username', 'updated_by', 'email'})


def history_put(which: str, workspace: WorkspaceScope | None, when: str, fields: Mapping[str, Any], *,
                by_sub: str) -> dict[str, Any]:
    """A change's history row of setting ``which`` as a transaction's create-only ``Put`` (D1, D4): ``LOG#<at>#<n>``
    in ``history_partition``, with ``fields`` (what changed and when) and who, ``by``: ``by_sub``, the caller's sub
    (none when it is empty). ValueError for ``fields`` naming a person any other way (``_PERSON_FIELDS``)."""
    named = _PERSON_FIELDS & set(fields)
    if named:
        raise ValueError(f'a settings history row names who by their sub alone, never {sorted(named)}')
    who = {'by': by_sub} if by_sub else {}
    return {'Put': {'Item': {'pk': history_partition(which, workspace), 'sk': f'LOG#{when}#{secrets.token_hex(4)}',
                             **fields, **who},
                    'ConditionExpression': 'attribute_not_exists(sk)'}}


def setting_key(which: str, sort_key: str, workspace: WorkspaceScope | None) -> dict[str, str]:
    """One setting row's key: ``setting_partition`` and ``sort_key``."""
    return {'pk': setting_partition(which, workspace), 'sk': sort_key}


def registry_entry(which: str, workspace: WorkspaceScope, at: str) -> dict[str, Any]:
    """The registry row naming the workspace's ``which`` partition, as a transaction's ``Update``: created by the
    first save, its ``created_at`` kept by every later one."""
    return {'Update': {'Key': {'pk': agent_registry_pk(workspace), 'sk': f'{REGISTRY_PREFIX}{which}'},
                       'UpdateExpression': 'SET created_at = if_not_exists(created_at, :at)',
                       'ExpressionAttributeValues': {':at': at}}}


def transact_setting(table: Any, entries: Sequence[Mapping[str, Any]], *, which: str,
                     workspace: WorkspaceScope | None, at: str) -> None:
    """One ``TransactWriteItems`` of a setting's ``entries`` (each ``{action: body}``, no ``TableName``), sent as every
    voc-agents transaction is (shared/agents_store.py ``transact``): through the table's client without a workspace
    (the request sent before), through the workspace's view in one, with the partition's registry row
    (``registry_entry``)."""
    sent = [dict(entry) for entry in entries]
    if workspace is not None:
        sent.append(registry_entry(which, workspace, at))
    agents_store.transact(table, sent, workspace=workspace)


def read_setting(table: Any, which: str, sort_key: str, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """One setting row as last saved (strongly consistent), {} when never saved."""
    key = setting_key(which, sort_key, workspace)
    if workspace is None:
        return table.get_item(Key=key, ConsistentRead=True).get('Item') or {}
    return ws_table(workspace, table).get_item(key, ConsistentRead=True).get('Item') or {}

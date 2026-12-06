"""The engineering agents' settings rows in voc-agents, the deployment's or a workspace's (docs/multi-workspace.md, the
project plan 3g3-c; slice c1).

Two settings, each one partition with its ``LOG#`` history rows: the hard cap's (``engineering``,
engineering/settings.py) and the setup guide's (``engineering_setup``, shared/agents_engineering_setup_routes.py).
Without a workspace, the deployment's ``SETTINGS#engineering`` and ``SETTINGS#engineering_setup``, every request as
before. In a workspace, ``WS#{ws}#SETTINGS#engineering`` and ``WS#{ws}#SETTINGS#engineering_setup``
(shared/ws_repo.py ``engineering_settings_pk``), every call through the workspace's view (a key outside it refused
before DynamoDB), and each save's transaction also writes the partition's registry row, ``ENGINEERING#{which}`` in
``WS#{ws}#AGENT_REGISTRY``, so the hard delete's ``agents`` sweep and the export find the partition.

Light on purpose: the runtime imports engineering/settings.py, which imports this, so nothing here reaches the request
resolution (shared/engineering_workspace.py does).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final

from shared.ws_repo import WorkspaceScope, agent_registry_pk, engineering_settings_pk, ws_table

__all__ = ['read_setting', 'setting_key', 'transact_setting']

#: The deployment's partition of each setting.
_DEPLOYMENT_PARTITIONS: Final = {'engineering': 'SETTINGS#engineering',
                                 'engineering_setup': 'SETTINGS#engineering_setup'}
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
    """One ``TransactWriteItems`` of a setting's ``entries`` (each ``{action: body}``, no ``TableName``): through the
    table's client without a workspace (the request sent before), through the workspace's view in one, with the
    partition's registry row (``registry_entry``)."""
    # jscpd:ignore-start — the same two sends as shared/agents_store.py `_transact`, kept here so this function
    # writes itself: py_stored_attrs follows a setting's dicts only into a function that writes, and
    # lambda/shared/test/test_ws_raw_access.py counts this module's own raw calls.
    if workspace is not None:
        ws_table(workspace, table).transact_write_items([*entries, registry_entry(which, workspace, at)])
        return
    table.meta.client.transact_write_items(TransactItems=[
        {action: {'TableName': table.name, **body} for action, body in entry.items()} for entry in entries])
    # jscpd:ignore-end of the accepted pair


def read_setting(table: Any, which: str, sort_key: str, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """One setting row as last saved (strongly consistent), {} when never saved."""
    key = setting_key(which, sort_key, workspace)
    if workspace is None:
        return table.get_item(Key=key, ConsistentRead=True).get('Item') or {}
    return ws_table(workspace, table).get_item(key, ConsistentRead=True).get('Item') or {}

"""voc-agents as one scope's engineering settings partition (8.00.00 per workspace, W5b; D8), for the rows the Kiro API
key keeps beside the hard cap: its state (``KIRO_KEY``), its models listing's lock (``KIRO_MODELS``) and its audit.

``settings_view(table)`` reads the running scope (shared/engineering_parameters.py ``credentials_workspace_id``, the
same rule the key's parameter follows, so a state row and the parameter it describes are always one scope's):

* the deployment's own scope: the table as it is, the rows in ``SETTINGS#engineering`` and the audit in
  ``AUDIT#engineering``, byte for byte as before;
* a workspace's: every key through the workspace's view (shared/ws_repo.py ``ws_table``: a key outside it is refused
  before DynamoDB), the rows and the audit (``AUDIT#`` sort keys) in its own ``WS#{ws}#SETTINGS#engineering``
  (shared/engineering_settings_rows.py ``setting_partition``), and before each write the partition's registry row
  (``ENGINEERING#engineering`` in ``WS#{ws}#AGENT_REGISTRY``, created once, kept after), so the hard delete's agents
  sweep and the export find the partition (the export keeps only its ``HARD_CAP`` and ``LOG#`` rows: none of these).

The view answers boto3's ``get_item(Key=…)`` and ``put_item(Item=…, ConditionExpression=…)``, so the key's modules
(and shared/audit_rows.py ``put_new_audit_row``) call it as they called the table. ``raw`` is the table itself, for the
listings' results (``KIRO_LISTING#engineering`` / ``<listing id>``, a workspace's ``KIRO_LISTING#<ws>`` since W7d:
shared/engineering_kiro_listing.py ``listing_partition``; one row per listing, read only once the scope's own lock
names it).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final

from shared.audit_rows import put_new_audit_row
from shared.engineering_parameters import credentials_workspace_id
from shared.engineering_settings_rows import registry_entry, setting_partition
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message, ws_table

__all__ = ['DEPLOYMENT_AUDIT_PK', 'SettingsView', 'as_view']

#: The deployment's engineering audit partition (its sort keys ``<at>#<id>#<status>``).
DEPLOYMENT_AUDIT_PK: Final = 'AUDIT#engineering'
#: A workspace's audit rows' sort key prefix, in its own settings partition.
WORKSPACE_AUDIT_PREFIX: Final = 'AUDIT#'


@dataclass(frozen=True)
class SettingsView:
    """One scope's engineering settings rows in voc-agents (the module docstring)."""

    raw: Any
    workspace: WorkspaceScope | None
    clock: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))

    @property
    def partition(self) -> str:
        """``SETTINGS#engineering``, or the workspace's ``WS#{ws}#SETTINGS#engineering``."""
        return setting_partition('engineering', self.workspace)

    def audit_key(self, sort_key: str) -> dict[str, str]:
        """An audit row's key: the deployment's ``AUDIT#engineering`` / ``sort_key``, or in the workspace's own
        partition ``AUDIT#<sort_key>``."""
        if self.workspace is None:
            return {'pk': DEPLOYMENT_AUDIT_PK, 'sk': sort_key}
        return {'pk': self.partition, 'sk': f'{WORKSPACE_AUDIT_PREFIX}{sort_key}'}

    def put_audit(self, kind: str, status: str, *, by: str, at: datetime, row_id: str,
                  extra: Mapping[str, Any] | None = None) -> None:
        """One create-only audit row under ``audit_key`` (``<at>#<row_id>#<status>``): what, how it went, who and when,
        and the writer's own ``extra`` fields (shared/audit_rows.py ``put_new_audit_row``)."""
        put_new_audit_row(self, {**self.audit_key(f'{at.isoformat()}#{row_id}#{status}'), 'kind': kind,
                                 'status': status, 'actor': by, 'at': at.isoformat(), **(extra or {})})

    def get_item(self, *, Key: Mapping[str, Any], **kwargs: Any) -> dict[str, Any]:
        if self.workspace is None:
            return self.raw.get_item(Key=dict(Key), **kwargs)
        return ws_table(self.workspace, self.raw).get_item(Key, **kwargs)

    def put_item(self, *, Item: Mapping[str, Any], **kwargs: Any) -> dict[str, Any]:
        if self.workspace is None:
            return self.raw.put_item(Item=dict(Item), **kwargs)
        view = ws_table(self.workspace, self.raw)
        registered = registry_entry('engineering', self.workspace, self.clock().isoformat())['Update']
        view.update_item(registered['Key'], UpdateExpression=registered['UpdateExpression'],
                         ExpressionAttributeValues=registered['ExpressionAttributeValues'])
        return view.put_item(Item, **kwargs)


def settings_view(table: Any, scope: str | None = None) -> SettingsView:
    """voc-agents as ``scope``'s (default: the running one's) engineering settings rows; ``ValueError`` for a scope
    that is neither the deployment's nor a workspace id. A workspace's store scope is the layer's, from the
    engineering scope already resolved (as shared/engineering_runs_scope.py builds it)."""
    workspace_id = credentials_workspace_id(scope)
    return SettingsView(table, None if workspace_id is None else scope_from_message({WORKSPACE_FIELD: workspace_id}))


def as_view(table: Any) -> SettingsView:
    """``table`` when it is a view already, else the running scope's view of it (each public call of the key's modules
    starts here, so a caller passes voc-agents as before)."""
    return table if isinstance(table, SettingsView) else settings_view(table)

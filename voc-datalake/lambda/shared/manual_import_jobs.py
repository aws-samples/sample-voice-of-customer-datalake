"""Where a paste's parse job row is kept (``POST /scrapers/manual/parse``: api/manual_import_handler.py writes it,
api/manual_import_processor.py fills it in, the status read and the confirm read it back; ttl one hour).

The deployment's job stays ``MANUAL_IMPORT#{job}`` / ``JOB``, as before. A workspace's is kept in that workspace's own
partition since 8.00.00 (G7), ``WS#{ws}#MANUAL_IMPORT`` / ``JOB#{job}``, read and written only through the workspace
layer (shared/ws_repo.py ``ws_table``): its pasted text never sits in a deployment-wide row, another workspace's view
refuses its key before any call, and the workspace's hard delete sweeps the partition (jobs/workspace_delete/sweeps.py
``manual_import_jobs``). One partition per workspace, so the delete finds every job without a Scan; a paste writes
one row there and its parse and confirm update it, far below a partition's limits.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.ws_repo import WorkspaceScope, WorkspaceTable, ws_table

#: The deployment's job rows' partition prefix and sort key (``MANUAL_IMPORT#{job}`` / ``JOB``).
DEPLOYMENT_JOB_PREFIX: Final = 'MANUAL_IMPORT#'
JOB_SK: Final = 'JOB'
#: A workspace's job partition's part (``WS#{ws}#MANUAL_IMPORT``), each job a row ``JOB#{job}`` in it.
MANUAL_IMPORT_JOBS_PK: Final = 'MANUAL_IMPORT'


def job_key(job_id: str, scope: WorkspaceScope | None) -> dict[str, str]:
    """The job row's key: the deployment's ``MANUAL_IMPORT#{job}`` / ``JOB`` (``scope`` None), else
    ``WS#{ws}#MANUAL_IMPORT`` / ``JOB#{job}``."""
    if scope is None:
        return {'pk': f'{DEPLOYMENT_JOB_PREFIX}{job_id}', 'sk': JOB_SK}
    return {'pk': scope.key(MANUAL_IMPORT_JOBS_PK), 'sk': f'{JOB_SK}#{job_id}'}


class PasteJobs:
    """One scope's paste jobs in voc-aggregates: the table itself for the deployment's, its workspace view
    (``ws_table``) for a workspace's, so every key a call names is checked to be in the scope first."""

    def __init__(self, table: Any, scope: WorkspaceScope | None) -> None:
        self._table = table
        self._scope = scope
        self._view: WorkspaceTable | None = None if scope is None else ws_table(scope, table)

    def key(self, job_id: str) -> dict[str, str]:
        """``job_id``'s row key in this scope (``job_key``)."""
        return job_key(job_id, self._scope)

    def get(self, job_id: str, **kwargs: Any) -> dict[str, Any] | None:
        """The job row, or None."""
        key = self.key(job_id)
        found = (self._table.get_item(Key=key, **kwargs) if self._view is None
                 else self._view.get_item(key, **kwargs))
        item = found.get('Item')
        return item if isinstance(item, dict) else None

    def put(self, job_id: str, fields: Mapping[str, Any]) -> None:
        """Write the job row: ``fields`` under ``job_id``'s key (any ``pk`` / ``sk`` among them replaced)."""
        item = {**{name: value for name, value in fields.items() if name not in ('pk', 'sk')}, **self.key(job_id)}
        if self._view is None:
            self._table.put_item(Item=item)
        else:
            self._view.put_item(item)

    def update(self, job_id: str, **kwargs: Any) -> dict:
        """An UpdateItem of the job row (``kwargs`` boto3's: the expressions and their names and values)."""
        key = self.key(job_id)
        if self._view is None:
            return self._table.update_item(Key=key, **kwargs)
        return self._view.update_item(key, **kwargs)

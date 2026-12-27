"""Hand a workspace's late upload to its hard delete (8.00.00, G108; docs/multi-workspace.md, "Export and delete"
step 4; the event: lambda/shared/late_uploads.py).

An S3-triggered ingestor refuses a run in a workspace that is not active (base_ingestor.py ``run_in_workspace``). When
the refused workspace's ``META`` reads ``deleting``, or is gone (its delete swept it), the objects the notification
named may have landed after the delete's ``import_objects`` sweep: this invokes ``voc-workspace-delete``
(``DELETE_FUNCTION``, set only where the hard delete is built) so the delete sweeps the workspace's ``ws/{ws}/`` of the
import bucket again. Nothing is deleted here: the ingestor's role cannot delete in the import bucket (TENETS.md D5:
the delete deletes).

Any other status (``migrating``: the migration's own copies into default; ``active`` again: a cancelled delete)
hands nothing. Without ``DELETE_FUNCTION`` (the hard delete off) nothing is read or sent. A failed status read or
invoke raises, so Lambda retries the S3 event (its records run again; their duplicates are skipped downstream).
"""
from __future__ import annotations

import os
from typing import Final

from shared.aws import get_dynamodb_resource, invoke_lambda_async
from shared.ingest_tables import ingest_table
from shared.late_uploads import late_upload_event
from shared.logging import logger, metrics
from shared.ws_repo import DELETING, WorkspaceScope, workspace_status

#: The delete job's name (lib/stacks/ingestion-late-uploads.ts), only where the hard delete is built.
DELETE_FUNCTION: Final = os.environ.get("DELETE_FUNCTION", "")
WORKSPACES_TABLE: Final = os.environ.get("WORKSPACES_TABLE", "")
#: The statuses whose late objects are the delete's: deleting, or no ``META`` (None) once the delete swept it.
_HANDED_STATUSES: Final = (DELETING, None)


def hand_late_uploads(scope: WorkspaceScope, objects: int) -> bool:
    """Invoke the workspace's delete for ``objects`` objects that landed in ``scope`` while it is not active; whether
    it was invoked (False: the hard delete is off, or the workspace is neither deleting nor gone)."""
    if not DELETE_FUNCTION or objects <= 0:
        return False
    # Uncached and strongly consistent: the refusal read the status through a container's cache (30 s when not
    # active), and a cancelled delete is active again. The role's META read is held to these attributes.
    status = workspace_status(ingest_table(None, get_dynamodb_resource(), WORKSPACES_TABLE).table, scope)
    if status not in _HANDED_STATUSES:
        return False
    invoke_lambda_async(DELETE_FUNCTION, late_upload_event(scope.ws, objects))
    logger.warning("A refused upload landed in a workspace being deleted: handed to its delete",
                   extra={"workspace_id": scope.ws, "objects": objects})
    metrics.add_metric(name="IngestorLateUploadHanded", unit="Count", value=1)
    return True

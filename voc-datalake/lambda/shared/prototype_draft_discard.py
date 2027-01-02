"""A prototype draft's Discard (docs/prototype-builder.md, part 2): its record, its object, then its job row.

Since 8.00.00 a Discard really deletes the draft (TENETS.md D5: a workspace artifact's delete is real and recorded),
by both routes that discard one: the draft DELETE (``DELETE /projects/{id}/prototypes/{doc}/drafts/{draft}``, what the
MCP tool calls) and the job DELETE the page uses on a draft job (``DELETE /projects/{id}/jobs/{job_id}``). In order:

1. the delete's record, ``AUDIT#delete`` / ``prototype_draft#{[ws#]project#job}`` in the projects table
   (``record_delete_once``: written BEFORE anything is deleted, one row however often the Discard is retried, and a
   Discard whose record cannot be written deletes nothing). Its target names the workspace (``delete_target``), so a
   workspace's record is also copied into its own audit, ``AUDIT#WS#{ws}`` (shared/delete_audit.py);
2. every S3 version of the draft's object, ``prototypes/{project}/drafts/{job}.html`` (a workspace's under
   ``ws/{ws}/``), the one key exactly (``delete_every_version``; the projects API already holds the version deletes
   on its prototype prefixes, lib/stacks/api-projects-lambda.ts). A listing or a delete that fails raises, so the job
   row stays and the Discard can be asked again; a version the bucket refuses is logged and counted
   (``PrototypeDraftVersionsRefused``), the rest of the Discard goes on;
3. the job row, by the caller (the draft GET and Apply then answer 404).

A draft discarded in the instant between its job recording the draft's detail and writing its object keeps that
object (the job writes it after this Discard's delete): no route reaches it, and the project's delete sweeps it.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.delete_audit import delete_target, record_delete_once, scoped_record_id
from shared.exceptions import ConfigurationError
from shared.logging import logger, metrics
from shared.prototype_drafts import DRAFT_JOB_TYPE
from shared.prototypes import prototype_draft_s3_key
from shared.s3_versions import delete_every_version
from shared.ws_repo import WorkspaceScope

#: The delete record's kind (``AUDIT#delete``'s ``kind``).
DRAFT_DELETE_KIND: Final = 'prototype_draft'


def is_draft_job(job: Mapping[str, Any] | None) -> bool:
    """Whether ``job`` is a prototype draft's job row (any status: a draft still being made is discarded too)."""
    return isinstance(job, Mapping) and job.get('job_type') == DRAFT_JOB_TYPE


def discard_draft_objects(projects_table: Any, s3: Any, bucket: str, project_id: str, job_id: str, *,
                          actor: Mapping[str, str] | None, workspace: WorkspaceScope | None) -> int:
    """Record the draft's delete, then delete every version of its object; the versions the bucket refused.

    Raises when the record cannot be written (nothing is deleted then) or the bucket cannot be listed or asked: the
    caller keeps the job row, so the Discard can be retried. The job row itself is the caller's to delete.
    """
    if not bucket:
        raise ConfigurationError('Prototype storage not configured')
    record_delete_once(projects_table, kind=DRAFT_DELETE_KIND,
                       record_id=scoped_record_id(workspace, project_id, job_id),
                       target=delete_target(workspace, project_id=project_id, draft_id=job_id), actor=actor)
    key = prototype_draft_s3_key(project_id, job_id, workspace=workspace)
    refused = delete_every_version(s3, bucket, key, exact=True)
    if refused:
        logger.warning('Some versions of a discarded prototype draft could not be deleted',
                       extra={'project_id': project_id, 'draft_id': job_id, 'refused': refused})
        metrics.add_metric(name='PrototypeDraftVersionsRefused', unit='Count', value=refused)
    return refused

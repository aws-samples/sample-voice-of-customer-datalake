"""An admin's resolution of an erasure job's participants part (8.00.00; TENETS.md D5, docs/source-policies.md).

An erasure by email without a source whose participants part did not finish (its row says ``participants_complete:
false``: a person refused, a guard's index row kept, or a malformed row skipped) is tried again by the worker itself
(jobs/retention/participants.py, ``RETRY_ROUNDS`` more passes once its walk ended) and by every later erasure of the
address. When it still cannot finish (an operator mended a row by hand, or the admin decided otherwise), an admin of
the job's scope resolves it with a reason (``POST /settings/erasure/{job_id}/resolve-participants``), so the job ends
either complete or explicitly resolved, never silently:

1. the job is read in the request's scope (the deployment's ``JOB#erasure`` or the workspace's own
   ``WS#{ws}#JOB#erasure``, through the workspace layer): 404 for none, 409 ``already_resolved`` for a job resolved
   already and 409 ``not_resolvable`` for one that has not completed or whose participants part is not false;
2. the resolution is recorded first, put once (a retry, or a second admin at the same time, finds the row and goes on
   with what it holds): in the deployment's ``AUDIT#erasure_resolutions`` / ``{job_id}`` (voc-aggregates), or for a
   workspace's job in the workspace's own audit ``AUDIT#WS#{ws}`` / ``{finished_at}#{job_id}`` (voc-workspaces, kind
   ``erasure_participants_resolved``); the row holds the job id, its field,
   its legal basis (kept as the job states it), the reason, who and when, and the participants' counts, never the
   erased value or the person;
3. the job row gets ``participants_resolution`` ``{by, at, reason}``, conditional on the job still completed,
   ``participants_complete`` still false and no resolution yet (409 ``already_resolved`` otherwise). The row's
   ``participants_complete`` stays false: the field says what the worker did, the resolution what the admin decided.

The reason follows the legal basis's rules (shared/legal_basis.py ``required_legal_basis``: at most 300 characters and
no personal data): it lands on audit rows kept for good.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.erasure_jobs import job_key, job_partition
from shared.exceptions import ConfigurationError, ConflictError, NotFoundError
from shared.ingest_tables import table_view
from shared.retention import ERASURE_ID_RE, GUARD_MALFORMED_COUNTER, INDEX_KEPT_COUNTER, NOT_ERASED_COUNTER
from shared.workspace import audit_key
from shared.ws_repo import WorkspaceScope

__all__ = ['AUDIT_PK', 'resolve_participants']

#: The job row's field an admin's resolution is kept in.
RESOLUTION_FIELD: Final = 'participants_resolution'
#: The deployment's record of each resolution (voc-aggregates, one row per job).
AUDIT_PK: Final = 'AUDIT#erasure_resolutions'
#: A workspace's record's kind in its own audit (``AUDIT#WS#{ws}``).
AUDIT_KIND: Final = 'erasure_participants_resolved'
#: The job row's field the worker writes (jobs/retention/runs.py ``participant_fields``).
PARTICIPANTS_COMPLETE: Final = 'participants_complete'
_COUNTS: Final = (NOT_ERASED_COUNTER, INDEX_KEPT_COUNTER, GUARD_MALFORMED_COUNTER)
_NOT_FOUND: Final = 'Erasure job not found'
_ALREADY: Final = "This erasure's participants part is already resolved"
_NOT_RESOLVABLE: Final = ("Only a completed erasure whose participants part did not finish can be resolved; run the "
                          'erasure again first')


def _count(value: Any) -> int:
    """A counter of the job row as the record keeps it: a whole number 0 or more (a bool or anything else is 0)."""
    if isinstance(value, bool):
        return 0
    try:
        return max(int(value or 0), 0)
    except (TypeError, ValueError, OverflowError):
        return 0


def _job(table: Any, job_id: str, scope: WorkspaceScope | None) -> dict[str, Any] | None:
    """The job row in ``scope``'s own job partition (one strongly consistent Query of its key), or None."""
    if not ERASURE_ID_RE.match(job_id):
        return None
    found = table_view(scope, table).query(
        'pk', job_partition(scope), sort_condition='#sk = :id', ExpressionAttributeNames={'#sk': 'sk'},
        ExpressionAttributeValues={':id': job_id}, ConsistentRead=True).get('Items') or []
    return dict(found[0]) if found and isinstance(found[0], Mapping) else None


def _record_fields(job: Mapping[str, Any], resolution: Mapping[str, str]) -> dict[str, Any]:
    """What a resolution's audit row holds: the job's ids and legal basis, the resolution, the counts left."""
    return {
        'job_id': str(job.get('job_id') or job.get('sk')), 'field': str(job.get('field') or ''),
        'legal_basis': str(job.get('legal_basis') or ''), **resolution,
        **{counter: _count(job.get(counter)) for counter in _COUNTS},
    }


def _workspace_record_key(ws: str, job: Mapping[str, Any]) -> dict[str, str]:
    """The key of a workspace job's resolution record in ``AUDIT#WS#{ws}``: ``{finished_at}#{job_id}``, the job's own
    finish time (the audit's ``{iso}#…`` sort key form) and its id, the same for every try, so a retry finds the row it
    wrote instead of writing a second one. So a reader ordering the workspace's audit by its sort key finds the
    resolution at the job's finish, not when it was resolved: the row's ``at`` says that (REVIEW-3 retention-01, kept:
    a key taken from the resolution's own time would differ between a retry and a second admin, two rows for one job)."""
    finished = str(job.get('finished_at') or job.get('created_at') or '')
    return {'pk': audit_key(ws), 'sk': f"{finished}#{job.get('job_id') or job.get('sk')}"}


def _put_once(table: Any, key: Mapping[str, str], item: Mapping[str, Any], resolution: dict[str, str]) -> dict[str, str]:
    """Put the record at ``key`` once (``attribute_not_exists``); a record there already (a retry whose job update was
    lost, or a second admin at the same time) is read back and its resolution goes on."""
    try:
        table.put_item(Item={**item, **key}, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        stored = table.get_item(Key=dict(key), ConsistentRead=True).get('Item') or {}
        return {name: str(stored.get(name) or resolution[name]) for name in resolution}
    return resolution


def _record(table: Any, workspaces_table: Any, job: Mapping[str, Any], scope: WorkspaceScope | None,
            resolution: dict[str, str]) -> dict[str, str]:
    """Write the resolution's audit row before the job changes; the resolution that holds (a retry's own row)."""
    fields = {'kind': AUDIT_KIND, **_record_fields(job, resolution)}
    if scope is None:
        return _put_once(table, {'pk': AUDIT_PK, 'sk': str(job.get('sk'))}, fields, resolution)
    if workspaces_table is None:
        raise ConfigurationError('Workspaces table not configured')
    return _put_once(workspaces_table, _workspace_record_key(scope.ws, job), fields, resolution)


def resolve_participants(table: Any, workspaces_table: Any, job_id: str, *, scope: WorkspaceScope | None,
                         by_sub: str, reason: str, now: str) -> dict[str, str]:
    """Resolve ``job_id``'s participants part in ``scope`` (the module docstring): its ``{by, at, reason}``."""
    job = _job(table, job_id, scope)
    if job is None:
        raise NotFoundError(_NOT_FOUND)
    if job.get(RESOLUTION_FIELD) is not None:
        raise ConflictError(_ALREADY, code='already_resolved')
    if job.get('status') != 'completed' or job.get(PARTICIPANTS_COMPLETE) is not False:
        raise ConflictError(_NOT_RESOLVABLE, code='not_resolvable')
    resolution = _record(table, workspaces_table, job, scope, {'by': by_sub, 'at': now, 'reason': reason})
    try:
        table_view(scope, table).update_item(
            job_key(job_id, scope), UpdateExpression='SET #res = :res',
            ConditionExpression='#st = :done AND #pc = :no AND attribute_not_exists(#res)',
            ExpressionAttributeNames={'#res': RESOLUTION_FIELD, '#st': 'status', '#pc': PARTICIPANTS_COMPLETE},
            ExpressionAttributeValues={':res': resolution, ':done': 'completed', ':no': False})
    except ClientError as error:
        if is_conditional_check_failure(error):
            raise ConflictError(_ALREADY, code='already_resolved') from error
        raise
    return resolution

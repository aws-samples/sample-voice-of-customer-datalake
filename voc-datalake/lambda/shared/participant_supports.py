"""A participant erased by id loses their feedback-board +1s too (8.00.00, G103; TENETS.md D5; docs/participants.md
-> Erasure).

``DELETE /participants/people/{id}`` erases one person from voc-participants (shared/participants_erasure.py). Their
+1s on the scope's feedback boards (voc-feature-requests) are keyed by an id derived from their address and keep it,
and a later promote of the request would make them a participant again. Re-keying a +1 is an erasure's work, and only
``voc-retention`` does it (D5: the one deleter, its tombstones and its job's report): so the route, which knows the
person's stored address, starts ONE erasure job of that address limited to the boards' own source
(``feature_requests``, shared/feature_requests_raw.py ``erasure_reaches_boards``), under the same legal basis, in the
same scope, before it erases the person, exactly as Administration -> Privacy & access would start it
(api/settings_handler.py ``start_erasure_route``): the job row (``JOB#erasure``, a workspace's own
``WS#{ws}#JOB#erasure`` under its one-live-erasure lock: 409 while another runs there, before anything changes), then
the asynchronous invoke of ``RETENTION_FUNCTION``. The job re-keys the person's +1s without their address and removes
it from the requests they filed, their customer contacts and the scope's list audiences (jobs/retention/boards.py),
and it is listed with the scope's other erasures (its ``started_by`` the admin; the row also keeps
``origin: participant``).

Load: the job's items phase reads voc-feedback for that source (the deployment's: one Scan; a workspace's: its day
walk), its boards phase the scope's boards (the deployment's: one Scan of voc-feature-requests; a workspace's: its
listings). An erasure by id is rare and admin-only.
"""
from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from shared.digests import sha256_hex
from shared.erasure_jobs import job_partition
from shared.erasure_scope import fail_unstarted_job, job_event, put_job_row, scoped_job_row
from shared.exceptions import ConfigurationError, ServiceError
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.logging import logger
from shared.retention import ERASURE_JOB_PREFIX
from shared.workspace import WorkspaceContext

__all__ = ['ORIGIN', 'RETENTION_FUNCTION_ENV', 'start_supports_erasure', 'stored_address']

RETENTION_FUNCTION_ENV: Final = 'RETENTION_FUNCTION'
#: What the job row says started it (beside ``started_by``): a participant's erasure by id.
ORIGIN: Final = 'participant'
_FIELD: Final = 'email'


def start_supports_erasure(aggregates: Any, email: str, *, legal_basis: str, started_by: str, started_by_sub: str,
                           context: WorkspaceContext | None,
                           invoke: Callable[[str, dict[str, Any]], Any]) -> dict[str, Any]:
    """Start the boards-limited erasure of ``email`` (the person's stored address) in the request's scope
    (``context``: its resolved membership, None for the deployment's), and return its job row. ConflictError while
    another erasure runs in the workspace (nothing written); ServiceError when the worker cannot be started (the job
    marked failed, the lock freed)."""
    function = os.environ.get(RETENTION_FUNCTION_ENV, '')
    if not function or aggregates is None:
        raise ConfigurationError('Retention worker not configured')
    value = email.strip().lower()
    now = datetime.now(UTC)
    job = _job_row(value, legal_basis, started_by, started_by_sub, context, aggregates, now)
    put_job_row(aggregates, job, context, now)
    try:
        invoke(function, job_event(job['job_id'], value, context))
    except Exception as exc:
        logger.warning('Failed to start the erasure worker', extra={'error_type': type(exc).__name__})
        fail_unstarted_job(aggregates, job, context, datetime.now(UTC))
        raise ServiceError('Failed to start the erasure of the person\'s board +1s') from exc
    logger.info('Erasure job started', extra={'job_id': job['job_id'], 'field': _FIELD, 'origin': ORIGIN})
    return job


def _job_row(value: str, legal_basis: str, started_by: str, started_by_sub: str, context: WorkspaceContext | None,
             aggregates: Any, now: datetime) -> dict[str, Any]:
    """The row as the settings API writes one (api/settings_handler.py ``_new_erasure_job``): a fresh erasure of its
    own (its ``erasure_id`` its job id), the value's hash only, never the value."""
    job_id = f'{ERASURE_JOB_PREFIX}{int(now.timestamp() * 1000):012x}'
    digest = sha256_hex(value)
    row: dict[str, Any] = {
        'pk': job_partition(None), 'sk': job_id, 'job_id': job_id, 'status': 'queued', 'field': _FIELD,
        'value_hash': digest, 'legal_basis': legal_basis, 'deleted_items': 0, 'deleted_objects': 0,
        'started_by': started_by, 'created_at': now.isoformat(), 'erasure_id': job_id, 'restart_hash': digest,
        'source': FEATURE_REQUESTS_SOURCE, 'origin': ORIGIN}
    if started_by_sub:
        row['started_by_sub'] = started_by_sub
    return scoped_job_row(row, context, aggregates)


def stored_address(person: Mapping[str, Any]) -> str | None:
    """The person's address as their row stores it (``email_lc``, else ``email``), None when it holds none."""
    for field in ('email_lc', 'email'):
        value = person.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
    return None

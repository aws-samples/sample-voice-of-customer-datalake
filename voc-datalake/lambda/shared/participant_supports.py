"""A participant erased by id loses their feedback-board +1s too (8.00.00, G103; TENETS.md D5; docs/participants.md
-> Erasure).

``DELETE /participants/people/{id}`` erases one person from voc-participants (shared/participants_erasure.py). Their
+1s on the scope's feedback boards (voc-feature-requests) are keyed by an id derived from their address and keep it,
and a later promote of the request would make them a participant again. Re-keying a +1 is an erasure's work, and only
``voc-retention`` does it (D5: the one deleter, its tombstones and its job's report): so the route, which knows the
person's stored address, starts ONE erasure of that address limited to the boards' own source (``feature_requests``,
shared/feature_requests_raw.py ``erasure_reaches_boards``), under the same legal basis, in the same scope, before it
erases the person.

(8.00.00, review cdk-02) It starts it THROUGH the settings API, the one API role that writes an erasure job row and
starts voc-retention: a synchronous invoke of ``voc-settings-api``'s ``POST /settings/erasure`` (shared/mcp_delegate.py
``call_domain``) as the caller, with the caller's own verified claims and the resolved workspace as ``X-Workspace-Id``
(never a body field), and ``origin: participant``. The settings route's own gate decides (the deployment's ``admins``,
or the workspace's member admins: an erasure cannot be undone, so a platform admin who entered the workspace without
being one of its admins, or a delegated caller, is refused there, as in Administration -> Privacy & access), writes the
job row (its ``started_by`` the caller, its one-live-erasure lock in a workspace) and starts the worker. Its answer is
the route's: a 409 while another erasure runs in the workspace (with the running job), its 4xx as they are, anything
else a 500, and nothing is erased before it answered 202. The engagement role holds no erasure job write and no
invoke of voc-retention for this.

Load: one synchronous invoke per erasure by id (rare and admin-only); the job's own load is the settings route's.
"""
from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from typing import Any, Final

from shared import mcp_delegate
from shared.exceptions import (
    ApiError,
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    ServiceError,
    ServiceUnavailableError,
    TooManyRequestsError,
    ValidationError,
)
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.logging import logger
from shared.mcp_delegate import DelegationUnavailable, DomainCall, DomainResult
from shared.workspace import WorkspaceContext

__all__ = ['ORIGIN', 'is_participant_erasure', 'start_supports_erasure', 'stored_address']

#: What the job row says started it (beside ``started_by``): a participant's erasure by id. The settings route takes it
#: only with ``field: email`` and ``source: feature_requests`` (``is_participant_erasure``).
ORIGIN: Final = 'participant'
#: The settings API's function name (lib/stacks/api-participants-lambda.ts, by name).
SETTINGS_FUNCTION_ENV: Final = 'SETTINGS_FUNCTION'
_FIELD: Final = 'email'
_PATH: Final = '/settings/erasure'
_NOT_STARTED: Final = "Failed to start the erasure of the person's board +1s"
#: The settings route's refusals, re-raised as they are (any other answer is a server error).
_REFUSALS: Final[Mapping[int, type[ApiError]]] = {
    400: ValidationError, 403: AuthorizationError, 404: NotFoundError, 409: ConflictError,
    429: TooManyRequestsError, 503: ServiceUnavailableError,
}

Call = Callable[..., DomainResult]


def is_participant_erasure(field: object, source: object) -> bool:
    """Whether an erasure of ``field`` in ``source`` may carry ``origin: participant``: the boards erasure of an
    address only (the settings route's check, api/settings_handler.py ``_erasure_request``)."""
    return field == _FIELD and source == FEATURE_REQUESTS_SOURCE


def _claims(event: Mapping[str, Any]) -> dict[str, str]:
    """The caller's verified authorizer claims, as API Gateway gave them to this request (text values only)."""
    context = event.get('requestContext')
    authorizer = context.get('authorizer') if isinstance(context, Mapping) else None
    claims = authorizer.get('claims') if isinstance(authorizer, Mapping) else None
    if not isinstance(claims, Mapping):
        return {}
    return {str(name): value for name, value in claims.items() if isinstance(value, str)}


def _refusal(result: DomainResult) -> ApiError:
    """The settings route's answer as this route's error: its message, code and details kept for a refusal."""
    body = result.payload if isinstance(result.payload, Mapping) else {}
    message = body.get('error')
    text = message if isinstance(message, str) and message else 'The erasure of the person\'s board +1s was refused'
    error_type = _REFUSALS.get(result.status_code)
    if error_type is None:
        return ServiceError(_NOT_STARTED)
    code = body.get('code')
    details = {key: value for key, value in body.items() if key not in {'success', 'error', 'code', 'message'}}
    return error_type(text, code=code if isinstance(code, str) else None, details=details or None)


def start_supports_erasure(event: Mapping[str, Any], email: str, *, legal_basis: str,
                           context: WorkspaceContext | None, call: Call | None = None) -> dict[str, Any]:
    """Start the boards-limited erasure of ``email`` (the person's stored address) through the settings API, as the
    caller of ``event``, in the request's scope (``context``: its resolved membership, None for the deployment's), and
    return the settings route's job view. The route's refusal re-raised (a 409 while another erasure runs in the
    workspace); ServiceError when it cannot be reached or fails; ConfigurationError without the settings API. ``call``:
    shared/mcp_delegate.py ``call_domain`` unless a test gives its own."""
    function = os.environ.get(SETTINGS_FUNCTION_ENV, '')
    if not function:
        raise ConfigurationError('Settings API not configured')
    body = {'field': _FIELD, 'value': email.strip().lower(), 'source': FEATURE_REQUESTS_SOURCE,
            'legal_basis': legal_basis, 'origin': ORIGIN}
    domain = call or mcp_delegate.call_domain  # read at call time (a stand-in swapped there is seen)
    try:
        result = domain(DomainCall(function_name=function, method='POST', path=_PATH, body=body),
                        claims=_claims(event), workspace=context.ws if context is not None else None)
    except DelegationUnavailable as exc:
        logger.warning('The settings API did not start the erasure', extra={'error_type': type(exc).__name__})
        raise ServiceError(_NOT_STARTED) from exc
    if not result.ok:
        raise _refusal(result)
    job = result.payload.get('job') if isinstance(result.payload, Mapping) else None
    if not isinstance(job, Mapping):
        raise ServiceError(_NOT_STARTED)
    logger.info('Erasure job started', extra={'job_id': job.get('job_id'), 'field': _FIELD, 'origin': ORIGIN})
    return dict(job)


def stored_address(person: Mapping[str, Any]) -> str | None:
    """The person's address as their row stores it (``email_lc``, else ``email``), None when it holds none."""
    for field in ('email_lc', 'email'):
        value = person.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
    return None

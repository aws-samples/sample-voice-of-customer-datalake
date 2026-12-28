"""
Shared API utilities for VoC Lambda functions.
Provides common helpers, encoders, validators, and decorators.
"""

import json
import os
import re
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Final

from aws_lambda_powertools.event_handler import APIGatewayRestResolver, CORSConfig, Response, content_types

from shared import deployment_freeze, deployment_freeze_routes, http_cache
from shared.app_clients import require_app_client
from shared.caller_claims import first_claim
from shared.categories_key import CATEGORIES_SETTINGS_KEY
from shared.category_override import redact_category_overrides
from shared.deployment_freeze import DeploymentMoving
from shared.e2e_tag import with_test_run_tag
from shared.earliest_date import parse_iso_date
from shared.exceptions import (
    ApiError,
    AuthenticationError,
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    PayloadTooLargeError,
    ServiceError,
    TooManyRequestsError,
    ValidationError,
)

# Date-basis values live in shared.feedback (the data layer) so job Lambdas
# don't import API-resolver machinery for constants; re-exported here for
# API handlers and backward compatibility.
from shared.feedback import (
    DATE_BASIS_IMPORTED,
    DATE_BASIS_REVIEW,
    validate_date_basis,
)
from shared.invocation_cost import measure_invocation_cost
from shared.logging import logger, metrics, tracer
from shared.model_profile import profile_for_groups, profile_from_job_event, with_model_profile
from shared.project_access import ADMIN_GROUP
from shared.workspace_config import get_config_item
from shared.ws_repo import WorkspaceScope


def decimal_default(obj):
    """JSON serializer for Decimal types.

    Use with json.dumps: json.dumps(data, default=decimal_default)
    """
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


# The most personas one generation may produce. Lives here rather than beside
# validate_persona_count because two other places size themselves against it: the avatar
# fan-out's max_workers and the image-model client's connection pool. Those were
# independent literals whose only link was a comment, and a comment cannot fail CI — so
# raising this ceiling used to silently halve the fan-out benefit while every test passed.
MAX_PERSONAS_PER_GENERATION = 10

# The shortest text search `/feedback/search` will run. Lives here, beside
# MAX_PERSONAS_PER_GENERATION and for the same reason, because THREE places size
# themselves against it and two of them are in other files: the route that
# enforces it, the MCP tool's `inputSchema.minLength` plus the sentence in its
# description that states it, and the frontend's own `FEEDBACK_SEARCH_MIN_CHARS`
# gate (`api/feedbackSearch.ts`).
#
# 🔑 The bound was previously the bare literal `2` in the route and a claim in
# English in the MCP tool description, with nothing declaring it — so the tool
# advertised "must be at least 2 characters" while its schema accepted `"a"`, the
# route answered `{'count': 0}` to it, and a model read that as "no customer
# mentioned this". A prose promise cannot fail CI.
SEARCH_QUERY_MIN_LENGTH = 2

# The longest window any route will honour, and `validate_days`' ceiling.
#
# Nothing is ever deleted (feedback items and aggregate rows carry no TTL), so the
# ceiling is a sanity bound on the integer rather than a retention horizon: ~27
# years. The frontend's `MAX_CUSTOM_DAYS` and the stream contract's maximum are
# the same number (`frontend/src/api/daysWindow.lockstep.test.ts` pins all three).
#
# It no longer bounds a request's DURATION: per-day `gsi1-by-date` walks are cut by
# the wall-clock budget in `shared/time_budget.py` instead, and the responses say so
# (`partial_reason: 'time_budget'`). `api-stack.test.ts` pins THAT budget against the
# metrics Lambda timeout.
MAX_FEEDBACK_WINDOW_DAYS = 9999

# `days=0` means "all time": from the earliest-data watermark to today.
ALL_TIME_DAYS = 0

# What `days=0` resolves to when no watermark exists yet (a deployment that has not
# ingested since the watermark was introduced and has not run
# `scripts/retention/remove_ttl.py --apply`): one year, the widest window the
# routes served before all-time windows existed.
ALL_TIME_FALLBACK_DAYS = 365


def validate_days(
    value: str | int | None,
    default: int = 7,
    min_val: int = ALL_TIME_DAYS,
    max_val: int = MAX_FEEDBACK_WINDOW_DAYS
) -> int:
    """Validate and bound a `days` parameter: 0 (all time) through MAX_FEEDBACK_WINDOW_DAYS.

    A 0 is returned as 0 — callers that walk or sum a window must resolve it to a
    concrete day count with `effective_window_days`.
    """
    return validate_int(value, default=default, min_val=min_val, max_val=max_val)


#: The 400 of a document's or a research's ``days`` window that is no whole number from 0 to 999999 (7.617.00); a
#: window past the 9999-day cap is read as the cap.
DAYS_NOT_A_NUMBER_MESSAGE: Final = 'days must be a whole number from 0 to 999999 (0 = all time)'
#: The 400 of a reprocess's ``days`` that is no integer (settings_handler.py ``_reprocess_days``, which refuses digit
#: strings too: it starts billed work); its range has a message of its own.
DAYS_NOT_AN_INTEGER_MESSAGE: Final = 'days must be an integer (0 = all time)'
#: A research's window when its request names none: the route's, the no-feedback check's and the run's (7.618.00).
RESEARCH_FEEDBACK_DAYS: Final = 30
#: A feedback selection's window when its request names none (api/projects.py ``feedback_filters_from_body``: the
#: feedback preview's and a persona generation's, 7.618.00); the synchronous research fallback is given the
#: research route's stored window instead (api/projects_handler.py ``api_run_research``).
FEEDBACK_REQUEST_DAYS: Final = 30
#: A window as digits: at most six (past the 9999-day cap already, so longer is no window anyone chose), no sign; the
#: same bound for a number.
_WINDOW_DIGITS_RE: Final = re.compile(r'[0-9]{1,6}', re.ASCII)
_WINDOW_MAX: Final = 999_999


def _whole_number(value: int | str) -> bool:
    """Whether ``value`` reads as a window: an int of 0 to six digits (never a bool) or at most six ASCII digits."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return 0 <= value <= _WINDOW_MAX
    return _WINDOW_DIGITS_RE.fullmatch(value.strip()) is not None


def validate_requested_days(value: object, default: int) -> int:
    """A request's ``days`` window, bounded as :func:`validate_days` bounds it; absent or null is ``default``.

    A bool, a negative number, a value that is no whole number or digits past six are a 400
    (:data:`DAYS_NOT_A_NUMBER_MESSAGE`): ``validate_days`` would read ``true`` as 1 day, a negative as all time and an
    unreadable value as ``default``, each a window nobody chose (``validate_int``'s note).
    """
    if value is None:
        return validate_days(None, default=default)
    if isinstance(value, float) and value.is_integer() and 0 <= value <= _WINDOW_MAX:
        return validate_days(int(value), default=default)
    if isinstance(value, int | str) and _whole_number(value):
        return validate_days(value, default=default)
    raise ValidationError(DAYS_NOT_A_NUMBER_MESSAGE)


def effective_window_days(days: int, earliest_date: str | None, today: date) -> int:
    """The concrete number of days a `days` request covers, given the data's history.

    * With a watermark: `0` (all time) and any window reaching past the earliest data
      both become "days since `earliest_date`, inclusive" (at least 1), so an all-time
      request walks exactly the history and no further. Shorter windows are unchanged.
    * Without one (absent or malformed): `days` as given, and `0` falls back to
      `ALL_TIME_FALLBACK_DAYS` — the history length is unknown, so a year is served.

    Never more than MAX_FEEDBACK_WINDOW_DAYS, so a corrupt watermark cannot make
    a window loop unbounded.
    """
    earliest = parse_iso_date(earliest_date)
    if earliest is None:
        return days if days > ALL_TIME_DAYS else ALL_TIME_FALLBACK_DAYS
    history = min(max((today - earliest).days + 1, 1), MAX_FEEDBACK_WINDOW_DAYS)
    return history if days <= ALL_TIME_DAYS else min(days, history)


def requested_window_cutoff(days: int, today: date) -> str:
    """The oldest YYYY-MM-DD a REQUESTED `days` window admits on a basis date; '' for all time.

    `effective_window_days` clamps a window to the import history, which is right for
    WALKING the import-date index (no review is imported before it was written, so the
    clamped import window still holds every review written in the requested window).
    It is wrong as a REVIEW-date cutoff: reviews imported yesterday but written months
    earlier would all fall before "the first import day" and vanish. The basis-date
    filter therefore uses this cutoff, computed from the days the caller asked for:
    none at all for all time (0), else the first day of a `days`-long window ending today.
    """
    if days <= ALL_TIME_DAYS:
        return ''
    return (today - timedelta(days=days - 1)).isoformat()


def validate_limit(
    value: str | int | None,
    default: int = 50,
    min_val: int = 1,
    max_val: int = 100
) -> int:
    """Validate and bound limit parameter. Convenience wrapper around validate_int."""
    return validate_int(value, default=default, min_val=min_val, max_val=max_val)


def validate_int(
    value: str | int | None,
    default: int,
    min_val: int = 1,
    max_val: int = 100
) -> int:
    """Generic integer validation with bounds.

    Returns ``default`` for ``None`` and for anything ``int()`` cannot read, and
    otherwise clamps into ``[min_val, max_val]``. So the contract is "always a
    bounded int, never a raise", which is what every caller relies on.

    ``OverflowError`` is caught alongside ``ValueError``/``TypeError`` because
    ``int(float('inf'))`` raises it, and a non-finite float is reachable wherever a
    request body is parsed: ``json.loads`` is non-strict by default and accepts the
    ``Infinity``/``-Infinity``/``NaN`` literals. Without it the fallback simply did
    not happen for that one input — the exception propagated out of a validator
    documented never to raise, which in a multi-write handler surfaced as a 500
    part way through the work.

    Two things a caller must know, because this cannot decide them here:

    * A ``bool`` is COERCED, not refused: ``isinstance(True, int)`` is true and
      ``int(True)`` is ``1``. Harmless where the result is a page size, wrong where
      it is a value a human is said to have chosen — a flag is not a slider
      position. A caller in the second case must refuse ``bool`` itself, before
      calling this (``validate_bool`` makes the mirror argument). Named as a
      requirement on callers rather than by pointing at one: a shared helper citing
      a particular handler's PRIVATE predicate reads as a dependency it does not
      have, and goes stale the moment that handler renames it.
    * ``default`` is returned for input this could not read, so it is not merely a
      value for "absent" — it is also the value for "unreadable". Where the two
      must be distinguishable, or where the default would read as a deliberate
      choice, check the value before calling rather than reading meaning into what
      comes back.
    """
    try:
        val = int(value) if value is not None else default
        return max(min_val, min(val, max_val))
    except (ValueError, TypeError, OverflowError):
        return default


def validate_bool(value: object, default: bool, field: str = 'value') -> bool:
    """Validate a boolean request field, refusing anything that is not a real bool.

    The other validators here clamp or fall back, which is right for a number whose
    worst case is a bounded value. A boolean has no such middle: coercing an unexpected
    value picks one of the two behaviours silently, and for a flag that gates billed work
    the wrong pick costs money in the direction the caller did not ask for. ``"false"``
    from a form post or an over-eager serialiser is the realistic case.

    Absent (``None``) yields ``default`` — an omitted field must keep behaving as it did
    before the field existed. Note this treats an explicit JSON ``null`` as absent, since
    ``dict.get`` cannot distinguish the two; that is deliberate and harmless, because both
    mean "the caller expressed no preference".

    Raises:
        ValidationError: for any non-boolean value, which the API resolver maps to a 400.
    """
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    # Type name only, not the value: the type is the diagnostic ("you sent a string"),
    # while the value is unbounded caller input and echoing it into a response body buys
    # nothing the caller does not already have.
    raise ValidationError(
        f'{field} must be true or false, got {type(value).__name__}'
    )


#: The most entries a selection list may hold (7.619.00): twice the most categories a deployment can configure
#: (shared/category_config.py ``MAX_CATEGORIES``), as each requested category is a partition read of its own.
MAX_SELECTION_ENTRIES: Final = 100
#: The longest entry a selection list may hold (7.619.00): the longest a stored source platform can be
#: (shared/ingest_schemas.py ``MAX_SOURCE_PLATFORM_LENGTH``; a category is at most ``MAX_CATEGORY_LENGTH``, 128).
MAX_SELECTION_ENTRY_CHARS: Final = 256


def validate_string_list(value: object, field: str) -> list[str]:
    """A selection list a request, an execution input or a project's saved filters carry (``sources``,
    ``categories`` or ``sentiments``), as a new list; absent or null is ``[]``, which every feedback selection reads
    as all.

    Null is read as absent, as :func:`validate_bool` reads it. Anything else that is no list of strings is refused
    (7.618.00; a 400 at a route, a failed run in a research's step), naming the field and, for a value that is no
    list, its type (never the value): a research's report joined a string one character at a time, and raised on a
    null after the run's paid steps. So is a list of more than :data:`MAX_SELECTION_ENTRIES` entries or with an entry
    over :data:`MAX_SELECTION_ENTRY_CHARS` characters (7.619.00): the count is checked before any entry is read.

    Raises:
        ValidationError: for a value that is no list, a list holding anything but strings, or a list past a cap.
    """
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValidationError(f'{field} must be a list of strings, got {type(value).__name__}')
    if len(value) > MAX_SELECTION_ENTRIES:
        raise ValidationError(f'{field} must hold at most {MAX_SELECTION_ENTRIES} entries')
    if not all(isinstance(entry, str) for entry in value):
        raise ValidationError(f'{field} must be a list of strings')
    if any(len(entry) > MAX_SELECTION_ENTRY_CHARS for entry in value):
        raise ValidationError(f'{field} entries must be at most {MAX_SELECTION_ENTRY_CHARS} characters')
    return list(value)


def get_caller_groups(event: dict) -> list[str]:
    """Extract Cognito group memberships from the API Gateway authorizer claims.

    Handles every format API Gateway emits for the ``cognito:groups`` claim:
    a real list, and strings that are comma- or space-separated — including
    the REST-authorizer serialization of the array claim as a
    bracket-wrapped string (``"[admins]"`` / ``"[admins, users]"``).
    """
    try:
        claims = event.get('requestContext', {}).get('authorizer', {}).get('claims', {})
        groups = claims.get('cognito:groups', '')
        if not groups:
            return []
        if isinstance(groups, list):
            return groups
        # REST API Gateway serializes array claims like "[admins, users]".
        cleaned = groups.strip().removeprefix('[').removesuffix(']').strip()
        if not cleaned:
            return []
        if ',' in cleaned:
            return [g.strip() for g in cleaned.split(',')]
        return cleaned.split(' ') if ' ' in cleaned else [cleaned]
    except (AttributeError, TypeError):
        # Only dict/str operations above: a malformed event or claim shape
        # (non-dict level, non-string groups) surfaces as one of these.
        return []


def get_caller_subject(event: dict) -> str:
    """Return the Cognito subject (``sub``) for the authenticated caller.

    The ``sub`` claim is the stable, immutable identifier assigned by Cognito
    at user-creation time.  Unlike a username (which can be reused) or an
    email (which can change), it never refers to a different person.

    The returned value identifies a person and must not be logged.

    Raises:
        AuthorizationError: If the ``sub`` claim is absent or empty.  These
            routes are protected by the Cognito authorizer, so an absent claim
            indicates misconfiguration rather than an anonymous request — the
            handler must fail closed rather than fall back to a shared key.
    """
    request_context = event.get('requestContext')
    authorizer = request_context.get('authorizer') if isinstance(request_context, dict) else None
    claims = authorizer.get('claims', {}) if isinstance(authorizer, dict) else {}
    raw_sub = claims.get('sub') if isinstance(claims, dict) else None
    sub = raw_sub.strip() if isinstance(raw_sub, str) else ''
    if sub:
        return sub
    raise AuthorizationError('Caller identity could not be determined')


def caller_label(event: dict) -> str:
    """Who started a job, for the admins' job view (username, else email, else sub)."""
    return first_claim(event, ('cognito:username', 'username', 'email')) or get_caller_subject(event)


def is_admin(event: dict) -> bool:
    """Whether the caller is in the admins group (Cognito authorizer claims)."""
    return ADMIN_GROUP in get_caller_groups(event)


def require_admin(event: dict) -> None:
    """Raise AuthorizationError (403) unless the caller is in the admins group.

    The Cognito authorizer only proves authentication; org-wide mutations
    (user administration, AI model selection) must also check the group.
    """
    if not is_admin(event):
        raise AuthorizationError('Admin access required')


def create_cors_config(allowed_origin: str | None = None) -> CORSConfig:
    """
    Create standard CORS configuration for API Gateway.

    Args:
        allowed_origin: Override origin, defaults to ALLOWED_ORIGIN env var

    Returns:
        Configured CORSConfig instance
    """
    origin = allowed_origin or os.environ.get("ALLOWED_ORIGIN", "http://localhost:5173")
    return CORSConfig(
        allow_origin=origin,
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-Requested-With",
            "X-Amz-Date",
            "X-Api-Key",
            "X-Amz-Security-Token",
            # The workspace a request acts in (shared/workspace.py WORKSPACE_HEADER; the gateway's preflight
            # lists it too: lib/stacks/api-gateway.ts CORS_ALLOW_HEADERS).
            "X-Workspace-Id",
            # A workspace's public board page names it by slug (shared/request_workspace.py BOARD_WORKSPACE_HEADER).
            "X-Board-Workspace",
        ],
        expose_headers=["Content-Type", "ETag"],
        max_age=300,
        allow_credentials=False,
    )


class CachingRestResolver(APIGatewayRestResolver):
    """The REST resolver plus HTTP revalidation of GET answers (``shared.http_cache``)
    and ``nosniff`` on every answer.

    Applied to the finished proxy response, so the ETag hashes the exact body sent
    and a matching ``If-None-Match`` becomes a bodiless 304 (docs/caching.md).
    """

    def resolve(self, event: Mapping[str, Any], context: Any) -> dict[str, Any]:
        response = super().resolve(event, context)
        http_cache.apply(event, response)
        http_cache.mark_nosniff(response)
        return response


def create_api_resolver(allowed_origin: str | None = None) -> APIGatewayRestResolver:
    """
    Create pre-configured API Gateway resolver with standard CORS and exception handlers.

    Args:
        allowed_origin: Override origin, defaults to ALLOWED_ORIGIN env var

    Returns:
        Configured APIGatewayRestResolver instance with exception handlers registered
        and GET answers tagged for revalidation (ETag / 304, ``shared.http_cache``)
    """
    cors_config = create_cors_config(allowed_origin)
    app = CachingRestResolver(cors=cors_config, enable_validation=True)

    # Register exception handlers for consistent error responses
    _register_exception_handlers(app)
    app.use(middlewares=[_app_clients_only, _refuse_deployment_writes_while_frozen, _redact_response_overrides])

    return app


def _app_clients_only(app: APIGatewayRestResolver, next_middleware):
    """401 for a Cognito token issued to any app client but the SPA's / board's (``shared.app_clients``)."""
    require_app_client(app.current_event.raw_event)
    return next_middleware(app)


def matched_route_key(app: APIGatewayRestResolver) -> str:
    """``"METHOD /path/<param>"`` of the route Powertools matched (its template, as the handlers declare it)."""
    route = app.context.get('_route')
    template = getattr(route, 'path', '')
    return f'{app.current_event.http_method.upper()} {template if isinstance(template, str) else ""}'


def _refuse_deployment_writes_while_frozen(app: APIGatewayRestResolver, next_middleware):
    """While M3's freeze stands, a write in the deployment's scope answers a retryable 503 (``DeploymentMoving``,
    shared/deployment_freeze.py): a write that names no workspace, or one of the routes that write the deployment's
    rows whatever the header says; the routes shared/deployment_freeze_routes.py exempts go on (their reads, the
    control plane, and the row-routed public paths, which check their stored route themselves), but a control-plane
    write that removes no access when its header names the marked workspace. A write that names a workspace is
    refused when the cut-over's mark or the ``default`` slug's guard names that workspace (or either cannot be read,
    docs/multi-workspace.md, "The cut-over mark", step 4); otherwise it goes on, marked so the projects seam refuses
    it if it lands in the deployment's rows after all (``deployment_write_pending``). A read never reads the freeze
    here, but for the GETs that save sessions (``deployment_freeze_routes.writes_on_read``: the voice offers and a
    session's state), which count as writes; a GET that writes as a side effect asks for its own write itself
    (``deployment_freeze.read_may_write``). After the move (a mark row and no freeze), a write naming no workspace
    and every route the deployment owns whatever the header says ask ``deployment_freeze.refuse_after_the_move`` with
    the route's class (``deployment_freeze_routes.class_of``): a moved one answers a non-retryable 409
    ``workspace_required`` (``moved_into_default`` for one that ignores the header), a shared one goes on."""
    event = app.current_event
    route = matched_route_key(app)
    if event.http_method.upper() not in deployment_freeze.WRITE_METHODS and not deployment_freeze_routes.writes_on_read(
            route):
        return next_middleware(app)
    workspace = deployment_freeze.named_workspace(event.raw_event)
    if deployment_freeze_routes.exempt(route):
        # In the marked workspace the control plane's exemption holds for what removes access only.
        if workspace is not None and deployment_freeze_routes.refused_in_the_marked_workspace(route):
            deployment_freeze.refuse_while_frozen(workspace)
        return next_middleware(app)
    if deployment_freeze_routes.always_refused(route) or workspace is None:
        # The freeze's refusal, then after the move (a mark row, no freeze) the route's class, on one read: a moved
        # write naming no workspace and a route that ignores the header answer a non-retryable 409, a shared route
        # goes on; with a header only a route moved even with one is refused (route split, slice A), but an
        # engineering route with the engineering scope's own header once that scope is default's id (3g3-c slice 3a).
        route_class = deployment_freeze_routes.class_of(route)
        if workspace is not None and (route_class != deployment_freeze.ROUTE_MOVED_EVEN
                                      or deployment_freeze_routes.opened_in(route, workspace)):
            route_class = deployment_freeze.ROUTE_SHARED
        deployment_freeze.refuse_after_the_move(route_class, message=deployment_freeze_routes.moved_message(route))
        return next_middleware(app)
    deployment_freeze.refuse_while_frozen(workspace)
    with deployment_freeze.deployment_write_pending():
        return next_middleware(app)


def _redact_response_overrides(app: APIGatewayRestResolver, next_middleware):
    """Strip ``category_override.by_sub`` from every JSON body this API returns.

    See ``shared.category_override``: one choke point for every route, so a raw
    feedback item can never carry the editor's Cognito subject to a client.
    """
    response = next_middleware(app)
    if isinstance(response, Response) and isinstance(response.body, (dict, list)):
        response.body = redact_category_overrides(response.body)
    return response


def _register_exception_handlers(app: APIGatewayRestResolver) -> None:
    """
    Register exception handlers for all custom API exceptions.

    This ensures all API errors return a consistent format:
    {
        "success": false,
        "error": "Human-readable error message"
    }

    Log levels: every 4xx the API answers on purpose (400, 403, 404, 409, 413, 429) is the
    API working as designed, so it is logged at INFO and WARNING stays meaningful for
    operators (System -> Logs lists WARNING lines). A refused authorization ("Admin access
    required", "You do not have permission to ...") is one of them: the caller's role or
    project access decided the answer, nothing failed. The access log still records every
    403 per request. Server faults (5xx) are ERROR.
    """
    for exception_type, status_code, log_level, label, both_keys in _EXCEPTION_ANSWERS:
        app.exception_handler(exception_type)(_exception_answer(status_code, log_level, label, both_keys))


# (exception, HTTP status, logger method, log prefix, the body also carries `message`).
# Powertools picks a handler by walking the raised type's ``__mro__``, so ApiError, the
# catch-all, answers with the exception's own ``status_code`` (None below) for any
# subclass not listed.
_EXCEPTION_ANSWERS: tuple[tuple[type[ApiError], int | None, str, str, bool], ...] = (
    (ValidationError, 400, 'info', 'Validation error', False),
    (NotFoundError, 404, 'info', 'Not found', False),
    # Intentionally covers the SecretUnreadableError SUBCLASS too, with no handler
    # of its own: Powertools resolves a handler by walking `exp_type.__mro__`, and
    # the HTTP answer is the same 500 — only callers that must decide whether to
    # COUNT the failure (see BaseIngestor._report_construction_failure) care which
    # of the two it is.
    (ConfigurationError, 500, 'error', 'Configuration error', False),
    (ServiceError, 500, 'exception', 'Service error', False),
    # An expected refusal (role / project access), not a fault: INFO, like every 4xx above.
    (AuthorizationError, 403, 'info', 'Authorization error', False),
    # A token of a foreign app client (an MCP OAuth client): refused like the authorizer would.
    (AuthenticationError, 401, 'info', 'Authentication error', False),
    (ConflictError, 409, 'info', 'Conflict error', False),
    # A client-side sizing problem, not a fault: logged at INFO (no stack
    # trace) and answered with BOTH keys, because callers parse `error ?? message`.
    (PayloadTooLargeError, 413, 'info', 'Payload too large', True),
    # A configured quota (the participant daily send cap): the caller's answer, not a fault.
    (TooManyRequestsError, 429, 'info', 'Quota reached', False),
    # M3's freeze (shared/deployment_freeze.py): the deployment's write refused on purpose, retryable, with
    # Retry-After: INFO without a stack trace, like a 4xx (a freeze that could not be read is that module's WARNING).
    (DeploymentMoving, 503, 'info', 'Deployment moving', False),
    (ApiError, None, 'exception', 'API error', False),
)


def _exception_answer(status_code: int | None, log_level: str, label: str,
                      both_keys: bool) -> Callable[[ApiError], Response]:
    """The handler for one row of ``_EXCEPTION_ANSWERS``: log, then ``{success: false, error}``."""
    def answer(ex: ApiError) -> Response:
        # The logger method is looked up per call, so a test that patches the module logger sees it.
        getattr(logger, log_level)(f"{label}: {ex.message}")
        body: dict[str, Any] = {'success': False, 'error': ex.message}
        if ex.code is not None:
            body['code'] = ex.code
        body.update(getattr(ex, 'details', None) or {})
        if both_keys:
            body['message'] = ex.message
        # An answer's own headers (DeploymentMoving's Retry-After), when the exception carries any.
        headers = getattr(ex, 'headers', None)
        return Response(
            status_code=ex.status_code if status_code is None else status_code,
            content_type=content_types.APPLICATION_JSON,
            body=json.dumps(body),
            headers=dict(headers) if isinstance(headers, Mapping) else None,
        )
    return answer


def _invocation_model_profile(event: object) -> str | None:
    """The model profile of an API invocation: verified Cognito groups first, then an internal event's field."""
    groups = get_caller_groups(event) if isinstance(event, dict) else []
    return profile_for_groups(groups) or profile_from_job_event(event)


def api_handler(func):
    """
    Combined decorator for Lambda API handlers.

    Applies in order:
    1. logger.inject_lambda_context - Adds request context to logs
    2. tracer.capture_lambda_handler - X-Ray tracing
    3. metrics.log_metrics - CloudWatch metrics with cold start
    4. measure_invocation_cost - one `invocation_cost` CPU line per request
       (innermost, so it is written inside the Powertools context)
    Outermost: with_test_run_tag - `test_run=<run id>` on every line of a request
    whose User-Agent carries the e2e suite's `voc-e2e/<run id>` token, removed
    again for every other request (shared/e2e_tag.py)

    Usage:
        @api_handler
        def lambda_handler(event, context):
            return app.resolve(event, context)

    Innermost of all: the model profile (shared/model_profile.py) — from the verified
    ``cognito:groups`` claim, or the stamped field of an internal (assist / job) event.
    """
    measured = measure_invocation_cost(with_model_profile(_invocation_model_profile)(func))
    return with_test_run_tag(logger)(logger.inject_lambda_context(
        tracer.capture_lambda_handler(
            metrics.log_metrics(capture_cold_start_metric=True)(measured))))


__all__ = [
    'ALL_TIME_DAYS',
    'DATE_BASIS_IMPORTED',
    'DATE_BASIS_REVIEW',
    'DEFAULT_CATEGORIES',
    'MAX_FEEDBACK_WINDOW_DAYS',
    'MAX_PERSONAS_PER_GENERATION',
    'api_handler',
    'create_api_resolver',
    'effective_window_days',
    'get_caller_groups',
    'get_caller_subject',
    'get_configured_categories',
    'requested_window_cutoff',
    'require_admin',
    'validate_bool',
    'validate_date_basis',
    'validate_days',
    'validate_int',
    'validate_limit',
]


# Default categories fallback (used when settings not configured)
DEFAULT_CATEGORIES = [
    'delivery', 'customer_support', 'product_quality', 'pricing',
    'website', 'app', 'billing', 'returns', 'communication', 'other'
]

# Cache for configured categories
#: workspace id (None: the deployment) -> (categories, read at): the categories each scope read last.
_categories_cache: dict[str | None, tuple[list, float]] = {}
CATEGORIES_CACHE_TTL = 300  # 5 minutes


def get_raw_categories_config(aggregates_table, *, workspace: WorkspaceScope | None) -> list[dict]:
    """
    Fetch raw categories config objects of ``workspace`` (the deployment's without one) from DynamoDB
    settings, cached per workspace for ``CATEGORIES_CACHE_TTL`` seconds.

    Returns list of category dicts (with name, description, subcategories).
    Returns empty list if not configured.
    """
    if not aggregates_table:
        return []

    now = datetime.now(UTC).timestamp()
    cache_key = None if workspace is None else workspace.ws
    cached = _categories_cache.get(cache_key)
    if cached is not None and (now - cached[1]) < CATEGORIES_CACHE_TTL:
        return cached[0]

    try:
        item = get_config_item(aggregates_table, 'categories', CATEGORIES_SETTINGS_KEY, workspace, consistent=False)
        categories = item.get('categories')
        if categories:
            _categories_cache[cache_key] = (categories, now)
            logger.info(f"Loaded {len(categories)} categories from settings")
            return categories
    except Exception as e:
        logger.exception(f"Could not fetch categories from settings: {e}")

    _categories_cache[cache_key] = ([], now)
    return []


def get_configured_categories(aggregates_table, *, workspace: WorkspaceScope | None) -> list:
    """
    Fetch configured category names of ``workspace`` (the deployment's without one) from DynamoDB settings
    with caching.

    Returns list of category name strings, falling back to DEFAULT_CATEGORIES.
    """
    raw = get_raw_categories_config(aggregates_table, workspace=workspace)
    if raw:
        return [cat.get('name') for cat in raw if cat.get('name')]
    return DEFAULT_CATEGORIES


def clear_categories_cache():
    """Clear the categories cache, every workspace's. Useful for testing or forced refresh."""
    _categories_cache.clear()

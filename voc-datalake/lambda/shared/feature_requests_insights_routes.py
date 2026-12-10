"""Insights over the feedback boards' requests (docs/feature-requests.md -> Insights), BOARD authorizer.

``GET /feature-requests/insights?board=&days=`` counts the requests of one board (``board``: slug or
id) or, without ``board``, of every board the caller may use (``shared.feature_boards_access``: an
invisible board is 404, as on every board route). ``days`` 0-3650 (0 = all time) filters on the
request's ``created_at``. Supporters are the request's ``totals.supporters`` (distinct supporter
emails, recomputed on META after every +1). Category and sentiment come from the request's own
enrichment (``shared.feature_requests_enrich``); a request without one counts as ``uncategorized`` /
``unknown``. These numbers are never mixed into the review metrics.

Reads are bounded: at most ``MAX_REQUESTS_LISTED`` requests, newest first; ``truncated`` says the
bound was reached.

``POST /feature-requests/insights/enrich`` (app admins): queue enrichment for up to
``MAX_BACKFILL`` requests with no enrichment, a stale one (title / description changed) or a failed
one; answers ``{queued, remaining}``. Call it again once the queued jobs finished for the rest.

In a workspace (7.492.00, B2b-1) the insights resolve the request's workspace first (``_scope``: a non-member gets the
one 404) and count that workspace's boards and requests only; without the header the deployment's, as before. The
enrich acts in it too (7.493.00, B2b-2): the workspace's own admin queues its requests, whose job's message names the
workspace (shared/feature_requests_enrich.py).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router

from shared.engagement_identity import ADMIN_REQUIRED
from shared.exceptions import AuthorizationError, ValidationError
from shared.feature_boards_access import FAILED_WORKSPACE, BoardScope, scope_in
from shared.feature_requests_enrich import (
    ENRICHMENT_FIELD,
    STATUS_OK,
    claim_for_backfill,
    queue,
    release_claims,
    wants_backfill,
)
from shared.feature_requests_store import (
    MAX_REQUESTS_LISTED,
    board_id_of,
    list_requests,
    requests_of_board,
    supporters_of,
)
from shared.logging import logger, tracer
from shared.problem_aggregation import UNCATEGORIZED
from shared.request_workspace import request_workspace

app = Router()

MAX_DAYS: Final = 3650
MAX_TOP: Final = 20
MAX_BACKFILL: Final = 200
UNKNOWN_SENTIMENT: Final = 'unknown'
DAYS_INVALID: Final = f'days must be a whole number from 0 to {MAX_DAYS}'


def parse_days(raw: object) -> int:
    """``days`` from the query string: 0 (all time) when absent, else 0-``MAX_DAYS``."""
    if raw is None or raw == '':
        return 0
    if not isinstance(raw, str) or not raw.isdigit() or int(raw) > MAX_DAYS:
        raise ValidationError(DAYS_INVALID)
    return int(raw)


def _cutoff(days: int) -> str | None:
    return (datetime.now(UTC) - timedelta(days=days)).isoformat() if days else None


def _ok_enrichment(request: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The request's enrichment when its model call succeeded, else None."""
    enrichment = request.get(ENRICHMENT_FIELD)
    return enrichment if isinstance(enrichment, Mapping) and enrichment.get('status') == STATUS_OK else None


def _enriched(request: Mapping[str, Any], key: str) -> str | None:
    """One value of the request's successful enrichment, or None."""
    enrichment = _ok_enrichment(request)
    value = enrichment.get(key) if enrichment is not None else None
    return value if isinstance(value, str) and value else None


def _group(requests: Iterable[Mapping[str, Any]], key: Callable[[Mapping[str, Any]], str], name: str,
           *, supporters: bool) -> list[dict[str, Any]]:
    """``[{name: value, requests, supporters?}]``, the largest group first."""
    groups: dict[str, dict[str, Any]] = {}
    for request in requests:
        value = key(request)
        group = groups.setdefault(value, {name: value, 'requests': 0, **({'supporters': 0} if supporters else {})})
        group['requests'] += 1
        if supporters:
            group['supporters'] += supporters_of(request)
    order = 'supporters' if supporters else 'requests'
    return sorted(groups.values(), key=lambda group: (-group[order], -group['requests'], str(group[name])))


def _top_row(request: Mapping[str, Any]) -> dict[str, Any]:
    return {'request_id': request.get('request_id'), 'board_id': board_id_of(request),
            'title': request.get('title') if isinstance(request.get('title'), str) else '',
            'status': request.get('status'), 'supporters': supporters_of(request),
            'category': _enriched(request, 'category')}


def _top(requests: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    newest_first = sorted(requests, key=lambda request: str(request.get('created_at', '')), reverse=True)
    ranked = sorted(newest_first, key=supporters_of, reverse=True)  # stable: ties stay newest first
    return [_top_row(request) for request in ranked[:MAX_TOP]]


def summarize(requests: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The C4 counts of ``requests`` (totals, top, by category / status / sentiment)."""
    return {
        'totals': {'requests': len(requests), 'supporters': sum(supporters_of(request) for request in requests),
                   'enriched': sum(1 for request in requests if _ok_enrichment(request) is not None)},
        'top': _top(requests),
        'by_category': _group(requests, lambda r: _enriched(r, 'category') or UNCATEGORIZED, 'category',
                              supporters=True),
        'by_status': _group(requests, lambda r: str(r.get('status') or ''), 'status', supporters=True),
        'by_sentiment': _group(requests, lambda r: _enriched(r, 'sentiment') or UNKNOWN_SENTIMENT, 'sentiment',
                               supporters=False),
    }


def _scoped_requests(scope: BoardScope, ref: str | None) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """``(the named board or None, its requests / every visible board's)``, newest first, bounded."""
    if ref:
        board = scope.board(ref)
        return board, requests_of_board(scope.table, str(board['board_id']), workspace=scope.workspace)
    visible = {str(board['board_id']) for board in scope.boards()}
    return None, [request for request in list_requests(scope.table, workspace=scope.workspace)
                  if board_id_of(request) in visible]


# jscpd:ignore-start — the same two functions as shared/feature_boards_routes.py's, kept in each route module: the
# cross-workspace detector and api/test/test_route_admin_gates.py read one module (allowlisted for clones_struct too).
def _scope(*, write: bool = False, public_read: bool = False) -> BoardScope:
    """The request's workspace resolved first (a non-member: the one 404; fresh for a write), then its scope (the
    route's own call: the cross-workspace detector reads one module)."""
    event = app.current_event.raw_event
    context = request_workspace(event, FAILED_WORKSPACE, fresh=write, elevate=False)
    return scope_in(event, context, public_read=public_read)


def _admin_scope() -> BoardScope:
    """A board admin's write: the scope (fresh), or 403 ``ADMIN_REQUIRED`` unless the caller is the board admin there
    (in a workspace its admin, else the deployment's ``admins`` group). The route's admin gate
    (api/test/test_route_admin_gates.py)."""
    scope = _scope(write=True)
    if not scope.viewer.is_admin:
        raise AuthorizationError(ADMIN_REQUIRED)
    return scope
# jscpd:ignore-end of the accepted pair


@app.get('/feature-requests/insights')
@tracer.capture_method
def get_insights():
    scope = _scope(public_read=True)  # a public board page may read it
    params = app.current_event.query_string_parameters or {}
    days = parse_days(params.get('days'))
    board, requests = _scoped_requests(scope, params.get('board') or None)
    truncated = len(requests) >= MAX_REQUESTS_LISTED
    cutoff = _cutoff(days)
    if cutoff is not None:
        requests = [request for request in requests if str(request.get('created_at', '')) >= cutoff]
    label = {'id': str(board['board_id']), 'label': str(board.get('name') or '')} if board else None
    return {'success': True, 'board': label, 'window_days': days, 'truncated': truncated, **summarize(requests)}


@app.post('/feature-requests/insights/enrich')
@tracer.capture_method
def post_backfill():
    """Admin (the workspace's, in one): queue enrichment for the place's requests that have none (or a stale /
    failed one)."""
    scope = _admin_scope()
    waiting = [str(request['request_id']) for request in list_requests(scope.table, workspace=scope.workspace)
               if isinstance(request.get('request_id'), str) and wants_backfill(request)]
    claimed = claim_for_backfill(scope.table, waiting[:MAX_BACKFILL], scope.workspace)
    queued_ids = queue(claimed, scope.workspace)
    # A job that could not be queued must not hold its requests' lease: the next call retries them.
    taken = set(queued_ids)
    release_claims(scope.table, [request_id for request_id in claimed if request_id not in taken], scope.workspace)
    queued = len(queued_ids)
    logger.info('Feature request enrichment backfill queued', extra={'queued': queued, 'waiting': len(waiting)})
    return {'success': True, 'queued': queued, 'remaining': len(waiting) - queued}

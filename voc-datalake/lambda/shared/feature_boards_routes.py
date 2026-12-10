"""Feedback board routes (docs/feature-requests.md -> API), behind the BOARD authorizer.

Every caller lists and reads the boards they may use (``shared.feature_boards_access``; an
invisible board is a 404). Only a board admin creates, configures, pauses, archives and deletes a
board: an app-pool admin, or in a workspace an app-pool member whose role there is ``admin``. Each
route resolves the request's workspace first (``_scope``) and acts on that workspace's boards
alone (the deployment's when the request names none). Included by ``api/engagement_handler.py``
BEFORE ``feature_requests_routes`` so that ``/feature-requests/boards/...`` is never read as a
request id.
"""
from __future__ import annotations

from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router

from shared import engagement_config
from shared.delete_audit import actor_from_event
from shared.engagement_common import created
from shared.engagement_identity import ADMIN_REQUIRED
from shared.exceptions import AuthorizationError, ConflictError
from shared.feature_board_fields import status_keys
from shared.feature_boards_access import FAILED_WORKSPACE, BoardScope, scope_in, share_base
from shared.feature_boards_delete import parse_with_requests, remove_board_and_requests
from shared.feature_boards_store import (
    board_view,
    create_board,
    update_board,
    validate_create,
    validate_update,
    with_pause_stamp,
)
from shared.feature_requests_store import requests_of_board
from shared.logging import logger, tracer
from shared.request_body import json_object_body
from shared.request_workspace import request_workspace

app = Router()
STATUS_IN_USE: Final = 'status_in_use'


def _scope(*, write: bool = False, public_read: bool = False) -> BoardScope:
    """The request's workspace resolved first (a non-member: the one 404; fresh for a write), then its scope."""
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


def _view(scope: BoardScope, board: dict[str, Any]) -> dict[str, Any]:
    return board_view(board, admin=scope.viewer.is_admin, share_prefix=share_base(scope))


def _refuse_removing_used_statuses(scope: BoardScope, board: dict[str, Any], statuses: list[dict[str, str]]) -> None:
    """409 ``status_in_use`` when a status the new list drops is still some request's status."""
    removed = set(status_keys(board)) - {status['key'] for status in statuses}
    rows = requests_of_board(scope.table, str(board['board_id']), workspace=scope.workspace) if removed else []
    if any(row.get('status') in removed for row in rows):
        raise ConflictError(STATUS_IN_USE)


@app.get('/feature-requests/boards')
@tracer.capture_method
def get_boards():
    scope = _scope(public_read=True)  # a public board page may read it
    return {'boards': [_view(scope, board) for board in scope.boards()], 'viewer': scope.viewer.view()}


@app.post('/feature-requests/boards')
@tracer.capture_method
def post_board():
    """Admin: a board from a template (``slug`` from the name when absent); 409 ``slug_taken``."""
    scope = _admin_scope()
    values = validate_create(json_object_body(app))
    scope.boards()  # the seeded board first, so a fresh scope never loses the old requests' home
    board = create_board(scope.table, engagement_config.participants_table(), values, scope.viewer.subject,
                         workspace=scope.workspace)
    logger.info('Board created', extra={'board_id': board['board_id'], 'template': board['template']})
    return created({'board': _view(scope, board)})


@app.get('/feature-requests/boards/<board_ref>')
@tracer.capture_method
def get_board_route(board_ref: str):
    scope = _scope(public_read=True)  # a public board page may read it
    return {'board': _view(scope, scope.board(board_ref))}


@app.put('/feature-requests/boards/<board_ref>')
@tracer.capture_method
def put_board(board_ref: str):
    """Admin: any of name, slug, description, fields, statuses, audience, archived, paused (pausing
    stamps ``paused_at`` / ``paused_by``; resuming clears them)."""
    scope = _admin_scope()
    board = scope.board(board_ref)
    changes = with_pause_stamp(board, validate_update(json_object_body(app)), scope.viewer.subject)
    if 'statuses' in changes:
        _refuse_removing_used_statuses(scope, board, changes['statuses'])
    updated = update_board(scope.table, engagement_config.participants_table(), board, changes,
                           workspace=scope.workspace)
    logger.info('Board updated', extra={'board_id': board['board_id'], 'changed': sorted(changes)})
    return {'board': _view(scope, updated)}


@app.delete('/feature-requests/boards/<board_ref>')
@tracer.capture_method
def remove_board(board_ref: str):
    """Admin: an empty board (409 ``board_not_empty``), or with ``?with_requests=true`` the board
    and its requests, resumably (``shared.feature_boards_delete``)."""
    scope = _admin_scope()
    with_requests = parse_with_requests(app.current_event.query_string_parameters)
    board = scope.board(board_ref)
    removal = remove_board_and_requests(scope.table, engagement_config.participants_table(), board,
                                        with_requests=with_requests, workspace=scope.workspace,
                                        actor=actor_from_event(app.current_event.raw_event,
                                                               admin=scope.viewer.is_admin))
    logger.info('Board deleted' if removal.done else 'Board emptying', extra={
        'board_id': board['board_id'], 'requests_deleted': removal.deleted, 'remaining': removal.remaining,
        'by': scope.viewer.subject})
    return removal.view()

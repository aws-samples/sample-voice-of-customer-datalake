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
from botocore.exceptions import BotoCoreError, ClientError

from shared import engagement_config
from shared.delete_audit import actor_from_event
from shared.engagement_common import created
from shared.exceptions import ConflictError
from shared.feature_board_fields import status_keys
from shared.feature_boards_access import (
    BoardScope,
    request_board_scope,
    require_board_scope_admin,
    share_base,
)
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

app = Router()
STATUS_IN_USE: Final = 'status_in_use'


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
    """The boards this caller may use, the viewer, and ``brand_name``: the brand of the boards' own scope (a
    workspace's, ``WS#{ws}#SETTINGS#brand``, on its public board page or inside it; the deployment's otherwise; ''
    when unset), which the standalone board page titles itself with (8.00.00, W7e: never the browser's last-seen
    brand, which may be another scope's)."""
    scope = request_board_scope(app.current_event.raw_event, public_read=True)  # a public board page may read it
    return {'boards': [_view(scope, board) for board in scope.boards()], 'viewer': scope.viewer.view(),
            'brand_name': _brand_name(scope)}


def _brand_name(scope: BoardScope) -> str:
    """The scope's brand name for the page's title; '' when it cannot be read (logged): a title never fails the list."""
    try:
        return engagement_config.brand_name(workspace=scope.workspace)
    except (BotoCoreError, ClientError):
        logger.warning('Brand name read failed; the board page shows its plain title', exc_info=True)
        return ''


@app.post('/feature-requests/boards')
@tracer.capture_method
def post_board():
    """Admin: a board from a template (``slug`` from the name when absent); 409 ``slug_taken``."""
    scope = require_board_scope_admin(app.current_event.raw_event)
    values = validate_create(json_object_body(app))
    scope.boards()  # the seeded board first, so a fresh scope never loses the old requests' home
    board = create_board(scope.table, engagement_config.participants_table(), values, scope.viewer.subject,
                         workspace=scope.workspace)
    logger.info('Board created', extra={'board_id': board['board_id'], 'template': board['template']})
    return created({'board': _view(scope, board)})


@app.get('/feature-requests/boards/<board_ref>')
@tracer.capture_method
def get_board_route(board_ref: str):
    scope = request_board_scope(app.current_event.raw_event, public_read=True)  # a public board page may read it
    return {'board': _view(scope, scope.board(board_ref))}


@app.put('/feature-requests/boards/<board_ref>')
@tracer.capture_method
def put_board(board_ref: str):
    """Admin: any of name, slug, description, fields, statuses, audience, archived, paused (pausing
    stamps ``paused_at`` / ``paused_by``; resuming clears them)."""
    scope = require_board_scope_admin(app.current_event.raw_event)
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
    scope = require_board_scope_admin(app.current_event.raw_event)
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

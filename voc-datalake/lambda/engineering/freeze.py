"""The engineering agents' writes under M3's freeze and after the move into default (3g3-c Option A's rest, slice 2).

The board API (engineering/board/api.py) and the broker (engineering/connectors/handler.py) are IAM-auth function
URLs with handlers of their own: no API resolver, so no freeze middleware (shared/api.py). Each asks ``write_refusal``
before a write, the board's ops and the broker's code-host writes, with the shared reader's one rule
(shared/deployment_freeze.py ``refuse_after_the_move``):

- while the engineering scope is the literal ``default`` (before M3's step 7 deploy sets ``ENGINEERING_WORKSPACE``),
  its writes are the deployment's: refused with the retryable 503 ``deployment_moving`` under the freeze, and, once
  the deployment has moved (a mark and no freeze), with the 409 ``moved_into_default``, so no write lands in the old
  ``WS#default`` keys after M2 copied them;
- once the scope is default's id, its writes are default's: refused under the freeze (default is the workspace the
  mark or the ``default`` slug's guard names), going on after the move.

Since 8.00.00 (W7d), the writers' fence too (engineering/workspace_fence.py): a workspace scope's writes answer the
409 ``workspace_not_active`` once its ``META`` is no longer ``active`` (its hard delete under way), and a status that
cannot be read the retryable 503 ``workspace_status_unreadable``.

A freeze, mark or guard that cannot be read refuses (fail closed, logged and counted as the reader does). Reads go
on. The role's grant is lib/utils/workspace-resolution-grants.ts ``grantFreezeRefusalReads`` (the freeze row, the
mark and the guard), with ``WORKSPACES_TABLE``.
"""
from __future__ import annotations

import json
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from engineering.workspace_fence import NOT_ACTIVE_CODE, NOT_ACTIVE_MESSAGE, workspace_open
from shared.deployment_freeze import (
    ROUTE_MOVED_EVEN,
    DeploymentMoving,
    MovedIntoDefault,
    WorkspaceRequired,
    refuse_after_the_move,
)
from shared.deployment_freeze_routes import ENGINEERING_MOVED_MESSAGE
from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE, current_scope
from shared.logging import logger

#: The writers' fence's answer when the workspace's status cannot be read (fail closed, retryable).
STATUS_UNREADABLE_CODE: Final = 'workspace_status_unreadable'
STATUS_UNREADABLE_RETRY_AFTER: Final = '60'


def write_refusal(scope: str | None = None) -> dict[str, Any] | None:
    """The function URL's answer refusing an engineering write now (its status, headers and JSON body), or None to
    go on. ``scope`` None: the current one (shared/engineering_scope.py ``current_scope``)."""
    scope = current_scope() if scope is None else scope
    try:
        refuse_after_the_move(ROUTE_MOVED_EVEN, workspace=None if scope == DEFAULT_ENGINEERING_SCOPE else scope,
                              message=ENGINEERING_MOVED_MESSAGE)
    except (DeploymentMoving, WorkspaceRequired, MovedIntoDefault) as refused:
        return _answer(refused.status_code, refused.body(), refused.headers)
    try:
        if not workspace_open(scope):
            return _answer(409, {'success': False, 'error': NOT_ACTIVE_MESSAGE, 'code': NOT_ACTIVE_CODE})
    except (ClientError, BotoCoreError, RuntimeError) as error:
        logger.warning('engineering: a workspace\'s status could not be read: the write is refused',
                       extra={'error_type': type(error).__name__})
        return _answer(503, {'success': False, 'error': 'The workspace\'s status could not be read: try again.',
                             'code': STATUS_UNREADABLE_CODE}, {'Retry-After': STATUS_UNREADABLE_RETRY_AFTER})
    return None


def _answer(status: int, body: dict[str, Any], headers: dict[str, str] | None = None) -> dict[str, Any]:
    """A function URL's JSON answer."""
    return {'statusCode': status, 'headers': {'Content-Type': 'application/json', **(headers or {})},
            'body': json.dumps(body)}

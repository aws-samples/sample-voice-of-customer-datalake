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

A freeze, mark or guard that cannot be read refuses (fail closed, logged and counted as the reader does). Reads go
on. The role's grant is lib/utils/workspace-resolution-grants.ts ``grantFreezeRefusalReads`` (the freeze row, the
mark and the guard), with ``WORKSPACES_TABLE``.
"""
from __future__ import annotations

import json
from typing import Any

from shared.deployment_freeze import (
    ROUTE_MOVED_EVEN,
    DeploymentMoving,
    MovedIntoDefault,
    WorkspaceRequired,
    refuse_after_the_move,
)
from shared.deployment_freeze_routes import ENGINEERING_MOVED_MESSAGE
from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE, current_scope


def write_refusal(scope: str | None = None) -> dict[str, Any] | None:
    """The function URL's answer refusing an engineering write now (its status, headers and JSON body), or None to
    go on. ``scope`` None: the current one (shared/engineering_scope.py ``current_scope``)."""
    scope = current_scope() if scope is None else scope
    try:
        refuse_after_the_move(ROUTE_MOVED_EVEN, workspace=None if scope == DEFAULT_ENGINEERING_SCOPE else scope,
                              message=ENGINEERING_MOVED_MESSAGE)
    except (DeploymentMoving, WorkspaceRequired, MovedIntoDefault) as refused:
        return {'statusCode': refused.status_code,
                'headers': {'Content-Type': 'application/json', **refused.headers},
                'body': json.dumps(refused.body())}
    return None

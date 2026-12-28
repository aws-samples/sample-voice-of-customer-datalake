"""Deleting a feedback board, optionally with its requests (docs/feature-requests.md -> API).

``DELETE /feature-requests/boards/{ref}`` without ``with_requests`` deletes an EMPTY board only
(409 ``board_not_empty``). With ``?with_requests=true`` it empties the board first: it archives
the board (so nobody, admins included, can post while it empties), then deletes its requests oldest first,
each with every support (``delete_request``), for at most ``DELETE_BUDGET_SECONDS``. When requests
remain the board is kept and the answer says how many (``done: false``); the call is idempotent
and resumes where the last one stopped. When none remain the board itself is deleted.

Each deleted request and the board itself are recorded (``shared.delete_audit``, ``AUDIT#delete`` in
the feature-requests table) as the admin who deleted them, BEFORE each delete (8.00.00, G115): a request once
(a delete resumed after it stopped writes no second row), the board a new row each time (the seeded board's id can
come back); a record that cannot be written deletes nothing more (``DeleteNotRecorded``, the 503), and the call that
repeats resumes. In a workspace (``workspace``) every row read and deleted is the workspace's own, and its records
name it (``delete_target``: the audit partition stays the deployment's, kept).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from time import monotonic
from typing import Any, Final

from shared.delete_audit import delete_target, record_before_delete, scoped_record_id
from shared.exceptions import ConflictError
from shared.feature_boards_store import delete_board, update_board
from shared.feature_requests_raw_gone import delete_with_copies
from shared.feature_requests_store import (
    board_requests,
    count_board_requests,
    delete_request,
    get_request,
    has_requests,
    supports_of,
)
from shared.request_body import query_flag
from shared.ws_repo import WorkspaceScope

# Under API Gateway's 29 s cut, leaving room for the count and the board delete after the loop.
DELETE_BUDGET_SECONDS: Final = 20.0
DELETE_PAGE: Final = 100
BOARD_NOT_EMPTY: Final = 'board_not_empty'


@dataclass(frozen=True)
class BoardRemoval:
    """One call's outcome: ``done`` = the board is gone; ``deleted`` = requests removed by this call."""

    done: bool
    deleted: int
    remaining: int

    def view(self) -> dict[str, Any]:
        return {'success': True, 'done': self.done, 'deleted': self.deleted, 'remaining': self.remaining}


def parse_with_requests(params: Mapping[str, Any] | None) -> bool:
    """``with_requests``: absent = False; true/false or 1/0 (any case); anything else is a 400."""
    return query_flag(params, 'with_requests')


def remove_board_and_requests(table: Any, participants: Any, board: Mapping[str, Any], *,
                              with_requests: bool, actor: Mapping[str, str] | None = None,
                              workspace: WorkspaceScope | None) -> BoardRemoval:
    """Delete ``board`` of ``workspace`` (an empty one only, unless ``with_requests``); ``actor`` is recorded."""
    board_id = str(board['board_id'])
    if not with_requests:
        if has_requests(table, board_id, workspace=workspace):
            raise ConflictError(BOARD_NOT_EMPTY)
        _delete_board(table, participants, board, actor, workspace)
        return BoardRemoval(done=True, deleted=0, remaining=0)
    deleted = _delete_requests(table, participants, board, monotonic() + DELETE_BUDGET_SECONDS, actor, workspace)
    remaining = count_board_requests(table, board_id, workspace=workspace)
    if remaining:
        return BoardRemoval(done=False, deleted=deleted, remaining=remaining)
    _delete_board(table, participants, board, actor, workspace)
    return BoardRemoval(done=True, deleted=deleted, remaining=0)


def _delete_board(table: Any, participants: Any, board: Mapping[str, Any], actor: Mapping[str, str] | None,
                  workspace: WorkspaceScope | None) -> None:
    record_before_delete(table, kind='feature_board', target=delete_target(workspace, board_id=str(board['board_id'])),
                         actor=actor)
    delete_board(table, participants, board, workspace=workspace)


def _delete_requests(table: Any, participants: Any, board: Mapping[str, Any], deadline: float,
                     actor: Mapping[str, str] | None, workspace: WorkspaceScope | None) -> int:
    """Delete the board's requests until none is left or ``deadline`` passes (at least one is
    attempted per call, so every call makes progress); how many were deleted."""
    board_id = str(board['board_id'])
    archive = _Archiver(table, participants, board, workspace)
    seen: set[str] = set()
    deleted = 0
    while True:
        page = [row for row in board_requests(table, board_id, limit=DELETE_PAGE, workspace=workspace)
                if str(row.get('request_id', '')) not in seen]
        if not page:  # none left, or the index still lists only what this call removed
            return deleted
        for row in page:
            if seen and monotonic() >= deadline:
                return deleted
            request_id = str(row.get('request_id', ''))
            seen.add(request_id)
            deleted += _delete_one(table, request_id, archive, actor, workspace)


@dataclass
class _Archiver:
    """Archives the board once, right before its first request is deleted."""

    table: Any
    participants: Any
    board: Mapping[str, Any]
    workspace: WorkspaceScope | None = None
    done: bool = field(init=False)

    def __post_init__(self) -> None:
        self.done = self.board.get('archived') is True

    def __call__(self) -> None:
        if not self.done:
            update_board(self.table, self.participants, self.board, {'archived': True}, workspace=self.workspace)
            self.done = True


def _delete_one(table: Any, request_id: str, archive: _Archiver, actor: Mapping[str, str] | None,
                workspace: WorkspaceScope | None) -> int:
    """1 when the request was deleted; 0 when it was already gone (the index lags behind deletes)."""
    request = get_request(table, request_id, workspace=workspace)
    if request is None:
        return 0
    archive()
    record_feature_request_delete(table, request, actor, reason='board deleted', workspace=workspace)
    # (8.00.00, G82) its raw copies and its +1s' go with it, as a request's own delete takes them
    delete_with_copies(workspace, [request, *supports_of(table, request_id, workspace=workspace)],
                       lambda: delete_request(table, request, workspace=workspace))
    return 1


def record_feature_request_delete(
    table: Any, request: Mapping[str, Any], actor: Mapping[str, str] | None, *, reason: str | None = None,
    workspace: WorkspaceScope | None = None,
) -> None:
    """The ``AUDIT#delete`` row of one request about to be deleted (with its supports), written BEFORE the delete,
    once per request (``record_before_delete``; ``DeleteNotRecorded``, the 503, when it cannot be written): ids only,
    and the workspace's id when the request was a workspace's (``delete_target``)."""
    request_id = str(request.get('request_id', ''))
    target = delete_target(workspace, request_id=request_id, board_id=str(request.get('board_id') or ''))
    record_before_delete(table, kind='feature_request', record_id=scoped_record_id(workspace, request_id),
                         target=target, actor=actor, reason=reason)

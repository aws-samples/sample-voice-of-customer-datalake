"""The workspace an MCP credential is created in, and its project pin (docs/mcp.md, "Who a token acts as";
docs/multi-workspace.md, 3h-S9).

A personal token (``POST /connect/tokens``) and an OAuth sign-in (``POST /connect/oauth/consent``) made inside a
workspace act in it: the request's ``X-Workspace-Id`` is resolved here with the person's own membership
(shared/request_workspace.py, fresh, and without a platform admin's elevation: the credential's calls carry no group,
so only a member's would work), and the credential's row records it (shared/mcp_global_tokens.py
``WORKSPACE_ATTRIBUTE``). A platform admin who is not a member is refused with ``NOT_A_MEMBER`` (403) rather than
handed a credential that could never work; anyone else not a member gets the one 404. A request that names no
workspace makes a deployment-wide credential, as before.

**The pin** (``require_pin``, since 3h-S9; the maintainers' 3h decision 4, refined): a credential made in a workspace
pins only a project of that workspace its maker can view, checked there with the resolved membership. A pin of a
project that lives elsewhere (another workspace, or the deployment) is refused by name, ``PIN_ELSEWHERE`` (400), only
when its maker can view that project where it lives; otherwise it gets the gate's one 404, the answer a missing project
gets, so the refusal never tells anyone a project exists elsewhere. The refusal never names the other workspace.
Where a project lives is its claim (shared/ws_repo.py ``project_claim``, read for its workspace id only), and that
workspace's own membership check is applied before anything is answered. A credential made outside any workspace is
checked in the deployment, as before.

**It takes effect with the flip** (3h-S12, shared/project_request_scope.py ``RESOLVE``, the one switch every project
route reads). Until then no workspace project exists and the projects API lists the deployment's projects inside a
workspace too, so a workspace credential's pin is checked in the deployment, as before 3h-S9; the credential still acts
only in its workspace and only while that workspace is active (api/mcp_global_handler.py).
"""
from __future__ import annotations

from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import project_gate, project_request_scope
from shared.exceptions import AuthorizationError, NotFoundError, ServiceError, ValidationError
from shared.logging import logger
from shared.platform_admin import is_platform_admin
from shared.project_access import Caller
from shared.request_workspace import current_context, request_workspace
from shared.workspace import WorkspaceContext, is_workspace_admin, membership_of
from shared.ws_repo import project_claim, scope_of

__all__ = ['acts_as_scope_admin', 'pinned_context', 'require_pin']

NOT_A_MEMBER: Final = ('Only a member of an existing workspace can create a token or approve a sign-in for it: open '
                       'the workspace from your list and add yourself as a member first')
#: The pin names a project its maker can view, but not in the workspace the credential is made in.
PIN_ELSEWHERE: Final = ('That project is not in this workspace: make the credential where the project is, or pin a '
                        "project of this workspace")
#: ``PIN_ELSEWHERE``'s machine-readable word in the body (``code``), which the Connect page reads, never the sentence.
PIN_ELSEWHERE_CODE: Final = 'pin_elsewhere'
#: The code of the pin's own 404, the same for a missing project and one out of sight (so it tells no one a project
#: exists), which tells the pages it apart from the workspace's own 404 (``pinned_context``), raised before any pin.
PIN_NOT_FOUND_CODE: Final = 'pin_not_found'


def pinned_context(event: dict, public_error: str) -> WorkspaceContext | None:
    """The workspace a credential created by ``event`` acts in and its maker's membership there, or None for a
    deployment-wide one (see above)."""
    try:
        return request_workspace(event, public_error, fresh=True, elevate=False)
    except NotFoundError as exc:
        if is_platform_admin(event):
            raise AuthorizationError(NOT_A_MEMBER) from exc
        raise


def require_pin(table: Any, project_id: object, caller: Caller, context: WorkspaceContext | None, *,
                public_error: str) -> str | None:
    """The optional project pin of a credential made in ``context`` (None: outside any workspace), which ``caller``
    must be able to view there (``project_gate.require_viewable_pin``). Raises its ValidationError, NotFoundError or
    AuthorizationError, or ValidationError ``PIN_ELSEWHERE`` (see the module docstring); its NotFoundError carries
    ``PIN_NOT_FOUND_CODE``. A failed read (the project, its claim, the other workspace's membership) is
    ServiceError ``public_error``, as ``pinned_context`` answers its own: never a 404 or the named refusal."""
    try:
        return _require_pin(table, project_id, caller, context)
    except NotFoundError as exc:
        raise NotFoundError(str(exc), code=PIN_NOT_FOUND_CODE) from None
    except (ClientError, BotoCoreError) as exc:
        logger.exception('Error checking the credential pin')  # the AWS error stays in the log, never in the answer
        raise ServiceError(public_error) from exc


def _require_pin(table: Any, project_id: object, caller: Caller, context: WorkspaceContext | None) -> str | None:
    """``require_pin`` before its 404 is marked as the pin's."""
    if context is None or not project_request_scope.RESOLVE:
        # Outside any workspace, or before the flip (3h-S12: until then every project is the deployment's, and the
        # projects API lists only those inside a workspace too), the pin is the deployment's, as before 3h-S9.
        return project_gate.require_viewable_pin(
            table, project_id, caller,
            workspace=None, membership=None)  # deployment: no workspace project exists before the flip
    if project_id is None or project_id == '':
        return None  # no pin: the membership is pinned_context's, already resolved for the request
    try:
        return project_gate.require_viewable_pin(table, project_id, caller, workspace=scope_of(context),
                                                 membership=membership_of(context))
    except NotFoundError:
        # Only a project id reaches here (a malformed one was refused before any read).
        if _viewable_where_it_lives(table, str(project_id), caller, context):
            raise ValidationError(PIN_ELSEWHERE, code=PIN_ELSEWHERE_CODE) from None
        raise


def _viewable_where_it_lives(table: Any, project_id: str, caller: Caller, context: WorkspaceContext) -> bool:
    """Whether ``caller`` can view ``project_id`` where its claim says it lives, outside ``context``'s workspace."""
    try:
        lives = project_claim(table, project_id)
    except ValueError:
        return False  # a claim that names no workspace is never read as the deployment's
    if lives == scope_of(context):
        return False  # it is here, and the gate refused it here
    try:
        if lives is None:
            project_gate.require_viewable_pin(
                table, project_id, caller,
                workspace=None, membership=None)  # deployment: the pin's project lives in the deployment
            return True
        there = current_context(lives.ws, caller.subject)
        if there is None:
            return False
        project_gate.require_viewable_pin(table, project_id, caller, workspace=lives, membership=membership_of(there))
    except (NotFoundError, AuthorizationError):
        return False
    return True


def acts_as_scope_admin(caller: Caller, context: WorkspaceContext | None) -> bool:
    """Whether an administrator of the scope a token or a sign-in acts in minted or approved it (its admin-only tools'
    first bar, stored as ``minted_by_admin``; the MCP Lambda re-checks it per call): the deployment's ``admins`` group
    outside any workspace, as before; since 8.00.00 inside a workspace that workspace's admin (shared/workspace.py
    ``is_workspace_admin``, the person's own membership: no platform admin's entry), never the deployment's group,
    which grants nothing there (TENETS.md tenet 6)."""
    return caller.is_admin if context is None else is_workspace_admin(context)

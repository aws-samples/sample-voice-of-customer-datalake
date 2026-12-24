"""Who may see and post on a feedback board (docs/feature-requests.md -> Who sees a board).

``board_access(board, viewer, company_domains)`` is the ONE rule, read by every board and
request route:

- an app-pool caller (an employee in the app) uses every non-archived board; an app admin also
  sees archived boards and is the board's admin;
- a board-pool caller uses a non-archived board whose audience admits the verified email
  (``shared.feature_boards_audience.audience_admits``).

A board the caller may not use is INVISIBLE: every board and request route answers 404, never
403, so its existence does not leak. ``BoardScope`` carries one request's caller and reads the
company domains at most once, and only when a board-pool caller meets a ``company`` board.

**In a workspace** (``scope_in``: the request's ``X-Workspace-Id``, resolved first by the route, shared/
request_workspace.py ``request_workspace``, fresh for a write; no platform-admin entry): the caller is its member (any other answers the
one 404), the boards and requests are the workspace's own (the stores' ``workspace=``), and a board admin is an
app-pool member whose role there is ``admin``, never the deployment's ``admins`` group. A request that names no
workspace is the deployment's, as before.

**A workspace's public board page** (``scope_in``, 7.514.00) names its workspace by slug in
``X-Board-Workspace``, for its board-pool visitors, who are never its members: the platform's slug guard gives the
workspace, active only, no membership read (shared/request_workspace.py ``board_page_workspace``), and each board is
judged by its audience as the deployment's are. Since 7.557.00 (the owner's F3 (a)) its visitors write there as on the
deployment's boards: a new request, a +1, the edit of their own request and the edit or removal of their own +1 (a
request's delete stays an admin's), each route opting in by name
(``public_write``) as the reads do (``public_read``); any other route is a 400 ``NOT_ON_PUBLIC_BOARD`` there. It never
seeds the Sales board. A slug that routes nowhere answers ``BOARD_NOT_FOUND``, as a board the visitor may not use; so
does the header from an app-pool caller (who keeps the member path) or beside a resolved ``X-Workspace-Id`` (a
board-pool caller naming one is no member: the member path's 404 first). No board-pool caller is a board admin.

**Filing** (a new request or +1) is open in a workspace since 7.557.00 (F3 (a), viewers (a)): to every member, a
viewer included, and to a public page's admitted visitors, under the board's rules (pause, archive, an ``anyone``
board's daily caps, counted in the workspace: shared/feature_boards_limits.py).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from functools import cached_property, partial
from typing import Any, Final

from shared import deployment_freeze, engagement_config
from shared.engagement_identity import ADMIN_REQUIRED, POOL_APP, BoardViewer, board_viewer
from shared.exceptions import AuthorizationError, NotFoundError, ValidationError
from shared.feature_boards_audience import audience_admits, audience_of
from shared.feature_boards_store import (
    BOARD_NOT_FOUND,
    SEEDED_BOARD_ID,
    find_board,
    get_board,
    list_boards,
    seed_if_empty,
)
from shared.feature_requests_store import REQUEST_NOT_FOUND, board_id_of, list_requests
from shared.http_cache import request_header
from shared.ingest_tables import scoped_calls
from shared.participants_settings import load_settings
from shared.project_request_scope import NOT_PER_WORKSPACE_YET_CODE
from shared.request_workspace import (
    BOARD_WORKSPACE_HEADER,
    board_page_workspace,
    names_a_board_page,
    names_a_workspace,
    request_workspace,
)
from shared.workspace import WorkspaceContext, is_workspace_admin
from shared.ws_repo import WorkspaceScope, optional_scope

ACCESS_ADMIN: Final = 'admin'
ACCESS_MEMBER: Final = 'member'
#: The one public error of a workspace the boards could not resolve (shared/request_workspace.py).
FAILED_WORKSPACE: Final = 'Failed to open the boards'
#: The 400 of a route that does not opt in on a workspace's public board page (7.514.00; since 7.557.00 every route
#: but the six reads and the visitor's five writes: a board admin's, which no board-pool caller is, and any route
#: added later until it opts in by name).
NOT_ON_PUBLIC_BOARD: Final = "This isn't available from a workspace's public board."
NOT_ON_PUBLIC_BOARD_CODE: Final = 'not_on_public_board'
#: The 400 of Promote, the one boards route still the deployment's only (B2b-4): it writes the deployment's
#: participants, so in any workspace (default too) it is refused, never run on the deployment's people under the
#: workspace's name (the insights and the search act in a workspace since 7.492.00, the enrich since 7.493.00).
NOT_IN_WORKSPACE_YET: Final = ("Promote isn't available in a workspace yet: it acts only on the deployment's "
                               "requests and participants.")


def board_access(board: Mapping[str, Any], viewer: BoardViewer, company_domains: Iterable[str] = ()) -> str | None:
    """``'admin'``, ``'member'`` (sees and posts) or None (the board is invisible to ``viewer``)."""
    if viewer.is_admin:
        return ACCESS_ADMIN
    if board.get('archived') is True:
        return None
    if viewer.pool == POOL_APP:
        return ACCESS_MEMBER
    return ACCESS_MEMBER if audience_admits(audience_of(board), viewer.email, company_domains) else None


class BoardScope:
    """One request's view of the boards: ``viewer`` plus the two tables, in ``workspace`` (the deployment's when
    None)."""

    def __init__(self, viewer: BoardViewer, table: Any, participants: Callable[[], Any],
                 company_domains: Callable[[], list[str]], workspace: WorkspaceScope | None = None, *,
                 seeds: bool = True, workspace_slug: str = '') -> None:
        self.viewer = viewer
        self.table = table
        self.workspace = workspace
        #: The workspace's slug, its boards' public address ``/board/{slug}/{board slug}`` (``share_base``): the
        #: member path's resolved context's, or the public page's own header; '' for the deployment's.
        self.workspace_slug = workspace_slug
        #: Whether a read may seed the Sales board where there is none: never for a public board page's visitor
        #: (7.514.00), who is no member, so a read never writes into a workspace on a non-member's call.
        self.seeds = seeds
        self._participants = participants
        self._company_domains = company_domains

    @cached_property
    def company_domains(self) -> list[str]:
        return self._company_domains()

    def access(self, board: Mapping[str, Any]) -> str | None:
        needs_domains = self.viewer.pool != POOL_APP and audience_of(board)['mode'] == 'company'
        return board_access(board, self.viewer, self.company_domains if needs_domains else ())

    def visible(self, board: Mapping[str, Any] | None) -> bool:
        return board is not None and self.access(board) is not None

    def boards(self) -> list[dict[str, Any]]:
        """The boards the caller may use, seeding the Sales board on a table never seeded before."""
        boards = list_boards(self.table, workspace=self.workspace) or self._seed()
        return [board for board in boards if self.visible(board)]

    def _seed(self) -> list[dict[str, Any]]:
        """No board at all: create the seeded Sales board (it holds every request filed before boards); nothing for a
        scope that does not seed (a public board page's: no board, so the visitor sees none), nor while M3's freeze
        holds the scope's writes (M3-2, 7.551.00, ``deployment_freeze.read_may_write``: a GET that writes skips only
        its write; the read answers with no board, and the first read after the freeze seeds)."""
        if not self.seeds or not deployment_freeze.read_may_write(None if self.workspace is None else self.workspace.ws):
            return []
        return seed_if_empty(self.table, self._participants(),
                             lambda: len(list_requests(self.table, workspace=self.workspace)),
                             workspace=self.workspace)

    def board(self, ref: object) -> dict[str, Any]:
        """The board by id or slug; omitted (None / '') = the seeded board. 404 when invisible."""
        board = self._default() if ref is None or ref == '' else find_board(self.table, ref, workspace=self.workspace)
        if board is None or not self.visible(board):
            raise NotFoundError(BOARD_NOT_FOUND)
        return board

    def _default(self) -> dict[str, Any] | None:
        board = get_board(self.table, SEEDED_BOARD_ID, workspace=self.workspace)
        if board is None and not list_boards(self.table, workspace=self.workspace):
            board = next(iter(self._seed()), None)
        return board

    def board_of(self, request: Mapping[str, Any]) -> dict[str, Any]:
        """The request's board; 404 (the REQUEST's not-found) when the caller may not use it."""
        board_id = board_id_of(request)
        board = (self._default() if board_id == SEEDED_BOARD_ID
                 else get_board(self.table, board_id, workspace=self.workspace))
        if board is None or not self.visible(board):
            raise NotFoundError(REQUEST_NOT_FOUND)
        return board


def _company_domains(workspace: WorkspaceScope | None) -> list[str]:
    """The company domains a ``company`` board admits: the deployment's, or ``workspace``'s own (7.511.00). A
    workspace's list is empty (the defaults) while it has no settings row of its own (the settings route still saves
    the deployment's, shared/participants_settings.py), so meanwhile a ``company`` board there admits no board-pool
    viewer (fail closed; an app-pool member sees every open board anyway)."""
    table = scoped_calls(engagement_config.participants_table(), workspace)
    return list(load_settings(table, workspace=workspace).get('company_domains', []))


def scope_for(viewer: BoardViewer, workspace: WorkspaceScope | None = None, *, seeds: bool = True,
              workspace_slug: str = '') -> BoardScope:
    """The scope of one API call (the engagement Lambda's tables), in ``workspace`` (the deployment's when None, its
    slug ``workspace_slug``); ``seeds=False``: its reads never seed the Sales board."""
    return BoardScope(viewer, engagement_config.feature_requests_table(), engagement_config.participants_table,
                      partial(_company_domains, workspace), workspace, seeds=seeds, workspace_slug=workspace_slug)


def _page_scope(event: Mapping[str, Any], viewer: BoardViewer, context: WorkspaceContext | None, *,
                public_read: bool, public_write: bool) -> BoardScope:
    """The scope of a board route called from a workspace's public board page (``X-Board-Workspace``: its slug): 404
    ``BOARD_NOT_FOUND`` for an app-pool caller, beside a resolved ``X-Workspace-Id``, or for a slug that routes nowhere,
    exactly as a board the visitor may not use (a listing of an active workspace's boards answers, so the answers tell
    at most whether a slug is an active workspace, which its pages and the sign-up show anyway). Default deny: a route
    that says neither that it is a public read (``public_read``, 7.536.00: the six board reads) nor a visitor's write
    (``public_write``, 7.557.00: a new request, a +1, the edit of one's own request, the edit or removal of one's own
    +1), each by its own
    ``_scope(…=True)``, is a 400 ``NOT_ON_PUBLIC_BOARD`` once the slug routes, so a route added later is refused there
    until it opts in. The slug guard is read consistently (shared/workspace_routing.py), so a write sees the
    workspace's state as it is. Nothing here seeds the Sales board: a workspace whose members never opened its boards
    has none for a visitor."""
    # A board-pool caller naming X-Workspace-Id is no member, so request_workspace refused it already: the context
    # arm is a backstop, should a board-pool subject ever hold a membership.
    if viewer.pool == POOL_APP or context is not None:
        raise NotFoundError(BOARD_NOT_FOUND)
    workspace = board_page_workspace(event, FAILED_WORKSPACE)
    if workspace is None:
        raise NotFoundError(BOARD_NOT_FOUND)
    if not (public_read or public_write):
        raise ValidationError(NOT_ON_PUBLIC_BOARD, code=NOT_ON_PUBLIC_BOARD_CODE)
    return scope_for(viewer, workspace, seeds=False,
                     workspace_slug=request_header(event, BOARD_WORKSPACE_HEADER) or '')


def scope_in(event: Mapping[str, Any], context: WorkspaceContext | None, *, public_read: bool = False,
             public_write: bool = False) -> BoardScope:
    """The scope of one board route in the workspace its route resolved FIRST (``context``: ``request_board_scope``
    below, shared/request_workspace.py ``request_workspace`` with ``FAILED_WORKSPACE``, fresh for a write, no
    platform-admin entry; None for a request that names none), then the caller (403 for an unknown pool or an
    unverified email); in a workspace a board admin is an app-pool member who is its admin (shared/workspace.py
    ``is_workspace_admin``). Each admin route checks ``scope.viewer.is_admin`` (``require_board_scope_admin``).
    A request from a workspace's public board page (``X-Board-Workspace``, 7.514.00) is that workspace's, through its
    slug and with no membership, for a board-pool caller alone (``_page_scope``), and only for a route that says it is
    a public read (``public_read``) or a visitor's write (``public_write``): default deny."""
    viewer = board_viewer(event)
    if names_a_board_page(event):
        return _page_scope(event, viewer, context, public_read=public_read, public_write=public_write)
    if context is not None:
        viewer = replace(viewer, is_admin=viewer.pool == POOL_APP and is_workspace_admin(context))
    return scope_for(viewer, optional_scope(context), workspace_slug='' if context is None else context.slug)


def request_board_scope(event: dict[str, Any], *, write: bool = False, public_read: bool = False,
                        public_write: bool = False) -> BoardScope:
    """A board route's scope: the request's workspace resolved FIRST (``request_workspace`` with ``FAILED_WORKSPACE``:
    a non-member the one 404, fresh for a write, no platform-admin entry), then ``scope_in``. Every board and request
    route calls it (or ``require_board_scope_admin``) by this name, a resolver of
    lambda/api/test/test_cross_workspace_routes.py."""
    context = request_workspace(event, FAILED_WORKSPACE, fresh=write, elevate=False)
    return scope_in(event, context, public_read=public_read, public_write=public_write)


def require_board_scope_admin(event: dict[str, Any]) -> BoardScope:
    """A board admin's write: the request's board scope (fresh), or 403 ``ADMIN_REQUIRED`` unless the caller is the
    board admin there (in a workspace its admin, else the deployment's ``admins`` group). A shared admin gate
    (lambda/api/test/test_route_admin_gates.py lists it with ``require_board_admin``)."""
    scope = request_board_scope(event, write=True)
    if not scope.viewer.is_admin:
        raise AuthorizationError(ADMIN_REQUIRED)
    return scope


#: The SPA's sign-in page, ``/board/login/…`` (frontend/src/pages/Board/boardHost.ts ``boardPlace``): a workspace slugged
#: so (the slug rule allows it) has no public page, so its boards get no share link, never one that the sign-in reads as
#: the deployment's board of the same slug.
_SIGN_IN_SEGMENT: Final = 'login'


def share_base(scope: BoardScope) -> str:
    """Where a board's public link starts (``board_view`` ``share_prefix``, the board's slug after it): the
    deployment's ``{frontend}/board``, a workspace's ``{frontend}/board/{workspace slug}`` (7.515.00: the public page
    ``/board/{workspace slug}/{board slug}`` names the workspace by its header). '' without a front end, for a
    workspace scope that knows no slug, or for a workspace slugged ``login`` (the sign-in's path); the SPA hides Copy
    share link then."""
    frontend = engagement_config.frontend_url()
    if not frontend or (scope.workspace is not None and scope.workspace_slug in {'', _SIGN_IN_SEGMENT}):
        return ''
    return f'{frontend}/board' if scope.workspace is None else f'{frontend}/board/{scope.workspace_slug}'


def refuse_in_workspace(event: Mapping[str, Any]) -> None:
    """400 ``NOT_IN_WORKSPACE_YET`` when the request names any workspace (default included), for the one route still
    the deployment's only: Promote (B2b-4; the insights and the search act in a workspace since 7.492.00, the enrich
    since 7.493.00). Called first in it. The header alone decides, unresolved: every caller who names one, member or
    not, reads the same 400, which says nothing of the workspace, and the route stays pending in the cross-workspace
    suite (it resolves none) until B2b-4 moves it. A public board page's ``X-Board-Workspace`` names one too
    (7.514.00), so it gets the same 400, never the deployment's Promote."""
    if names_a_workspace(event) or names_a_board_page(event):
        raise ValidationError(NOT_IN_WORKSPACE_YET, code=NOT_PER_WORKSPACE_YET_CODE)

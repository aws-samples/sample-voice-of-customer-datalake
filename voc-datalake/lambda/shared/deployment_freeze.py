"""The freeze's write refusals (docs/multi-workspace.md, "The cut-over mark", step 1, and "The public intake during the
freeze"; M3-2, 7.551.00).

While M3's freeze row stands (shared/migration_freeze.py ``deployment_frozen``: voc-workspaces ``MIGRATION#freeze`` /
``freeze``, strongly consistent, its keys only), every write in the deployment's scope answers a retryable 503
(``DeploymentMoving`` below, code ``deployment_moving``, ``Retry-After``). Reads go on, and a workspace's writes go
on, but in the workspace the cut-over's mark or the ``default`` slug's guard names (below). Only M3's script writes
the row (scripts/workspaces/): until it runs, nothing is refused.

* **Default, read-only under the freeze** (docs/multi-workspace.md, "The cut-over mark", step 4): after M3's
  cut-over mark (voc-workspaces ``MIGRATION#mark`` / ``mark``, whose ``migrated_to`` names default's workspace id;
  scripts/workspaces/migrate_mark.py writes it, in the transaction that turns default's ``META`` active) default is
  active but read-only until step 7 lifts the freeze: while the freeze stands, a write in the workspace the mark
  names answers the same 503, and so does one in the workspace the ``default`` slug's guard names
  (``SLUG#default`` / ``META``, ``workspace_id``; shared/platform_workspaces.py ``guard_default``), mark or no mark,
  so a reader whose cache still says "frozen, no mark" in the 30 seconds after the mark's transaction refuses
  default's writes all the same. Their reads go on, and every other workspace's writes. Under the freeze the marked
  workspace is the guard's by construction (migrate_cutover.py ``mark_held`` marks the workspace ``default_holder``
  gave, the guard's), so the mark is read as defence in depth: a mark naming a workspace the guard does not, which M3
  never writes, has writes refused in both workspaces, the mark's and the guard's.
* **After the close, the route split** (the owner's choice (a'), 2026-12-10; slice A of (e4), 7.566.00): M3-5's close
  (scripts/workspaces/migrate_close.py, 7.505.00, which M3's opening runs last, scripts/workspaces/migrate_opening.py,
  7.525.00) lifts the freeze row in the transaction that opens default. From then on the deployment has moved (a mark
  row and no freeze, as shared/migration_mark.py ``deployment_moved`` defines it; a malformed mark counts as moved),
  and a write that would land in the deployment's old keys is refused for good: a non-retryable 409, code
  ``workspace_required`` (``WorkspaceRequired``) for a route that honours the header and named none,
  ``moved_into_default`` (``MovedIntoDefault``) for one that ignores it (shared/deployment_freeze_routes.py
  ``MOVED_EVEN_WITH_A_HEADER``, and the row-routed paths on a deployment's route: ``refuse_row_routed``). The routes
  the deployment keeps after the move (``SHARED_AFTER_THE_MOVE``) go on. ``refuse_while_frozen`` stays the freeze's
  alone; the move's refusal is ``refuse_after_the_move``, by the route's class. A mark that cannot be read with no
  freeze refuses a moved write with the retryable 503 and is not kept; a shared route goes on.
* **The moved answer is sticky**: once a container has seen the move it reads the mark again only while a freeze
  written later stands (the freeze's own read of it); with no freeze it keeps "moved", and the mark's workspace, for
  its life (nothing removes a mark after writes open; a mark removed or corrected after that recycles the functions,
  question 11 of the route split, docs/multi-workspace.md's rollback), but still reads the freeze row every 30
  seconds, so a freeze written later is seen. Before the move a write reads the mark with the freeze row, at most
  once per 30 seconds, and the freeze's check and the move's share that one read (``refuse_after_the_move``,
  ``read_may_write``).
* **The read** (``FreezeCache``): one per warm container, kept ``CACHE_SECONDS`` (30, the design's) of wall time, so
  a write reads voc-workspaces at most once in 30 seconds; a freeze set inside the window is seen once it ends. The
  freeze row is read keys-only; while it stands the mark right after it (``pk``, ``sk`` and ``migrated_to``,
  shared/migration_mark.py ``mark_names``), then the guard (``pk``, ``sk`` and ``workspace_id``); one answer kept for
  all three (``FreezeState``); without the freeze neither is read. The rows are read for a write the freeze governs
  (a workspace's too: it may be the marked one), for the memory recall, which marks what it returns used only where
  a write would go on (api/memory_handler.py), and for a GET's own write (``read_may_write``). Any other read never
  reads them.
* **A failed read fails closed**: the write answers the same 503 (logged, and counted as
  ``DeploymentFreezeUnreadable``), and the failure is not kept, so the next write reads again. A freeze that cannot be
  read refuses a write in a workspace too (it cannot tell whether the mark or the guard names it), and so does a mark
  that cannot be read while the freeze stands (``MarkUnreadable``; a mark that names no workspace id is one:
  shared/migration_mark.py ``MalformedMark``, never read as no mark), and so does a guard that cannot be read or
  names no workspace while the freeze stands (``GuardUnreadable``: a freeze row exists only once M2 made default, so
  under it no default is a fault, and nothing then tells which workspace is default). A container without
  ``WORKSPACES_TABLE`` cannot tell, and refuses the same way.
* **Who asks**: shared/api.py's resolver middleware for every Python API route (shared/deployment_freeze_routes.py
  names the routes it lets through and the ones the deployment owns whatever the header says), with the header's
  workspace for a write that names one; the projects seam (shared/project_request_scope.py ``project_scope``) for a
  write that names a workspace but lands in the deployment's rows while the projects' switch is off
  (``pending_deployment_write``), or with the switch on resolves into the workspace the mark or the guard names
  (``pending_workspace_write``);
  the row-routed public paths (a form's submit and events, a review link's comments, a voting session's ballot,
  the webhooks), each with its stored route's workspace, None for the deployment's
  (``refuse_while_frozen``, ``refuse_row_routed``, ``refusal``); and the chat stream's own copy in TypeScript
  (lambda/stream/src/assistant/runtime/deployment-freeze.ts, LOCKSTEP: the same cache and answer).

Light on purpose (no Powertools at import), so the test suites can stand in for the read in every test
(lambda/conftest.py, plugins/conftest.py).
"""
from __future__ import annotations

import time
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, ClassVar, Final, NoReturn

from shared.exceptions import ConfigurationError, ConflictError, ServiceUnavailableError
from shared.http_cache import request_header
from shared.migration_freeze import deployment_frozen

#: What other production modules import (shared/test/test_dunder_all_exports.py holds every name to one such use,
#: ``WORKSPACE_HEADER`` among them: shared/workspace.py's). The test seams stay out, as that test asks: ``FREEZE``
#: and ``FreezeCache`` (lambda/conftest.py and plugins/conftest.py stand one in for the read),
#: ``DEPLOYMENT_MOVING_MESSAGE``, ``MarkUnreadable`` and ``GuardUnreadable`` (the suites' own imports).
__all__ = [
    'DEPLOYMENT_MOVING_CODE',
    'DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS',
    'MOVED_INTO_DEFAULT_CODE',
    'ROUTE_MOVED',
    'ROUTE_MOVED_EVEN',
    'ROUTE_SHARED',
    'WORKSPACE_HEADER',
    'WORKSPACE_REQUIRED_CODE',
    'WRITE_METHODS',
    'DeploymentMoving',
    'deployment_moved',
    'deployment_write_pending',
    'move_state',
    'named_workspace',
    'names_a_workspace',
    'pending_deployment_write',
    'pending_workspace_write',
    'read_may_write',
    'refusal',
    'refuse_after_the_move',
    'refuse_row_routed',
    'refuse_while_frozen',
    'refuse_while_the_move_is_unknown',
]

#: How long a warm container keeps what it read of the freeze row (the design's 30 seconds; M3 waits the longest
#: function timeout plus twice this before its delta).
CACHE_SECONDS: Final = 30.0
#: The methods that write. A GET or HEAD never reads the freeze.
WRITE_METHODS: Final = frozenset({'POST', 'PUT', 'PATCH', 'DELETE'})
#: The request header that names a workspace: its one home (shared/workspace.py imports it from here; that module
#: imports shared/api.py, so the resolver's own middleware cannot import it from there).
WORKSPACE_HEADER: Final = 'x-workspace-id'
#: How long a refused writer is asked to wait (``Retry-After``), in seconds: twice the cache.
DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS: Final = 60
#: The refusal's machine-readable word (LOCKSTEP with lambda/stream/src/assistant/runtime/deployment-freeze.ts).
DEPLOYMENT_MOVING_CODE: Final = 'deployment_moving'
#: Its sentence (LOCKSTEP with the stream's).
DEPLOYMENT_MOVING_MESSAGE: Final = 'This deployment is moving into its workspace; please try again shortly.'


class DeploymentMoving(ServiceUnavailableError):
    """A write in the deployment's scope while M3's freeze stands, or while it cannot be read (or in the workspace the
    cut-over's mark or the ``default`` slug's guard names): a retryable 503, code ``deployment_moving``, with
    ``Retry-After`` (``headers``) and the same seconds in the body (``retry_after``), which a caller that sees no
    headers reads (the MCP server, api/mcp_global_handler.py). Kept here, beside its reader, as
    shared/retention_defaults.py keeps ``RetentionDefaultsMissing`` (shared/api.py answers both).

    HTTP Status: 503 Service Unavailable (retry after ``Retry-After``)
    """

    def __init__(self) -> None:
        super().__init__(DEPLOYMENT_MOVING_MESSAGE,
                         code=DEPLOYMENT_MOVING_CODE, details={'retry_after': DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS})
        self.headers = {'Retry-After': str(DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS)}

    def body(self) -> dict[str, Any]:
        """The answer's JSON body, the one shape every refusal sends (shared/api.py's ``_exception_answer`` builds the
        same from the exception; the webhooks, which answer without the resolver, send this)."""
        return {'success': False, 'error': self.message, 'code': self.code, **self.details}


#: The refusal's code for a route that honours the header and named no workspace, after the move: the projects'
#: code (shared/project_request_scope.py ``WORKSPACE_REQUIRED_CODE``, which the web app already gates on).
WORKSPACE_REQUIRED_CODE: Final = 'workspace_required'
#: The refusal's code for a route that ignores the header, after the move (``MOVED_EVEN_WITH_A_HEADER``, and a
#: row-routed path on a deployment's route): a header would not help.
MOVED_INTO_DEFAULT_CODE: Final = 'moved_into_default'
#: The sentence of ``workspace_required``: the route works in a workspace, so open one.
WORKSPACE_REQUIRED_MESSAGE: Final = 'This deployment has moved into its default workspace: open a workspace first.'
#: The general sentence of ``moved_into_default`` (a route that ignores the header: opening a workspace would not
#: help); the route tables give each of their groups its own (shared/deployment_freeze_routes.py ``Placement``).
MOVED_INTO_DEFAULT_MESSAGE: Final = ('This deployment has moved into its default workspace, and this action is no '
                                     'longer taken outside it: open the default workspace and do it there.')
#: A row-routed public path's (a form's submit, a review link's comment, a room vote's ballot) on a deployment's
#: route after the move: what it pointed at moved into default, which serves every live one under its own route.
ROW_ROUTED_MOVED_MESSAGE: Final = ('This deployment has moved into its default workspace, and this link no longer '
                                   'takes answers: ask whoever shared it for its new link.')
#: The projects seam's, with the projects' switch off (a write naming a workspace that would land in the deployment's
#: rows): every route that takes the seam (the projects, the company and personal context, the design system, the
#: email inbox, a room vote's open and close, the engineering settings and setup) stays read-only until the switch is
#: turned on (the route split's slice B, 7.567.00: M3's resume opens writes only once every function carries it), so
#: the sentence names none of them. With the switch on the seam's backstop answers ``workspace_required`` instead
#: (``pending_deployment_write``'s ``switched``): a header naming a workspace is what it needs then.
PROJECTS_MOVED_MESSAGE: Final = ("This deployment has moved into its default workspace, and this can't be changed "
                                 'yet: it opens there once projects are switched on.')

#: A route's class after the move (shared/deployment_freeze_routes.py ``class_of``): the deployment keeps it, it is
#: moved (refused naming no workspace), or it is moved whatever the header says.
ROUTE_SHARED: Final = 'shared'
ROUTE_MOVED: Final = 'moved'
ROUTE_MOVED_EVEN: Final = 'moved_even'


class _MovedRefusal(ConflictError):
    """A write that would land in the deployment's old keys after the move (a mark row and no freeze): a
    non-retryable 409, no ``Retry-After``; one type per code (``WorkspaceRequired``, ``MovedIntoDefault``).
    ``headers`` (none) and ``body`` match ``DeploymentMoving``'s, so the webhooks answer either the same way. Each
    subclass names its ``CODE`` and its general ``MESSAGE``, which ``message`` (a group's own sentence) replaces.

    HTTP Status: 409 Conflict
    """

    CODE: ClassVar[str]
    MESSAGE: ClassVar[str]

    def __init__(self, *, message: str | None = None) -> None:
        super().__init__(message or self.MESSAGE, code=self.CODE)
        self.headers: dict[str, str] = {}

    def body(self) -> dict[str, Any]:
        """The answer's JSON body (shared/api.py's ``_exception_answer`` builds the same)."""
        return {'success': False, 'error': self.message, 'code': self.code, **self.details}


class WorkspaceRequired(_MovedRefusal):
    """After the move, a write naming no workspace on a route that honours the header: code ``workspace_required``
    (opening a workspace is what helps).

    HTTP Status: 409 Conflict
    """

    CODE = WORKSPACE_REQUIRED_CODE
    MESSAGE = WORKSPACE_REQUIRED_MESSAGE


class MovedIntoDefault(_MovedRefusal):
    """After the move, a write on a route that ignores the header (``ROUTE_MOVED_EVEN``, a row-routed path on a
    deployment's route, the projects seam with its switch off): code ``moved_into_default`` (a header would not help).

    HTTP Status: 409 Conflict
    """

    CODE = MOVED_INTO_DEFAULT_CODE
    MESSAGE = MOVED_INTO_DEFAULT_MESSAGE


@dataclass(frozen=True)
class FreezeState:
    """One answer of the freeze read: whether the freeze stands, the workspace id the cut-over's mark names
    (``marked``; None without a mark) and the one the ``default`` slug's guard names (``guarded``); without the freeze
    the guard is not read (None), and ``marked`` is the mark's workspace once moved (None before the move and for a
    malformed mark: the route split, slice B, 7.567.00, tells default by it). ``moved``: with no freeze, whether a
    mark row stands (the deployment has moved; a malformed mark too), None when the mark could not be read
    (``failure``: its error's type, for the log); False under the freeze."""

    frozen: bool
    marked: str | None = None
    guarded: str | None = None
    moved: bool | None = False
    failure: str | None = field(default=None, compare=False)

    def refuses(self, workspace: str | None) -> bool:
        """Whether a write in ``workspace`` (its id; None for the deployment's scope) is refused by this answer: under
        the freeze, the deployment's and default's (the mark's or the guard's workspace)."""
        return self.frozen and (workspace is None or workspace in (self.marked, self.guarded))


_NOT_FROZEN: Final = FreezeState(frozen=False)


class MarkUnreadable(Exception):
    """The freeze stands, and the cut-over's mark could not be read or names no workspace id (its read's error is the
    ``__cause__``)."""


class GuardUnreadable(Exception):
    """The freeze stands, and the ``default`` slug's guard could not be read (its read's error is the ``__cause__``) or
    names no workspace (no ``__cause__``)."""


class FreezeCache:
    """Whether the freeze stands, read through ``read``, and while it does the workspace the cut-over's mark names,
    read through ``read_mark`` right after it, and the one the ``default`` slug's guard names (``read_guard``; None
    for no guard or one naming no workspace, which raises ``GuardUnreadable``): one answer (``FreezeState``) at most
    once per ``ttl_seconds`` of wall time (``clock``, ``time.time``, injectable; LOCKSTEP with the stream's copy,
    which reads ``Date.now()``): M3's wait assumes 30 seconds of wall time, which a monotonic clock does not promise
    across a sandbox's freeze and restore. A clock that went back since the read (an NTP step) leaves the answer
    untrusted, so the rows are read again. Without the freeze the guard is not read, and the mark is read only to
    tell whether the deployment has moved (``FreezeState.moved``: any mark row, a malformed one too). A read that
    raises is not kept: it raises to the caller (a failed mark read under the freeze as ``MarkUnreadable``, a failed
    or empty guard as ``GuardUnreadable``), and the next call reads them again; a failed mark read with no freeze
    answers ``moved=None``, not kept either. Once moved is seen it is kept for the container's life, its workspace
    with it (``FreezeState.marked``): with no freeze the mark is not read again, the freeze row still is, and a
    freeze written later reads the mark with it while it stands (the module docstring: the moved answer is sticky).
    A malformed mark seen with no freeze is kept the same way (moved, naming no workspace), logged and counted
    (``DeploymentFreezeUnreadable``, error type ``MalformedMark``) once, right after it is first recorded and kept: a
    corrected mark is seen only by a recycled container. A log that raises never changes the answer and never
    raises (``_logged_closed``: the standard library logs its failure), so every reader gets the moved answer, never
    an unknown one; the count is tried again at the next fresh read (each 30 seconds) until it succeeds."""

    def __init__(self, read: Callable[[], bool], *, read_mark: Callable[[], str | None],
                 read_guard: Callable[[], str | None], ttl_seconds: float = CACHE_SECONDS,
                 clock: Callable[[], float] = time.time) -> None:
        self._read = read
        self._read_mark = read_mark
        self._read_guard = read_guard
        self._ttl = ttl_seconds
        self._clock = clock
        self._value = _NOT_FROZEN
        self._read_at: float | None = None
        self._moved_for_good = False
        self._moved_to: str | None = None
        self._malformed_counted = False

    def state(self) -> FreezeState:
        now = self._clock()
        if self._read_at is not None and self._read_at <= now < self._read_at + self._ttl:
            return self._value
        if self._read():
            value = FreezeState(frozen=True, marked=self._marked(), guarded=self._guarded())
        elif self._moved_for_good:
            # sticky: the mark is not read again, the freeze row still is, every 30 seconds
            value = FreezeState(frozen=False, marked=self._moved_to, moved=True)
        else:
            moved, marked, failure = self._moved()
            if moved is None:
                self._read_at = None   # not kept: the next call reads again
                return FreezeState(frozen=False, moved=None, failure=failure)
            self._moved_for_good, self._moved_to = moved, marked
            value = FreezeState(frozen=False, marked=marked, moved=True) if moved else _NOT_FROZEN
        self._value, self._read_at = value, now
        if value.moved and value.marked is None and not self._malformed_counted:
            # A malformed mark: the answer kept first, then logged and counted once; a log that fails is logged
            # itself and never changes the answer (no raise), and the next fresh read tries the count again.
            self._malformed_counted = _logged_closed(_MARK_MALFORMED, metric='DeploymentFreezeUnreadable',
                                                     error_type='MalformedMark')
        return value

    def _moved(self) -> tuple[bool | None, str | None, str | None]:
        """Whether a mark row stands (read with no freeze), the workspace it names and a failed read's error type:
        True for any row, a malformed one too (shared/migration_mark.py ``MalformedMark``: only an absent row is not
        moved; it names no workspace), None for a failed read."""
        try:
            marked = self._read_mark()
        except Exception as error:  # noqa: BLE001 - a failed read answers unknown, never not moved
            from shared.migration_mark import MalformedMark  # at first use: shared/aws.py loads Powertools

            return (True, None, None) if isinstance(error, MalformedMark) else (None, None, type(error).__name__)
        return marked is not None, marked, None

    def _marked(self) -> str | None:
        try:
            return self._read_mark()
        except Exception as error:
            raise MarkUnreadable from error

    def _guarded(self) -> str:
        try:
            guarded = self._read_guard()
        except Exception as error:
            raise GuardUnreadable from error
        if guarded is None:
            raise GuardUnreadable
        return guarded


def _workspaces_table() -> Any:
    from shared.tables import get_workspaces_table  # at first use: no AWS client at import

    table = get_workspaces_table()
    if table is None:
        raise ConfigurationError(
            "WORKSPACES_TABLE is not configured: the migration's freeze or the mark cannot be read")
    return table


def _read_freeze_row() -> bool:
    """One strongly consistent, keys-only GetItem of the freeze row in this container's voc-workspaces."""
    return deployment_frozen(_workspaces_table())


def _read_mark_row() -> str | None:
    """One strongly consistent GetItem of the cut-over's mark (``pk``, ``sk`` and ``migrated_to``): the workspace id
    it names, None without a mark row, and ``MalformedMark`` for a row that names no workspace id
    (shared/migration_mark.py ``mark_names``, the strict reader: its "no mark" would let the marked workspace's
    writes through)."""
    from shared.migration_mark import mark_names  # at first use: shared/aws.py loads Powertools

    return mark_names(_workspaces_table())


def _read_guard_row() -> str | None:
    """One strongly consistent GetItem of the ``default`` slug's guard (``pk``, ``sk`` and ``workspace_id``): the
    workspace id it names, None without a guard or with one naming no workspace id (shared/platform_workspaces.py
    ``guard_default``, the retention worker's read)."""
    from shared.platform_workspaces import guard_default  # at first use, as the mark's

    return guard_default(_workspaces_table())


#: This container's read of the freeze, the mark and the guard (the test suites replace it).
FREEZE: FreezeCache = FreezeCache(_read_freeze_row, read_mark=_read_mark_row, read_guard=_read_guard_row)


def _logged(message: str, *, metric: str, error: BaseException | None = None, error_type: str | None = None,
            reason: str | None = None) -> None:
    """One log line (a warning when it names a failed read's error, by its exception or its type's name) and one
    count of ``metric``."""
    from shared.logging import logger, metrics  # at first use: Powertools only once a write is refused

    named = type(error).__name__ if error is not None else error_type
    extra = {'error_type': named} if named is not None else {}
    if reason is not None:
        extra['reason'] = reason
    (logger.warning if named is not None else logger.info)(message, extra=extra)
    metrics.add_metric(name=metric, unit='Count', value=1)


def _logged_closed(message: str, **fields: Any) -> bool:
    """``_logged`` on a refusal's own path (the freeze's, the move's and a read that cannot be told) and the cache's
    malformed mark: a log or count that fails is never the answer, so the refusal stands as it is (a 503 stays a
    503, never a raw 500); the line falls back to the standard library's logger, which needs no Powertools. True
    when ``_logged`` succeeded (the count was made)."""
    try:
        _logged(message, **fields)
    except Exception:  # logged below: the refusal must stand whatever the log does
        import logging

        logging.getLogger(__name__).exception('%s (its log or count failed)', message)
        return False
    return True


#: Who asks, and what a freeze that cannot be read means for it (the log line and its ``reason``): a write is
#: refused; the memory recall (a POST that reads, and marks what it returns used) goes on and marks nothing; a GET
#: that writes as a side effect (``read_may_write``) answers its read and skips that write.
_UNREADABLE: Final = {
    'write': "The migration's freeze could not be read: the deployment's write is refused",
    'recall': "The migration's freeze could not be read: the recall marks nothing used",
    'read': "The migration's freeze could not be read: the read's own write is skipped",
}
#: The same for the cut-over's mark, read while the freeze stands: a write in any workspace is refused, since it
#: cannot tell whether that workspace is the marked one.
_MARK_UNREADABLE: Final = {
    'write': "The cut-over's mark could not be read: the write in a workspace is refused",
    'recall': "The cut-over's mark could not be read: the recall marks nothing used",
    'read': "The cut-over's mark could not be read: the read's own write is skipped",
}
#: The same for the ``default`` slug's guard, read while the freeze stands (a failed read, or a guard naming no
#: workspace): a write in any workspace is refused, since it cannot tell which workspace is default.
_GUARD_UNREADABLE: Final = {
    'write': "The default slug's guard could not be read or names no workspace: the write in a workspace is refused",
    'recall': "The default slug's guard could not be read or names no workspace: the recall marks nothing used",
    'read': "The default slug's guard could not be read or names no workspace: the read's own write is skipped",
}
#: The refusal's log line, by where the write is: the deployment's scope, or a workspace's (default's, or any while
#: the freeze's reads cannot clear it).
_REFUSED: Final = {
    'deployment': "A write in the deployment's scope refused: the deployment is moving into its workspace",
    'workspace': "A write in a workspace refused (default's, or the freeze's reads could not clear it): the deployment "
                 'is moving into its workspace',
}


def refusal(workspace: str | None = None, *, reason: str = 'write') -> DeploymentMoving | None:
    """The freeze's refusal of a write now, in ``workspace`` (its id) or, with None, in the deployment's scope, or
    None: the freeze stands and the write is the deployment's, or is in the workspace the cut-over's mark or the
    ``default`` slug's guard names; or the freeze, or while it stands the mark or the guard, cannot be read, or the
    guard names no workspace (fail closed: logged by ``reason``, ``write``, ``recall`` or ``read``, and counted as
    ``DeploymentFreezeUnreadable``). Without the freeze the guard is not read, and the mark only to tell the move,
    which this answer never refuses (``refuse_after_the_move`` does)."""
    state = _state(reason)
    if isinstance(state, DeploymentMoving):
        return state
    return DeploymentMoving() if state.refuses(workspace) else None


def _state(reason: str) -> FreezeState | DeploymentMoving:
    """This container's answer (``FREEZE.state()``), or, when the freeze, or while it stands the mark or the guard,
    cannot be read, the retryable 503 it fails closed to (logged by ``reason`` and counted)."""
    try:
        return FREEZE.state()
    except MarkUnreadable as unreadable:
        _logged_closed(_MARK_UNREADABLE[reason], metric='DeploymentFreezeUnreadable',
                       error=unreadable.__cause__, reason=reason)
        return DeploymentMoving()
    except GuardUnreadable as unreadable:
        # a guard naming no workspace has no cause: logged by its own name, at warning as a failed read is
        _logged_closed(_GUARD_UNREADABLE[reason], metric='DeploymentFreezeUnreadable',
                       error=unreadable.__cause__ or unreadable, reason=reason)
        return DeploymentMoving()
    except Exception as error:  # noqa: BLE001 - any failure to tell is read as frozen (fail closed)
        _logged_closed(_UNREADABLE[reason], metric='DeploymentFreezeUnreadable', error=error, reason=reason)
        return DeploymentMoving()


#: A mark that could not be read with no freeze (whether the deployment has moved is unknown), by who asks: a moved
#: write is refused (the retryable 503), a read's own write in the deployment's scope is skipped.
_MOVE_UNREADABLE: Final = {
    'write': "The cut-over's mark could not be read with no freeze: the write naming no workspace is refused",
    'recall': "The cut-over's mark could not be read with no freeze: the recall marks nothing used",
    'read': "The cut-over's mark could not be read with no freeze: the read's own write is skipped",
}
#: The move's refusal's log line, by its code.
_MOVED_REFUSED: Final = {
    WORKSPACE_REQUIRED_CODE: "A write naming no workspace refused: the deployment has moved into its default workspace",
    MOVED_INTO_DEFAULT_CODE: "A write in the deployment's old keys refused: the deployment has moved into its default "
                             'workspace',
}


#: A malformed mark seen with no freeze (moved, naming no workspace): no workspace is the moved default, so default's
#: shared stores' writes are refused until an operator fixes the mark and recycles the functions (the answer is sticky
#: until the container is recycled). ``FreezeCache`` logs it once per container, when it first records it.
_MARK_MALFORMED: Final = ("The cut-over's mark names no workspace (malformed): default is not told, its shared stores' "
                          'writes are refused')


def move_state() -> FreezeState | None:
    """This container's answer (``FREEZE.state()``) for a reader that only says less (no log, no count for a failed
    read), or None when the freeze, or while it stands the mark or the guard, cannot be read: ``deployment_moved``
    without a reason, and shared/project_request_scope.py ``is_moved_default``, which needs the mark's workspace too.
    A malformed mark (moved, ``marked`` None) is logged and counted by the cache, once per container, whoever asked
    first (``FreezeCache``; ``DeploymentFreezeUnreadable``, error type ``MalformedMark``), not here on each answer; its
    log never makes this answer None. A write deciding by this answer refuses an unknown one
    (``refuse_while_the_move_is_unknown``)."""
    try:
        return FREEZE.state()
    except Exception:  # noqa: BLE001 - unknown: the caller decides, failing closed
        return None


#: A write in a workspace whose rule turns on the move, while the move cannot be told (``move_state`` None, or a mark
#: that cannot be read with no freeze).
_MOVE_UNKNOWN_SHARED: Final = ("The migration's freeze or the cut-over's mark could not be read: a project's create in a "
                               "workspace slugged default, with the projects' switch off, is refused")


def refuse_while_the_move_is_unknown(state: FreezeState | None) -> None:
    """``DeploymentMoving`` (the retryable 503; logged and counted as a write's ``DeploymentFreezeUnreadable``) when
    ``state`` (``move_state``'s answer) cannot tell the move: None, or with no freeze ``moved`` None; nothing
    otherwise. For a write whose rule turns on the move after its rule let it through
    (shared/project_request_scope.py ``refuse_project_create_elsewhere``): an unknown answer never lets it
    through."""
    if state is not None and (state.frozen or state.moved is not None):
        return
    _logged_closed(_MOVE_UNKNOWN_SHARED, metric='DeploymentFreezeUnreadable',
                   error_type=(state.failure if state is not None else None) or 'unknown', reason='write')
    raise DeploymentMoving


def deployment_moved(*, reason: str | None = None) -> bool | None:
    """Whether the deployment has moved (a mark row and no freeze: ``FreezeState.moved``), False under the freeze
    (the freeze refuses, not the move), None when the freeze or the mark cannot be read (the caller fails closed).
    With ``reason`` (``write``, ``recall`` or ``read``: a caller that fails closed on it, a source's enable, the
    erasure route) a failed read is logged and counted as ``DeploymentFreezeUnreadable``, as the middleware's is;
    without it (a caller that only says less, ``GET /me/workspaces``, the shared stores' check, a room vote's routing,
    whose ballot ``refuse_row_routed`` then logs and counts) it is not. Either way a malformed mark is logged and
    counted once per container, by the cache when it first records it (``FreezeCache``), not by this call."""
    if reason is None:
        found = move_state()
        if found is None:
            return None
        state = found
    else:
        read = _state(reason)
        if isinstance(read, DeploymentMoving):
            return None
        state = read
    if state.frozen:
        return False
    if state.moved is None and reason is not None:
        _logged_closed(_MOVE_UNREADABLE[reason], metric='DeploymentFreezeUnreadable',
                       error_type=state.failure or 'unknown', reason=reason)
    return state.moved


def _move_refusal(state: FreezeState, route_class: str, message: str | None,
                  reason: str) -> DeploymentMoving | _MovedRefusal | None:
    """The move's refusal, from ``state`` (read once by the caller), of a write in the deployment's scope of
    ``route_class``, or None: nothing for a shared route or under the freeze (the freeze's own refusal covers it);
    once moved ``MovedIntoDefault`` for ``ROUTE_MOVED_EVEN``, else ``WorkspaceRequired`` (with ``message`` when
    given; any class but these three reads as moved, the safe side); the retryable 503 when the mark could not be
    read (logged by its error's type, counted as ``DeploymentFreezeUnreadable``)."""
    if route_class == ROUTE_SHARED or state.frozen:
        return None
    if state.moved is None:
        _logged_closed(_MOVE_UNREADABLE[reason], metric='DeploymentFreezeUnreadable',
                       error_type=state.failure or 'unknown', reason=reason)
        return DeploymentMoving()
    if not state.moved:
        return None
    refused = (MovedIntoDefault(message=message) if route_class == ROUTE_MOVED_EVEN
               else WorkspaceRequired(message=message))
    _logged_closed(_MOVED_REFUSED[refused.CODE], metric='DeploymentMovedWriteRefused')
    return refused


def refuse_after_the_move(route_class: str, *, workspace: str | None = None, message: str | None = None) -> None:
    """The deployment's scope's check, the freeze's and the move's on one read of the rows: ``refuse_while_frozen``'s
    503 (with ``workspace``, the id of the workspace a row-routed write lands in), then, for a write in the
    deployment's scope (``workspace`` None), ``WorkspaceRequired`` or ``MovedIntoDefault`` (a non-retryable 409) for
    a ``route_class`` (shared/deployment_freeze_routes.py ``class_of``) the move refuses, with ``message`` for its
    group, the retryable 503 when the mark cannot be read; nothing otherwise or for a shared route. Call it where a
    write names no workspace, for a route that ignores the header, and on a row-routed path."""
    state = _state('write')
    if isinstance(state, DeploymentMoving) or state.refuses(workspace):
        _logged_closed(_REFUSED['deployment' if workspace is None else 'workspace'],
                       metric='DeploymentWriteRefused')
        raise state if isinstance(state, DeploymentMoving) else DeploymentMoving()
    if workspace is None:
        moved = _move_refusal(state, route_class, message, 'write')
        if moved is not None:
            raise moved


def refuse_row_routed(workspace: str | None) -> None:
    """A row-routed path's check (a form's submit and events, a review link's comments, a voting session's ballot),
    before it writes anything, with its stored route's workspace (None for the deployment's): the freeze's 503, then,
    on a deployment's route after the move, the 409 ``moved_into_default`` (the path carries no header to send;
    ``ROW_ROUTED_MOVED_MESSAGE``). After the move M3's routes send every live form to default (M1 refuses while an
    enabled one has an id no route routes), and stamp default's id on each review link of default's registry whose
    row names no workspace (``route_review_links``), so a disabled form, a link that step missed and a deployment room
    vote's session (which answers as unknown first: api/ballots_handler.py ``_routed_workspace``) can meet it, never
    writing the old keys. The webhooks
    need no such check: after the move a delivery on the deployment's address is default's
    (plugins/_shared/base_webhook.py ``_marked_delivery``)."""
    refuse_after_the_move(ROUTE_MOVED_EVEN, workspace=workspace, message=ROW_ROUTED_MOVED_MESSAGE)


def read_may_write(workspace: str | None, *, shared: bool = False, reason: str = 'read') -> bool:
    """Whether a read may make the write it makes as a side effect (a GET that promotes, expires, creates or saves a
    row: the design system's landed logo, a person's brief subscription, a stale plan's expiry, the default and the
    engineering agents' seeding; and the memory recall's mark of what it returns used, ``reason`` ``recall``), in
    ``workspace`` (its id) or, with None, in the deployment's scope, on one read of the rows: False while the freeze
    refuses that write, or the freeze, the mark or the guard cannot be read (logged by ``reason``); and in the
    deployment's scope after the move (or while the mark cannot be read), unless the write is one the deployment keeps
    (``shared``: the brief's status and a plan's expiry; the logo, the agents' and boards' seeds and the memories are
    moved). The read answers as before either way: a 503 would break the page's read, so only its write waits."""
    state = _state(reason)
    if isinstance(state, DeploymentMoving) or state.refuses(workspace):
        return False
    if shared or workspace is not None or state.frozen:
        return True
    if state.moved is None:
        _logged_closed(_MOVE_UNREADABLE[reason], metric='DeploymentFreezeUnreadable',
                       error_type=state.failure or 'unknown', reason=reason)
    return state.moved is False


def refuse_while_frozen(workspace: str | None = None) -> None:
    """``DeploymentMoving`` (a retryable 503) when ``refusal(workspace)``; nothing otherwise. Call it before a write
    writes anything, with the id of the workspace it writes in, or None for a write in the deployment's scope. The
    freeze's alone: after the move it refuses nothing (``refuse_after_the_move``, which includes it, does)."""
    refused = refusal(workspace)
    if refused is not None:
        _logged_closed(_REFUSED['deployment' if workspace is None else 'workspace'],
                       metric='DeploymentWriteRefused')
        raise refused


#: (7.610.00) A write the freeze's check let through whose row moved before it was written (its condition failed).
REFUSED_AFTER_THE_CHECK: Final = ('A write refused: its row changed since the freeze checked it (M3 routing it, or '
                                  "another write of it); the retryable 503 answered, the client's retry reads it again")


def refuse_after_the_check() -> NoReturn:
    """(7.610.00) The freeze's retryable 503 for a write that ``refuse_while_frozen`` let through and whose row moved
    before it was written (its condition failed: M3 routing it in between), logged and counted as the freeze's own
    refusals are (``DeploymentWriteRefused``, reason ``moved_since_the_check``); its retry reads the row again."""
    _logged_closed(REFUSED_AFTER_THE_CHECK, metric='DeploymentWriteRefused', reason='moved_since_the_check')
    raise DeploymentMoving


def named_workspace(event: Mapping[str, Any]) -> str | None:
    """The workspace id the request names: its ``X-Workspace-Id`` (case-insensitive) trimmed, as the resolver trims
    it (shared/workspace.py), or None for none or a blank one (LOCKSTEP with the stream's ``namedWorkspace``). A blank
    one names none, so the freeze governs the write: a route that resolves the header answers it 400 anyway, and one
    that ignores it would otherwise write the deployment's rows past the freeze."""
    named = request_header(event, WORKSPACE_HEADER)
    return (named.strip() or None) if isinstance(named, str) else None


def names_a_workspace(event: Mapping[str, Any]) -> bool:
    """Whether the request names a workspace (``named_workspace``)."""
    return named_workspace(event) is not None


#: Set by the resolver's middleware for a governed write that names a workspace: its route resolves the scope,
#: and if that scope is the deployment's (the projects seam with its switch off) the write is refused there.
_PENDING: ContextVar[bool] = ContextVar('deployment_write_pending', default=False)


@contextmanager
def deployment_write_pending() -> Generator[None]:
    """For the length of one request: a write the freeze governs, which named a workspace. The mark is a
    ``ContextVar``: a thread-pool worker the route starts (``ThreadPoolExecutor.submit`` runs in a fresh context)
    does not see it, so a seam reached from such a worker would not refuse. No route reaches the seam from one today;
    one that does must copy the context (``contextvars.copy_context().run``)."""
    token = _PENDING.set(True)
    try:
        yield
    finally:
        _PENDING.reset(token)


def pending_deployment_write(*, switched: bool = False) -> None:
    """The projects seam's check, where a request resolves to the deployment's rows (shared/project_request_scope.py
    ``project_scope``: while ``RESOLVE`` is off, a request that named a workspace; with it on, ``switched``, one that
    resolved to no workspace): ``refuse_while_frozen`` when the
    resolver's middleware marked this request a governed write; nothing for a read, a route the freeze lets through,
    or a call outside a request. After the move such a write (its header, any non-blank one, let it past the
    middleware) would land in the deployment's old keys: it answers the 409 ``moved_into_default``
    (``PROJECTS_MOVED_MESSAGE``) while the projects' switch is off. ``switched`` (the seam with ``RESOLVE`` on, where
    the request resolved to no workspace: a backstop, the middleware refused such a write already) answers the 409
    ``workspace_required`` instead (``WORKSPACE_REQUIRED_MESSAGE``: the route split, slice B, 7.567.00): with the
    switch on the route honours the header, so opening a workspace is what helps, and ``PROJECTS_MOVED_MESSAGE``'s
    "once projects are switched on" would be wrong."""
    if _PENDING.get():
        if switched:
            refuse_after_the_move(ROUTE_MOVED)
        else:
            refuse_after_the_move(ROUTE_MOVED_EVEN, message=PROJECTS_MOVED_MESSAGE)


def pending_workspace_write(workspace: str) -> None:
    """The projects seam's check with its switch on, where the request resolved to ``workspace`` (its id):
    ``refuse_while_frozen(workspace)`` for a governed write (refused when the cut-over's mark or the ``default``
    slug's guard names it); nothing for a read, a route the freeze lets through, or a call outside a request. The
    resolver's middleware refused such a write by its header already, and this runs only inside a request it marked:
    a backstop on the workspace the route itself resolved, not a check for any other caller."""
    if _PENDING.get():
        refuse_while_frozen(workspace)

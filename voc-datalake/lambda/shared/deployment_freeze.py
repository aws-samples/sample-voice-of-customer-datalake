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
  gave, the guard's), so the mark is read as defence in depth: it catches a mark naming a workspace the guard does
  not, which M3 never writes, and fails closed.
* **After the close, nothing** (the owner's choice (a'), 2026-12-10): M3-5's close (scripts/workspaces/
  migrate_close.py, 7.505.00, which M3's opening runs last, scripts/workspaces/migrate_opening.py, 7.525.00) lifts
  the freeze row in the transaction that opens default, and from then on nothing here refuses a write; a write naming
  no workspace lands in the deployment's old keys, which is why no mark may be written on a real deployment until the
  route split (docs/multi-workspace.md, the cut-over's preconditions, (e4)).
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
  (``refuse_while_frozen``, ``write_refused``); and the chat stream's own copy in TypeScript
  (lambda/stream/src/assistant/runtime/deployment-freeze.ts, LOCKSTEP: the same cache and answer).

Light on purpose (no Powertools at import), so the test suites can stand in for the read in every test
(lambda/conftest.py, plugins/conftest.py).
"""
from __future__ import annotations

import time
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Final

from shared.exceptions import ConfigurationError, ServiceUnavailableError
from shared.http_cache import request_header
from shared.migration_freeze import deployment_frozen

#: What other production modules import (shared/test/test_dunder_all_exports.py holds every name to one such use,
#: ``WORKSPACE_HEADER`` among them: shared/workspace.py's). The test seams stay out, as that test asks: ``FREEZE``
#: and ``FreezeCache`` (lambda/conftest.py and plugins/conftest.py stand one in for the read),
#: ``DEPLOYMENT_MOVING_MESSAGE``, ``MarkUnreadable`` and ``GuardUnreadable`` (the suites' own imports).
__all__ = [
    'DEPLOYMENT_MOVING_CODE',
    'DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS',
    'WORKSPACE_HEADER',
    'WRITE_METHODS',
    'DeploymentMoving',
    'deployment_write_pending',
    'named_workspace',
    'names_a_workspace',
    'pending_deployment_write',
    'pending_workspace_write',
    'read_may_write',
    'refusal',
    'refuse_while_frozen',
    'write_refused',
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


@dataclass(frozen=True)
class FreezeState:
    """One answer of the freeze read: whether the freeze stands, the workspace id the cut-over's mark names
    (``marked``; None without a mark) and the one the ``default`` slug's guard names (``guarded``); both None without
    the freeze, when neither is read."""

    frozen: bool
    marked: str | None = None
    guarded: str | None = None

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
    untrusted, so the rows are read again. Without the freeze neither the mark nor the guard is read. A read that
    raises is not kept: it raises to the caller (a failed mark read as ``MarkUnreadable``, a failed or empty guard as
    ``GuardUnreadable``), and the next call reads them again."""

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

    def state(self) -> FreezeState:
        now = self._clock()
        if self._read_at is not None and self._read_at <= now < self._read_at + self._ttl:
            return self._value
        value = _NOT_FROZEN
        if self._read():
            value = FreezeState(frozen=True, marked=self._marked(), guarded=self._guarded())
        self._value, self._read_at = value, now
        return value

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
        raise ConfigurationError("WORKSPACES_TABLE is not configured: the migration's freeze cannot be read")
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


def _logged(message: str, *, metric: str, error: BaseException | None = None, reason: str | None = None) -> None:
    from shared.logging import logger, metrics  # at first use: Powertools only once a write is refused

    extra = {'error_type': type(error).__name__} if error is not None else {}
    if reason is not None:
        extra['reason'] = reason
    (logger.warning if error is not None else logger.info)(message, extra=extra)
    metrics.add_metric(name=metric, unit='Count', value=1)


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
    """The refusal of a write now, in ``workspace`` (its id) or, with None, in the deployment's scope, or None: the
    freeze stands and the write is the deployment's, or is in the workspace the cut-over's mark or the ``default``
    slug's guard names; or the freeze, or while it stands the mark or the guard, cannot be read, or the guard names no
    workspace (fail closed: logged by ``reason``, ``write``, ``recall`` or ``read``, and counted as
    ``DeploymentFreezeUnreadable``). Without the freeze neither the mark nor the guard is read."""
    try:
        state = FREEZE.state()
    except MarkUnreadable as unreadable:
        _logged(_MARK_UNREADABLE[reason], metric='DeploymentFreezeUnreadable', error=unreadable.__cause__,
                reason=reason)
        return DeploymentMoving()
    except GuardUnreadable as unreadable:
        # a guard naming no workspace has no cause: logged by its own name, at warning as a failed read is
        _logged(_GUARD_UNREADABLE[reason], metric='DeploymentFreezeUnreadable',
                error=unreadable.__cause__ or unreadable, reason=reason)
        return DeploymentMoving()
    except Exception as error:  # noqa: BLE001 - any failure to tell is read as frozen (fail closed)
        _logged(_UNREADABLE[reason], metric='DeploymentFreezeUnreadable', error=error, reason=reason)
        return DeploymentMoving()
    return DeploymentMoving() if state.refuses(workspace) else None


def write_refused(workspace: str | None = None, *, reason: str = 'write') -> bool:
    """Whether a write must not happen now (``refusal``)."""
    return refusal(workspace, reason=reason) is not None


def read_may_write(workspace: str | None) -> bool:
    """Whether a read may make the write it makes as a side effect (a GET that promotes, expires, creates or saves a
    row: the design system's landed logo, a person's brief subscription, a stale plan's expiry, the default and the
    engineering agents' seeding), in ``workspace`` (its id) or, with None, in the deployment's scope: False while
    ``write_refused`` holds, or the freeze, the mark or the guard cannot be read (logged by reason ``read``). The read
    answers as before either way: a 503 would break the page's read, so only its write waits for the freeze to lift
    (the recall's rule, api/memory_handler.py)."""
    return not write_refused(workspace, reason='read')


def refuse_while_frozen(workspace: str | None = None) -> None:
    """``DeploymentMoving`` (a retryable 503) when ``refusal(workspace)``; nothing otherwise. Call it before a write
    writes anything, with the id of the workspace it writes in (a row-routed path: its stored route's), or None for a
    write in the deployment's scope."""
    refused = refusal(workspace)
    if refused is not None:
        _logged(_REFUSED['deployment' if workspace is None else 'workspace'], metric='DeploymentWriteRefused')
        raise refused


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


def pending_deployment_write() -> None:
    """The projects seam's check, where a request that named a workspace resolves to the deployment's rows
    (shared/project_request_scope.py ``project_scope`` while ``RESOLVE`` is off): ``refuse_while_frozen`` when the
    resolver's middleware marked this request a governed write; nothing for a read, a route the freeze lets through,
    or a call outside a request."""
    if _PENDING.get():
        refuse_while_frozen()


def pending_workspace_write(workspace: str) -> None:
    """The projects seam's check with its switch on, where the request resolved to ``workspace`` (its id):
    ``refuse_while_frozen(workspace)`` for a governed write (refused when the cut-over's mark or the ``default``
    slug's guard names it); nothing for a read, a route the freeze lets through, or a call outside a request. The
    resolver's middleware refused such a write by its header already, and this runs only inside a request it marked:
    a backstop on the workspace the route itself resolved, not a check for any other caller."""
    if _PENDING.get():
        refuse_while_frozen(workspace)

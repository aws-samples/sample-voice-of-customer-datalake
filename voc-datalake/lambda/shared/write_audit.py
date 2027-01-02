"""One audit row per accepted REST write of every API (TENETS.md D4; 8.00.00, G136 and G139).

D4: every write records who or what made it, when, and with which version. A feedback item's in-place change
already does (shared/silver_provenance.py), and so does a delete (shared/delete_audit.py); this module records every
other REST write of the API Lambdas. Each handler installs ``middleware`` once (``app.use``), so a route added later is
recorded with no edit of its own; lambda/api/test/test_write_audit_contract.py holds every handler to it: the projects,
settings, engagement (boards and participants) and feedback forms APIs since G136, and since G139 every other one but
two decided exceptions, the ballots API (below) and the global MCP endpoint, which writes nothing of its own (each tool
calls a domain API, which records it). The job workers write no row of their own: the route that started a job names it
by its ``job_id`` (D6).

A write is a POST, PUT, PATCH or DELETE that answered 2xx, made by a signed-in caller (a public route's anonymous
call, a widget's submit or a one-click unsubscribe, names no one and is not recorded: the response it stores is the
record), and not one of the handler's read POSTs (``reads``: a route that answers data and writes nothing). Its row:

    kind       ``write``
    operation  the route as declared, ``"PUT /projects/<project_id>"`` (a template: no id, no content)
    target     the route's own ids, by name (``{"project_id": "p1"}``), and a started job's ``job_id`` (a 202 body's);
               a capability in a path (a review link's ``share_id``, ``CAPABILITY_ARGS``) and an argument that may be
               personal data (a user pool ``username``, ``PERSONAL_ARGS``) are never kept
    actor      ``{sub, kind[, plan_id]}`` (shared/delete_audit.py ``actor_from_event``, shared/actor_stamp.py): a
               person, an admin, an agent, an MCP token or a plan step, told apart; never an email
    version    the app release that made the write (``APP_VERSION``, as a Silver item's ``pipeline_version``)
    status     the answer's HTTP status
    scope      the workspace id, ``deployment``, or ``unattributed`` (below)
    at         when

ONE HANDLER WRITES ITS ROWS ITSELF: the ballots API (api/ballots_handler.py), for a room vote opened or closed
(``POST /voting-sessions``, ``POST /voting-sessions/<session_id>/close``), through ``record_scoped_write``. Its row is
this module's with two differences the owner decided: the actor is its KIND alone (``kind_only``), never the
facilitator's sub; and the scope is the one the handler resolved (a routed vote's workspace), passed in. Its target is
the row's and its project's ids, never the session id (the credential the room's QR carries).

No request body, answer body (but a job id) or free text reaches a row, so D4's "why" is the operation: a reason a
person typed is content, and the rows hold ids and actors only (the delete records' rule).

WHERE. In the scope the request was counted to (shared/usage_meter.py ``current_attribution``: set where a request's
workspace resolves, the same scope that tags its log lines):

- a workspace's write: that workspace's own audit, ``AUDIT#WS#{ws}`` in voc-workspaces (shared/workspace.py
  ``audit_key``), beside its entry, membership and delete records (the X5 precedent), so the workspace's export carries
  it (its ``audit`` entity, jobs/workspace_export/entities.py) and its hard delete keeps it (as every ``AUDIT#WS#`` row);
- the deployment's: ``AUDIT#write#{YYYY-MM-DD}`` (one partition a day) in the table the handler names (``tables``:
  voc-projects, voc-aggregates, voc-feature-requests, voc-participants, voc-conversations or voc-workspaces), as
  ``AUDIT#delete`` is; a request no workspace resolved for is the deployment's, its row's ``scope`` ``unattributed``.
  Each role that puts them is named their writer by lib/utils/audit-row-guard.ts (lib/utils/write-audit-grants.ts).

The sort key is ``{at}#{random}`` (shared/workspace.py ``audit_sort_key``) and each row is put only if new
(shared/audit_rows.py ``put_new_audit_row``); no row carries a ``ttl``: an audit trail never expires.

An erasure by email does not reach these rows and need not: an actor is a Cognito ``sub`` or a synthetic subject,
never an email, and a target holds ids only.

A ROW THAT CANNOT BE WRITTEN never fails its write (the rule of a delete record's workspace copy, X5): the write has
already landed when its answer is ready, so failing it would only make the caller retry a done write. The failure is
logged (the operation and the error's type only) and counted (``WriteAuditFailures``, namespace ``VoC``), so a
missing row can be found.

Load: one PutItem per accepted write (and a strongly consistent GetItem only when botocore retried a put that had
landed). A workspace's rows share its one ``AUDIT#WS#{ws}`` partition, the deployment's one partition a day per table:
both far below a partition's 1,000 writes a second at people's write rates.
"""
from __future__ import annotations

import json
import os
from collections.abc import Callable, Mapping
from typing import Any, Final

from aws_lambda_powertools.event_handler import Response

from shared import usage_meter
from shared.actor_stamp import stamped_actor
from shared.api import matched_route_key
from shared.audit_rows import put_new_audit_row
from shared.aws import get_dynamodb_resource
from shared.delete_audit import actor_from_event
from shared.deployment_freeze import WRITE_METHODS
from shared.logging import logger, metrics
from shared.raw_versions import UNKNOWN_VERSION
from shared.silver_provenance import SYSTEM_ACTOR
from shared.tables import cached_table
from shared.timestamps import now_iso
from shared.workspace import audit_key, audit_sort_key
from shared.workspace_ids import is_workspace_id

__all__ = ['middleware', 'record_scoped_write']

#: The kind of every row this module writes.
WRITE_KIND: Final = 'write'
#: The deployment's write audit partitions: ``AUDIT#write#{YYYY-MM-DD}``.
DEPLOYMENT_AUDIT_PREFIX: Final = 'AUDIT#write#'
#: Route arguments that are capabilities, not ids: never written (a review link's id lets its holder in).
CAPABILITY_ARGS: Final = frozenset({'share_id'})
#: Route arguments that may be personal data, not ids: never written (8.00.00, G139). A user pool's ``username`` is a
#: generated id for a user made by the users API, but an email for one made before it (or signed in by its alias):
#: the row keeps the operation and the actor, never the address (an erasure does not reach these rows).
PERSONAL_ARGS: Final = frozenset({'username'})
#: Every route argument a row never holds.
UNWRITTEN_ARGS: Final = CAPABILITY_ARGS | PERSONAL_ARGS
#: The ``scope`` of a deployment's row whose request resolved the deployment, or resolved nothing.
DEPLOYMENT_SCOPE: Final = 'deployment'
UNATTRIBUTED_SCOPE: Final = 'unattributed'
#: Each target value is cut to this many characters.
_MAX_ID_CHARS: Final = 200
#: The variable naming voc-workspaces (a workspace's rows).
_WORKSPACES_TABLE_ENV: Final = 'WORKSPACES_TABLE'

#: Who decides an actor's ``admin`` kind for a handler whose routes take another pool's tokens (the boards: a board
#: pool's token is never an admin); None: the groups claim (shared/delete_audit.py ``actor_from_event``).
AdminOf = Callable[[Mapping[str, Any]], bool]


def deployment_partition(at: str) -> str:
    """``AUDIT#write#{YYYY-MM-DD}``: the deployment's write audit partition of the day ``at`` (an ISO time) falls on."""
    return f'{DEPLOYMENT_AUDIT_PREFIX}{at[:10]}'


def _version() -> str:
    """This Lambda's release (``APP_VERSION``, lib/utils/app-version-env.ts), read at each write."""
    return os.environ.get('APP_VERSION') or UNKNOWN_VERSION


#: The longest answer body read for a started job's id (a 202's ``{success, job_id, status}`` is far shorter).
_MAX_JOB_BODY_CHARS: Final = 4_096


def _job_id(body: object) -> str | None:
    """A started job's ``job_id``: from a dict body, or from a short JSON text body (shared/assist_jobs.py
    ``accepted`` answers ``json.dumps(started)``)."""
    if isinstance(body, str) and len(body) <= _MAX_JOB_BODY_CHARS:
        try:
            body = json.loads(body)
        except ValueError:
            return None
    job_id = body.get('job_id') if isinstance(body, Mapping) else None
    return job_id if isinstance(job_id, str) and job_id else None


def _target(route_args: Mapping[str, object], body: object) -> dict[str, str]:
    """The route's ids by name (capabilities and personal arguments left out) and a started job's id, each bounded."""
    ids = {str(name): value[:_MAX_ID_CHARS] for name, value in route_args.items()
           if name not in UNWRITTEN_ARGS and isinstance(value, str) and value}
    job_id = _job_id(body)
    if job_id is not None and 'job_id' not in ids:
        ids['job_id'] = job_id[:_MAX_ID_CHARS]
    return ids


def write_row(*, operation: str, target: Mapping[str, str], actor: Mapping[str, object], status: int,
              scope: str, at: str, version: str, kind_only: bool = False) -> dict[str, Any]:
    """The row of one write in ``scope`` (a workspace id, ``deployment`` or ``unattributed``), keyed where it goes.
    ``kind_only``: the actor's kind alone, never its sub (the ballots API's room votes, the module docstring)."""
    pk = audit_key(scope) if is_workspace_id(scope) else deployment_partition(at)
    stamped = stamped_actor(actor, fallback=SYSTEM_ACTOR)
    return {'pk': pk, 'sk': audit_sort_key(at), 'kind': WRITE_KIND, 'operation': operation, 'target': dict(target),
            'actor': {'kind': stamped['kind']} if kind_only else stamped, 'version': version, 'status': status,
            'scope': scope, 'at': at}


def _scope() -> str:
    """The workspace this request was counted to, else ``deployment`` / ``unattributed`` (the module docstring)."""
    attribution = usage_meter.current_attribution()
    if is_workspace_id(attribution):
        return attribution
    return DEPLOYMENT_SCOPE if attribution == usage_meter.DEPLOYMENT else UNATTRIBUTED_SCOPE


def _table(env: str) -> Any:
    """The table ``env`` names; ``LookupError`` when it is unset (counted as a failed row)."""
    name = os.environ.get(env, '')
    if not name:
        raise LookupError(env)
    return cached_table(get_dynamodb_resource(), name)


def _table_env(tables: Mapping[str, str], path: str) -> str:
    """The variable naming the deployment's table of a route at ``path``: its longest matching prefix in ``tables``;
    ``LookupError`` for a path none matches."""
    matches = [prefix for prefix in tables if path == prefix or path.startswith(prefix.rstrip('/') + '/')]
    if not matches:
        raise LookupError(path)
    return tables[max(matches, key=len)]


def _put_or_count(operation: str, put: Callable[[], None]) -> None:
    """Run ``put`` (a row's build and put); a failure is logged and counted, never raised (the module docstring)."""
    try:
        put()
    except Exception as exc:  # noqa: BLE001 - a write's audit row never fails the write it records
        logger.warning('Could not record a write', extra={'operation': operation, 'error_type': type(exc).__name__})
        metrics.add_metric(name='WriteAuditFailures', unit='Count', value=1)


def record_write(*, operation: str, path: str, route_args: Mapping[str, object], body: object,
                 actor: Mapping[str, object], status: int, tables: Mapping[str, str]) -> None:
    """Write the row of one accepted write in this request's scope; never raises (the module docstring)."""
    def put() -> None:
        scope = _scope()
        row = write_row(operation=operation, target=_target(route_args, body), actor=actor, status=status,
                        scope=scope, at=now_iso(), version=_version())
        env = _WORKSPACES_TABLE_ENV if is_workspace_id(scope) else _table_env(tables, path)
        put_new_audit_row(_table(env), row)

    _put_or_count(operation, put)


def record_scoped_write(*, operation: str, target: Mapping[str, object], actor: Mapping[str, object], status: int,
                        workspace: str | None, table_of: Callable[[str | None], Any], kind_only: bool = False) -> None:
    """Write the row of one accepted write whose handler resolved its scope itself (the ballots API, the module
    docstring): ``workspace``'s audit, or the deployment's (scope ``deployment``), in the table ``table_of(workspace)``
    names, resolved here so that a table not configured is a failed row too. ``target``'s non-empty text ids only,
    bounded, capabilities left out. Never raises."""
    def put() -> None:
        scope = workspace if workspace is not None else DEPLOYMENT_SCOPE
        row = write_row(operation=operation, target=_target(target, None), actor=actor, status=status, scope=scope,
                        at=now_iso(), version=_version(), kind_only=kind_only)
        put_new_audit_row(table_of(workspace), row)

    _put_or_count(operation, put)


def _accepted(response: object) -> int | None:
    """The status of a 2xx answer, else None."""
    status = response.status_code if isinstance(response, Response) else None
    return status if isinstance(status, int) and 200 <= status < 300 else None


def middleware(*, tables: Mapping[str, str], reads: frozenset[str] = frozenset(),
               admin_of: AdminOf | None = None) -> Callable[[Any, Callable[[Any], Any]], Any]:
    """A handler's write-audit middleware (``app.use(middlewares=[...])``): after each route, the row of an accepted
    write (the module docstring). ``tables``: route path prefix → the variable naming the deployment's table for it
    (``{'/': 'PROJECTS_TABLE'}``). ``reads``: the handler's read POSTs, by route key (``"POST /projects/library/context"``).
    ``admin_of``: who is an admin, for a handler that takes another pool's tokens."""
    def audit_writes(app: Any, next_middleware: Callable[[Any], Any]) -> Any:
        response = next_middleware(app)
        event = app.current_event
        operation = matched_route_key(app)
        status = _accepted(response)
        if status is None or event.http_method.upper() not in WRITE_METHODS or operation in reads:
            return response
        raw = event.raw_event
        actor = actor_from_event(raw, admin=None if admin_of is None else admin_of(raw))
        if actor == SYSTEM_ACTOR:
            return response
        route_args = app.context.get('_route_args')
        path = operation.split(' ', 1)[1] if ' ' in operation else ''
        record_write(operation=operation, path=path, route_args=route_args if isinstance(route_args, Mapping) else {},
                     body=response.body if isinstance(response, Response) else None, actor=actor, status=status,
                     tables=tables)
        return response

    return audit_writes

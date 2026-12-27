"""The agents' memory, curated by a person (8.00.00, G204; included by ``api/agents_handler.py``): a repository
connection's memories and its roles' lessons, read, written, approved, edited, forgotten and restored, and the
retention pass that hides what is past its review.

    GET  /agents/engineering/memory/<connection>                           -> {connection, scopes, pending}
    GET  /agents/engineering/memory/<connection>/<memory_id>?scope=&role=    -> {connection, memory, versions}
    POST /agents/engineering/memory/<connection>  {scope, role?, subject, kind, statement, review_by?}
                                                                          -> 201 {connection, memory}
    POST /agents/engineering/memory/<connection>/<memory_id>/approve  {scope, role?, version}  -> {connection, memory}
    POST /agents/engineering/memory/<connection>/<memory_id>/edit  {scope, role?, base_version, statement?, review_by?}
                                                                          -> {connection, memory}
    POST /agents/engineering/memory/<connection>/<memory_id>/forget   {scope, role?}  -> {connection, memory}
    POST /agents/engineering/memory/<connection>/<memory_id>/restore  {scope, role?}  -> {connection, memory}
    POST /agents/engineering/memory/<connection>/retention  {apply}        -> {connection, due, hidden, more}

``scope`` is ``repository`` (the connection's) or ``role`` (one agent role's lessons on it, ``role`` named). A
person's own memories are never here: an administrator neither reads nor approves them (agent_memory/store.py). The
store decides the rest: an administrator's write and edit are approved at once (a new version, never an overwrite:
D1), an approval never moves the approved version down, forget archives (out of every recall, restorable), and the
retention pass (agent_memory/retention.py) forgets what is past its review, deleting nothing.

Administrators of the request's scope only, acting for themselves (the engineering gate, ``require_engineering_admin``:
inside a workspace its admins, its own memory), 404 while the engineering agents are off; each write recorded in
the scope's engineering audit (shared/engineering_audit.py: who, what, the ids, never the statement); 409 when the
memory changed since the screen read it, 503 when the table cannot be read or written. The engineering package ships
only with the module on, so it is imported where it is used.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime
from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import BotoCoreError, ClientError

from shared.agents_store import require_agents_table
from shared.engineering_agent_runs import connection_row
from shared.engineering_agents import engineering_client_and_table, require_engineering_on
from shared.engineering_audit import audited
from shared.engineering_gate import require_engineering_admin
from shared.exceptions import AuthorizationError, ConflictError, NotFoundError, ServiceUnavailableError, ValidationError
from shared.logging import logger, tracer
from shared.project_access import Caller
from shared.request_body import json_object_body
from shared.route_answers import json_response

__all__ = ['app']

#: A memory's id (agent_memory/store.py ``_new_id``).
MEMORY_ID: Final = re.compile(r'amem_[0-9a-f]{16}\Z')
#: The scopes a person curates here.
CURATED: Final = ('repository', 'role')
NOT_SAVED: Final = 'the memory could not be saved: read it again and retry'
_STATUSES: Final = {'invalid': ValidationError, 'not_found': NotFoundError, 'forbidden': AuthorizationError,
                    'conflict': ConflictError}

app = Router()


def _admin() -> Caller:
    """404 while the module is off, then the engineering gate (403 for anyone but an administrator)."""
    require_engineering_on()
    return require_engineering_admin(app.current_event.raw_event)


def _connection(connection_id: str) -> str:
    """The connection, once it is the scope's stored one (404 for another scope's or none: its memory is never read or
    written beside a connection the scope does not hold)."""
    from engineering.workspace.layout import CONNECTION
    if not CONNECTION.fullmatch(connection_id) or connection_row(require_agents_table(), connection_id) is None:
        raise NotFoundError('no such connection')
    return connection_id


def _memory_id(memory_id: str) -> str:
    if not MEMORY_ID.fullmatch(memory_id):
        raise NotFoundError('no such memory')
    return memory_id


def _scope(connection: str, kind: object, role: object) -> Any:
    from engineering.agent_memory.model import AgentMemoryError, Scope
    if kind not in CURATED:
        raise ValidationError('scope is repository or role')
    try:
        return Scope('role', connection, role=str(role or '')) if kind == 'role' else Scope('repository', connection)
    except AgentMemoryError as refused:
        raise ValidationError(str(refused)) from None


def _call[T](call: Callable[[], T], failed: str = 'the agents\' memory could not be read: retry') -> T:
    """``call()``, the store's refusals answered with their status and a failed call with 503."""
    from engineering.agent_memory.model import AgentMemoryError
    try:
        return call()
    except AgentMemoryError as refused:
        raise _STATUSES.get(refused.kind, ValidationError)(str(refused)[:500]) from None
    except (ClientError, BotoCoreError) as exc:
        logger.exception('engineering: an agent memory call failed')
        raise ServiceUnavailableError(failed) from exc


def _store(caller: Caller) -> Any:
    """The store, whose one person is the administrator calling (a signed-in user of this deployment)."""
    from engineering.agent_memory.store import AgentMemoryStore
    client, table = engineering_client_and_table()
    return AgentMemoryStore(client, table, is_user=lambda person: person == caller.subject)


def _actor(caller: Caller) -> Any:
    from engineering.knowledge.store import Actor
    return Actor(caller.subject, 'person', admin=True)


def _ws() -> str:
    from engineering.connectors.identity import current_ws
    return current_ws()


def memory_view(memory: Any, today: date) -> dict[str, Any]:
    """A memory as the page shows it: its approved and latest statements, its status and what the retention pass would
    do with it today (``due``: '' or its reason)."""
    from engineering.agent_memory.retention import due_reason
    scope = memory.scope
    return {'memory_id': memory.memory_id, 'scope': scope.kind, 'role': scope.role or None, 'subject': memory.subject,
            'kind': memory.kind, 'status': memory.status, 'latest_version': memory.latest_version,
            'approved_version': memory.approved_version, 'statement': memory.statement,
            'latest_statement': memory.latest_statement, 'confidence': memory.confidence,
            'review_by': memory.review_by or None, 'confirmations': memory.confirmations,
            'revision': memory.revision, 'created_at': memory.created_at, 'updated_at': memory.updated_at,
            'due': due_reason(memory, today)}


def version_view(version: Any) -> dict[str, Any]:
    provenance = version.provenance
    return {'version': version.version, 'status': version.status, 'statement': version.statement,
            'confidence': version.confidence, 'review_by': version.review_by or None,
            'provenance': {'run_id': provenance.run_id or None, 'task_id': provenance.task_id or None,
                           'comment_url': provenance.comment_url or None, 'person': provenance.person or None,
                           # (8.00.00) a run's repository memory's version: the step that wrote it and its commit
                           'step': version.prov_step or None, 'commit': version.prov_commit or None},
            'feedback_ids': list(version.feedback_ids), 'author': version.author, 'author_kind': version.author_kind,
            'base_version': version.base_version, 'created_at': version.created_at,
            'approved_by': version.approved_by or None, 'approved_at': version.approved_at or None}


def _scopes(connection: str) -> list[Any]:
    """The connection's repository scope, then each agent role's, by name."""
    from engineering.agent_memory.model import Scope
    from engineering.connectors.identity import AGENT_ROLES
    return [Scope('repository', connection), *(Scope('role', connection, role=role) for role in sorted(AGENT_ROLES))]


def _today() -> date:
    return datetime.now(UTC).date()


@app.get('/agents/engineering/memory/<connection_id>')
@tracer.capture_method(capture_response=False)
def list_engineering_memory(connection_id: str):
    """The connection's memories, the repository's and each role's that holds any, and how many wait for review."""
    caller = _admin()
    connection = _connection(connection_id)
    store, ws, by, today = _store(caller), _ws(), _actor(caller), _today()
    scopes = []
    for scope in _scopes(connection):
        memories = _call(lambda scope=scope: store.agent_memories(ws, scope, by=by))
        if memories or scope.kind == 'repository':
            scopes.append({'scope': scope.kind, 'role': scope.role or None,
                           'memories': [memory_view(memory, today) for memory in memories]})
    pending = sum(1 for entry in scopes for view in entry['memories']
                  if view['status'] != 'archived' and view['latest_version'] > view['approved_version'])
    return {'connection': connection, 'scopes': scopes, 'pending': pending}


def _query(name: str) -> str:
    value = (app.current_event.query_string_parameters or {}).get(name)
    return value if isinstance(value, str) else ''


@app.get('/agents/engineering/memory/<connection_id>/<memory_id>')
@tracer.capture_method(capture_response=False)
def get_engineering_memory(connection_id: str, memory_id: str):
    """``?scope=repository|role&role=<role>`` → one memory and its every version, oldest first (D1); 404 for none."""
    caller = _admin()
    connection, number = _connection(connection_id), _memory_id(memory_id)
    scope = _scope(connection, _query('scope'), _query('role'))
    store, ws, by = _store(caller), _ws(), _actor(caller)
    versions = _call(lambda: store.agent_memory_history(ws, scope, number, by=by))
    memory = _call(lambda: store.agent_memory(ws, scope, number, by=by))
    return {'connection': connection, 'memory': memory_view(memory, _today()),
            'versions': [version_view(version) for version in versions]}


def _body(allowed: frozenset[str], required: frozenset[str], shape: str) -> dict[str, Any]:
    body = json_object_body(app)
    if set(body) - allowed or not set(body) >= required:
        raise ValidationError(f'the body is {shape}')
    return body


def _number(body: Mapping[str, Any], name: str) -> int:
    value = body.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValidationError(f'{name} is a version number')
    return value


def _review_by(body: Mapping[str, Any]) -> date | None:
    value = body.get('review_by')
    if value is None:
        return None
    try:
        if isinstance(value, str):
            return date.fromisoformat(value)
    except ValueError:
        pass
    raise ValidationError('review_by is a day, YYYY-MM-DD')


def _text(body: Mapping[str, Any], name: str) -> str:
    value = body.get(name)
    if not isinstance(value, str):
        raise ValidationError(f'{name} is text')
    return value


def _write(caller: Caller, kind: str, ids: Mapping[str, object], write: Callable[[], Any]) -> Any:
    """``write`` recorded in the scope's engineering audit, its refusals (no row) and failures answered."""
    from engineering.agent_memory.model import AgentMemoryError
    return _call(lambda: audited(require_agents_table(), kind, by=caller.subject, ids=ids, write=write,
                                 refusals=(AgentMemoryError,)), NOT_SAVED)


@app.post('/agents/engineering/memory/<connection_id>')
@tracer.capture_method(capture_response=False)
def write_engineering_memory(connection_id: str):
    """``{scope, role?, subject, kind, statement, review_by?}`` → 201: an administrator's memory, approved at once (its
    provenance the administrator); the same statement on the same subject is a confirmation of that memory instead."""
    caller = _admin()
    connection = _connection(connection_id)
    body = _body(frozenset({'scope', 'role', 'subject', 'kind', 'statement', 'review_by'}),
                 frozenset({'scope', 'subject', 'kind', 'statement'}),
                 '{scope, role?, subject, kind, statement, review_by?}')
    scope = _scope(connection, body['scope'], body.get('role'))
    from engineering.agent_memory.model import AgentMemoryError, MemoryInput, Provenance
    try:
        memory = MemoryInput(subject=_text(body, 'subject'), kind=_text(body, 'kind'),
                             statement=_text(body, 'statement'), provenance=Provenance(person=caller.subject),
                             review_by=_review_by(body))
    except AgentMemoryError as refused:
        raise ValidationError(str(refused)[:500]) from None
    store, ws, by = _store(caller), _ws(), _actor(caller)
    learned = _write(caller, 'agent_memory.write', {'connection': connection, 'scope': scope.kind, 'role': scope.role},
                     lambda: store.write_agent_memory(ws, scope, memory, by=by, review_texts=()))
    logger.info('engineering: a memory written by a person', extra={'connection_id': connection,
                                                                   'confirmed': learned.confirmed})
    return json_response(201, {'connection': connection, 'memory': memory_view(learned.memory, _today()),
                               'confirmed': learned.confirmed})


def _target(connection_id: str, memory_id: str, allowed: frozenset[str], required: frozenset[str],
            shape: str) -> tuple[Caller, str, str, Any, dict[str, Any]]:
    """The administrator, the connection, the memory, its scope and the body of one memory's change, each checked
    before anything is recorded or written."""
    caller = _admin()
    connection, number = _connection(connection_id), _memory_id(memory_id)
    body = _body(allowed | {'scope', 'role'}, required | {'scope'}, shape)
    return caller, connection, number, _scope(connection, body['scope'], body.get('role')), body


def _done(caller: Caller, connection: str, scope: Any, number: str, kind: str, write: Callable[[Any, str, Any], Any],
          version: int | None = None) -> dict[str, Any]:
    """``write(store, ws, by)``, recorded in the audit with the memory's ids, and the memory as it is now."""
    store, ws, by = _store(caller), _ws(), _actor(caller)
    ids = {'connection': connection, 'scope': scope.kind, 'role': scope.role, 'memory_id': number, 'version': version}
    memory = _write(caller, kind, ids, lambda: write(store, ws, by))
    logger.info(f'engineering: a memory {kind.removeprefix("agent_memory.")}', extra={'connection_id': connection})
    return {'connection': connection, 'memory': memory_view(memory, _today())}


@app.post('/agents/engineering/memory/<connection_id>/<memory_id>/approve')
@tracer.capture_method(capture_response=False)
def approve_engineering_memory(connection_id: str, memory_id: str):
    """``{scope, role?, version}``: a draft version becomes the memory's approved one (never one older than it)."""
    caller, connection, number, scope, body = _target(connection_id, memory_id, frozenset({'version'}),
                                                      frozenset({'version'}), '{scope, role?, version}')
    version = _number(body, 'version')
    return _done(caller, connection, scope, number, 'agent_memory.approve',
                 lambda store, ws, by: store.approve_agent_memory(ws, scope, number, version, by=by), version)


@app.post('/agents/engineering/memory/<connection_id>/<memory_id>/edit')
@tracer.capture_method(capture_response=False)
def edit_engineering_memory(connection_id: str, memory_id: str):
    """``{scope, role?, base_version, statement?, review_by?}``: a new version on the latest one, approved at once
    (an unchanged statement is the administrator's "still true": its review date moves on)."""
    caller, connection, number, scope, body = _target(
        connection_id, memory_id, frozenset({'base_version', 'statement', 'review_by'}), frozenset({'base_version'}),
        '{scope, role?, base_version, statement?, review_by?}')
    base, review_by = _number(body, 'base_version'), _review_by(body)
    statement = None if body.get('statement') is None else _text(body, 'statement')
    return _done(caller, connection, scope, number, 'agent_memory.edit',
                 lambda store, ws, by: store.edit_agent_memory(ws, scope, number, base_version=base, by=by,
                                                               review_texts=(), statement=statement,
                                                               review_by=review_by), base)


@app.post('/agents/engineering/memory/<connection_id>/<memory_id>/forget')
@tracer.capture_method(capture_response=False)
def forget_engineering_memory(connection_id: str, memory_id: str):
    """``{scope, role?}``: archived, out of every recall, restorable; forgetting a forgotten one answers it."""
    caller, connection, number, scope, _ = _target(connection_id, memory_id, frozenset(), frozenset(), '{scope, role?}')
    return _done(caller, connection, scope, number, 'agent_memory.forget',
                 lambda store, ws, by: store.forget_agent_memory(ws, scope, number, by=by))


@app.post('/agents/engineering/memory/<connection_id>/<memory_id>/restore')
@tracer.capture_method(capture_response=False)
def restore_engineering_memory(connection_id: str, memory_id: str):
    """``{scope, role?}``: a forgotten memory back as it was (active when it has an approved version)."""
    caller, connection, number, scope, _ = _target(connection_id, memory_id, frozenset(), frozenset(), '{scope, role?}')
    return _done(caller, connection, scope, number, 'agent_memory.restore',
                 lambda store, ws, by: store.restore_agent_memory(ws, scope, number, by=by))


@app.post('/agents/engineering/memory/<connection_id>/retention')
@tracer.capture_method(capture_response=False)
def run_engineering_memory_retention(connection_id: str):
    """``{apply}``: what the retention pass hides on the connection (agent_memory/retention.py), forgotten when
    ``apply`` is true, else listed (a preview, nothing written). Nothing is deleted."""
    caller = _admin()
    connection = _connection(connection_id)
    body = _body(frozenset({'apply'}), frozenset({'apply'}), '{apply: true | false}')
    if not isinstance(body['apply'], bool):
        raise ValidationError('apply is true or false')
    from engineering.agent_memory.retention import retention_pass
    store, ws, by, today = _store(caller), _ws(), _actor(caller), _today()

    def run() -> Any:
        return retention_pass(store, ws, _scopes(connection), by=by, today=today, apply=body['apply'])
    done = _write(caller, 'agent_memory.retention', {'connection': connection}, run) if body['apply'] else _call(run)
    logger.info('engineering: the agent memory retention pass', extra={
        'connection_id': connection, 'due': len(done.due), 'hidden': len(done.hidden)})
    return {'connection': connection, 'apply': body['apply'],
            'due': [{**memory_view(item.memory, today), 'due': item.reason} for item in done.due],
            'hidden': list(done.hidden), 'more': done.more}

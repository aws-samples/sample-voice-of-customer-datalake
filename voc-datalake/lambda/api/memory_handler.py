"""
Memory API Lambda (``voc-memory-api``) — every ``/memory`` route.

Who may do what:

* **Company** memories are visible to every signed-in user (§0 M7). Curating
  them — adding live, editing, forgetting, restoring, merging, resolving the
  review queue, importing pages — needs a *curator*: a workspace admin or a user
  with the ``memory_reviewer`` flag (``USERFLAGS#{sub}`` / ``config`` in the
  aggregates table). A non-curator's company add is stored as ``proposed``.
  Anyone may ``confirm`` (+1) a company memory.
* **Personal** memories are their owner's only; admins never see their
  content. A personal id is only ever looked up under the caller's own
  partition, so another user's memory is a 404, not a 403.
* **Delegated** principals (MCP tokens, ``agent:`` principals) may read
  (``retrieve``, ``conflict-check``) company memory only and write nothing, but for one write (8.00.00, the owner's
  decision of 2026-12-26): an engineering run's principal (``agent:engineering-run-<run>``) adds, through
  ``POST /memory``, a note of what the run did to the personal memory of the person it acts for, and no one else's;
  live for a person working AI-driven, else ``proposed`` for them to keep or forget (shared/memory_run_notes.py).

Inside a workspace (``X-Workspace-Id``; docs/multi-workspace.md, "Request flow": memory) every route acts on that
workspace's memories (shared/memory_store.py, its partitions), resolved first, before anything else, for any member
(shared/request_workspace.py; fresh for a write, from the warm cache for a read and for the assistant's
``POST /memory/retrieve``, its ``used`` marks included): its **admins** curate (the deployment's ``admins`` group and the
``memory_reviewer`` flag grant nothing there), a **viewer** reads only, and a page import is the workspace's (its page under
``ws/{ws}/memory-imports/``, its queue message naming the workspace: shared/memory_store.py ``import_message``, so the
extractor writes its memories there). A request that names no workspace keeps the deployment's memories and rules, as before.

``POST /memory/retrieve`` and ``GET /memory/conflict-check`` are internal: the
stream assistant and the agents runtime call them with the end user's claims.
Statements are screened (``memory_policy.clean_statement``) on every write;
an instruction-shaped statement is a 400. Subjects and content are never logged.
"""

import json
import os
import sys
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aws_lambda_powertools.event_handler import Response, content_types

from shared import deployment_freeze, user_flags, write_audit
from shared import memory_policy as policy
from shared import memory_run_notes as run_notes
from shared import memory_store as store
from shared.ai_writing import autonomous_write_is_live
from shared.api import api_handler, create_api_resolver, validate_int
from shared.aws import get_dynamodb_resource, get_s3_client, get_sqs_client
from shared.category_access import CategoryScope
from shared.category_gate import read_categories_config, scope_in
from shared.exceptions import (
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    PayloadTooLargeError,
    ServiceError,
    ValidationError,
)
from shared.logging import logger, tracer
from shared.memory_categories import category_ids, classify_statement
from shared.project_access import Caller
from shared.project_gate import caller_from_event
from shared.request_body import json_body_value
from shared.request_workspace import (
    request_workspace,
    require_workspace_writer,
    route_scope,
    route_workspace,
)
from shared.review_copies import MEMORY_CITED, index_memory
from shared.scope_names import HiddenNames, hidden_names_for
from shared.snapstart import api_route_warmer, register_snapshot_hooks
from shared.timestamps import now_iso
from shared.warm_init import warm_at_init
from shared.workspace import WorkspaceContext, is_workspace_admin
from shared.ws_repo import WorkspaceScope, partition_scope

AGGREGATES_TABLE = os.environ.get('AGGREGATES_TABLE', '')
RAW_DATA_BUCKET = os.environ.get('RAW_DATA_BUCKET', '')
# The CDK names the variable MEMORY_EXTRACT_QUEUE_URL (lib/stacks/api-stack.ts).
MEMORY_QUEUE_URL = os.environ.get('MEMORY_EXTRACT_QUEUE_URL', '')

MEMORY_NOT_FOUND = 'Memory not found'
IMPORT_NOT_FOUND = 'Import not found'
MAX_QUERY_CHARS = 4_000
MAX_TITLE_CHARS = 200
MAX_URL_CHARS = 2_000
DEFAULT_PAGE = 50
MAX_PAGE = 100
MAX_REVIEW_ITEMS = 200
_REFUSAL_MESSAGES = {
    'not_text': 'statement must be a string',
    'injection': 'statement reads like an instruction to the assistant and cannot be stored',
    'profanity': 'statement contains language that cannot be stored',
    'judgment': 'statement contains a judgment about a person and cannot be stored',
    'too_short': f'statement must be {policy.MIN_STATEMENT_CHARS}-{policy.MAX_STATEMENT_CHARS} characters',
}

app = create_api_resolver()
#: A request whose workspace could not be resolved (a DynamoDB fault).
FAILED_WORKSPACE = 'Failed to open the memory'
#: The POST routes that only read (the assistant's recall on every run): resolved from the warm cache, as a GET is.
READ_ONLY_POSTS = frozenset({'/memory/retrieve'})


def workspace_middleware(app, next_middleware):
    """Every route acts in the workspace the request names: resolved first, before any read or write (the caller's
    membership; fresh for a write, so a removed member writes nothing there), kept for the route in the request's
    context. None for a request that names none: the deployment's memories, as before."""
    event = app.current_event.raw_event
    reads = app.current_event.http_method == 'GET' or app.current_event.path in READ_ONLY_POSTS
    context = request_workspace(event, FAILED_WORKSPACE, fresh=not reads)
    app.append_context(workspace=context)
    return next_middleware(app)


app.use(middlewares=[workspace_middleware])
# Every accepted memory write gets its write audit row, in the request's workspace or the deployment's
# voc-aggregates (D4, G139, shared/write_audit.py), beside its own audit event (MEMEVT#); a retrieve is a read.
audit_writes = write_audit.middleware(tables={'/': 'AGGREGATES_TABLE'}, reads=frozenset({'POST /memory/retrieve'}))
app.use(middlewares=[audit_writes])


def _workspace_context() -> WorkspaceContext | None:
    return route_workspace(app)


def _workspace() -> WorkspaceScope | None:
    return route_scope(app)


# ── Tables + caller ──────────────────────────────────────────────────────────
def get_memory_table():
    table = store.get_memory_table()
    if table is None:
        raise ConfigurationError('Memory is not configured')
    return table


def get_aggregates_table():
    return get_dynamodb_resource().Table(AGGREGATES_TABLE) if AGGREGATES_TABLE else None


def _now() -> datetime:
    return datetime.now(UTC)


def _caller() -> Caller:
    return caller_from_event(app.current_event.raw_event)


def _category_scope(caller: Caller) -> CategoryScope:
    """The feedback categories ``caller`` may see — company memories about any
    other category are hidden, like the reviews they were learned from. Inside a workspace, against that
    workspace's categories and restricted sources (never the deployment's: D8), where its admin role, never the
    deployment's ``admins`` group, sees every category. Fails closed (ServiceError) when access cannot be verified."""
    return scope_in(caller, get_aggregates_table(), _workspace_context())


def _reader(caller: Caller) -> tuple[CategoryScope, HiddenNames | None]:
    """``caller``'s category scope and, when it is restricted, the category names it may not
    read (a memory naming one is withheld even without category tags — owner rule 2026-10-21).
    The config read is strong and fails closed (500)."""
    scope = _category_scope(caller)
    return scope, hidden_names_for(scope, get_aggregates_table(), workspace=_workspace())


def _visible(rows: list[dict], reader: tuple[CategoryScope, HiddenNames | None]) -> list[dict]:
    """``rows`` the reader may see; unchanged (not copied) when their category rule hides nothing."""
    scope, hidden = reader
    if scope.categories_all:
        return rows
    return [row for row in rows if store.visible_to(scope, row, hidden)]


def _person(caller: Caller) -> Caller:
    """A real signed-in person (not a delegated credential), or 403."""
    if caller.delegated or not caller.subject:
        raise AuthorizationError('Memory writes need a signed-in user')
    return caller


def _writer(caller: Caller) -> Caller:
    """``_person``, and inside a workspace one who writes there (an editor or an admin; a viewer reads only)."""
    _person(caller)
    context = _workspace_context()
    if context is not None:
        require_workspace_writer(context)
    return caller


def is_curator(caller: Caller) -> bool:
    """Admin, or a user flagged ``memory_reviewer``; inside a workspace, its admins only. A failed flag read is
    "no"."""
    if caller.delegated or not caller.subject:
        return False
    context = _workspace_context()
    if context is not None:
        return is_workspace_admin(context)
    if caller.is_admin:
        return True
    aggregates = get_aggregates_table()
    if aggregates is None:
        return False
    try:
        return user_flags.is_memory_reviewer(aggregates, caller.subject)
    except Exception:  # noqa: BLE001 - fail closed: no curation on a read failure
        logger.warning('User flags read failed; treating the caller as a non-curator')
        return False


def _curators() -> str:
    return "the workspace's admins" if _workspace_context() is not None else 'admins and memory reviewers'


def _require_curator(caller: Caller) -> None:
    if not is_curator(caller):
        raise AuthorizationError(f'Only {_curators()} can do this')


def _body() -> dict:
    """The request body as an object. Unparseable JSON is the shared helper's
    400; a body that parses to a non-object keeps this API's own wording."""
    body = json_body_value(app)
    if body is None:
        return {}
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    return body


def _params() -> dict:
    return app.current_event.query_string_parameters or {}


# ── Validation ───────────────────────────────────────────────────────────────
def _choice(value: object, allowed: tuple, field: str, default: str | None = None) -> str | None:
    if value in (None, ''):
        return default
    if not isinstance(value, str) or value not in allowed:
        raise ValidationError(f"{field} must be one of: {', '.join(allowed)}")
    return value


def _statement(value: object) -> str:
    if isinstance(value, str) and len(value) > policy.MAX_STATEMENT_CHARS:
        raise ValidationError(f'statement must be at most {policy.MAX_STATEMENT_CHARS} characters')
    cleaned = policy.clean_statement(value)
    if cleaned.statement is None:
        raise ValidationError(_REFUSAL_MESSAGES.get(str(cleaned.reason), 'statement cannot be stored'))
    return cleaned.statement


def _categories(value: object) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > policy.MAX_CATEGORIES_PER_MEMORY:
        raise ValidationError(f'categories must be a list of at most {policy.MAX_CATEGORIES_PER_MEMORY} names')
    return policy.normalise_categories(value)


def _categories_config() -> list[dict]:
    """The configured categories (strong read) of the request's workspace (the deployment's without one); [] when
    unreadable — tagging never blocks a write."""
    aggregates = get_aggregates_table()
    if aggregates is None:
        return []
    try:
        return read_categories_config(aggregates, workspace=_workspace())
    except ServiceError:
        return []


def _tags(statement: str, given: list[str] | None = None) -> list[str]:
    """The category tags for ``statement`` (docs/memory.md "Category tags"): ``given`` (validated
    against the configured ids) + the model's closed-list answer + the names it contains."""
    return classify_statement(statement, _categories_config(), given).ids


def _retag(table, item: dict, statement: str, now: datetime) -> dict:
    """After a statement change: add the new statement's tags (an existing tag is never removed)."""
    existing = [c for c in item.get('categories') or [] if isinstance(c, str)]
    added = [c for c in _tags(statement) if c not in existing]
    return store.set_fields(table, item, {'categories': [*existing, *added]}, now=now) if added else item


def _retention(body: dict, kind: str, today) -> tuple[str, str | None]:
    retention = _choice(body.get('retention'), policy.RETENTIONS, 'retention')
    expires_at = body.get('expires_at')
    if expires_at not in (None, ''):
        expiry = policy.parse_iso_date(expires_at)
        if expiry is None or expiry <= today:
            raise ValidationError('expires_at must be a future date (YYYY-MM-DD)')
    return policy.resolve_retention(kind, retention, expires_at, today)


def _memory_or_404(memory_id: str, caller: Caller) -> dict:
    """The memory ``caller`` may read, by id; 404 when it is missing OR hidden by the caller's category
    access (WA SEC08-BP04, BE-3): the same rule as the listing, so an id is no way around it."""
    item = store.locate(get_memory_table(), memory_id, caller.subject or None, workspace=_workspace())
    if item is None or not _visible([item], _reader(caller)):
        raise NotFoundError(MEMORY_NOT_FOUND)
    return item


def _require_can_edit(item: Mapping[str, Any], caller: Caller) -> None:
    """Company → curator; personal → its owner (``locate`` only finds the caller's own); a writer of the workspace
    inside one."""
    _writer(caller)
    if item.get('scope') == policy.SCOPE_COMPANY:
        _require_curator(caller)


def _view(item: dict) -> dict:
    return {'memory': store.public_view(item)}


# ── Listing + stats ──────────────────────────────────────────────────────────
@app.get('/memory')
@tracer.capture_method
def list_memories():
    caller = _caller()
    params = _params()
    scope = _choice(params.get('scope'), policy.SCOPES, 'scope', policy.SCOPE_COMPANY)
    status = _choice(params.get('status'), policy.STATUSES, 'status', policy.STATUS_ACTIVE)
    kind = _choice(params.get('kind'), policy.KINDS, 'kind')
    q = (params.get('q') or '').strip()[:200] or None
    limit = validate_int(params.get('limit'), default=DEFAULT_PAGE, min_val=1, max_val=MAX_PAGE)
    table = get_memory_table()
    if scope == policy.SCOPE_COMPANY:
        if status == policy.STATUS_ARCHIVED and not is_curator(caller):
            # Archived includes forgotten (tombstoned) statements: curators only.
            raise AuthorizationError(f'Only {_curators()} can see archived company memories')
        start = store.decode_page_token(params.get('cursor'), store.COMPANY_PAGE_KEYS)
        rows, last = store.list_company(table, str(status), kind=kind, q=q, limit=limit, start_key=start,
                                        workspace=_workspace())
        visible = _visible(rows, _reader(caller))
        return {'items': [store.public_view(r) for r in visible], 'next_cursor': store.encode_page_token(last)}
    person = _person(caller)
    offset_token = store.decode_page_token(params.get('cursor'), frozenset({'o'}))
    offset = validate_int((offset_token or {}).get('o'), default=0, min_val=0, max_val=1_000_000)
    rows = _visible(store.list_personal(table, person.subject, str(status), kind=kind, q=q, workspace=_workspace()),
                    _reader(person))
    page = rows[offset:offset + limit]
    more = offset + limit < len(rows)
    return {'items': [store.public_view(r) for r in page],
            'next_cursor': store.encode_page_token({'o': str(offset + limit)}) if more else None}


# ── Add + edit ───────────────────────────────────────────────────────────────
@app.post('/memory')
@tracer.capture_method
def add_memory():
    caller = _caller()
    if run_notes.is_run_note_caller(caller):
        return _run_note(caller)
    caller = _writer(caller)
    body = _body()
    now = _now()
    scope = _choice(body.get('scope'), policy.SCOPES, 'scope')
    if scope is None:
        raise ValidationError('scope is required')
    statement = _statement(body.get('statement'))
    kind = _choice(body.get('kind'), policy.KINDS, 'kind') or 'other'
    retention, expires_at = _retention(body, kind, now.date())
    status = policy.explicit_status(scope, scope == policy.SCOPE_PERSONAL or is_curator(caller))
    candidate = store.Candidate(
        statement=statement, kind=kind, scope=scope, confidence=1.0,
        source_kind=policy.SOURCE_USER_EXPLICIT,
        source={'type': 'session', 'ref': 'manual', 'at': now_iso(now)},
        supporter=store.supporter_hash(caller.subject),
        owner_sub=caller.subject if scope == policy.SCOPE_PERSONAL else None,
        retention=retention, expires_at=expires_at, categories=_tags(statement, _categories(body.get('categories'))),
        workspace=_workspace(),
    )
    item, deduplicated = store.write_explicit(get_memory_table(), candidate, status=status,
                                              aggregates_table=get_aggregates_table(), now=now)
    return {**_view(item), 'deduplicated': deduplicated}


def _run_note(caller: Caller) -> dict:
    """(8.00.00, the owner's decision of 2026-12-26) An engineering run's note of what it did, into the memory of the
    person who started it (the principal's acting subject) and no one else's: ``{scope: personal, step, statement}``;
    live for a person working AI-driven, else ``proposed`` for them to keep or forget (shared/memory_run_notes.py,
    shared/ai_writing.py ``autonomous_write_is_live``). Inside a workspace, only where that person writes."""
    if not caller.subject:
        raise AuthorizationError("An engineering run's note needs the person who started the run")
    context = _workspace_context()
    if context is not None:
        require_workspace_writer(context)
    body = _body()
    if body.get('scope') != policy.SCOPE_PERSONAL:
        raise AuthorizationError("An engineering run writes only its starter's own personal memory")
    step = body.get('step')
    if not isinstance(step, str) or not run_notes.STEP_ID.fullmatch(step):
        raise ValidationError('step must be the id of the flow step that writes the note')
    statement = _statement(body.get('statement'))
    aggregates = get_aggregates_table()
    live = aggregates is not None and autonomous_write_is_live(aggregates, caller.subject)
    item, deduplicated = run_notes.write_run_note(
        get_memory_table(), agent_id=caller.agent_id, owner_sub=caller.subject, step=step, statement=statement,
        live=live, categories=category_ids([], _categories_config(), statement), workspace=_workspace(),
        aggregates_table=aggregates, now=_now())
    return {**_view(item), 'deduplicated': deduplicated}


@app.put('/memory/<memory_id>')
@tracer.capture_method
def update_memory(memory_id: str):
    caller = _caller()
    item = _memory_or_404(memory_id, caller)
    _require_can_edit(item, caller)
    body = _body()
    now = _now()
    table = get_memory_table()
    fields: dict[str, Any] = {}
    kind = _choice(body.get('kind'), policy.KINDS, 'kind') or str(item.get('kind') or 'other')
    if 'kind' in body:
        fields['kind'] = kind
    if 'categories' in body:
        # Set by a person: kept when configured (an id or a label), plus what the statement names.
        fields['categories'] = category_ids(_categories(body.get('categories')), _categories_config(),
                                            str(item.get('statement') or ''))
    if 'retention' in body or 'expires_at' in body:
        retention, expires_at = _retention(body, kind, now.date())
        fields['retention'] = retention
        fields['expires_at'] = expires_at
    if fields:
        item = store.set_fields(table, item, fields, now=now)
    if 'statement' in body:
        statement = _statement(body.get('statement'))
        if statement != item.get('statement'):
            item = store.reembed(table, item, statement, aggregates_table=get_aggregates_table(), now=now)
            item = _retag(table, item, statement, now)
    store.append_event(table, memory_id, 'edited', actor=store.supporter_hash(caller.subject), now=now,
                       workspace=_workspace())
    return _view(item)


@app.post('/memory/<memory_id>/confirm')
@tracer.capture_method
def confirm_memory(memory_id: str):
    caller = _writer(_caller())
    item = _memory_or_404(memory_id, caller)
    if item.get('tombstoned') or item.get('status') == policy.STATUS_ARCHIVED:
        raise ConflictError('An archived memory cannot be confirmed; restore it first')
    table = get_memory_table()
    now = _now()
    counted = store.reinforce(table, item, store.supporter_hash(caller.subject), None, now=now)
    store.append_event(table, memory_id, 'confirmed', actor=store.supporter_hash(caller.subject), now=now,
                       workspace=_workspace())
    return {**_view(store.get_item(table, store.item_key(item)) or item), 'counted': counted}


@app.post('/memory/<memory_id>/forget')
@tracer.capture_method
def forget_memory(memory_id: str):
    caller = _caller()
    item = _memory_or_404(memory_id, caller)
    _require_can_edit(item, caller)
    table = get_memory_table()
    now = _now()
    item = store.set_fields(table, item, {'status': policy.STATUS_ARCHIVED, 'tombstoned': True,
                                          'archived_reason': 'forgotten', 'archived_at': now_iso(now)}, now=now)
    store.append_event(table, memory_id, 'forgotten', actor=store.supporter_hash(caller.subject), now=now,
                       workspace=_workspace())
    return _view(item)


@app.post('/memory/<memory_id>/restore')
@tracer.capture_method
def restore_memory(memory_id: str):
    caller = _caller()
    item = _memory_or_404(memory_id, caller)
    _require_can_edit(item, caller)
    if item.get('status') != policy.STATUS_ARCHIVED:
        raise ConflictError('Only an archived memory can be restored')
    table = get_memory_table()
    now = _now()
    item = store.set_fields(table, item, {
        'status': policy.STATUS_ACTIVE, 'tombstoned': False, 'archived_reason': None,
        'last_reinforced_at': now_iso(now), 'gsi1sk': now_iso(now),
    }, now=now)
    store.append_event(table, memory_id, 'restored', actor=store.supporter_hash(caller.subject), now=now,
                       workspace=_workspace())
    return _view(item)


def _mergeable(ids: object, caller: Caller) -> list[Mapping[str, Any]]:
    if (not isinstance(ids, list) or not 2 <= len(ids) <= store.MAX_MERGE
            or not all(isinstance(i, str) for i in ids) or len(set(ids)) != len(ids)):
        raise ValidationError(f'ids must list 2-{store.MAX_MERGE} distinct memory ids')
    items: list[Mapping[str, Any]] = [_memory_or_404(memory_id, caller) for memory_id in ids]
    if len({str(i['pk']) for i in items}) != 1:
        raise ValidationError('Only memories of the same scope can be merged')
    if any(i.get('status') == policy.STATUS_ARCHIVED for i in items):
        raise ConflictError('Archived memories cannot be merged; restore them first')
    _require_can_edit(items[0], caller)
    return items


@app.post('/memory/merge')
@tracer.capture_method
def merge_memories():
    caller = _caller()
    body = _body()
    items = _mergeable(body.get('ids'), caller)
    statement = _statement(body.get('statement'))
    kind = _choice(body.get('kind'), policy.KINDS, 'kind')
    merged = store.merge_memories(get_memory_table(), items, statement, actor=store.supporter_hash(caller.subject),
                                  kind=kind, aggregates_table=get_aggregates_table(), now=_now(),
                                  categories=_tags(statement))
    return _view(_index_merged(merged, items))


def _index_merged(merged: dict, items: Sequence[Mapping[str, Any]]) -> dict:
    """(8.00.00, W7b item 6) A merged memory indexed by every review its memories were (shared/review_citations.py),
    in its own scope, any review an erasure marked taken out of it; the merged memory as it is now."""
    aggregates = get_aggregates_table()
    if aggregates is None:
        return merged
    cited = sorted({one for item in items for one in item.get(MEMORY_CITED) or () if isinstance(one, str)})
    key = {'pk': merged['pk'], 'sk': merged['sk']}
    table = get_memory_table()
    taken_out = index_memory(aggregates, table, key, cited, scope=partition_scope(merged['pk']), drop_marked=False)
    # Read again only when a review was taken out of its words (the index's own marks are not in its view).
    return (store.get_item(table, key) or merged) if taken_out else merged


# ── Review queue ─────────────────────────────────────────────────────────────
def _review_entry(table, item: dict, reader: tuple[CategoryScope, HiddenNames | None]) -> dict:
    """One review-queue entry. Linked memories the reader may not see are left out, and so are their ids
    from ``conflicts_with`` (BE-3): the queue never reveals a hidden memory, nor that one exists."""
    linked: list[Mapping[str, Any]] = list(_visible(list(store.linked_items(table, item)), reader))
    view = store.public_view(item)
    # A reader with a category rule keeps only the ids they can see in conflicts_with (a whitelist:
    # an id that resolves to nothing or to a hidden memory both go). `_visible` hides nothing from
    # a reader who sees every category, so their list stays whole (beyond `linked_items`' cap too).
    if not reader[0].categories_all:
        visible_ids = {other.get('memory_id') for other in linked}
        view['conflicts_with'] = [mid for mid in view.get('conflicts_with') or [] if mid in visible_ids]
    return {
        'memory': view,
        'linked': [store.public_view(other) for other in linked],
        'suggestion': policy.suggest_resolution(item, linked),
    }


@app.get('/memory/review')
@tracer.capture_method
def review_queue():
    caller = _person(_caller())
    table = get_memory_table()
    items: list[dict] = []
    if is_curator(caller):
        for status in (policy.STATUS_CONFLICT, policy.STATUS_PROPOSED):
            items += store.query_status(table, policy.SCOPE_COMPANY, status, attributes=store.LIST_ATTRIBUTES,
                                        workspace=_workspace())
    for status in (policy.STATUS_CONFLICT, policy.STATUS_PROPOSED):
        items += store.list_personal(table, caller.subject, status, kind=None, q=None, workspace=_workspace())
    # A restricted memory reviewer curates only what they may read.
    reader = _reader(caller)
    items = _visible(items, reader)[:MAX_REVIEW_ITEMS]
    return {'items': [_review_entry(table, item, reader) for item in items], 'count': len(items)}


def _clear_link(table, item: dict, other_id: str, now: datetime) -> None:
    remaining = [x for x in item.get('conflicts_with') or [] if x != other_id]
    store.set_fields(table, item, {'conflicts_with': remaining}, now=now)


def _retire(table, losers: list[dict], winner_id: str, actor: str, now: datetime) -> None:
    """Archive + tombstone the losing side: automation must not re-learn it."""
    for loser in losers:
        store.set_fields(table, loser, {'status': policy.STATUS_ARCHIVED, 'tombstoned': True,
                                        'archived_reason': 'superseded', 'superseded_by': winner_id,
                                        'conflicts_with': []}, now=now)
        store.append_event(table, str(loser.get('memory_id')), 'superseded', actor=actor,
                           detail={'by': winner_id}, now=now, workspace=_workspace())


def _resolve_keep(table, item: dict, linked: list[dict], winner_id: str, actor: str, now: datetime) -> dict:
    sides = {str(s.get('memory_id')): s for s in [item, *linked]}
    winner = sides.get(winner_id)
    if winner is None:
        raise ValidationError('winner_id must be this memory or one it conflicts with')
    _retire(table, [s for sid, s in sides.items() if sid != winner_id], winner_id, actor, now)
    return store.set_fields(table, winner, {'status': policy.STATUS_ACTIVE, 'conflicts_with': []}, now=now)


@app.post('/memory/review/<memory_id>/resolve')
@tracer.capture_method
def resolve_review(memory_id: str):
    caller = _caller()
    item = _memory_or_404(memory_id, caller)
    _require_can_edit(item, caller)
    if item.get('status') not in (policy.STATUS_PROPOSED, policy.STATUS_CONFLICT):
        raise ConflictError('This memory is not waiting for review')
    body = _body()
    action = _choice(body.get('action'), policy.RESOLVE_ACTIONS, 'action')
    table = get_memory_table()
    now = _now()
    actor = store.supporter_hash(caller.subject)
    linked = store.linked_items(table, item)
    if action == 'keep_both':
        for other in linked:
            _clear_link(table, other, memory_id, now)
        result = store.set_fields(table, item, {'status': policy.STATUS_ACTIVE, 'conflicts_with': []}, now=now)
    elif action == 'keep':
        result = _resolve_keep(table, item, linked, str(body.get('winner_id') or memory_id), actor, now)
    elif action == 'replace':
        statement = _statement(body.get('statement')) if body.get('statement') is not None else None
        if statement and statement != item.get('statement'):
            item = store.reembed(table, item, statement, aggregates_table=get_aggregates_table(), now=now)
            item = _retag(table, item, statement, now)
        result = _resolve_keep(table, item, linked, memory_id, actor, now)
    elif action == 'merge':
        merged_statement = _statement(body.get('statement'))
        result = _index_merged(store.merge_memories(table, [item, *linked], merged_statement, actor=actor,
                                                    aggregates_table=get_aggregates_table(), now=now,
                                                    categories=_tags(merged_statement)), [item, *linked])
    else:
        raise ValidationError('action is required')
    store.append_event(table, memory_id, f'resolved_{action}', actor=actor, now=now, workspace=_workspace())
    return _view(result)


# ── Imports ──────────────────────────────────────────────────────────────────
def _validated_import(body: dict) -> tuple[str, str | None, str]:
    title, url, content = body.get('title'), body.get('url'), body.get('content')
    if not isinstance(title, str) or not title.strip() or len(title) > MAX_TITLE_CHARS:
        raise ValidationError(f'title is required (at most {MAX_TITLE_CHARS} characters)')
    if url not in (None, ''):
        parsed = urlparse(url) if isinstance(url, str) else None
        if parsed is None or len(url) > MAX_URL_CHARS or parsed.scheme not in ('http', 'https') or not parsed.netloc:
            raise ValidationError('url must be an http(s) URL')
    if not isinstance(content, str) or not content.strip():
        raise ValidationError('content is required')
    if len(content) > policy.MAX_IMPORT_CHARS:
        raise PayloadTooLargeError(f'content must be at most {policy.MAX_IMPORT_CHARS} characters')
    return title.strip(), (url or None), content


@app.post('/memory/imports')
@tracer.capture_method
def create_import():
    caller = _caller()
    _require_curator(caller)
    if not RAW_DATA_BUCKET or not MEMORY_QUEUE_URL:
        raise ConfigurationError('Memory imports are not configured')
    title, url, content = _validated_import(_body())
    table = get_memory_table()
    now = _now()
    import_id = store.new_import_id()
    workspace = _workspace()
    s3_key = store.import_object_key(import_id, workspace=workspace)
    get_s3_client().put_object(
        Bucket=RAW_DATA_BUCKET, Key=s3_key, ContentType='application/json',
        Body=json.dumps({'import_id': import_id, 'title': title, 'url': url, 'content': content,
                         'created_at': now_iso(now)}, ensure_ascii=False).encode('utf-8'),
    )
    record = {
        **store.import_key(import_id, workspace=workspace), 'import_id': import_id, 'title': title, 'status': 'queued',
        's3_key': s3_key, 'content_chars': len(content), 'chunks_total': len(policy.chunk_text(content)),
        'chunks_done': 0, 'created': 0, 'reinforced': 0, 'proposed': 0, 'conflicts': 0, 'dropped': 0,
        'created_by_hash': store.supporter_hash(caller.subject),
        'created_at': now_iso(now), 'updated_at': now_iso(now),
    }
    if caller.username:
        record['created_by_username'] = caller.username
    if url:
        record['url'] = url
    store.put_new(table, record)
    try:
        # `notify`: who the extractor tells when the import ends (docs/realtime.md). In the message only: the
        # import row keeps a supporter hash, never the sub. Inside a workspace the message names it (the extractor
        # writes the memories there), from the request's resolved scope.
        get_sqs_client().send_message(QueueUrl=MEMORY_QUEUE_URL, MessageBody=json.dumps(
            store.import_message(import_id, 0, caller.subject, workspace=workspace)))
    except Exception as exc:
        store.add_import_counts(table, import_id, {}, {'status': 'failed', 'error': 'Could not queue the import'},
                                now=now, workspace=workspace)
        raise ServiceError('Could not queue the import. Please retry.') from exc
    return Response(status_code=202, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps({'import_id': import_id, 'import': store.public_import(record)}, default=str))


@app.get('/memory/imports/<import_id>')
@tracer.capture_method
def get_import(import_id: str):
    _require_curator(_caller())
    record = store.get_import(get_memory_table(), import_id, workspace=_workspace())
    if record is None:
        raise NotFoundError(IMPORT_NOT_FOUND)
    return {'import': store.public_import(record)}


# ── Internal: retrieve + conflict-check ──────────────────────────────────────
def _query_text(body: dict) -> str:
    query = body.get('query')
    if not isinstance(query, str) or not query.strip():
        raise ValidationError('query is required')
    text = query.strip()[:MAX_QUERY_CHARS]
    page = body.get('page')
    if isinstance(page, dict):
        hints = [str(page.get(k)) for k in ('kind', 'title') if isinstance(page.get(k), str) and page.get(k)]
        if hints:
            text = f"{text}\n({' / '.join(hints)[:200]})"
    return text


@app.post('/memory/retrieve')
@tracer.capture_method
def retrieve_memories():
    caller = _caller()
    body = _body()
    query = _query_text(body)
    k = policy.clamp_top_k(body.get('k'))
    # Personal memories are the caller's own: a person, or an MCP credential acting
    # for its minter (same subject). Never an `agent:` principal, whose subject is
    # its owner but which must not read the owner's private notes.
    include_personal = bool(caller.subject) and not caller.agent_id
    scope, hidden = _reader(caller)
    workspace = _workspace()
    rows = store.retrieve(get_memory_table(), query, caller_sub=caller.subject or None,
                          include_personal=include_personal, k=k, scope=scope, hidden=hidden, now=_now(),
                          workspace=workspace, touch=_may_mark_used(workspace))
    return {'items': [store.summary_view(r) for r in rows]}


def _may_mark_used(workspace: WorkspaceScope | None) -> bool:
    """Whether a recall may mark what it returns used (a write, though the route reads): not while M3's freeze
    stands, or cannot be read, in the deployment's memories or in the workspace the cut-over's mark or the
    ``default`` slug's guard names (or any workspace while the mark or the guard cannot be read), nor in the
    deployment's memories after the move, their rows having moved into default (or while the mark cannot be read;
    shared/deployment_freeze.py ``read_may_write``), so the recall goes on and writes nothing there."""
    return deployment_freeze.read_may_write(None if workspace is None else workspace.ws, reason='recall')


def _conflict_statement() -> str:
    statement = _params().get('statement')
    if statement is None:
        statement = _body().get('statement')
    if not isinstance(statement, str) or not statement.strip():
        raise ValidationError('statement is required')
    return statement.strip()[:policy.MAX_STATEMENT_CHARS]


@app.get('/memory/conflict-check')
@tracer.capture_method
def conflict_check():
    caller = _caller()
    statement = _conflict_statement()
    scope, hidden = _reader(caller)
    related = store.related_live(get_memory_table(), statement,
                                 caller_sub=None if caller.delegated else (caller.subject or None),
                                 scope=scope, hidden=hidden, workspace=_workspace())
    labels = store.judge_relations([(statement, str(row.get('statement') or '')) for row, _ in related],
                                   service_tier=None)
    # judge_relations returns exactly one label per pair (it pads), so strict holds.
    conflicts = [store.summary_view(row) for (row, _), label in zip(related, labels, strict=True)
                 if label == policy.RELATION_CONTRADICTS]
    return {'conflicts': conflicts}


# SnapStart (lib/utils/snapstart.ts): build the DynamoDB resource and the tables
# GET /memory reads before the snapshot, so a restored environment skips them.
register_snapshot_hooks(store.get_memory_table, get_aggregates_table, api_route_warmer(app))
# A `$LATEST` environment (an unqualified invoke: assistant, MCP, agents) is not restored from the
# snapshot; it builds its clients during its own INIT instead (shared/warm_init.py).
warm_at_init(store.get_memory_table, get_aggregates_table)


@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    return app.resolve(event, context)

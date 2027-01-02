"""
Chat API Lambda - Handles /chat/conversations/*
Stores the AI assistant's conversation sessions. The assistant itself streams at
POST /chat/stream (the TypeScript stream Lambda); the legacy non-streaming
POST /chat route this module once served is gone.

Two record shapes share ``voc-conversations`` (``pk USER#{sub}``, or ``WS#{ws}#USER#{sub}`` inside a workspace the
caller is a member of, ``sk CONV#{id}``), both strictly scoped to the caller's Cognito subject:

- **assistant** sessions of the unified AI assistant (``kind: 'assistant'``):
  ``messages`` / ``page`` / ``pendingInterrupts`` are stored as JSON strings
  (``messages_json`` / ``page_json`` / ``pending_json``) so arbitrary AG-UI
  message objects round-trip without boto3's float/Decimal restrictions and
  each blob is one attribute.
- **legacy** chat-page records (no ``kind``) with a native ``messages`` list —
  written exactly as before so an old client keeps working, and listed as
  ``kind: 'chat'``.

Inside a workspace each save first lists the caller among the workspace's conversation owners
(``WS#{ws}#CONVERSANTS`` / ``{sub}``, put if absent; shared/conversations.py ``record_conversant``), as the stream
Lambda does before its first write, so the workspace's export and delete find every member's partition, a former
member's too, with one Query.

The stream Lambda (``lambda/stream/src/assistant/session/``) writes the same
assistant item while a run streams, adding ``run_id`` / ``run_status``
(running|finished|failed|interrupted|stopped) / ``revision`` (a number that only grows,
time-based). The server owns a run's answer, so an SPA save may never overwrite
a newer server revision:

- refused (409) while the stored run is ``running`` and its last write is
  younger than ``STALE_RUN_SECONDS`` (an older one is a dead run);
- refused (409) when the stored ``revision`` is newer than the save's
  ``baseRevision`` (the revision the client last saw: the stream's
  ``assistant.session`` event, or a GET);
- otherwise written with a condition on the revision read, so a server write
  landing in between still wins; the run fields are carried over unchanged.

Stop (``POST /chat/conversations/{id}/cancel`` ``{runId}``, 5.35): the SPA's own abort
does not reach the stream Lambda (API Gateway response streaming does not end the
invocation when the client goes away), so Stop also writes a cancel marker the
stream Lambda polls while its run streams (``lambda/stream/src/assistant/session/cancel.ts``).
It is its own item, ``sk RUNCANCEL#{id}``, not an attribute of the conversation: the stream's
whole-item PutItems would erase an attribute before it was read. It expires (``ttl``)
after a day, and the list reads ``CONV#`` keys only, so it is never a conversation.
The stopped run is saved as ``run_status: stopped`` with its partial answer.

A user's rename (``PUT /chat/conversations/{id}/title``) is stored as
``custom_title`` (and ``title``); every later save, the SPA's here and the
stream Lambda's, keeps it as the title instead of the first-message one.
"""

import json
import os
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

# Add shared module to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aws_lambda_powertools.event_handler.exceptions import NotFoundError
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared import write_audit
from shared.api import api_handler, create_api_resolver, get_caller_subject
from shared.aws import get_dynamodb_resource
from shared.conversations import (
    ASSISTANT_KIND,
    CHAT_KIND,
    CONVERSATION_SK_PREFIX,
    SCOPE_KIND,
    conversation_partition,
    record_conversant,
    scope_kind,
)
from shared.delete_audit import actor_from_event, record_before_delete
from shared.dynamo_paging import iter_query
from shared.exceptions import ConfigurationError, ConflictError, PayloadTooLargeError, ValidationError
from shared.exceptions import NotFoundError as WorkspaceNotFoundError
from shared.http_cache import request_header
from shared.ingest_tables import table_view
from shared.logging import logger, tracer
from shared.platform_admin import is_platform_admin
from shared.project_access import is_synthetic_subject
from shared.request_body import json_body_value, validated_text
from shared.request_workspace import is_live_workspace, request_workspace
from shared.row_ids import LONG_OPAQUE_ID_RE, OPAQUE_ID_RE
from shared.timestamps import now_iso
from shared.workspace import NOT_FOUND as WORKSPACE_NOT_FOUND
from shared.workspace import WORKSPACE_HEADER
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WorkspaceScope, scope_of, ws_table

# AWS Clients
dynamodb = get_dynamodb_resource()

# Configuration
CONVERSATIONS_TABLE = os.environ.get("CONVERSATIONS_TABLE", "")

conversations_table = dynamodb.Table(CONVERSATIONS_TABLE) if CONVERSATIONS_TABLE else None

app = create_api_resolver()
# Every accepted conversation write gets its audit row, in the request's workspace or the deployment's
# voc-conversations (D4, G139, shared/write_audit.py): ids and the actor only, never a message.
audit_writes = write_audit.middleware(tables={'/': 'CONVERSATIONS_TABLE'})
app.use(middlewares=[audit_writes])


# ============================================
# Chat Conversations Endpoints
# ============================================

LEGACY_KIND = CHAT_KIND
DEFAULT_ASSISTANT_TITLE = 'New conversation'
MAX_TITLE_CHARS = 120
MAX_MESSAGES = 300
MAX_PENDING_INTERRUPTS = 20
# DynamoDB's hard item limit is 400 KB; stay well under it so attribute-name
# overhead and the estimate below can never tip a write into a 400 error.
MAX_ITEM_BYTES = 350_000
# The path segment the pre-assistant client posted a new or body-identified conversation to.
LEGACY_NEW_PATH_ID = 'new'
LIST_LIMIT = 100
# LOCKSTEP with STALE_RUN_SECONDS in lambda/stream/src/assistant/contract.ts: a
# stored `running` run whose last write is older than this is dead (the stream
# Lambda times out at 900 s, 15 minutes, and writes at every tool boundary; 60 s margin).
STALE_RUN_SECONDS = 960
RUN_STATUS_RUNNING = 'running'
# LOCKSTEP with SESSION_RUN_STATUSES in lambda/stream/src/assistant/contract.ts.
RUN_STATUSES = ('running', 'finished', 'failed', 'interrupted', 'stopped')
# LOCKSTEP with CANCEL_SK_PREFIX in lambda/stream/src/assistant/session/record.ts.
CANCEL_SK_PREFIX = 'RUNCANCEL#'
CANCEL_TTL_SECONDS = 86_400

# Server-owned attributes an SPA save carries over unchanged.
_RUN_FIELDS = ('run_id', 'run_status', 'revision')
# The user's own name for an assistant conversation (PUT .../title). Every save
# (the SPA's and the stream Lambda's) carries it over and stores it as `title`.
CUSTOM_TITLE_FIELD = 'custom_title'
# Everything the list view needs, and nothing it doesn't: the JSON blobs (and
# a legacy record's native `messages` list) are what make items large.
# `messages` is projected for legacy items only so their count can be reported;
# assistant items never carry that attribute.
_LIST_PROJECTION = '#cid, #title, #ct, #kind, #mc, #created, #updated, #msgs, #rs'
_LIST_PROJECTION_NAMES = {
    '#cid': 'conversation_id',
    '#title': 'title',
    '#ct': CUSTOM_TITLE_FIELD,
    '#kind': 'kind',
    '#mc': 'message_count',
    '#created': 'created_at',
    '#updated': 'updated_at',
    '#msgs': 'messages',
    '#rs': 'run_status',
}


# Fixed text: the requested id is never echoed back into a response.
CONVERSATION_NOT_FOUND = 'Conversation not found'


def _require_valid_conversation_id(conversation_id: str) -> None:
    """Reject ids outside OPAQUE_ID_RE as not found.

    Legacy ids (``conv-<timestamp>``) and assistant ids both match the pattern,
    so valid records stay reachable; anything else cannot name a stored record
    this API would write, and gets the same answer as a missing one.
    """
    if not OPAQUE_ID_RE.fullmatch(conversation_id):
        raise NotFoundError(CONVERSATION_NOT_FOUND)


def _conversations_store():
    """The conversations table, for the helpers the routes call once they have
    checked it is configured (so this raise is the backstop, not the answer)."""
    if conversations_table is None:
        raise ConfigurationError('Conversations not configured')
    return conversations_table


#: A request whose workspace could not be resolved (a DynamoDB fault).
FAILED_WORKSPACE = 'Failed to open the conversations'


@dataclass(frozen=True)
class _Caller:
    """Whose conversations a request reaches: the verified caller's own partition, inside the workspace the
    request names when it names one (shared/conversations.py ``conversation_partition``)."""

    pk: str
    workspace: WorkspaceScope | None
    #: The verified caller's Cognito subject (the partition's own), listed among the workspace's conversation owners.
    sub: str = ''

    def table(self) -> Any:
        """The conversations table as this caller reaches it: the workspace's view (shared/ws_repo.py
        ``ws_table``: a key outside it is refused before DynamoDB), or the table itself."""
        return table_view(self.workspace, _conversations_store())

    def list_as_owner(self, at: str) -> None:
        """Inside a workspace, list the caller among its conversation owners (``WS#{ws}#CONVERSANTS`` / ``{sub}``,
        put if absent: shared/conversations.py ``record_conversant``) BEFORE their conversation row or a run's Stop
        marker is written, so no row of theirs there is ever unlisted; a fault here fails the write. Nothing outside a workspace. Sent on
        every save (no warm-container memory, unlike the stream Lambda's many writes per run): a listed owner's put
        is refused by its condition, which still bills one write; accepted for one save per turn."""
        if self.workspace is not None:
            record_conversant(ws_table(self.workspace, _conversations_store()), self.sub, at)


def _caller(*, fresh: bool = False) -> _Caller:
    """The caller's partition: ``USER#{sub}`` for a request that names no workspace (as before), else theirs inside
    the workspace, which they must be a member of (shared/request_workspace.py, without a platform admin's elevation:
    the stream Lambda, which writes the same rows, checks membership alone; ``fresh`` for a write, so a removed member
    writes nothing there). A non-member, a malformed id, a workspace being deleted or a credential's or agent's
    subject gets the one 404."""
    event = app.current_event.raw_event
    sub = get_caller_subject(event)
    context = request_workspace(event, FAILED_WORKSPACE, fresh=fresh, elevate=False)
    if context is not None and is_synthetic_subject(sub):
        # A credential or an agent has no conversations of its own inside a workspace (as the stream Lambda refuses).
        raise WorkspaceNotFoundError(WORKSPACE_NOT_FOUND)
    workspace = None if context is None else scope_of(context)
    return _Caller(pk=conversation_partition(sub, workspace), workspace=workspace, sub=sub)


def _entered_workspace(event: dict) -> str | None:
    """The workspace a platform admin (the token's ``platform-admins`` group) entered without being a member: the
    request's well-formed, live ``X-Workspace-Id`` (its ``META``'s status, 7.614.00), for a person, not a service
    subject. None for anyone else, and for a malformed, deleted, being deleted or unknown workspace."""
    named = (request_header(event, WORKSPACE_HEADER) or '').strip()
    if is_workspace_id(named) and not is_synthetic_subject(get_caller_subject(event)) and is_platform_admin(event) \
            and is_live_workspace(named, FAILED_WORKSPACE):
        return named
    return None


def _reading_caller(*, fresh: bool = False) -> _Caller | None:
    """The caller of a read, as ``_caller``, except a platform admin (the token's ``platform-admins`` group) inside a
    well-formed workspace they are not a member of: None, nothing of theirs is there. The stream Lambda, the other
    writer of these rows, answers that caller's runs and saves nothing for them (session/workspace-member.ts
    ``resolveSessionOwner``), so their list there is empty, not the one 404 (7.49.00: a platform admin who entered a
    workspace, by the console or a direct link, reads its pages without an error). A malformed id, a workspace that is
    deleted, being deleted or unknown (its ``META``'s status, 7.614.00), a service subject and anyone else stay the one
    404, as the stream's ``resolveSessionOwner`` answers that caller's run there; writes keep ``_caller``'s membership
    rule (``fresh`` as there: a write's read of the membership, Stop's)."""
    try:
        return _caller(fresh=fresh)
    except WorkspaceNotFoundError:
        if _entered_workspace(app.current_event.raw_event) is not None:
            return None
        raise


def entered_cancel_key(sub: str, workspace: str, conversation_id: str) -> dict[str, str]:
    """The Stop marker's key for a platform admin's run in a workspace they entered without being a member: their own
    partition outside any workspace, ``RUNCANCEL#{ws}#{id}`` (LOCKSTEP with the stream's session/record.ts
    ``enteredCancelKey``, through schemas/conversation-keys-cases.json)."""
    return {'pk': conversation_partition(sub, None), 'sk': f'{CANCEL_SK_PREFIX}{workspace}#{conversation_id}'}


def _stop_marker(conversation_id: str) -> tuple[_Caller, str]:
    """Where Stop writes its marker, and its sort key: the caller's own partition (inside a workspace, theirs there,
    ``_caller``) at ``RUNCANCEL#{id}``. For a platform admin who entered a workspace they are not a member of, whose
    run saves nothing there, ``entered_cancel_key``: the marker names only their own run, so no row of theirs is
    written inside a workspace they do not belong to. The workspace is resolved first (``_reading_caller``, the
    membership read fresh), so anyone else gets the one 404 before anything is written."""
    caller = _reading_caller(fresh=True)
    if caller is not None:
        return caller, f'{CANCEL_SK_PREFIX}{conversation_id}'
    event = app.current_event.raw_event
    entered = _entered_workspace(event)
    if entered is None:   # (the workspace stopped being live between the two reads: the one 404, as for anyone)
        raise WorkspaceNotFoundError(WORKSPACE_NOT_FOUND)
    sub = get_caller_subject(event)
    key = entered_cancel_key(sub, entered, conversation_id)
    return _Caller(pk=key['pk'], workspace=None, sub=sub), key['sk']


def _conversation_key(caller: _Caller, conversation_id: str) -> dict[str, str]:
    return {'pk': caller.pk, 'sk': f'{CONVERSATION_SK_PREFIX}{conversation_id}'}


def _is_iso_timestamp(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return False
    return True


def _validated_assistant_title(raw: object) -> str:
    return validated_text(raw, 'title', MAX_TITLE_CHARS) or DEFAULT_ASSISTANT_TITLE


def _validated_object_list(
    raw: object, field: str, limit: int, too_many: type[Exception] = ValidationError,
) -> list:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(entry, dict) for entry in raw):
        raise ValidationError(f'{field} must be a list of objects')
    if len(raw) > limit:
        raise too_many(f'{field} must contain at most {limit} entries')
    return raw


def _validated_assistant_body(proxy: str, body: dict) -> dict:
    """Validate an assistant-session save; returns the normalised fields."""
    conversation_id = _body_id_matching_path(body.get('id'), proxy)
    page = body.get('page')
    if page is not None and not isinstance(page, dict):
        raise ValidationError('page must be an object or null')
    created_at = body.get('createdAt')
    if created_at is not None and not _is_iso_timestamp(created_at):
        raise ValidationError('createdAt must be an ISO-8601 timestamp')
    base_revision = body.get('baseRevision', 0)
    if isinstance(base_revision, bool) or not isinstance(base_revision, int) or base_revision < 0:
        raise ValidationError('baseRevision must be a non-negative integer')
    return {
        'base_revision': base_revision,
        'id': conversation_id,
        'title': _validated_assistant_title(body.get('title')),
        # Too many messages is a size problem, not a malformed body: 413 lets the
        # client's trim-and-retry path shorten the thread instead of giving up.
        'messages': _validated_object_list(
            body.get('messages'), 'messages', MAX_MESSAGES, too_many=PayloadTooLargeError,
        ),
        'page': page,
        'pending': _validated_object_list(
            body.get('pendingInterrupts'), 'pendingInterrupts', MAX_PENDING_INTERRUPTS,
        ),
        'created_at': created_at,
    }


def _estimated_item_bytes(item: dict) -> int:
    """Upper-bound estimate of the stored item size (UTF-8 names + values)."""
    return len(json.dumps(item, ensure_ascii=False, default=str).encode('utf-8'))


def _valid_conversation_id(conversation_id: object) -> str:
    """`conversation_id`, when it matches OPAQUE_ID_RE."""
    if not isinstance(conversation_id, str) or not OPAQUE_ID_RE.fullmatch(conversation_id):
        raise ValidationError('id must match ^[A-Za-z0-9_-]{1,64}$')
    return conversation_id


def _body_id_matching_path(conversation_id: object, path_id: str) -> str:
    """The body's id, when it is a valid conversation id equal to the one in the path."""
    valid = _valid_conversation_id(conversation_id)
    if valid != path_id.strip():
        raise ValidationError('id must equal the conversation id in the path')
    return valid


def _require_fits(item: dict) -> None:
    """Refuse an item DynamoDB would reject (400 KB), with a margin, as 413."""
    if _estimated_item_bytes(item) > MAX_ITEM_BYTES:
        raise PayloadTooLargeError(
            f'Conversation is too large to save (limit about {MAX_ITEM_BYTES} bytes); '
            'start a new conversation'
        )


def _existing_state(caller: _Caller, conversation_id: str) -> dict:
    """The stored item's created_at and server-owned run fields ({} when absent)."""
    response = caller.table().get_item(
        _conversation_key(caller, conversation_id),
        ProjectionExpression='#created, #updated, #rid, #rs, #rev, #ct, #kind',
        ExpressionAttributeNames={
            '#created': 'created_at', '#updated': 'updated_at',
            '#rid': 'run_id', '#rs': 'run_status', '#rev': 'revision',
            '#ct': CUSTOM_TITLE_FIELD, '#kind': 'kind',
        },
    )
    return response.get('Item') or {}


def _custom_title_of(item: dict) -> str | None:
    """The title the user gave the conversation (rename), or None."""
    raw = item.get(CUSTOM_TITLE_FIELD)
    return raw if isinstance(raw, str) and raw else None


def _revision_of(item: dict) -> int:
    raw = item.get('revision')
    # boto3 hands numbers back as Decimal.
    return int(raw) if isinstance(raw, (int, Decimal)) and not isinstance(raw, bool) else 0


def _run_is_live(item: dict) -> bool:
    """A stored run still streaming: `running` and written within STALE_RUN_SECONDS."""
    if item.get('run_status') != RUN_STATUS_RUNNING:
        return False
    updated = item.get('updated_at')
    if not _is_iso_timestamp(updated):
        return False
    age = datetime.now(UTC) - datetime.fromisoformat(str(updated))
    return age.total_seconds() < STALE_RUN_SECONDS


def _require_no_newer_server_revision(existing: dict, base_revision: int) -> None:
    """The server owns a run's answer: refuse a save that would overwrite it (409)."""
    if _run_is_live(existing):
        raise ConflictError('A reply is still being generated for this conversation')
    if _revision_of(existing) > base_revision:
        raise ConflictError('The conversation has a newer saved revision; reload it first')


def _unrevised_condition(existing: dict) -> dict:
    """A write condition: the stored revision is still the one read in `existing`."""
    if 'revision' in existing:
        return {
            'ConditionExpression': '#rev = :rev',
            'ExpressionAttributeNames': {'#rev': 'revision'},
            'ExpressionAttributeValues': {':rev': existing['revision']},
        }
    return {
        'ConditionExpression': 'attribute_not_exists(#rev)',
        'ExpressionAttributeNames': {'#rev': 'revision'},
    }


def _raise_conflict_if_revised(error: ClientError) -> None:
    if error.response.get('Error', {}).get('Code') == 'ConditionalCheckFailedException':
        raise ConflictError('The conversation has a newer saved revision; reload it first') from error


def _put_unless_revised(caller: _Caller, item: dict, existing: dict) -> None:
    """Put, conditional on the revision read still being the stored one."""
    try:
        caller.table().put_item(item, **_unrevised_condition(existing))
    except ClientError as error:
        _raise_conflict_if_revised(error)
        raise


def _save_assistant_conversation(caller: _Caller, proxy: str, body: dict) -> dict:
    fields = _validated_assistant_body(proxy, body)
    now = now_iso()
    existing = _existing_state(caller, fields['id'])
    _require_no_newer_server_revision(existing, fields['base_revision'])
    stored_created = existing.get('created_at')
    created_at = (
        (stored_created if isinstance(stored_created, str) and stored_created else None)
        or fields['created_at'] or now
    )
    # A renamed conversation keeps its name: the SPA's save always sends the
    # first-message title, so the stored rename wins and is carried over.
    custom_title = _custom_title_of(existing)
    item = {
        **_conversation_key(caller, fields['id']),
        'conversation_id': fields['id'],
        'kind': ASSISTANT_KIND,
        # (8.00.00, decision #4) its kind in its own scope: the leadership view counts a scope's alone.
        SCOPE_KIND: scope_kind(caller.workspace),
        'title': custom_title or fields['title'],
        **({CUSTOM_TITLE_FIELD: custom_title} if custom_title else {}),
        'messages_json': json.dumps(fields['messages'], ensure_ascii=False, separators=(',', ':')),
        'page_json': json.dumps(fields['page'], ensure_ascii=False, separators=(',', ':')),
        'pending_json': json.dumps(fields['pending'], ensure_ascii=False, separators=(',', ':')),
        'message_count': len(fields['messages']),
        'created_at': created_at,
        'updated_at': now,
        **{field: existing[field] for field in _RUN_FIELDS if field in existing},
    }
    _require_fits(item)
    caller.list_as_owner(now)
    _put_unless_revised(caller, item, existing)
    return {'success': True, 'id': fields['id'], 'updatedAt': now, 'revision': _revision_of(existing)}


def _run_fields(item: dict) -> dict:
    """The server-owned run state as the SPA reads it (null status = never streamed server-side)."""
    status = item.get('run_status')
    return {
        'runStatus': status if status in RUN_STATUSES else None,
        'runId': item.get('run_id') if isinstance(item.get('run_id'), str) else None,
        'revision': _revision_of(item),
    }


def _decode_json_blob(raw: object, fallback):
    """Decode a stored JSON blob; a corrupt value degrades to the fallback."""
    if not isinstance(raw, str):
        return fallback
    try:
        return json.loads(raw)
    except ValueError:
        logger.warning('Stored conversation blob is not valid JSON; returning a fallback')
        return fallback


def _conversation_detail(item: dict) -> dict:
    if item.get('kind') == ASSISTANT_KIND:
        messages = _decode_json_blob(item.get('messages_json'), [])
        page = _decode_json_blob(item.get('page_json'), None)
        pending = _decode_json_blob(item.get('pending_json'), [])
        return {
            'id': item.get('conversation_id'),
            'title': item.get('title', DEFAULT_ASSISTANT_TITLE),
            'customTitle': _custom_title_of(item),
            'kind': ASSISTANT_KIND,
            'messages': messages if isinstance(messages, list) else [],
            'page': page if isinstance(page, dict) else None,
            'pendingInterrupts': pending if isinstance(pending, list) else [],
            'createdAt': item.get('created_at'),
            'updatedAt': item.get('updated_at'),
            **_run_fields(item),
        }
    # Legacy chat-page record: keep every field the old client reads, and
    # add the assistant shape's keys so one reader handles both.
    return {
        'id': item.get('conversation_id'),
        'title': item.get('title', 'New Conversation'),
        'kind': LEGACY_KIND,
        'messages': item.get('messages', []),
        'filters': item.get('filters', {}),
        'page': None,
        'pendingInterrupts': [],
        'createdAt': item.get('created_at'),
        'updatedAt': item.get('updated_at'),
    }


def _conversation_summary(item: dict) -> dict:
    is_assistant = item.get('kind') == ASSISTANT_KIND
    if is_assistant:
        count = item.get('message_count', 0)
        # boto3 hands numbers back as Decimal.
        message_count = int(count) if isinstance(count, (int, Decimal)) else 0
    else:
        messages = item.get('messages', [])
        message_count = len(messages) if isinstance(messages, list) else 0
    return {
        'id': item.get('conversation_id'),
        'title': item.get('title', DEFAULT_ASSISTANT_TITLE if is_assistant else 'New Conversation'),
        'customTitle': _custom_title_of(item) if is_assistant else None,
        'kind': ASSISTANT_KIND if is_assistant else LEGACY_KIND,
        'messageCount': message_count,
        'createdAt': item.get('created_at'),
        'updatedAt': item.get('updated_at'),
        'runStatus': item.get('run_status') if item.get('run_status') in RUN_STATUSES else None,
    }


def _list_conversations(caller: _Caller, kind: str | None) -> dict:
    """Every conversation of the caller (paginated Query), newest first.

    Sorted by ``updatedAt`` rather than by key: the sort key is the id, which
    says nothing about recency.
    """
    # The CONV# keys only: the partition also holds the RUNCANCEL# markers of stopped runs.
    summaries = [_conversation_summary(item) for item in _stored_conversations(caller)]
    if kind:
        summaries = [summary for summary in summaries if summary['kind'] == kind]
    summaries.sort(key=lambda summary: summary.get('updatedAt') or '', reverse=True)
    return {'conversations': summaries[:LIST_LIMIT]}


def _stored_conversations(caller: _Caller) -> Iterator[dict]:
    """Every ``CONV#`` row of the caller's partition, every page: the same query as before without a workspace,
    through the workspace's view of the table inside one (it builds the key condition itself)."""
    if caller.workspace is None:
        yield from iter_query(_conversations_store(), {
            'KeyConditionExpression': Key('pk').eq(caller.pk) & Key('sk').begins_with(CONVERSATION_SK_PREFIX),
            'ProjectionExpression': _LIST_PROJECTION,
            'ExpressionAttributeNames': _LIST_PROJECTION_NAMES,
        })
        return
    yield from ws_table(caller.workspace, _conversations_store()).iter_query(
        'pk', caller.pk, sort_condition='begins_with(#conv_sk, :conv)', ProjectionExpression=_LIST_PROJECTION,
        ExpressionAttributeNames={**_LIST_PROJECTION_NAMES, '#conv_sk': 'sk'},
        ExpressionAttributeValues={':conv': CONVERSATION_SK_PREFIX})


# The routes name the segment `<conversation_id>`, not API Gateway's `{proxy+}`:
# Powertools only recognises `<\w+>` as a dynamic segment, so the `<proxy+>`
# spelling these routes used to carry matched no request at all and every call
# through `lambda_handler` answered 404. API Gateway still fronts them with a
# `{proxy+}` resource; Powertools matches the request PATH, so the one segment
# after `/chat/conversations/` arrives here as `conversation_id`.
@app.get("/chat/conversations/<conversation_id>")
@tracer.capture_method
def get_conversations(conversation_id: str = ""):
    """List (``_list[?kind=assistant|chat]``) or get one of the caller's conversations."""
    # Identity is resolved before the table check on purpose: whether the caller
    # is allowed to ask must not depend on whether the resource happens to be
    # configured. Reversing these two lines hands a 200 to a caller with no
    # subject claim whenever the table is unset.
    caller = _reading_caller()
    if not conversations_table:
        # Deliberately softer than the write paths, which raise ConfigurationError:
        # a deployment without the conversations table has no history to show, and
        # "no conversations" is the truthful answer to that read. A write, by
        # contrast, cannot be honoured at all, so it must fail loudly rather than
        # report success for data it silently dropped.
        return {'conversations': []}
    requested = conversation_id.strip() if conversation_id and conversation_id != '_list' else None
    if caller is None:
        # A platform admin outside their memberships: nothing of theirs is kept there (``_reading_caller``).
        if requested:
            raise NotFoundError(CONVERSATION_NOT_FOUND)
        return {'conversations': []}

    if requested:
        _require_valid_conversation_id(requested)
        response = caller.table().get_item(_conversation_key(caller, requested))
        item = response.get('Item')
        if not item:
            raise NotFoundError(CONVERSATION_NOT_FOUND)
        return _conversation_detail(item)

    params = app.current_event.query_string_parameters or {}
    kind = params.get('kind')
    if kind is not None and kind not in (ASSISTANT_KIND, LEGACY_KIND):
        raise ValidationError(f"kind must be '{ASSISTANT_KIND}' or '{LEGACY_KIND}'")
    return _list_conversations(caller, kind)


@app.post("/chat/conversations/<conversation_id>")
@tracer.capture_method
def save_conversation(conversation_id: str = ""):
    """Save a chat conversation (assistant session when ``kind`` is set)."""
    caller = _caller(fresh=True)
    if not conversations_table:
        raise ConfigurationError('Conversations not configured')
    body = json_body_value(app)
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    if 'kind' in body:
        if body.get('kind') != ASSISTANT_KIND:
            raise ValidationError(f"kind must be '{ASSISTANT_KIND}'")
        return _save_assistant_conversation(caller, conversation_id, body)
    return _save_legacy_conversation(caller, conversation_id, body)


def _save_legacy_conversation(caller: _Caller, path_id: str, body: dict) -> dict:
    """The pre-assistant save, in its old item shape.

    Its id is held to the same pattern as an assistant save (or GET/DELETE could
    never reach the record again) and the item must fit MAX_ITEM_BYTES. The old
    client posted to `/chat/conversations/new` with the id in the body (or none, for
    a server-made `conv-<timestamp>`); any other path id must equal the body's.
    """
    if path_id == LEGACY_NEW_PATH_ID:
        generated = f"conv-{datetime.now(UTC).strftime('%Y%m%d%H%M%S%f')}"
        conversation_id = _valid_conversation_id(body.get('id', generated))
    else:
        conversation_id = _body_id_matching_path(body.get('id', path_id), path_id)

    item = {
        **_conversation_key(caller, conversation_id),
        'conversation_id': conversation_id,
        'title': body.get('title', 'New Conversation'),
        'messages': body.get('messages', []),
        'filters': body.get('filters', {}),
        # (8.00.00, W7b) its kind stored, so the erasure's citation walk reaches it by Query (shared/conversations.py).
        'kind': LEGACY_KIND,
        'created_at': body.get('createdAt') or now_iso(),
        'updated_at': now_iso(),
    }
    _require_fits(item)

    caller.list_as_owner(item['updated_at'])
    caller.table().put_item(item)
    return {'success': True, 'id': conversation_id}


@app.delete("/chat/conversations/<conversation_id>")
@tracer.capture_method
def delete_conversation(conversation_id: str):
    """Delete a chat conversation; a delete of one that exists is recorded BEFORE it runs (``shared.delete_audit``,
    in the deployment's audit partition, naming the workspace the conversation was in; 8.00.00, G115: a new row each
    delete, as a conversation's id may be saved again, and a record that cannot be written deletes nothing, the 503).
    An id that names no conversation records nothing and answers success, as before."""
    caller = _caller(fresh=True)
    if not conversations_table:
        raise ConfigurationError('Conversations table not configured')
    _require_valid_conversation_id(conversation_id)
    key = _conversation_key(caller, conversation_id)
    if caller.table().get_item(key, ConsistentRead=True, ProjectionExpression='pk').get('Item'):
        target = {'conversation_id': conversation_id,
                  **({} if caller.workspace is None else {'workspace': caller.workspace.ws})}
        record_before_delete(conversations_table, kind='conversation', target=target,
                             actor=actor_from_event(app.current_event.raw_event))
    caller.table().delete_item(key)
    return {'success': True}


def _validated_rename_title(body: object) -> str:
    raw = body.get('title') if isinstance(body, dict) else None
    if not isinstance(raw, str) or not raw.strip():
        raise ValidationError('title must be a non-empty string')
    title = ' '.join(raw.split())
    if len(title) > MAX_TITLE_CHARS:
        raise ValidationError(f'title must be at most {MAX_TITLE_CHARS} characters')
    return title


@app.put("/chat/conversations/<conversation_id>/title")
@tracer.capture_method
def rename_conversation(conversation_id: str):
    """Rename one of the caller's assistant conversations ``{title}``.

    Title-only UpdateItem: messages, revision and ``updated_at`` stay as they
    are (a rename neither moves the conversation up the list nor overwrites an
    answer), so it needs no ``baseRevision``. It follows the save's 409 rules
    for the parts that can race: refused while the stream Lambda's run is live
    (that run would write its own title over it), and conditional on the
    revision read, so a server write landing in between wins.
    """
    caller = _caller(fresh=True)
    if not conversations_table:
        raise ConfigurationError('Conversations not configured')
    _require_valid_conversation_id(conversation_id)
    title = _validated_rename_title(json_body_value(app))
    existing = _existing_state(caller, conversation_id)
    if existing.get('kind') != ASSISTANT_KIND:
        raise NotFoundError(CONVERSATION_NOT_FOUND)
    if _run_is_live(existing):
        raise ConflictError('A reply is still being generated for this conversation')
    condition = _unrevised_condition(existing)
    try:
        caller.table().update_item(
            _conversation_key(caller, conversation_id),
            UpdateExpression='SET #title = :title, #ct = :title',
            ConditionExpression=f"attribute_exists(pk) AND {condition['ConditionExpression']}",
            ExpressionAttributeNames={**condition['ExpressionAttributeNames'], '#title': 'title', '#ct': CUSTOM_TITLE_FIELD},
            ExpressionAttributeValues={**condition.get('ExpressionAttributeValues', {}), ':title': title},
        )
    except ClientError as error:
        _raise_conflict_if_revised(error)
        raise
    return {'success': True, 'id': conversation_id, 'title': title}



@app.post("/chat/conversations/<conversation_id>/cancel")
@tracer.capture_method
def cancel_run(conversation_id: str):
    """Stop the stream Lambda's run ``{runId}`` of one of the caller's conversations.

    Writes the cancel marker the run polls; the run then stops generating (no more model
    calls) and saves its partial answer as ``stopped``. Idempotent, and harmless when the run
    already ended: nothing reads the marker then, and it expires. A platform admin who entered
    a workspace they are not a member of stops their run too (``_stop_marker``).
    """
    caller, marker_sk = _stop_marker(conversation_id)
    if not conversations_table:
        raise ConfigurationError('Conversations not configured')
    _require_valid_conversation_id(conversation_id)
    body = json_body_value(app)
    run_id = body.get('runId') if isinstance(body, dict) else None
    if not isinstance(run_id, str) or not LONG_OPAQUE_ID_RE.fullmatch(run_id):
        raise ValidationError('runId must be a run id')
    requested_at = now_iso()
    # Inside a workspace the marker sits in the caller's partition there, so the owner is listed first, as a save
    # lists them: the workspace's delete finds every partition through that list, and a run can be stopped before
    # its first save (no CONV# row is required).
    caller.list_as_owner(requested_at)
    caller.table().put_item({
        'pk': caller.pk,
        'sk': marker_sk,
        'run_id': run_id,
        'requested_at': requested_at,
        'ttl': int(time.time()) + CANCEL_TTL_SECONDS,
    })
    return {'success': True, 'id': conversation_id, 'runId': run_id}


# ============================================
# Lambda Handler
# ============================================

@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    """Main Lambda handler."""
    return app.resolve(event, context)

"""Asks (an email asking people for feedback), their recipients, tokens and the send counter.

``ASK#{id}`` / ``META`` is the ask, ``ASK#{id}`` / ``RCPT#{person}`` one recipient, and
``PERSON#{person}`` / ``ASK#{id}`` its mirror (the person's asks, and what erasure walks).
Tokens are minted at SEND time, one per email: ``TOKEN#{sha256}`` / ``RESPONSE``
(attributes a form answer to the recipient) and ``TOKEN#{sha256}`` / ``UNSUB``
(unsubscribes the person). Only the hash is stored; the plaintext is in the email.
``SENDCOUNT#{day}`` / ``COUNT`` counts the emails sent per UTC day, every scope's, ``SENDCOUNT#{day}`` /
``SCOPE#{ws}`` those of one workspace's asks (8.00.00, G24), ``SENDCOUNT#{day}`` / ``SCOPE#deployment`` those of the
deployment's own asks (8.00.00) and ``SENDCOUNT#{day}`` / ``SENDER#{sub}`` those of one sender's asks (TTL +3 days;
counts only, on the deployment's one sending account).

In a workspace (7.454.00, working; docs/multi-workspace.md, the project plan, 3d) the asks, their recipients and
mirrors and their listing are the workspace's own (shared/participants_keys.py ``ask_partition``,
``asks_index_pk``), every call through the participants' layer
(shared/participants_tables.py, shared/ingest_tables.py ``scoped_calls``: a key outside the workspace is refused
before DynamoDB), each ask's partition listed in the workspace's index (``WS#{ws}#PARTICIPANTS``) before its first
row, so the hard delete reaches it. Every store takes ``workspace`` keyword-only with no default (the store guard,
shared/test/test_project_workspace_keyword.py). No route or job passes a workspace yet (the switch's). A token row is
deployment-wide by design (its key is an unguessable hash, like a review link's): since 7.480.00 (working) a
workspace's names its workspace (``WORKSPACE_FIELD``, what ``token_workspace`` reads), is listed in the workspace's
index before it is written (``token_index_key``), and is deleted only while it names the workspace
(``release_token``).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.batch_get import batch_get_all
from shared.delete_audit import record_delete_once
from shared.digests import sha256_hex
from shared.dynamo_paging import query_all
from shared.engagement_common import (
    conditional_write,
    new_id,
    new_token,
    now_iso,
    public_fields,
)
from shared.exceptions import ServiceError
from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.ingest_tables import scoped_calls
from shared.logging import logger
from shared.participants_keys import (
    ASKS_PARTITION,
    ask_partition,
    asks_index_pk,
    participants_index_key,
    person_partition,
    token_index_key,
)
from shared.participants_settings import MAX_DAILY_CAP
from shared.participants_store import remember_token
from shared.participants_tables import delete_many, rows_by_id_in, scoped_rows
from shared.scoped_query import iter_partition
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, named_scope, ws_table

ASK_PREFIX: Final = 'ask'
MAX_ASKS_LISTED: Final = 200
MAX_RECIPIENTS: Final = 500
# Emails one person's asks may send per UTC day (BE-4): any signed-in user can send an ask, so one
# account cannot use the deployment's whole daily cap (default 500) on outside addresses.
PER_SENDER_DAILY_CAP: Final = 50
# The ask's attribute naming whose cap its emails count against: the creator's sub for a
# non-administrator, absent for an administrator (and for asks created before the cap existed).
# Fixed when the ask is created: a later promotion or demotion does not change an ask already queued.
CAP_SENDER_FIELD: Final = 'cap_sender'
SENDER_CAP_REFUSAL: Final = 'sender_daily_cap'
DAILY_CAP_REFUSAL: Final = 'daily_cap'
SEND_COUNT_TTL: Final = timedelta(days=3)
#: The limit on every scope's emails of a day together (8.00.00, G24): the most any one scope's ``daily_send_cap`` may
#: be (shared/participants_settings.py). Decided (owner, 2026-12-26): 5,000 a UTC day for every scope together, fixed
#: here and not a setting, since every scope sends from the one SES account and shares its sending reputation
#: (docs/participants.md). The SES account's own quota stays the deployment's, by design. Each scope's own cap counts
#: its own emails only (``SCOPE#{ws}``, ``SCOPE#deployment``), and a workspace's is at most the deployment's
#: ``workspace_daily_max`` (1,000 by default), so no one scope's asks use up another's.
DEPLOYMENT_DAILY_CEILING: Final = MAX_DAILY_CAP
#: The deployment's own count's sort key, beside the workspaces' ``SCOPE#{ws}`` (a workspace id is ``ws_…``).
DEPLOYMENT_SCOPE_SK: Final = 'SCOPE#deployment'
RCPT_QUEUED: Final = 'queued'
RCPT_SENT: Final = 'sent'
RCPT_FAILED: Final = 'failed'
RCPT_SKIPPED: Final = 'skipped_unsubscribed'
RCPT_RESPONDED: Final = 'responded'
ASK_QUEUED: Final = 'queued'
ASK_SENDING: Final = 'sending'
ASK_SENT: Final = 'sent'
ASK_FAILED: Final = 'failed'
# Cancelled by its sender or an administrator: the job sends no more, its queued recipients settle ``cancelled``.
ASK_CANCELLED: Final = 'cancelled'
RCPT_CANCELLED: Final = 'cancelled'
#: The statuses a cancel may stop; any other is finished.
CANCELLABLE: Final = frozenset({ASK_QUEUED, ASK_SENDING})
#: The kind of a deleted ask's ``AUDIT#delete`` record (``delete_audit.record_delete_once``): who deleted it, when,
#: who sent it and its counts; nothing it said or to whom.
ASK_DELETE_KIND: Final = 'participant_ask'
RESPONSE_SK: Final = 'RESPONSE'
UNSUBSCRIBE_SK: Final = 'UNSUB'
# What a presented token may look like before it costs a read (token_urlsafe(24) is 32 characters).
MIN_TOKEN_CHARS: Final = 16
MAX_TOKEN_CHARS: Final = 128
COUNT_FIELDS: Final = ('recipients', 'sent', 'failed', 'skipped', 'responded')
# The sender's verified address, the emails' Reply-To: hidden from every view, read by the send job before each
# email, and removed by an erasure of that address (jobs/retention/participants.py).
SENDER_EMAIL_FIELD: Final = 'created_by_email'
_HIDDEN: Final = frozenset({SENDER_EMAIL_FIELD, 'api_base', CAP_SENDER_FIELD, 'cancelled_by'})


def ask_key(ask_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': ask_partition(ask_id, workspace=workspace), 'sk': 'META'}


def recipient_key(ask_id: str, person_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': ask_partition(ask_id, workspace=workspace), 'sk': f'RCPT#{person_id}'}


def _mirror_key(ask_id: str, person_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """The ask's mirror in its person's partition (the person's asks, and what the erasure walks)."""
    return {'pk': person_partition(person_id, workspace=workspace), 'sk': f'ASK#{ask_id}'}


def token_key(token: str, kind: str) -> dict[str, str]:
    return hashed_token_key(sha256_hex(token), kind)


def hashed_token_key(token_hash: str, kind: str) -> dict[str, str]:
    return {'pk': f'TOKEN#{token_hash}', 'sk': kind}


def ask_view(item: Mapping[str, Any]) -> dict[str, Any]:
    view = public_fields(item, _HIDDEN)
    stored = view.get('counts')
    counts: Mapping[str, Any] = stored if isinstance(stored, dict) else {}
    view['counts'] = {field: int(counts.get(field) or 0) for field in COUNT_FIELDS}
    return view


def draft_ask(fields: Mapping[str, Any], recipient_ids: list[str], created_by: str) -> dict[str, Any]:
    """The ask ``create_ask`` would write for these, without its id or keys and without writing anything (an ask's
    dry run answers it)."""
    now = now_iso()
    return {**fields, 'status': ASK_QUEUED,
            'counts': {field: (len(recipient_ids) if field == 'recipients' else 0) for field in COUNT_FIELDS},
            'created_by': created_by, 'created_at': now, 'updated_at': now}


def create_ask(table: Any, fields: Mapping[str, Any], recipient_ids: list[str], created_by: str, *,
               workspace: WorkspaceScope | None) -> dict[str, Any]:
    """Write the ask (status ``queued``), one ``queued`` recipient row per person and their mirrors, ``META`` last (a
    half-written ask is never listed). In a workspace the ask's partition is listed in its index first, so the hard
    delete reaches every row written after it, and each row is put through the layer."""
    ask_id = new_id(ASK_PREFIX)
    draft = draft_ask(fields, recipient_ids, created_by)
    now = str(draft['created_at'])
    item = {**ask_key(ask_id, workspace=workspace), 'ask_id': ask_id, **draft,
            'gsi1pk': asks_index_pk(workspace=workspace), 'gsi1sk': f'{now}#{ask_id}'}
    rows = [row for person_id in recipient_ids for row in (
        {**recipient_key(ask_id, person_id, workspace=workspace), 'person_id': person_id, 'status': RCPT_QUEUED},
        {**_mirror_key(ask_id, person_id, workspace=workspace), 'ask_id': ask_id, 'added_at': now})]
    if workspace is None:
        with table.batch_writer() as batch:
            for row in rows:
                batch.put_item(Item=row)
    else:
        # The index row first, on its own: every row the batch writes after it is in a listed partition.
        scoped_calls(table, workspace).put_item(
            Item=participants_index_key(ask_partition(ask_id, workspace=workspace), workspace=workspace))
        with ws_table(workspace, table).batch_writer() as batch:   # each row checked before it is buffered
            for row in rows:
                batch.put_item(Item=row)
    scoped_calls(table, workspace).put_item(Item=item)
    return item


def get_ask(table: Any, ask_id: str, *, workspace: WorkspaceScope | None) -> dict[str, Any] | None:
    item = scoped_calls(table, workspace).get_item(Key=ask_key(ask_id, workspace=workspace),
                                                   ConsistentRead=True).get('Item')
    return item if isinstance(item, dict) else None


def list_asks(table: Any, *, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """The scope's asks, newest first (its ``gsi1`` listing; at most ``MAX_ASKS_LISTED``)."""
    if workspace is None:
        return query_all(table, {
            'IndexName': PARTICIPANTS_LISTING_INDEX, 'KeyConditionExpression': 'gsi1pk = :p',
            'ExpressionAttributeValues': {':p': ASKS_PARTITION}, 'ScanIndexForward': False,
        }, max_items=MAX_ASKS_LISTED)
    return list(iter_partition(workspace, table, 'gsi1pk', asks_index_pk(workspace=workspace),
                               max_items=MAX_ASKS_LISTED, IndexName=PARTICIPANTS_LISTING_INDEX, ScanIndexForward=False))


def recipient_rows(table: Any, ask_id: str, *, workspace: WorkspaceScope | None, after: str | None = None,
                   limit: int | None = None) -> list[dict[str, Any]]:
    """Recipient rows in person-id order, after the recipient sort key ``after`` when given (strongly consistent:
    the send job pages through them)."""
    partition = ask_partition(ask_id, workspace=workspace)
    start = {'ExclusiveStartKey': {'pk': partition, 'sk': after}} if after else {}
    if workspace is None:
        return query_all(table, {
            'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :r)',
            'ExpressionAttributeValues': {':pk': partition, ':r': 'RCPT#'},
            'ConsistentRead': True, **start,
        }, max_items=limit)
    return list(iter_partition(workspace, table, 'pk', partition, sort_prefix='RCPT#', max_items=limit,
                               ConsistentRead=True, **start))


def asks_of_person(table: Any, person_id: str, *, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """``[{ask_id, subject, status, sent_at, responded_at}]`` for every ask the person received in the scope."""
    ask_ids = [str(row['ask_id']) for row in scoped_rows(
        table, person_partition(person_id, workspace=workspace), workspace=workspace, sort_prefix='ASK#',
        limit=MAX_ASKS_LISTED, placeholders=(':pk', ':a')) if row.get('ask_id')]
    metas = _rows(table, [ask_key(a, workspace=workspace) for a in ask_ids], workspace)
    rcpts = {str(row['pk']).rsplit('#', 1)[-1]: row
             for row in _rows(table, [recipient_key(a, person_id, workspace=workspace) for a in ask_ids], workspace)}
    by_id = {str(row['ask_id']): row for row in metas if row.get('ask_id')}
    newest_first = sorted(by_id, key=lambda a: str(by_id[a].get('created_at', '')), reverse=True)
    return [_person_ask(by_id[ask_id], rcpts.get(ask_id, {})) for ask_id in newest_first]


def _rows(table: Any, keys: list[dict[str, str]], workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """The rows of ``keys`` that exist: the deployment's batch read as before, the layer's in a workspace."""
    if workspace is None:
        return list(batch_get_all(table, keys, failure=ServiceError('Could not read the asks. Please retry.')))
    return list(rows_by_id_in(table, keys, 'pk', 'asks', workspace=workspace).values())


def _person_ask(meta: Mapping[str, Any], rcpt: Mapping[str, Any]) -> dict[str, Any]:
    return {'ask_id': meta['ask_id'], 'subject': meta.get('subject', ''), 'status': rcpt.get('status'),
            'sent_at': rcpt.get('sent_at'), 'responded_at': rcpt.get('responded_at')}


def cancel_ask(table: Any, ask_id: str, cancelled_by: str, *, workspace: WorkspaceScope | None) -> bool:
    """Mark a queued or sending ask ``cancelled``, with who and when (D4; ``cancelled_by`` is kept out of the view);
    False when it had finished (or was cancelled) first."""
    now = now_iso()
    return conditional_write(
        scoped_calls(table, workspace).update_item, Key=ask_key(ask_id, workspace=workspace),
        UpdateExpression='SET #s = :c, updated_at = :now, cancelled_at = :now, cancelled_by = :by',
        ConditionExpression='#s IN (:q, :g)', ExpressionAttributeNames={'#s': 'status'},
        ExpressionAttributeValues={':c': ASK_CANCELLED, ':q': ASK_QUEUED, ':g': ASK_SENDING, ':now': now,
                                   ':by': cancelled_by})


def send_state(table: Any, ask_id: str, *, workspace: WorkspaceScope | None) -> dict[str, Any] | None:
    """The ask's status and its sender's address as they are now (None: the ask is gone), read strongly consistent:
    the send job reads it before each email, so it stops for a cancel before the next one, and an address an erasure
    removed meanwhile is no later email's Reply-To."""
    item = scoped_calls(table, workspace).get_item(
        Key=ask_key(ask_id, workspace=workspace), ConsistentRead=True, ProjectionExpression='#s, #e',
        ExpressionAttributeNames={'#s': 'status', '#e': SENDER_EMAIL_FIELD}).get('Item')
    return item if isinstance(item, dict) else None


def is_cancelled(state: Mapping[str, Any] | None) -> bool:
    """Whether a ``send_state`` says stop: the ask was cancelled, or is gone."""
    return state is None or state.get('status') == ASK_CANCELLED


def cancel_queued(table: Any, ask_id: str, *, workspace: WorkspaceScope | None) -> int:
    """Settle every still-queued recipient of a cancelled ask ``cancelled``; how many it settled (at most every
    recipient: an ask holds at most ``MAX_RECIPIENTS``)."""
    rows = recipient_rows(table, ask_id, workspace=workspace, limit=MAX_RECIPIENTS + 1)
    return sum(settle_recipient(table, ask_id, str(row['person_id']), RCPT_CANCELLED, workspace=workspace)
               for row in rows if row.get('status') == RCPT_QUEUED)


def finish_ask(table: Any, ask_id: str, status: str, *, workspace: WorkspaceScope | None) -> bool:
    """Set the ask's ``status`` (the job's ``sending``, or a sent ask's final one) unless it was cancelled meanwhile (a
    cancel between the job's read and this write, or after its last send, always stands) or deleted; False then."""
    return conditional_write(scoped_calls(table, workspace).update_item, Key=ask_key(ask_id, workspace=workspace),
                             UpdateExpression='SET #s = :s, updated_at = :now',
                             ConditionExpression='attribute_exists(pk) AND #s <> :c',
                             ExpressionAttributeNames={'#s': 'status'},
                             ExpressionAttributeValues={':s': status, ':c': ASK_CANCELLED, ':now': now_iso()})


def delete_ask(table: Any, ask: Mapping[str, Any], rows: Sequence[Mapping[str, Any]],
               actor: Mapping[str, str], *, workspace: WorkspaceScope | None) -> int:
    """Delete a finished or cancelled ask: its META, every recipient row, each recipient's mirror and each recipient's
    RESPONSE token (so a later form answer is no longer attributed to it; a token a cancelled ask's job minted after
    ``rows`` were read is left, and attributes nothing: ``live_response``; in a workspace each is released only
    while it names the workspace, before the rows, so a retry still finds them), after its record in ``AUDIT#delete``
    (``delete_audit.record_delete_once``, kind ``participant_ask``: who deleted it, when, who sent it, when and for
    which project, and its counts; the audit-row guard keeps it). Every UNSUB token stays: an unsubscribe link already
    sent keeps working. ``rows`` are its recipient rows. The record is written first and only once, so a delete is
    recorded even if the rest fails, and a retry never overwrites it. How many recipients it had."""
    ask_id = str(ask['ask_id'])
    target = {'ask_id': ask_id, 'created_by': str(ask.get('created_by') or ''),
              'created_at': str(ask.get('created_at') or ''),
              **({'project_id': str(ask['project_id'])} if ask.get('project_id') else {}),
              **({WORKSPACE_FIELD: workspace.ws} if workspace is not None else {})}
    counts = {name: int(value) for name, value in (ask_view(ask).get('counts') or {}).items()}
    record_id = ask_id if workspace is None else f'{workspace.ws}#{ask_id}'
    # (a retried delete keeps the first record: who deleted it first, and when)
    record_delete_once(table, kind=ASK_DELETE_KIND, record_id=record_id, target=target, actor=actor, counts=counts)
    if workspace is not None:
        for row in rows:
            if isinstance(row.get('response_token_hash'), str):
                release_token(table, row['response_token_hash'], RESPONSE_SK, workspace=workspace)
        delete_many(table, [*(key for row in rows for key in (
            recipient_key(ask_id, str(row['person_id']), workspace=workspace),
            _mirror_key(ask_id, str(row['person_id']), workspace=workspace))),
            ask_key(ask_id, workspace=workspace)], workspace=workspace)
        return len(rows)
    with table.batch_writer() as batch:
        for row in rows:
            person_id = str(row['person_id'])
            batch.delete_item(Key=recipient_key(ask_id, person_id, workspace=workspace))
            batch.delete_item(Key=_mirror_key(ask_id, person_id, workspace=workspace))
            if isinstance(row.get('response_token_hash'), str):
                batch.delete_item(Key=hashed_token_key(row['response_token_hash'], RESPONSE_SK))
        batch.delete_item(Key=ask_key(ask_id, workspace=workspace))
    return len(rows)


def bump_count(table: Any, ask_id: str, field: str, *, workspace: WorkspaceScope | None) -> None:
    """Count one more ``field`` on the ask; nothing once the ask was deleted (a late settle never recreates it)."""
    conditional_write(scoped_calls(table, workspace).update_item, Key=ask_key(ask_id, workspace=workspace),
                      UpdateExpression='ADD #c.#f :one',
                      ConditionExpression='attribute_exists(pk)',
                      ExpressionAttributeNames={'#c': 'counts', '#f': field}, ExpressionAttributeValues={':one': 1})


def settle_recipient(table: Any, ask_id: str, person_id: str, status: str, *, workspace: WorkspaceScope | None,
                     **fields: Any) -> bool:
    """Move a ``queued`` recipient to ``status`` (+ ``fields``); False when it was already settled."""
    names = {'#s': 'status', **{f'#f{i}': name for i, name in enumerate(fields)}}
    values = {':s': status, ':q': RCPT_QUEUED, **{f':v{i}': value for i, value in enumerate(fields.values())}}
    sets = ['#s = :s', *(f'#f{i} = :v{i}' for i in range(len(fields)))]
    return conditional_write(scoped_calls(table, workspace).update_item,
                             Key=recipient_key(ask_id, person_id, workspace=workspace),
                             UpdateExpression='SET ' + ', '.join(sets), ConditionExpression='#s = :q',
                             ExpressionAttributeNames=names, ExpressionAttributeValues=values)


def _put_token(table: Any, item: Mapping[str, Any], token_hash: str, *, workspace: WorkspaceScope | None) -> None:
    """Write a token's row, ``TOKEN#{sha}``: deployment-wide by design whatever its scope (the emailed link carries
    the token alone). In a workspace it names the workspace (``WORKSPACE_FIELD``, what ``token_workspace`` reads), and
    its index row is written first, so the hard delete's token sweep releases every token row there is (7.480.00)."""
    if workspace is None:
        table.put_item(Item=dict(item))
        return
    scoped_calls(table, workspace).put_item(Item=token_index_key(token_hash, workspace=workspace))
    table.put_item(Item={**item, WORKSPACE_FIELD: workspace.ws})


def mint_response_token(table: Any, ask: Mapping[str, Any], person_id: str, *,
                        workspace: WorkspaceScope | None) -> str:
    """A fresh form-attribution token for one recipient of ``ask`` (only its hash is stored), in the ask's scope."""
    token = new_token()
    token_hash = sha256_hex(token)
    item: dict[str, Any] = {**hashed_token_key(token_hash, RESPONSE_SK), 'ask_id': ask['ask_id'],
                            'person_id': person_id}
    if ask.get('project_id'):
        item['project_id'] = ask['project_id']
    _put_token(table, item, token_hash, workspace=workspace)
    # (only while the recipient row exists: a deleted ask's row is never recreated by a late send)
    conditional_write(scoped_calls(table, workspace).update_item,
                      Key=recipient_key(str(ask['ask_id']), person_id, workspace=workspace),
                      UpdateExpression='SET response_token_hash = :h', ConditionExpression='attribute_exists(pk)',
                      ExpressionAttributeValues={':h': token_hash})
    remember_token(table, person_id, token_hash, unsubscribe=False, workspace=workspace)
    return token


def release_token(table: Any, token_hash: str, kind: str, *, workspace: WorkspaceScope) -> bool:
    """Delete a workspace's token row (``TOKEN#{sha}`` / ``kind``) only while it names ``workspace``: the key names no
    workspace (the deployment's tokens share it), so the condition is what keeps a workspace's delete to its own
    (shared/ws_repo.py ``_release_naming``'s rule). False, nothing deleted, when it does not (no row, the
    deployment's, another workspace's)."""
    return conditional_write(table.delete_item, Key=hashed_token_key(token_hash, kind),
                             ConditionExpression='#ws = :ws', ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},
                             ExpressionAttributeValues={':ws': workspace.ws})


def live_response(table: Any, row: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> bool:
    """Whether a RESPONSE token's recipient row is still there (read strongly consistent): a deleted ask's token
    attributes nothing, also one its job minted while the delete ran (the delete removes the tokens its recipient rows
    named when it read them, so one put after that read outlives the ask)."""
    item = scoped_calls(table, workspace).get_item(
        Key=recipient_key(str(row['ask_id']), str(row['person_id']), workspace=workspace), ConsistentRead=True,
        ProjectionExpression='pk').get('Item')
    return isinstance(item, dict)


def mint_unsubscribe_token(table: Any, person_id: str, *, workspace: WorkspaceScope | None) -> str:
    """A fresh unsubscribe token for the person of the scope (only its hash is stored)."""
    token = new_token()
    token_hash = sha256_hex(token)
    _put_token(table, {**hashed_token_key(token_hash, UNSUBSCRIBE_SK), 'person_id': person_id}, token_hash,
               workspace=workspace)
    remember_token(table, person_id, token_hash, unsubscribe=True, workspace=workspace)
    return token


def resolve_token(table: Any, token: object, kind: str) -> dict[str, Any] | None:
    """The token row, or None for anything that is not a live token of ``kind``. Read strongly consistent (7.603.00):
    the workspace a row names decides where an opt-out writes, and M4's rollback, once it removes step 5's stamp,
    waits out only the requests already running (scripts/workspaces/migrate_rollback.py, step 4), never a stale read."""
    if not isinstance(token, str) or not MIN_TOKEN_CHARS <= len(token) <= MAX_TOKEN_CHARS:
        return None
    item = table.get_item(Key=token_key(token, kind), ConsistentRead=True).get('Item')
    return item if isinstance(item, dict) and isinstance(item.get('person_id'), str) else None


def token_workspace(row: Mapping[str, Any]) -> WorkspaceScope | None:
    """The workspace a stored token row names in ``workspace_id`` (our own code writes it, from a scope), or None for
    the deployment's (no such field: every token today). ValueError for a field that names no workspace: such a token
    is never used, and never under the deployment instead."""
    return named_scope(row)


def mark_responded(table: Any, ask_id: str, person_id: str, *, workspace: WorkspaceScope | None) -> bool:
    """The recipient answered: ``responded`` once (counted once); False when already counted or gone."""
    if not conditional_write(scoped_calls(table, workspace).update_item,
                             Key=recipient_key(ask_id, person_id, workspace=workspace),
                             UpdateExpression='SET #s = :r, responded_at = :now',
                             ConditionExpression='attribute_exists(pk) AND #s <> :r',
                             ExpressionAttributeNames={'#s': 'status'},
                             ExpressionAttributeValues={':r': RCPT_RESPONDED, ':now': now_iso()}):
        return False
    bump_count(table, ask_id, 'responded', workspace=workspace)
    return True


# ── The daily send counter ────────────────────────────────────────────────────

def _count_key(day: str) -> dict[str, str]:
    return {'pk': f'SENDCOUNT#{day}', 'sk': 'COUNT'}


def _scope_count_key(day: str, workspace: WorkspaceScope | None) -> dict[str, str]:
    """One scope's own count of the day, a workspace's or the deployment's (``DEPLOYMENT_SCOPE_SK``), beside every
    scope's in the day's partition: a count, no row of the workspace's own (it expires with the day's rows)."""
    return {'pk': f'SENDCOUNT#{day}', 'sk': DEPLOYMENT_SCOPE_SK if workspace is None else f'SCOPE#{workspace.ws}'}


def _sender_count_key(day: str, sender: str) -> dict[str, str]:
    return {'pk': f'SENDCOUNT#{day}', 'sk': f'SENDER#{sender}'}


def _today() -> datetime:
    return datetime.now(UTC)


def _sent(table: Any, key: Mapping[str, str]) -> int:
    item = table.get_item(Key=dict(key), ConsistentRead=True).get('Item')
    return int(item.get('count') or 0) if item else 0


def sent_today(table: Any, *, workspace: WorkspaceScope | None) -> int:
    """Emails counted today against the scope's own cap: a workspace's own (``SCOPE#{ws}``), or the deployment's own
    (``SCOPE#deployment``, 8.00.00: before, the deployment's cap was held against every scope's)."""
    return _sent(table, _scope_count_key(_today().date().isoformat(), workspace))


def sent_today_by_everyone(table: Any) -> int:
    """Emails counted today across every scope (``COUNT``), held under ``DEPLOYMENT_DAILY_CEILING``."""
    return _sent(table, _count_key(_today().date().isoformat()))


def sent_today_by(table: Any, sender: str) -> int:
    """Emails counted today against one person's own cap (PER_SENDER_DAILY_CAP)."""
    return _sent(table, _sender_count_key(_today().date().isoformat(), sender))


def _claim(table: Any, key: Mapping[str, str], cap: int, now: datetime) -> bool:
    return conditional_write(
        table.update_item,
        Key=dict(key),
        UpdateExpression='ADD #c :one SET #t = if_not_exists(#t, :ttl)',
        ConditionExpression='attribute_not_exists(#c) OR #c < :cap',
        ExpressionAttributeNames={'#c': 'count', '#t': 'ttl'},
        ExpressionAttributeValues={':one': 1, ':cap': cap, ':ttl': int((now + SEND_COUNT_TTL).timestamp())},
    )


def _claims(day: str, cap: int, sender: str, workspace: WorkspaceScope | None) -> list[tuple[dict[str, str], int, str]]:
    """Each count one email takes, in order, with its limit and the refusal it answers: the sender's own (when
    capped), the scope's own under its cap (a workspace's, or the deployment's), and every scope's (``COUNT``) under
    ``DEPLOYMENT_DAILY_CEILING``."""
    claims = [(_sender_count_key(day, sender), PER_SENDER_DAILY_CAP, SENDER_CAP_REFUSAL)] if sender else []
    claims.append((_scope_count_key(day, workspace), cap, DAILY_CAP_REFUSAL))
    claims.append((_count_key(day), DEPLOYMENT_DAILY_CEILING, DAILY_CAP_REFUSAL))
    return claims


def claim_send(table: Any, cap: int, sender: str, *, workspace: WorkspaceScope | None) -> str | None:
    """Count one email from ``sender`` of an ask in ``workspace`` (None: the deployment's) against every limit it meets.

    None when it was counted; otherwise the limit that refused it (``'sender_daily_cap'`` or ``'daily_cap'``), with
    nothing left counted: each claim made before a refusal (or a failure) is given back. An ask without a capped sender
    (an administrator's, or one created before 5.65) takes no sender count, never one shared empty-sender bucket. A
    scope's emails count against its own ``cap`` (``SCOPE#{ws}``, the deployment's ``SCOPE#deployment``), so another
    scope's sends never use it up, and with every scope's under ``DEPLOYMENT_DAILY_CEILING`` (8.00.00, G24): one
    sending account. ``cap`` is the scope's effective one (a workspace's held to the deployment's maximum,
    shared/participants_intake.py ``scope_settings``). The sender's own cap is the person's, whichever scope they send
    in.
    """
    now = _today()
    taken: list[dict[str, str]] = []
    for key, limit, refusal in _claims(now.date().isoformat(), cap, sender, workspace):
        try:
            counted = _claim(table, key, limit, now)
        except Exception:
            _give_back(table, taken)
            raise
        if not counted:
            _give_back(table, taken)
            return refusal
        taken.append(key)
    return None


def _give_back(table: Any, keys: Sequence[Mapping[str, str]]) -> None:
    """Undo each claim of ``keys``; a failure only leaves that count one email short today (logged)."""
    for key in keys:
        try:
            table.update_item(Key=dict(key), UpdateExpression='ADD #c :minus',
                              ExpressionAttributeNames={'#c': 'count'}, ExpressionAttributeValues={':minus': -1})
        except (ClientError, BotoCoreError):
            logger.warning('Could not give back a send claim', extra={'day_key': key.get('pk')})

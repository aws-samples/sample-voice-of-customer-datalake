"""Asks (an email asking people for feedback), their recipients, tokens and the send counter.

``ASK#{id}`` / ``META`` is the ask, ``ASK#{id}`` / ``RCPT#{person}`` one recipient, and
``PERSON#{person}`` / ``ASK#{id}`` its mirror (the person's asks, and what erasure walks).
Tokens are minted at SEND time, one per email: ``TOKEN#{sha256}`` / ``RESPONSE``
(attributes a form answer to the recipient) and ``TOKEN#{sha256}`` / ``UNSUB``
(unsubscribes the person). Only the hash is stored; the plaintext is in the email.
``SENDCOUNT#{day}`` / ``COUNT`` counts the emails sent per UTC day and ``SENDCOUNT#{day}`` /
``SENDER#{sub}`` those of one sender's asks (TTL +3 days).

Not per workspace yet (docs/multi-workspace.md, the project plan, 3d): the asks, their recipients, the tokens and
the counters are the deployment's, so a store that would reach them for a workspace refuses it
(``PARTICIPANT_ASKS_STORE``, shared/project_keys.py ``NotPerWorkspaceError``), never falling back to the
deployment's keys. A token row is deployment-wide by design (its key is an unguessable hash, like a review link's):
``token_workspace`` reads the workspace a token names, so the public unsubscribe finds its person there; no token
names one yet, since none is minted in a workspace.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.batch_get import batch_get_all
from shared.delete_audit import record_delete_once
from shared.digests import sha256_hex
from shared.dynamo_paging import iter_query, query_all
from shared.engagement_common import (
    conditional_write,
    new_id,
    new_token,
    now_iso,
    public_fields,
)
from shared.exceptions import ServiceError
from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.logging import logger
from shared.participants_keys import PARTICIPANT_ASKS_STORE, person_partition
from shared.participants_store import remember_token
from shared.project_keys import require_deployment
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

ASK_PREFIX: Final = 'ask'
ASKS_PARTITION: Final = 'ASKS'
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
#: How long a cancelled ask's job may still be settling (a Lambda's longest run): past it, a delete takes the ask
#: whatever is still queued (a job that never ran, or died after its retries, settles nothing).
CANCEL_SETTLES_WITHIN: Final = timedelta(minutes=15)
#: The kind of a deleted ask's ``AUDIT#delete`` record (``delete_audit.record_delete_once``): who deleted it, when,
#: who sent it and its counts; nothing it said or to whom.
ASK_DELETE_KIND: Final = 'participant_ask'
RESPONSE_SK: Final = 'RESPONSE'
UNSUBSCRIBE_SK: Final = 'UNSUB'
# What a presented token may look like before it costs a read (token_urlsafe(24) is 32 characters).
MIN_TOKEN_CHARS: Final = 16
MAX_TOKEN_CHARS: Final = 128
COUNT_FIELDS: Final = ('recipients', 'sent', 'failed', 'skipped', 'responded')
_HIDDEN: Final = frozenset({'created_by_email', 'api_base', CAP_SENDER_FIELD, 'cancelled_by'})


def ask_key(ask_id: str) -> dict[str, str]:
    return {'pk': f'ASK#{ask_id}', 'sk': 'META'}


def recipient_key(ask_id: str, person_id: str) -> dict[str, str]:
    return {'pk': f'ASK#{ask_id}', 'sk': f'RCPT#{person_id}'}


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
    """Write the ask (status ``queued``), one ``queued`` recipient row per person and their mirrors. The deployment's
    only: a workspace is refused before anything is written."""
    require_deployment(workspace, PARTICIPANT_ASKS_STORE)
    ask_id = new_id(ASK_PREFIX)
    draft = draft_ask(fields, recipient_ids, created_by)
    now = str(draft['created_at'])
    item = {**ask_key(ask_id), 'ask_id': ask_id, **draft, 'gsi1pk': ASKS_PARTITION, 'gsi1sk': f'{now}#{ask_id}'}
    with table.batch_writer() as batch:
        for person_id in recipient_ids:
            batch.put_item(Item={**recipient_key(ask_id, person_id), 'person_id': person_id, 'status': RCPT_QUEUED})
            batch.put_item(Item={'pk': person_partition(person_id, workspace=workspace), 'sk': f'ASK#{ask_id}',
                                 'ask_id': ask_id, 'added_at': now})
    # META last: a half-written ask (a failed batch) is never listed.
    table.put_item(Item=item)
    return item


def get_ask(table: Any, ask_id: str) -> dict[str, Any] | None:
    item = table.get_item(Key=ask_key(ask_id), ConsistentRead=True).get('Item')
    return item if isinstance(item, dict) else None


def list_asks(table: Any) -> list[dict[str, Any]]:
    """Asks, newest first."""
    return query_all(table, {
        'IndexName': PARTICIPANTS_LISTING_INDEX, 'KeyConditionExpression': 'gsi1pk = :p',
        'ExpressionAttributeValues': {':p': ASKS_PARTITION}, 'ScanIndexForward': False,
    }, max_items=MAX_ASKS_LISTED)


def recipient_rows(table: Any, ask_id: str, after: str | None = None,
                   limit: int | None = None) -> list[dict[str, Any]]:
    """Recipient rows in person-id order, after the recipient sort key ``after`` when given."""
    request: dict[str, Any] = {
        'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :r)',
        'ExpressionAttributeValues': {':pk': f'ASK#{ask_id}', ':r': 'RCPT#'},
        'ConsistentRead': True,
    }
    if after:
        request['ExclusiveStartKey'] = {'pk': f'ASK#{ask_id}', 'sk': after}
    return query_all(table, request, max_items=limit)


def asks_of_person(table: Any, person_id: str, *, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """``[{ask_id, subject, status, sent_at, responded_at}]`` for every ask the person received. The deployment's
    only: a workspace is refused before any read."""
    require_deployment(workspace, PARTICIPANT_ASKS_STORE)
    ask_ids = [str(row['ask_id']) for row in iter_query(table, {
        'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :a)',
        'ExpressionAttributeValues': {':pk': person_partition(person_id, workspace=workspace), ':a': 'ASK#'},
    }, max_items=MAX_ASKS_LISTED) if row.get('ask_id')]
    failure = ServiceError('Could not read the asks. Please retry.')
    metas = {row['ask_id']: row for row in batch_get_all(table, [ask_key(a) for a in ask_ids], failure=failure)}
    rcpts = {row['pk'].removeprefix('ASK#'): row for row in batch_get_all(
        table, [recipient_key(a, person_id) for a in ask_ids], failure=failure)}
    newest_first = sorted(metas, key=lambda a: str(metas[a].get('created_at', '')), reverse=True)
    return [_person_ask(metas[ask_id], rcpts.get(ask_id, {})) for ask_id in newest_first]


def _person_ask(meta: Mapping[str, Any], rcpt: Mapping[str, Any]) -> dict[str, Any]:
    return {'ask_id': meta['ask_id'], 'subject': meta.get('subject', ''), 'status': rcpt.get('status'),
            'sent_at': rcpt.get('sent_at'), 'responded_at': rcpt.get('responded_at')}


def cancel_ask(table: Any, ask_id: str, cancelled_by: str) -> bool:
    """Mark a queued or sending ask ``cancelled``, with who and when (D4; ``cancelled_by`` is kept out of the view);
    False when it had finished (or was cancelled) first."""
    now = now_iso()
    return conditional_write(
        table.update_item, Key=ask_key(ask_id),
        UpdateExpression='SET #s = :c, updated_at = :now, cancelled_at = :now, cancelled_by = :by',
        ConditionExpression='#s IN (:q, :g)', ExpressionAttributeNames={'#s': 'status'},
        ExpressionAttributeValues={':c': ASK_CANCELLED, ':q': ASK_QUEUED, ':g': ASK_SENDING, ':now': now,
                                   ':by': cancelled_by})


def settled_or_stale(ask: Mapping[str, Any], rows: Sequence[Mapping[str, Any]], now: datetime) -> bool:
    """Whether a finished or cancelled ask may be deleted: a sent or failed one always (its job is done), a cancelled
    one once nothing is still queued, or once its job can no longer be settling (``CANCEL_SETTLES_WITHIN``)."""
    if ask.get('status') != ASK_CANCELLED:
        return True
    if not any(row.get('status') == RCPT_QUEUED for row in rows):
        return True
    cancelled_at = str(ask.get('cancelled_at') or '')
    try:
        return now - datetime.fromisoformat(cancelled_at.replace('Z', '+00:00')) > CANCEL_SETTLES_WITHIN
    except ValueError:
        return False


def is_cancelled(table: Any, ask_id: str) -> bool:
    """Whether the ask was cancelled (or is gone), read strongly consistent: the send job asks before each email, and
    stops for either."""
    item = table.get_item(Key=ask_key(ask_id), ConsistentRead=True, ProjectionExpression='#s',
                          ExpressionAttributeNames={'#s': 'status'}).get('Item')
    return not isinstance(item, dict) or item.get('status') == ASK_CANCELLED


def cancel_queued(table: Any, ask_id: str) -> int:
    """Settle every still-queued recipient of a cancelled ask ``cancelled``; how many it settled (at most every
    recipient: an ask holds at most ``MAX_RECIPIENTS``)."""
    rows = recipient_rows(table, ask_id, limit=MAX_RECIPIENTS + 1)
    return sum(settle_recipient(table, ask_id, str(row['person_id']), RCPT_CANCELLED)
               for row in rows if row.get('status') == RCPT_QUEUED)


def mark_sending(table: Any, ask_id: str) -> bool:
    """Mark an ask ``sending`` unless it was cancelled meanwhile (a cancel between the job's read and this write must
    stand); False then."""
    return finish_ask(table, ask_id, ASK_SENDING)


def finish_ask(table: Any, ask_id: str, status: str) -> bool:
    """Set the ask's ``status`` (the job's ``sending``, or a sent ask's final one) unless it was cancelled meanwhile (a
    cancel always stands); False then."""
    return conditional_write(table.update_item, Key=ask_key(ask_id), UpdateExpression='SET #s = :s, updated_at = :now',
                             ConditionExpression='attribute_exists(pk) AND #s <> :c',
                             ExpressionAttributeNames={'#s': 'status'},
                             ExpressionAttributeValues={':s': status, ':c': ASK_CANCELLED, ':now': now_iso()})


def delete_ask(table: Any, ask: Mapping[str, Any], rows: Sequence[Mapping[str, Any]],
               actor: Mapping[str, str]) -> int:
    """Delete a finished or cancelled ask: its META, every recipient row, each recipient's mirror and each recipient's
    RESPONSE token (so a later form answer is no longer attributed to it), after its record in ``AUDIT#delete``
    (``delete_audit.record_delete_once``, kind ``participant_ask``: who deleted it, when, who sent it, when and for
    which project, and its counts; the audit-row guard keeps it). Every UNSUB token stays: an unsubscribe link already
    sent keeps working. ``rows`` are its recipient rows. The record is written first and only once, so a delete is
    recorded even if the rest fails, and a retry never overwrites it. How many recipients it had."""
    ask_id = str(ask['ask_id'])
    target = {'ask_id': ask_id, 'created_by': str(ask.get('created_by') or ''),
              'created_at': str(ask.get('created_at') or ''),
              **({'project_id': str(ask['project_id'])} if ask.get('project_id') else {})}
    counts = {name: int(value) for name, value in (ask_view(ask).get('counts') or {}).items()}
    # (a retried delete keeps the first record: who deleted it first, and when)
    record_delete_once(table, kind=ASK_DELETE_KIND, record_id=ask_id, target=target, actor=actor, counts=counts)
    with table.batch_writer() as batch:
        for row in rows:
            person_id = str(row['person_id'])
            batch.delete_item(Key=recipient_key(ask_id, person_id))
            batch.delete_item(Key={'pk': person_partition(person_id, workspace=None), 'sk': f'ASK#{ask_id}'})
            if isinstance(row.get('response_token_hash'), str):
                batch.delete_item(Key=hashed_token_key(row['response_token_hash'], RESPONSE_SK))
        batch.delete_item(Key=ask_key(ask_id))
    return len(rows)


def bump_count(table: Any, ask_id: str, field: str) -> None:
    """Count one more ``field`` on the ask; nothing once the ask was deleted (a late settle never recreates it)."""
    conditional_write(table.update_item, Key=ask_key(ask_id), UpdateExpression='ADD #c.#f :one',
                      ConditionExpression='attribute_exists(pk)',
                      ExpressionAttributeNames={'#c': 'counts', '#f': field}, ExpressionAttributeValues={':one': 1})


def settle_recipient(table: Any, ask_id: str, person_id: str, status: str, **fields: Any) -> bool:
    """Move a ``queued`` recipient to ``status`` (+ ``fields``); False when it was already settled."""
    names = {'#s': 'status', **{f'#f{i}': name for i, name in enumerate(fields)}}
    values = {':s': status, ':q': RCPT_QUEUED, **{f':v{i}': value for i, value in enumerate(fields.values())}}
    sets = ['#s = :s', *(f'#f{i} = :v{i}' for i in range(len(fields)))]
    return conditional_write(table.update_item, Key=recipient_key(ask_id, person_id),
                             UpdateExpression='SET ' + ', '.join(sets), ConditionExpression='#s = :q',
                             ExpressionAttributeNames=names, ExpressionAttributeValues=values)


def mint_response_token(table: Any, ask: Mapping[str, Any], person_id: str) -> str:
    """A fresh form-attribution token for one recipient of ``ask`` (only its hash is stored)."""
    token = new_token()
    token_hash = sha256_hex(token)
    item: dict[str, Any] = {**hashed_token_key(token_hash, RESPONSE_SK), 'ask_id': ask['ask_id'],
                            'person_id': person_id}
    if ask.get('project_id'):
        item['project_id'] = ask['project_id']
    table.put_item(Item=item)
    # (only while the recipient row exists: a deleted ask's row is never recreated by a late send)
    conditional_write(table.update_item, Key=recipient_key(str(ask['ask_id']), person_id),
                      UpdateExpression='SET response_token_hash = :h', ConditionExpression='attribute_exists(pk)',
                      ExpressionAttributeValues={':h': token_hash})
    remember_token(table, person_id, token_hash, unsubscribe=False, workspace=None)
    return token


def mint_unsubscribe_token(table: Any, person_id: str) -> str:
    token = new_token()
    token_hash = sha256_hex(token)
    table.put_item(Item={**hashed_token_key(token_hash, UNSUBSCRIBE_SK), 'person_id': person_id})
    remember_token(table, person_id, token_hash, unsubscribe=True, workspace=None)
    return token


def resolve_token(table: Any, token: object, kind: str) -> dict[str, Any] | None:
    """The token row, or None for anything that is not a live token of ``kind``."""
    if not isinstance(token, str) or not MIN_TOKEN_CHARS <= len(token) <= MAX_TOKEN_CHARS:
        return None
    item = table.get_item(Key=token_key(token, kind)).get('Item')
    return item if isinstance(item, dict) and isinstance(item.get('person_id'), str) else None


def token_workspace(row: Mapping[str, Any]) -> WorkspaceScope | None:
    """The workspace a stored token row names in ``workspace_id`` (our own code writes it, from a scope), or None for
    the deployment's (no such field: every token today). ValueError for a field that names no workspace: such a token
    is never used, and never under the deployment instead."""
    return scope_from_message(row) if WORKSPACE_FIELD in row else None


def mark_responded(table: Any, ask_id: str, person_id: str) -> bool:
    """The recipient answered: ``responded`` once (counted once); False when already counted or gone."""
    if not conditional_write(table.update_item, Key=recipient_key(ask_id, person_id),
                             UpdateExpression='SET #s = :r, responded_at = :now',
                             ConditionExpression='attribute_exists(pk) AND #s <> :r',
                             ExpressionAttributeNames={'#s': 'status'},
                             ExpressionAttributeValues={':r': RCPT_RESPONDED, ':now': now_iso()}):
        return False
    bump_count(table, ask_id, 'responded')
    return True


# ── The daily send counter ────────────────────────────────────────────────────

def _count_key(day: str) -> dict[str, str]:
    return {'pk': f'SENDCOUNT#{day}', 'sk': 'COUNT'}


def _sender_count_key(day: str, sender: str) -> dict[str, str]:
    return {'pk': f'SENDCOUNT#{day}', 'sk': f'SENDER#{sender}'}


def _today() -> datetime:
    return datetime.now(UTC)


def _sent(table: Any, key: Mapping[str, str]) -> int:
    item = table.get_item(Key=dict(key), ConsistentRead=True).get('Item')
    return int(item.get('count') or 0) if item else 0


def sent_today(table: Any) -> int:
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


def claim_send(table: Any, cap: int, sender: str) -> str | None:
    """Count one email from ``sender`` against their own cap and today's cap.

    None when it was counted; otherwise the cap that refused it (``'sender_daily_cap'`` or
    ``'daily_cap'``), with nothing left counted: a sender claim the deployment cap then refuses
    (or fails on) is given back. An ask without a capped sender (an administrator's, or one created
    before 5.65) counts against the deployment cap only, never one shared empty-sender bucket.
    """
    now = _today()
    day = now.date().isoformat()
    if not sender:
        return None if _claim(table, _count_key(day), cap, now) else DAILY_CAP_REFUSAL
    sender_key = _sender_count_key(day, sender)
    if not _claim(table, sender_key, PER_SENDER_DAILY_CAP, now):
        return SENDER_CAP_REFUSAL
    try:
        counted = _claim(table, _count_key(day), cap, now)
    except Exception:
        _give_back(table, sender_key)
        raise
    if counted:
        return None
    _give_back(table, sender_key)
    return DAILY_CAP_REFUSAL


def charge_sender(table: Any, sender: str) -> None:
    """Count one recipient against ``sender``'s own cap without sending (the email probes): a capped sender's skipped
    recipient (an unsubscribed person) is charged as an emailed one is, so the sender's own count, which their next
    ask meets as ``sender_daily_cap``, never tells who on their list is unsubscribed. The deployment's count is left
    alone (nothing was sent). At the cap it counts nothing more, as a refused send does."""
    if sender:
        now = _today()
        _claim(table, _sender_count_key(now.date().isoformat(), sender), PER_SENDER_DAILY_CAP, now)


def _give_back(table: Any, sender_key: Mapping[str, str]) -> None:
    """Undo one sender claim; a failure only leaves that sender one email short today (logged)."""
    try:
        table.update_item(Key=dict(sender_key), UpdateExpression='ADD #c :minus',
                          ExpressionAttributeNames={'#c': 'count'}, ExpressionAttributeValues={':minus': -1})
    except (ClientError, BotoCoreError):
        logger.warning('Could not give back a sender send claim', extra={'day_key': sender_key.get('pk')})

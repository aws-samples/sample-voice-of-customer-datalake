"""The async send job of an ask: ``{"engagement_job": "send_ask", "ask_id", "cursor"?, "workspace_id"?}``.

The job runs in the ask's scope (8.00.00): ``workspace_id`` names the workspace whose ask it is (written by ``start``
from the route's resolved scope, read back with shared/ws_repo.py ``named_scope``), and every read and write of the
job is that scope's: the ask, its recipients, its people, its settings (the sender name and the daily cap) and the
tokens it mints (deployment-wide rows by design, naming the workspace: shared/participants_keys.py). No field: the
deployment's ask, as before. A field that names no workspace is never sent under the deployment instead (ignored).
The day's send counts stay the deployment's whatever the scope: one sending account, one quota.

``POST /participants/asks`` writes the ask and its ``queued`` recipients, then invokes
the engagement Lambda ITSELF with this event (``lambda_handler`` routes it before the
resolver). One invocation sends at most ``SEND_BATCH`` recipients, at most
``MAX_SENDS_PER_SECOND``, and stops early when the Lambda's time runs low; it then
re-invokes itself with the last recipient it settled as ``cursor``.

Per recipient: an erased person fails with ``erased``, an unsubscribed one is
``skipped_unsubscribed``, today's cap reached fails with ``daily_cap``; otherwise a
fresh response token (form links) and unsubscribe token are minted and the email is
sent. A refused send records the SES error CODE only (``MessageRejected``), never
the exception text, which can carry the address. A recipient is settled only from
``queued``, so a repeated event never sends twice to anyone already settled.
"""
from __future__ import annotations

import re
import time
from collections.abc import Mapping
from typing import Any, Final
from urllib.parse import quote

from botocore.exceptions import BotoCoreError, ClientError

from shared import engagement_config, participant_mailer
from shared.aws import invoke_lambda_async
from shared.engagement_common import is_id, now_iso
from shared.logging import logger
from shared.participants_asks import (
    ASK_CANCELLED,
    ASK_FAILED,
    ASK_SENDING,
    ASK_SENT,
    CAP_SENDER_FIELD,
    RCPT_FAILED,
    RCPT_QUEUED,
    RCPT_SENT,
    RCPT_SKIPPED,
    SENDER_EMAIL_FIELD,
    bump_count,
    cancel_queued,
    claim_send,
    finish_ask,
    get_ask,
    is_cancelled,
    mint_response_token,
    mint_unsubscribe_token,
    recipient_rows,
    send_state,
    settle_recipient,
)
from shared.participants_intake import scope_settings
from shared.participants_store import get_people, is_active
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, named_scope

SEND_JOB: Final = 'send_ask'
JOB_FIELD: Final = 'engagement_job'
SEND_BATCH: Final = 200
MAX_SENDS_PER_SECOND: Final = 10
# Stop with this much of the invocation left: one send plus the re-invoke fit easily.
MIN_REMAINING_MS: Final = 10_000
ERROR_ERASED: Final = 'erased'
ERROR_SEND: Final = 'send_error'
_ERROR_CODE: Final = re.compile(r'^[A-Za-z][A-Za-z0-9_.]{0,63}\Z')


def is_send_event(event: object) -> bool:
    return isinstance(event, dict) and event.get(JOB_FIELD) == SEND_JOB and 'httpMethod' not in event


def start(ask_id: str, cursor: str | None = None, *, workspace: WorkspaceScope | None) -> None:
    """Invoke the job for the scope's ask (``workspace_id`` set last, only in a workspace)."""
    payload: dict[str, Any] = {JOB_FIELD: SEND_JOB, 'ask_id': ask_id}
    if cursor:
        payload['cursor'] = cursor
    if workspace is not None:
        payload[WORKSPACE_FIELD] = workspace.ws
    invoke_lambda_async(engagement_config.engagement_function(), payload)


class Pacer:
    """Keeps sends at most ``per_second`` apart."""

    def __init__(self, per_second: int) -> None:
        self._interval = 1.0 / per_second
        self._last: float | None = None

    def wait(self) -> None:
        now = time.monotonic()
        if self._last is not None and now - self._last < self._interval:
            time.sleep(self._interval - (now - self._last))
        self._last = time.monotonic()


def error_code(error: Exception) -> str:
    """A short, safe code for a failed send: the AWS error code, never the message."""
    code = error.response.get('Error', {}).get('Code') if isinstance(error, ClientError) else None
    return code if isinstance(code, str) and _ERROR_CODE.match(code) else ERROR_SEND


def _links(ask: Mapping[str, Any], response_token: str | None, unsubscribe_token: str) -> tuple[str, str, str]:
    """``(the ask's link, the unsubscribe page, the one-click unsubscribe POST url)``."""
    link = ask.get('link') or {}
    url = str(link.get('url', ''))
    if response_token:
        url = f'{url}?r={quote(response_token)}'
    token = quote(unsubscribe_token)
    return (url, f'{engagement_config.frontend_url()}/unsubscribe?t={token}',
            f'{ask.get("api_base", "")}/unsubscribe?t={token}')


def _deliver(table: Any, ask: Mapping[str, Any], person: Mapping[str, Any], sender_name: str,
             workspace: WorkspaceScope | None) -> str | None:
    """Send to one active person of the scope; None on success, else the error code to record."""
    person_id = str(person['person_id'])
    is_form = (ask.get('link') or {}).get('kind') == 'form'
    response_token = mint_response_token(table, ask, person_id, workspace=workspace) if is_form else None
    link, page, post = _links(ask, response_token, mint_unsubscribe_token(table, person_id, workspace=workspace))
    email = participant_mailer.AskEmail(
        to=str(person['email']), subject=str(ask.get('subject', '')), message=str(ask.get('message', '')),
        link=link, sender_name=sender_name, unsubscribe_page=page, unsubscribe_post=post,
        reply_to=str(ask.get(SENDER_EMAIL_FIELD) or ''), recipient_name=str(person.get('name') or ''))
    try:
        participant_mailer.send(email, engagement_config.email_from())
    except (ClientError, BotoCoreError) as error:
        code = error_code(error)
        logger.warning('Ask email not sent', extra={'ask_id': ask['ask_id'], 'person_id': person_id, 'code': code})
        return code
    return None


class _Job:
    """One invocation's table, scope, settings and pacing."""

    def __init__(self, table: Any, workspace: WorkspaceScope | None) -> None:
        self.table = table
        self.workspace = workspace
        self.settings = scope_settings(table, engagement_config.brand_name(workspace=workspace), workspace=workspace)
        self.pacer = Pacer(MAX_SENDS_PER_SECOND)

    def settle(self, ask_id: str, person_id: str, status: str, counter: str, **fields: Any) -> bool:
        """Settle one recipient and count it; False when its row was not ``queued`` (settled already, or gone)."""
        if not settle_recipient(self.table, ask_id, person_id, status, **fields, workspace=self.workspace):
            return False
        bump_count(self.table, ask_id, counter, workspace=self.workspace)
        return True


def _send_one(job: _Job, ask: Mapping[str, Any], row: Mapping[str, Any], person: Mapping[str, Any] | None) -> None:
    table, settings = job.table, job.settings
    ask_id, person_id = str(ask['ask_id']), str(row['person_id'])
    sender = str(ask.get(CAP_SENDER_FIELD) or '')
    if person is None:
        job.settle(ask_id, person_id, RCPT_FAILED, 'failed', error=ERROR_ERASED)
    elif not is_active(person):
        # (the email probes) A capped sender's skip is charged as a send, by the very claim a send makes (both
        # counts or neither: neither count, which their next ask meets as `sender_daily_cap` or `daily_cap`, tells who
        # on their list is unsubscribed; at a cap it counts nothing, as a refused send). An administrator's ask (no
        # capped sender) is charged nothing: an administrator reads the people. Charged only once the row is settled
        # here, so an invocation that runs again over the same recipient never charges it twice. At most once, not
        # exactly once: a charge that raises after the settle leaves that skip uncharged (the engagement Lambda does
        # not retry; a rerun finds it settled).
        if settle_recipient(table, ask_id, person_id, RCPT_SKIPPED, workspace=job.workspace):
            bump_count(table, ask_id, 'skipped', workspace=job.workspace)
            if sender:
                claim_send(table, int(settings['daily_send_cap']), sender, workspace=job.workspace)
    elif (refusal := claim_send(table, int(settings['daily_send_cap']), sender, workspace=job.workspace)) is not None:
        job.settle(ask_id, person_id, RCPT_FAILED, 'failed', error=refusal)
    else:
        job.pacer.wait()
        code = _deliver(table, ask, person, str(settings['sender_name']), job.workspace)
        if code:
            job.settle(ask_id, person_id, RCPT_FAILED, 'failed', error=code)
        elif not job.settle(ask_id, person_id, RCPT_SENT, 'sent', sent_at=now_iso()):
            # (the ask was deleted while this email went, after the job's check: the one email a delete can let go,
            # in no recipient row and no count but the day's; or a second invocation settled it first. Ids only)
            logger.warning('Ask email sent to a recipient no longer queued (settled meanwhile, or its ask deleted)',
                           extra={'ask_id': ask_id, 'person_id': person_id})


def _finish(table: Any, ask_id: str, workspace: WorkspaceScope | None) -> str:
    counts = (get_ask(table, ask_id, workspace=workspace) or {}).get('counts') or {}
    status = ASK_FAILED if not counts.get('sent') and counts.get('failed') else ASK_SENT
    if not finish_ask(table, ask_id, status, workspace=workspace):
        # (cancelled after its last send: the cancel stands)
        return ASK_CANCELLED
    logger.info('Ask sent', extra={'ask_id': ask_id, 'status': status,
                                   **{key: int(value) for key, value in counts.items()}})
    return status


def _out_of_time(context: Any) -> bool:
    remaining = getattr(context, 'get_remaining_time_in_millis', None)
    if not callable(remaining):
        return False
    left = remaining()
    return isinstance(left, int | float) and left < MIN_REMAINING_MS


def _send_batch(job: _Job, ask: Mapping[str, Any], rows: list[dict[str, Any]], context: Any) -> str | None:
    """Settle ``rows`` in order; the sort key to continue after when time ran out, ``ASK_CANCELLED`` when the ask was
    cancelled (read before each send, strongly consistent: it stops before the next email), else None. Each email's
    Reply-To is the sender's address as that read finds it: once an erasure of the address removed it, none has one
    (the emails sent before keep theirs: an email cannot be recalled)."""
    table, workspace = job.table, job.workspace
    queued = [row for row in rows if row.get('status') == RCPT_QUEUED]
    people = get_people(table, [str(row['person_id']) for row in queued], workspace=workspace)
    last: str | None = None
    for row in rows:
        if _out_of_time(context) and last is not None:
            return last
        if row.get('status') == RCPT_QUEUED:
            state = send_state(table, str(ask['ask_id']), workspace=workspace)
            if is_cancelled(state):
                cancel_queued(table, str(ask['ask_id']), workspace=workspace)
                return ASK_CANCELLED
            # (the ask as read at the start, with its sender's address as it is now: absent once erased)
            current = {**{name: value for name, value in ask.items() if name != SENDER_EMAIL_FIELD}, **(state or {})}
            _send_one(job, current, row, people.get(str(row['person_id'])))
        last = str(row['sk'])
    return None


def _job_scope(event: Mapping[str, Any]) -> tuple[bool, WorkspaceScope | None]:
    """``(usable, scope)``: the workspace the event names, None for the deployment's; not usable when its
    ``workspace_id`` names no workspace (never sent under the deployment instead)."""
    try:
        return True, named_scope(event)
    except ValueError:
        return False, None


def _open(table: Any, ask_id: str, workspace: WorkspaceScope | None) -> tuple[str | None, dict[str, Any]]:
    """Move the scope's ask to ``sending`` (or ``failed`` with email off): ``(the job's answer status when it stops
    here, else None, the ask as read before the move)``."""
    ask = get_ask(table, ask_id, workspace=workspace)
    if ask is None or ask.get('status') in (ASK_SENT, ASK_FAILED):
        return 'ignored', {}
    return _move(table, ask_id, workspace, str(ask.get('status'))), ask


def _move(table: Any, ask_id: str, workspace: WorkspaceScope | None, status: str) -> str | None:
    """The move ``_open`` makes from the ask's read ``status``: the job's answer status when it stops, else None."""
    if status == ASK_CANCELLED:
        # (cancelled before this invocation: whatever is still queued settles cancelled, nothing is sent)
        cancel_queued(table, ask_id, workspace=workspace)
        return ASK_CANCELLED
    email_on = bool(engagement_config.email_from())
    if not finish_ask(table, ask_id, ASK_SENDING if email_on else ASK_FAILED, workspace=workspace):
        # (cancelled between the read above and this write, email on or off: the cancel stands, and what is still
        # queued settles cancelled)
        cancel_queued(table, ask_id, workspace=workspace)
        return ASK_CANCELLED
    return None if email_on else ASK_FAILED


def run(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
    """One invocation of the send job (see the module docstring)."""
    raw_id = event.get('ask_id')
    cursor = event.get('cursor') if isinstance(event.get('cursor'), str) else None
    usable, workspace = _job_scope(event)
    if not usable or not isinstance(raw_id, str) or not is_id(raw_id, 'ask'):
        logger.warning('Send job without a valid ask id or workspace')
        return {'status': 'ignored'}
    ask_id: str = raw_id
    table = engagement_config.participants_table()
    stopped, ask = _open(table, ask_id, workspace)
    if stopped is not None:
        return {'status': stopped}
    rows = recipient_rows(table, ask_id, after=cursor, limit=SEND_BATCH + 1, workspace=workspace)
    batch = rows[:SEND_BATCH]
    stopped_at = _send_batch(_Job(table, workspace), ask, batch, context)
    if stopped_at == ASK_CANCELLED:
        return {'status': ASK_CANCELLED}
    if stopped_at is None and len(rows) > SEND_BATCH:
        stopped_at = str(batch[-1]['sk'])
    if stopped_at is not None:
        start(ask_id, stopped_at, workspace=workspace)
        return {'status': ASK_SENDING, 'cursor': stopped_at}
    return {'status': _finish(table, ask_id, workspace)}

"""One received email, from the SES object in ``inbound/`` to at most one processing-queue message.

Cheapest first, so nothing is spent on mail that is dropped (docs/email-intake.md):

1. parse; guards (spam / virus verdicts, automatic and bulk mail, system senders);
2. a forward is resolved to its original (author = the customer, not the forwarder);
3. the same Message-ID already ingested -> ``duplicate_message``;
4. the per-sender daily cap (``sender_cap``, dropped: the full address when SPF or DKIM
   passed, else one shared bucket per sender DOMAIN), then the overall daily cap: past it
   the email is DEFERRED like a spent model budget (kept in ``inbound/``, retried the
   next day), so a flood of rotating senders can delay real feedback but never lose it;
5. the thread (References / In-Reply-To, else the ``Re:`` subject + domain within 14 days);
   the same new text already seen in the thread -> ``seen_in_thread``; the same forwarded
   original -> ``forward_duplicate`` (the forwarder's domain is added to ``forwarded_by``);
6. a reply is gated: a one-liner or a model ``no_new_info`` -> ``no_new_info``;
7. attachments are read in ONE model call; past the daily model budget the email is
   DEFERRED (left in ``inbound/``, retried the next day), never lost;
8. the message goes through the source policy (``pii: redact`` by default) and the queue
   schema, the original is kept under ``inbound-raw/<item id>/`` (a workspace's ``inbound-raw/ws/<ws>/<item id>/``
   since 8.01.00; 90-day lifecycle), its copies named under its people (``IntakeState.record_copies``), and the
   ``inbound/`` copy is deleted. When the source profile permits a raw copy (not by default:
   ``pii: redact``), the email is also kept in the raw lake (``email_intake.raw_keep``), and so is
   filtered mail (``FILTERED_REASONS``) with its ``drop-reason``.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from email.message import EmailMessage
from email.utils import parseaddr
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from email_intake import compose, guards, mime, model_calls, text_cleanup
from email_intake.raw_keep import FILTERED_REASONS, keep_raw
from email_intake.state import IntakeState
from shared import usage_meter
from shared.converse import BedrockThrottlingError
from shared.email_intake_keys import DOMAIN_BUCKET_PREFIX, original_prefix
from shared.email_intake_settings import ALIASES
from shared.ingest_schemas import validate_message
from shared.logging import logger
from shared.migration_freeze import deployment_frozen
from shared.model_pick import NoModelAvailable
from shared.queued_stamp import stamped
from shared.source_policy import policy_message
from shared.workspace_routing import RoutedWorkspace, Unroutable, route_marked, workspace_payload

__all__ = [
    'MAX_RAW_BYTES',
    'DeferredError',
    'IntakeContext',
    'Outcome',
    'WorkspacesTableMissing',
    'deployment_context',
    'drop',
    'process_email',
]

#: An email larger than this is never read (``too_large``): the handler checks the object's size
#: before downloading it, and the parser never sees more. SES itself stores up to 40 MB.
MAX_RAW_BYTES: Final = 25_000_000
#: How many workspaces one email is decided for at most (E2): the first named, in envelope order (E3); the rest logged.
MAX_WORKSPACES_PER_EMAIL: Final = 5
_AUTH_HEADERS: Final = {'spf': 'X-SES-SPF-Verdict', 'dkim': 'X-SES-DKIM-Verdict', 'dmarc': 'X-SES-DMARC-Verdict'}
#: A message with less own text than this, carrying a ``.eml``, is a forward-as-attachment.
_FORWARD_NOTE_MAX_CHARS: Final = 500


class DeferredError(Exception):
    """Keep the email in ``inbound/`` and try again tomorrow (``reason`` says why). ``states``: the state of each
    target that deferred (E2: the deployment's, or a workspace's), each counting its own ``deferred``."""

    reason = 'deferred'
    states: tuple[IntakeState, ...] = ()


class BudgetSpentError(DeferredError):
    """The daily model budget is spent: keep the email and try again tomorrow."""

    reason = 'model_budget'


class DailyCapError(DeferredError):
    """The overall daily cap is reached: keep the email and try again tomorrow."""

    reason = 'daily_cap'


class MigrationFrozen(DeferredError):
    """M3's freeze row stands (7.595.00): no email is decided and nothing is written, no counter either (the handler
    counts none); the email waits on its queue and comes back once the row is gone, then decided by the move as it
    stands. While the row stands the move reads as "not moved", so an alias's email would be the deployment's: after
    the delta, a late write that stops M3 (docs/multi-workspace.md, "The cut-over mark", step 1)."""

    reason = 'migration_freeze'


class WorkspacesTableMissing(RuntimeError):
    """No voc-workspaces (``WORKSPACES_TABLE`` unset): whether the deployment moved cannot be told, so no email is
    decided (7.586.00); the record fails and stays on the queue, then in the intake DLQ."""


@dataclass
class IntakeContext:
    s3: Any
    sqs: Any
    bedrock: Any
    state: IntakeState
    bucket: str
    queue_url: str
    inbox_domain: str
    #: The raw lake (``RAW_DATA_BUCKET``); '' = no raw copies.
    raw_bucket: str = ''
    #: voc-workspaces, where a claiming workspace's status is read (E2; the claim is in voc-aggregates) and the move
    #: (7.586.00); None: no email is decided (``WorkspacesTableMissing``).
    workspaces: Any = None
    #: The workspace this context decides an email for, and the local part it was addressed to (None and '': the
    #: deployment's; default's and '': the deployment's part once moved, ``deployment_context``).
    routed: RoutedWorkspace | None = None
    inbox_local: str = ''
    #: (the deployment's context) the local parts a workspace claims that this email was addressed at, routed or not
    #: (off, not active): never its channel.
    workspace_locals: tuple[str, ...] = ()
    #: (the deployment's context) the envelope's local parts at the domain (E3), its channel's choice; None: no
    #: envelope, the headers' as before.
    delivered_locals: tuple[str, ...] | None = None
    #: Whether this email's move was read (``deployment_context``, once per email, moved or not), so a second call
    #: keeps the first answer and reads nothing (7.586.00, round 2).
    move_read: bool = False


@dataclass(frozen=True)
class Outcome:
    status: str  # accepted | dropped | deduped | kept (E3: undecided, left in inbound/ for its envelope)
    reason: str = ''
    item_id: str = ''


@dataclass
class _Content:
    """What the email says, once a forward is resolved to its original."""

    text: str
    author: str
    email: str
    forwarded: bool = False
    forwarder_domain: str = ''
    attachments: list[mime.Attachment] = field(default_factory=list)


def _hash(value: str | bytes) -> str:
    data = value.encode('utf-8') if isinstance(value, str) else value
    return hashlib.sha256(data).hexdigest()[:32]


def _domain(address: str) -> str:
    return address.rpartition('@')[2]


def _from_header(message: EmailMessage) -> tuple[str, str]:
    name, address = parseaddr(str(message.get('From', '')))
    return name.strip(), address.strip().lower()


def _nested_forward(parsed: mime.ParsedEmail, own_text: str) -> _Content | None:
    """A forward sent as an attached ``.eml``: the nested message is the customer's email."""
    if not parsed.nested:
        return None
    if not text_cleanup.is_forward_subject(parsed.subject) and len(own_text) > _FORWARD_NOTE_MAX_CHARS:
        return None
    nested = parsed.nested[0]
    name, address = _from_header(nested)
    return _Content(text=text_cleanup.clean_new_text(mime.body_text(nested)), author=name or address,
                    email=address, forwarded=True)


def _content(parsed: mime.ParsedEmail, sender: str) -> _Content:
    own_text = text_cleanup.clean_new_text(parsed.body)
    nested = _nested_forward(parsed, own_text)
    if nested is not None and nested.text:
        nested.forwarder_domain = _domain(sender)
        return nested
    original = text_cleanup.split_forward(parsed.body) if text_cleanup.is_forward_subject(parsed.subject) else None
    if original is not None:
        return _Content(text=original.body, author=original.sender_name or original.sender,
                        email=original.sender or sender, forwarded=True, forwarder_domain=_domain(sender))
    name, _address = _from_header(parsed.message)
    return _Content(text=own_text, author=name or sender, email=sender)


def _thread(parsed: mime.ParsedEmail, ctx: IntakeContext, sender: str, own_id: str,
            content_hash: str) -> tuple[str, bool]:
    """``(thread_id, is_reply)``."""
    root = mime.thread_root_id(parsed.message)
    if root:
        return f'thr_{_hash(root)}', True
    if text_cleanup.is_reply_subject(parsed.subject):
        known = ctx.state.subject_thread(text_cleanup.normalise_subject(parsed.subject), _domain(sender))
        if known:
            return known, True
    # The same text from the same sender under a new Message-ID joins its first thread, where
    # the content hash is already recorded (``seen_in_thread``).
    resent = ctx.state.content_thread(sender, content_hash)
    if resent:
        return resent, False
    return f'thr_{own_id}', False


def drop(ctx: IntakeContext, reason: str) -> Outcome:
    """Count ``dropped_<reason>`` for today; the dropped Outcome."""
    ctx.state.count(f'dropped_{reason}')
    return Outcome('dropped', reason)


def _dedupe(ctx: IntakeContext, reason: str, item_id: str = '') -> Outcome:
    ctx.state.count(f'deduped_{reason}')
    return Outcome('deduped', reason, item_id)


def _spend(ctx: IntakeContext) -> None:
    if not ctx.state.spend_model_call():
        raise BudgetSpentError


@contextmanager
def _model_scope(ctx: IntakeContext) -> Generator[None]:
    """A workspace's email (E2; the deployment's once moved, default's): its model calls are attributed to that
    workspace inside the block, so they run its own AI-model picks (shared/model_config.py ``settings_workspace``) and
    are counted to it (shared/usage_meter.py); the deployment's email runs as before, unattributed."""
    workspace = ctx.state.workspace
    if workspace is None:
        yield
        return
    with usage_meter.attributed(workspace.ws):
        yield


def _gated_out(ctx: IntakeContext, text: str) -> bool:
    """True when a reply's new text adds nothing (``no_new_info``)."""
    if model_calls.is_trivial_reply(text):
        return True
    with _model_scope(ctx):
        return _relevance_gated_out(ctx, text)


def _relevance_gated_out(ctx: IntakeContext, text: str) -> bool:
    """The model's half of ``_gated_out``, in the email's scope."""
    if not model_calls.relevance_runs():  # (the model check refuses the gate: kept as feedback, no budget spent)
        logger.warning('Relevance gate refused by the model check; keeping the reply')
        return False
    _spend(ctx)
    try:
        return model_calls.relevance_label(text) == model_calls.LABEL_NONE
    except (BedrockThrottlingError, BotoCoreError, ClientError, NoModelAvailable) as error:
        # Fail open: when the gate cannot answer (the model check passing none of its models too), the reply is kept as
        # feedback.
        logger.warning('Relevance gate failed; keeping the reply', extra={'error_type': type(error).__name__})
        return False


def _summaries(ctx: IntakeContext, subject: str, attachments: list[mime.Attachment]) -> dict:
    readable = [attachment for attachment in attachments if attachment.kind in ('document', 'image')]
    if not readable:
        return {}
    _spend(ctx)  # (ingestion: the summaries' call walks the data path's order, its counts its own)
    with _model_scope(ctx):
        return model_calls.summarise_attachments(ctx.bedrock, subject, readable)


def _queue(ctx: IntakeContext, message: dict[str, Any]) -> bool:
    """Policy, schema, queue. False when the policy leaves nothing to queue. A workspace's email (E2) under its own
    profile, stamped with its workspace (``workspace_payload``, from the workspace's stored META) after the policy."""
    policed, _profile = policy_message(message, ctx.state.workspace)
    if policed is None:
        return False
    validated = validate_message(workspace_payload(stamped(policed), ctx.routed))
    body = validated.model_dump(mode='json', exclude_none=True)
    ctx.sqs.send_message(QueueUrl=ctx.queue_url, MessageBody=json.dumps(body))
    return True


def _archive(ctx: IntakeContext, key: str, item_id: str) -> str:
    # (8.01.00, G66) a workspace's own folder: shared/email_intake_keys.py ``original_prefix``
    prefix = original_prefix(item_id, ctx.state.workspace)
    ctx.s3.copy_object(Bucket=ctx.bucket, Key=f'{prefix}message.eml',
                       CopySource={'Bucket': ctx.bucket, 'Key': key})
    return prefix


def _auth_verdicts(message: EmailMessage) -> dict[str, str]:
    verdicts = {check: str(message.get(header, '')).strip().upper()[:16] for check, header in _AUTH_HEADERS.items()}
    return {check: verdict for check, verdict in verdicts.items() if verdict}


def _own_id(parsed: mime.ParsedEmail, raw: bytes) -> str:
    """A hash of the Message-ID, or of the whole message when it has none."""
    return _hash(parsed.message_id) if parsed.message_id else _hash(raw)


def _item_id(parsed: mime.ParsedEmail, raw: bytes, content: _Content, content_hash: str) -> str:
    if content.forwarded:
        return f'em_{_hash(f"forward|{content_hash}")}'
    return f'em_{_own_id(parsed, raw)}'


def _sender_bucket(message: EmailMessage, sender: str) -> str:
    """What the per-sender cap counts: the address when SPF or DKIM passed, else the sender's domain.

    An unauthenticated From is free to rotate, so all of them at one domain share one bucket.
    """
    verdicts = _auth_verdicts(message)
    if 'PASS' in (verdicts.get('spf'), verdicts.get('dkim')):
        return sender
    return f'{DOMAIN_BUCKET_PREFIX}{_domain(sender)}'


def _admitted(ctx: IntakeContext, prepared: _Prepared) -> bool:
    """False when the per-sender cap refuses the email; raises DailyCapError past the daily cap."""
    if not ctx.state.admit_sender(_sender_bucket(prepared.parsed.message, prepared.sender)):
        return False
    if not ctx.state.admit_daily():
        raise DailyCapError
    return True


@dataclass(frozen=True)
class _Prepared:
    parsed: mime.ParsedEmail
    sender: str
    content: _Content
    content_hash: str
    item_id: str
    raw: bytes


def _prepare(raw: bytes, ctx: IntakeContext) -> _Prepared | Outcome:
    """Parse and guard; the dropped Outcome, or what the email says."""
    if len(raw) > MAX_RAW_BYTES:
        return drop(ctx, 'too_large')
    try:
        parsed = mime.parse_email(raw)
    except (ValueError, LookupError, RecursionError, MemoryError):
        # A hostile structure (deep nesting, a decompression-bomb-sized part) is not an email we read.
        return drop(ctx, 'unparseable')
    reason = guards.drop_reason(parsed.message, ctx.inbox_domain)
    if reason:
        return drop(ctx, reason)
    if parsed.skipped_count:
        logger.info('Attachments skipped (logos, invites, archives, executables)',
                    extra={'skipped': parsed.skipped_count})
    sender = guards.sender_address(parsed.message)
    content = _content(parsed, sender)
    content.attachments = parsed.attachments
    if not content.text and not parsed.attachments:
        return drop(ctx, 'no_text')
    content_hash = text_cleanup.content_hash(content.text or ' '.join(a.filename for a in parsed.attachments))
    return _Prepared(parsed, sender, content, content_hash, _item_id(parsed, raw, content, content_hash), raw)


def _deduped(ctx: IntakeContext, prepared: _Prepared, thread_id: str, is_reply: bool) -> Outcome | None:
    """The dedupe Outcome for a forward, a repeat or a reply without news; None for new feedback."""
    content = prepared.content
    if prepared.content_hash in ctx.state.thread(thread_id).hashes:
        ctx.state.bump_thread(thread_id, 'repeats')
        return _dedupe(ctx, 'seen_in_thread')
    if is_reply and not content.forwarded and content.text and _gated_out(ctx, content.text):
        ctx.state.bump_thread(thread_id, 'no_new_info')
        return _dedupe(ctx, 'no_new_info')
    return None


def _forward_duplicate(ctx: IntakeContext, prepared: _Prepared) -> Outcome | None:
    """A forward of an original already ingested: one more forwarder on that item.

    Checked BEFORE the Message-ID marker: a forwarded original's item id is derived from
    its content, so the second forwarder's email would otherwise read as a re-delivery.
    """
    if not prepared.content.forwarded:
        return None
    existing = ctx.state.forward_item(prepared.content_hash)
    if not existing:
        return None
    ctx.state.record_forward(prepared.content_hash, existing, prepared.content.forwarder_domain)
    return _dedupe(ctx, 'forward_duplicate', existing)


def _accept(ctx: IntakeContext, prepared: _Prepared, key: str, thread_id: str, is_reply: bool) -> Outcome:
    parsed, content = prepared.parsed, prepared.content
    summaries = _summaries(ctx, parsed.subject, content.attachments)
    section = compose.attachments_section(content.attachments, summaries)
    # (a workspace's email: its own address is its channel; the deployment's, in default too once moved: the aliases it
    # was delivered to, E3)
    delivered = (ctx.delivered_locals if ctx.delivered_locals is not None
                 else mime.recipient_aliases(parsed.message, ctx.inbox_domain))
    aliases = [ctx.inbox_local] if ctx.inbox_local else [a for a in delivered if a not in ctx.workspace_locals]
    channel, feedback_type = compose.channel_and_type(aliases, text_cleanup.subject_tags(parsed.subject))
    attachments_key = _archive(ctx, key, prepared.item_id)
    item = compose.EmailItem(
        item_id=prepared.item_id, created_at=parsed.created_at, subject=parsed.subject,
        text=compose.item_text(content.text, section), author=content.author, email=content.email,
        channel=channel, feedback_type=feedback_type, thread_id=thread_id, message_hash=prepared.content_hash,
        attachment_count=len(content.attachments), attachments_key=attachments_key if content.attachments else '',
        is_reply=is_reply, forwarded=content.forwarded, auth=_auth_verdicts(parsed.message),
    )
    message = compose.build_message(item)
    raw_uri = keep_raw(ctx.s3, ctx.raw_bucket, prepared.raw, prepared.item_id, scope=ctx.state.workspace)
    if raw_uri:
        message['s3_raw_uri'] = raw_uri
    # (8.01.00, G66) Every copy named under the email's people before the message is queued: an erasure by email
    # reaches the original (and a raw copy a failed queueing leaves unnamed) even when the item keeps no address.
    ctx.state.record_copies(_people(prepared), original=attachments_key, raw_key=_raw_key(raw_uri))
    if not _queue(ctx, message):
        return drop(ctx, 'no_text')
    _remember(ctx, prepared, thread_id)
    ctx.state.count('accepted')
    return Outcome('accepted', item_id=prepared.item_id)


def _remember(ctx: IntakeContext, prepared: _Prepared, thread_id: str) -> None:
    ctx.state.mark_message(prepared.item_id)
    ctx.state.bump_thread(thread_id, 'messages', prepared.content_hash)
    ctx.state.remember_subject(text_cleanup.normalise_subject(prepared.parsed.subject),
                               _domain(prepared.sender), thread_id)
    ctx.state.remember_content(prepared.sender, prepared.content_hash, thread_id)
    if prepared.content.forwarded:
        ctx.state.record_forward(prepared.content_hash, prepared.item_id, prepared.content.forwarder_domain)


def _workspace_target(ctx: IntakeContext, local: str) -> IntakeContext | bool | None:
    """The context deciding the email for the workspace whose address ``local`` is (E2): ``False`` when no workspace
    claims it (the deployment's, as before); ``None`` when one claims it but is not active or its address is off (the
    email is decided for no one there, never for the deployment: it was that workspace's address)."""
    try:
        routed = ctx.state.routed_inbox(local, ctx.workspaces)
    except Unroutable:
        return None
    if routed is None:
        return False
    state = ctx.state.in_workspace(routed.scope)
    if not state.address_on():
        return None
    return replace(ctx, state=state, routed=routed, inbox_local=local)


def targets(ctx: IntakeContext, aliases: list[str]) -> tuple[bool, list[IntakeContext]]:
    """``(whether the deployment decides the email, the workspaces' contexts)``: each delivered local part that a
    workspace claims, while active with its address on, is that workspace's (at most ``MAX_WORKSPACES_PER_EMAIL``,
    the rest logged); one of the deployment's aliases, or one no workspace claims, is the deployment's, as before. An
    email naming no recipient at the domain is the deployment's."""
    deployment, contexts, _claimed = _targets(ctx, aliases)
    return deployment, contexts


def _targets(ctx: IntakeContext, aliases: list[str]) -> tuple[bool, list[IntakeContext], tuple[str, ...]]:
    """``targets``, and every local part a workspace claims among ``aliases``, routed or not (off, not active)."""
    if ctx.workspaces is None or not aliases:
        return True, [], ()
    deployment, contexts, claimed = False, [], []
    for local in aliases:
        if local in ALIASES:
            deployment = True
            continue
        target = _workspace_target(ctx, local)
        if target is False:
            deployment = True
            continue
        claimed.append(local)
        if isinstance(target, IntakeContext):
            if len(contexts) < MAX_WORKSPACES_PER_EMAIL:
                contexts.append(target)
            else:
                logger.warning('Email names more workspace inboxes than one email is decided for',
                               extra={'max': MAX_WORKSPACES_PER_EMAIL})
    return deployment, contexts, tuple(claimed)


def _decided(ctx: IntakeContext, prepared: _Prepared, key: str) -> Outcome:
    outcome = _decide(ctx, prepared, key)
    if outcome.status != 'accepted' and outcome.reason in FILTERED_REASONS:
        raw_uri = keep_raw(ctx.s3, ctx.raw_bucket, prepared.raw, prepared.item_id, outcome.reason,
                           scope=ctx.state.workspace)
        # (8.01.00, G66) No item ever names a filtered email's copy: its people's raw copies row does.
        ctx.state.record_copies(_people(prepared), raw_key=_raw_key(raw_uri))
    return outcome


def _people(prepared: _Prepared) -> tuple[str, ...]:
    """The addresses an email's copies are named under (G66): its sender and, for a forward, the original author."""
    return (prepared.sender, prepared.content.email)


def _raw_key(raw_uri: str | None) -> str | None:
    """The object key of a raw copy's ``s3://`` URI (``keep_raw``), None for none."""
    if not raw_uri:
        return None
    return raw_uri.removeprefix('s3://').partition('/')[2] or None


def deployment_context(ctx: IntakeContext) -> IntakeContext:
    """The context the deployment's part of an email is decided in (7.586.00, the route split's slice C3, question 9):
    ``ctx`` as before until M3's cut-over moved the deployment, then default's (shared/workspace_routing.py
    ``route_marked``: a mark row naming default and no freeze row), so its dedupe rows, caps, counters, source profile
    and raw copy are default's and its message is stamped with default. Default's own "address on" switch is not asked:
    the aliases always answer. ``Unroutable`` (a mark naming no workspace id, a default missing or not active) and a
    failed read raise before anything is decided, so SQS brings the email back and the alarmed DLQ keeps it at last:
    never decided for the deployment, never dropped. Without voc-workspaces the move cannot be told:
    ``WorkspacesTableMissing``, the same way (every deployed stack sets ``WORKSPACES_TABLE``). Read once per email: the
    answer is recorded (``move_read``), so a context already read (moved or not; the handler's, then
    ``process_email``'s) or a workspace's is returned as it is, and the two calls can never disagree. The freeze row
    is read first (7.595.00): while it stands no email is decided (``MigrationFrozen``), so nothing is written. It is
    read once per email: ``route_marked`` takes the answer (not frozen) instead of reading the row again."""
    if ctx.move_read or ctx.routed is not None:
        return ctx
    if ctx.workspaces is None:
        raise WorkspacesTableMissing
    if deployment_frozen(ctx.workspaces):
        raise MigrationFrozen
    routed = route_marked(ctx.workspaces, frozen=False)
    if routed is None:
        return replace(ctx, move_read=True)
    return replace(ctx, state=ctx.state.in_workspace(routed.scope), routed=routed, move_read=True)


def _routed(ctx: IntakeContext, parsed: mime.ParsedEmail,
            envelope: Sequence[str] | None) -> tuple[bool, list[IntakeContext], IntakeContext]:
    """``targets`` on the envelope's recipients (E3: SES's, a Bcc'd address included), else on the headers (an S3
    event queued before E3, which names no envelope; ``process_email`` keeps such an email when they name a workspace
    inbox), and the deployment's context (``deployment_context``'s), every claimed local part kept out of its channel.
    Once moved, an email the deployment's context decides that also names default's own address is decided once, for
    default, its channel the alias's (default 5: default's own context is left out)."""
    delivered = None if envelope is None else tuple(mime.envelope_aliases(envelope, ctx.inbox_domain))
    deployment, workspaces, claimed = _targets(ctx, list(delivered if delivered is not None
                                                         else mime.recipient_aliases(parsed.message, ctx.inbox_domain)))
    moved = ctx.routed
    if deployment and moved is not None:
        workspaces = [target for target in workspaces if target.routed is None or target.routed.ws != moved.ws]
    return deployment, workspaces, replace(ctx, workspace_locals=claimed, delivered_locals=delivered)


def process_email(raw: bytes, key: str, ctx: IntakeContext, *, envelope: Sequence[str] | None = None) -> Outcome:
    """Decide one email: for the deployment and for each workspace whose address it was delivered to (``envelope``,
    SES's recipients; E2, E3), each on its own state, every one before any deferral or error. Raises the first error
    of a target (after marking every decided target's message, so a retry never decides it twice), else the first
    ``DeferredError`` when one must wait for tomorrow (model budget, daily cap): SQS brings the email back. The first
    accepted outcome, else the first. Without an envelope, an email whose headers name a workspace inbox is decided
    for no one and ``kept`` (left in ``inbound/``): a header never routes, and its SES notification (the cut-over's
    overlap) or an operator decides it. Once M3's cut-over moved the deployment, the deployment's part is default's
    (``deployment_context``, read first, so even a drop before routing counts on default's counters)."""
    ctx = deployment_context(ctx)
    prepared = _prepare(raw, ctx)
    if isinstance(prepared, Outcome):
        return prepared
    deployment, workspaces, own = _routed(ctx, prepared.parsed, envelope)
    if envelope is None and workspaces:
        logger.warning('Email without an envelope names a workspace inbox in its headers: kept for its envelope')
        return Outcome('kept', 'no_envelope')
    outcomes: list[Outcome] = []
    decided: list[IntakeContext] = []
    deferred: DeferredError | None = None
    deferring: list[IntakeState] = []
    failure: Exception | None = None
    for target in ([own] if deployment else []) + workspaces:
        # (each target on its own: one's spent cap or error never holds back another's decision; review rounds 1, 2)
        try:
            outcomes.append(_decided(target, prepared, key))
            decided.append(target)
        except DeferredError as error:
            deferred = deferred or error
            deferring.append(target.state)
        except Exception as error:  # noqa: BLE001 - raised after every other target is decided
            failure = failure or error
    if failure is not None or deferred is not None:
        # (the email comes back: a target already decided, whatever its outcome, is a duplicate then, never decided
        # twice; review round 2)
        for target in decided:
            try:
                target.state.mark_message(prepared.item_id)
            except (ClientError, BotoCoreError):
                # (the original error or deferral still goes out; the rest are still marked: final GO)
                logger.exception('A decided target could not be marked before the email comes back')
        if failure is not None:
            raise failure
        if deferred is not None:
            deferred.states = tuple(deferring)
            raise deferred
    if not outcomes:
        logger.info('Email addressed only to workspace inboxes that are off or not active: decided for no one')
        return Outcome('dropped', 'no_inbox')
    return next((outcome for outcome in outcomes if outcome.status == 'accepted'), outcomes[0])


def _decide(ctx: IntakeContext, prepared: _Prepared, key: str) -> Outcome:
    raw = prepared.raw
    forward = _forward_duplicate(ctx, prepared)
    if forward is not None:
        return forward
    if ctx.state.message_seen(prepared.item_id):
        return _dedupe(ctx, 'duplicate_message', prepared.item_id)
    if not _admitted(ctx, prepared):
        return drop(ctx, 'sender_cap')
    thread_id, is_reply = _thread(prepared.parsed, ctx, prepared.sender, _own_id(prepared.parsed, raw),
                                  prepared.content_hash)
    deduped = _deduped(ctx, prepared, thread_id, is_reply)
    if deduped is not None:
        return deduped
    return _accept(ctx, prepared, key, thread_id, is_reply)

"""``voc-email-intake``: SQS (SES's receipt notification) -> one processing-queue message per email.

SES receiving stores each email in the inbound bucket and publishes its receipt notification
(the object's key and the envelope recipients, E3) to the intake topic, which delivers it raw
to the ``voc-email-intake`` queue (an S3 ``ObjectCreated`` event queued before E3 is still
read: it names no envelope); this worker decides each email (``email_intake.intake``, routed on
the envelope) and reports partial batch
failures, so one bad email never re-runs its neighbours. An email past the daily model
budget or the overall daily cap is DEFERRED: its SQS message is made invisible until the
next UTC day and reported as failed, so SQS redelivers it then (``maxReceiveCount`` leaves
room for that). An object over ``MAX_RAW_BYTES`` is dropped (``too_large``) from its
``HeadObject`` size, never downloaded.

Nothing here ever sends mail.
"""
from __future__ import annotations

import json
import os
from datetime import UTC, datetime, timedelta
from typing import Any, Final
from urllib.parse import unquote_plus

from botocore.exceptions import ClientError

from email_intake.intake import (
    MAX_RAW_BYTES,
    DeferredError,
    IntakeContext,
    MigrationFrozen,
    Outcome,
    WorkspacesTableMissing,
    deployment_context,
    drop,
    process_email,
)
from email_intake.state import IntakeState
from shared.aws import get_bedrock_client, get_dynamodb_resource, get_s3_client, get_sqs_client, is_missing_s3_object
from shared.email_intake_settings import today
from shared.invocation_cost import instrumented_handler
from shared.logging import logger, metrics
from shared.workspace_routing import Unroutable

INBOUND_PREFIX: Final = 'inbound/'
SES_SETUP_OBJECT: Final = 'AMAZON_SES_SETUP_NOTIFICATION'
#: SQS caps a visibility timeout at 12 hours; a deferral waits at most that long per receive.
MAX_VISIBILITY_SECONDS: Final = 43_200
MIN_DEFER_SECONDS: Final = 60
#: Deferred mail comes back a few minutes into the new UTC day, after the counters roll over.
DEFER_UNTIL_MINUTE: Final = 5
#: (7.595.00) While M3's freeze row stands an email comes back after this long: 90 minutes each receive keeps a freeze
#: as long as its hold's cap and the steps outside it within the queue's receives, with one left to decide it, two for
#: a model-budget deferral and one spare for a failed receive (a throttle, a model error; test_freeze_deferral.py
#: holds the count); past that the alarmed intake DLQ keeps it.
FREEZE_RETRY_SECONDS: Final = 5400
#: A kept email's message (E3: no envelope, its headers naming a workspace inbox) comes back after this long: by then
#: its SES notification has decided it (the retry finds its object gone), else it ends in the alarmed DLQ.
KEPT_RETRY_SECONDS: Final = 900
#: (7.586.00) A record kept on the queue because the move gives the deployment's mail nowhere to go, or cannot be
#: told: fixed text naming the cause and the operator's step, never an address. The DLQ keeps a record 14 days
#: (email-intake.ts), so the redrive is due within them (its DLQ alarm fires first); past that only the email's
#: object in inbound/ (90 days) is left, and no step here takes it in again.
UNROUTABLE_LINE: Final = ("Email kept on the queue: the cut-over's mark names no workspace, or default is not active, "
                          "so the deployment's mail has nowhere to go. It is retried, then held in the intake DLQ: "
                          "correct the mark (MIGRATION#mark in voc-workspaces) or default's workspace, then redrive "
                          'the DLQ')
NO_TABLE_LINE: Final = ('Email kept on the queue: WORKSPACES_TABLE is not configured, so whether the deployment moved '
                        'cannot be told. It is retried, then held in the intake DLQ: set the table on the function, '
                        'then redrive the DLQ')


def _context() -> IntakeContext:
    dynamodb = get_dynamodb_resource()
    return IntakeContext(
        s3=get_s3_client(),
        sqs=get_sqs_client(),
        bedrock=get_bedrock_client(),
        state=IntakeState(dynamodb.Table(os.environ['WATERMARKS_TABLE']),
                          dynamodb.Table(os.environ['AGGREGATES_TABLE']), day=today()),
        bucket=os.environ['INBOUND_BUCKET'],
        queue_url=os.environ['PROCESSING_QUEUE_URL'],
        inbox_domain=os.environ.get('INBOUND_EMAIL_DOMAIN', '').strip().lower(),
        raw_bucket=os.environ.get('RAW_DATA_BUCKET', ''),
        # (E2) a workspace inbox's status (its claim is in voc-aggregates), and (7.586.00) the move; without the table
        # no email is decided (WorkspacesTableMissing: kept on the queue, NO_TABLE_LINE)
        workspaces=dynamodb.Table(workspaces) if (workspaces := os.environ.get('WORKSPACES_TABLE', '')) else None,
    )


def _email_key(key: str) -> bool:
    return key.startswith(INBOUND_PREFIX) and not key.endswith(SES_SETUP_OBJECT)


def _envelope(receipt: dict[str, Any]) -> tuple[str, ...] | None:
    """The strings of ``receipt.recipients`` (an empty envelope when it holds none: delivered nowhere at the domain);
    None when it is not a list (no envelope)."""
    recipients = receipt.get('recipients')
    if not isinstance(recipients, list):
        return None
    return tuple(r for r in recipients if isinstance(r, str))


def _ses_email(notification: dict[str, Any]) -> list[tuple[str, str, tuple[str, ...] | None]]:
    """SES's receipt notification of the rule's S3 action: ``(bucket, key, its envelope recipients)``."""
    receipt = notification.get('receipt')
    if not isinstance(receipt, dict):
        return []
    action = receipt.get('action')
    if notification.get('notificationType') != 'Received' or not isinstance(action, dict) or action.get('type') != 'S3':
        return []
    bucket, key = action.get('bucketName'), action.get('objectKey')
    if not isinstance(bucket, str) or not isinstance(key, str) or not _email_key(key):
        return []
    return [(bucket, key, _envelope(receipt))]


def notified_emails(body: str) -> list[tuple[str, str, tuple[str, ...] | None]]:
    """``(bucket, key, envelope)`` of every email a queued message names: SES's receipt notification names its
    envelope recipients (E3); an S3 event names none (``None``: the email is routed on its headers' deployment
    aliases only, ``intake.process_email``)."""
    try:
        notification = json.loads(body)
    except json.JSONDecodeError:
        return []
    if isinstance(notification, dict) and 'notificationType' in notification:
        return _ses_email(notification)
    return [(bucket, key, None) for bucket, key in object_keys(body)]


def object_keys(body: str) -> list[tuple[str, str]]:
    """``(bucket, key)`` of every email object an S3 notification names (the test event names none)."""
    try:
        notification = json.loads(body)
    except json.JSONDecodeError:
        return []
    keys: list[tuple[str, str]] = []
    for record in notification.get('Records', []) if isinstance(notification, dict) else []:
        s3 = record.get('s3') if isinstance(record, dict) else None
        bucket = ((s3 or {}).get('bucket') or {}).get('name')
        key = unquote_plus(((s3 or {}).get('object') or {}).get('key') or '')
        if isinstance(bucket, str) and _email_key(key):
            keys.append((bucket, key))
    return keys


def seconds_until_tomorrow(now: datetime | None = None) -> int:
    current = now or datetime.now(UTC)
    midnight = (current + timedelta(days=1)).replace(hour=0, minute=DEFER_UNTIL_MINUTE, second=0, microsecond=0)
    return max(MIN_DEFER_SECONDS, min(MAX_VISIBILITY_SECONDS, int((midnight - current).total_seconds())))


def _decide(ctx: IntakeContext, key: str, envelope: tuple[str, ...] | None) -> Outcome:
    """The size first (HeadObject, covered by ``s3:GetObject``): an oversized email is never downloaded. Once the
    deployment moved, the deployment's part is default's (``deployment_context``, 7.586.00, read here once for the
    email and kept by ``process_email``), its drop here too; a mark that routes nowhere or cannot be read, or no
    ``WORKSPACES_TABLE`` (``WorkspacesTableMissing``), raises, so SQS brings the email back."""
    ctx = deployment_context(ctx)
    size = int(ctx.s3.head_object(Bucket=ctx.bucket, Key=key).get('ContentLength', 0))
    if size > MAX_RAW_BYTES:
        return drop(ctx, 'too_large')
    raw = ctx.s3.get_object(Bucket=ctx.bucket, Key=key)['Body'].read()
    return process_email(raw, key, ctx, envelope=envelope)


def _handle_object(ctx: IntakeContext, key: str, envelope: tuple[str, ...] | None) -> Outcome:
    outcome = _decide(ctx, key, envelope)
    if outcome.status != 'kept':
        # The decision is made: the only copy left is the restricted inbound-raw/ one (accepted mail). (A kept email,
        # decided for no one, stays for its envelope, and its message comes back: E3, _handle_record.)
        ctx.s3.delete_object(Bucket=ctx.bucket, Key=key)
    # (a kept email is decided for no one yet: its EmailKept counts each delivery of its message, up to the receives)
    logger.info('Email kept' if outcome.status == 'kept' else 'Email decided',
                extra={'status': outcome.status, 'reason': outcome.reason, 'item_id': outcome.item_id})
    metrics.add_metric(name=f'Email{outcome.status.capitalize()}', unit='Count', value=1)
    return outcome


def _defer(ctx: IntakeContext, record: dict[str, Any], error: DeferredError) -> None:
    frozen = isinstance(error, MigrationFrozen)
    queue_url = os.environ.get('INTAKE_QUEUE_URL', '')
    if queue_url and record.get('receiptHandle'):
        timeout = FREEZE_RETRY_SECONDS if frozen else seconds_until_tomorrow()
        ctx.sqs.change_message_visibility(QueueUrl=queue_url, ReceiptHandle=record['receiptHandle'],
                                          VisibilityTimeout=timeout)
    if frozen:
        # (7.595.00) nothing is written while M3's freeze stands, not even this deferral's count
        metrics.add_metric(name='EmailDeferredFrozen', unit='Count', value=1)
        logger.info("Email deferred: M3's freeze stands", extra={'reason': error.reason})
        return
    # (each target that deferred counts its own: a workspace's cap never bumps the deployment's counters, E2; once
    # moved the deployment's part is default's state there, 7.586.00. The fallback is never reached: a deferral raises
    # only inside process_email's targets, which sets ``states`` to every one that deferred before raising it.)
    for state in error.states or (ctx.state,):
        state.count('deferred')
    if error.reason == 'daily_cap':
        # Worth an operator's look: a mail flood, or a cap set too low for the real volume.
        metrics.add_metric(name='EmailDailyCapHit', unit='Count', value=1)
        logger.warning('Email deferred: a daily cap is reached', extra={
            'reason': error.reason, 'workspaces': sum(1 for state in error.states if state.workspace)})
        return
    logger.info('Email deferred: the daily model budget is spent', extra={'reason': error.reason})


def _retry_kept(ctx: IntakeContext, record: dict[str, Any]) -> None:
    queue_url = os.environ.get('INTAKE_QUEUE_URL', '')
    if queue_url and record.get('receiptHandle'):
        ctx.sqs.change_message_visibility(QueueUrl=queue_url, ReceiptHandle=record['receiptHandle'],
                                          VisibilityTimeout=KEPT_RETRY_SECONDS)


def _handle_record(ctx: IntakeContext, record: dict[str, Any]) -> bool:
    """True when the record is done; False when SQS must deliver it again (a deferral; a kept email, E3)."""
    for bucket, key, envelope in notified_emails(str(record.get('body', ''))):
        if bucket != ctx.bucket:
            logger.warning('Notification for another bucket ignored')
            continue
        try:
            if _handle_object(ctx, key, envelope).status == 'kept':
                _retry_kept(ctx, record)
                return False
        except DeferredError as error:
            _defer(ctx, record, error)
            return False
        except ClientError as error:
            if not is_missing_s3_object(error):
                raise
            logger.info('Email object already handled')
    return True


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    ctx = _context()
    failures: list[dict[str, str]] = []
    for record in event.get('Records', []):
        try:
            done = _handle_record(ctx, record)
        except Unroutable:
            # (7.586.00) the move gives the deployment's mail nowhere to go: kept, and the operator told what to do
            logger.error(UNROUTABLE_LINE)  # noqa: TRY400 — one fixed line is the whole cause; a traceback adds nothing
            done = False
        except WorkspacesTableMissing:
            logger.error(NO_TABLE_LINE)  # noqa: TRY400 — one fixed line is the whole cause; a traceback adds nothing
            done = False
        except Exception:
            logger.exception('Email intake failed; SQS will retry')
            done = False
        if not done:
            failures.append({'itemIdentifier': str(record.get('messageId', ''))})
    return {'batchItemFailures': failures}

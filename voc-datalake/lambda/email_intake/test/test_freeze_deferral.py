"""While M3's freeze row stands, the intake decides no email: each waits on its queue (7.595.00, the owner's follow-up
1; docs/multi-workspace.md, "The cut-over mark", step 1, "Email during the freeze").

SES keeps delivering while the freeze stands, and while it stands the move reads as "not moved" (7.586.00), so an
alias's email would be decided for the deployment: after the delta, a late write that stops M3. So the intake reads
the freeze row first, for every email, and while it stands decides nothing and writes nothing (no dedupe row, no
counter, no message, no raw copy; the object stays in ``inbound/``): the record is reported failed with its message
made invisible for ``FREEZE_RETRY_SECONDS`` (90 minutes), so SQS delivers it again. Once the close lifts the row the
email is decided by the move as it then stands: an alias's for default, once; after a rollback (no mark), the
deployment's. A
freeze row that cannot be read fails the record, never read as no freeze. Every email waits, a workspace's own too:
the deployment's counters move even for one that is dropped before routing.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import replace
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from email_intake import handler
from email_intake.test.conftest import BUCKET, DOMAIN, mail, put_email, queued
from email_intake.test.test_deployment_moved import FailingRead
from shared.migration_freeze import FREEZE_KEY, HOLD_CAP_SECONDS
from shared.migration_mark import MARK_KEY, MIGRATED_TO

DEFAULT = 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'
FREEZE_ROW = {**FREEZE_KEY, 'holder': 'migration-m3-run1'}
INTAKE_QUEUE = 'https://sqs.us-east-1.amazonaws.com/123456789012/test-intake'
EMAIL_INTAKE_STACK = Path(__file__).parents[3] / 'lib' / 'stacks' / 'email-intake.ts'
#: The freeze outside step 6's hold, at most: before it the wait (the longest function timeout and twice the cache),
#: M1's drain under it (its --wait, at most 30 minutes), the delta, the verify, the mark and the routes; after it step
#: 7's opening, which still runs under the row (its last check, the routes' saved links); with room to spare.
OUTSIDE_THE_HOLD_SECONDS = 2 * 3600
#: Receives a freeze leaves unspent: one to decide the email, two for a model-budget deferral (it costs up to two:
#: lib/stacks/email-intake.ts), one for a failed receive (a throttled read, a model error).
LEFT_AFTER_THE_FREEZE = 4


@pytest.fixture
def frozen(routed_ctx, monkeypatch) -> Any:
    """Default active, the freeze row set; the handler's intake queue named, its visibility change recorded."""
    routed_ctx.workspaces.put_item(Item={'pk': f'WS#{DEFAULT}', 'sk': 'META', 'slug': 'default', 'status': 'active'})
    routed_ctx.workspaces.put_item(Item=FREEZE_ROW)
    monkeypatch.setenv('INTAKE_QUEUE_URL', INTAKE_QUEUE)
    return replace(routed_ctx, sqs=_Visibility(routed_ctx.sqs))


class _Visibility:
    """The intake's SQS client, its visibility changes recorded instead of sent (the record's handle is a test's)."""

    def __init__(self, sqs: Any) -> None:
        self._sqs = sqs
        self.change_message_visibility = MagicMock()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._sqs, name)


def _record(to: str) -> tuple[dict, str]:
    """The intake queue's record of SES's notification for one email to ``to`` (its envelope), and its object key."""
    receipt = {'action': {'type': 'S3', 'bucketName': BUCKET, 'objectKey': 'inbound/new.eml'}, 'recipients': [to]}
    body = json.dumps({'notificationType': 'Received', 'receipt': receipt})
    return {'messageId': 'm0', 'receiptHandle': 'handle-0', 'body': body}, 'inbound/new.eml'


def _rows(aws) -> tuple[list[dict], list[dict]]:
    return aws['watermarks'].scan()['Items'], aws['aggregates'].scan()['Items']


def _run(aws, ctx, to: str, monkeypatch, lambda_context) -> tuple[dict, str]:
    """One email to ``to`` through the worker; its answer and its object key."""
    record, key = _record(to)
    put_email(aws, 'new.eml', key=key, raw=mail(to))
    monkeypatch.setattr(handler, '_context', lambda: ctx)
    return handler.lambda_handler({'Records': [record]}, lambda_context), key


def _waits(aws, ctx, to: str, monkeypatch, lambda_context) -> str:
    """Assert one email to ``to`` waits on its queue with nothing written; its object key."""
    before = _rows(aws)
    metrics = MagicMock()
    monkeypatch.setattr(handler, 'metrics', metrics)
    answer, key = _run(aws, ctx, to, monkeypatch, lambda_context)
    assert answer == {'batchItemFailures': [{'itemIdentifier': 'm0'}]}
    ctx.sqs.change_message_visibility.assert_called_once_with(
        QueueUrl=INTAKE_QUEUE, ReceiptHandle='handle-0', VisibilityTimeout=handler.FREEZE_RETRY_SECONDS)
    assert key in [o['Key'] for o in aws['s3'].list_objects_v2(Bucket=BUCKET)['Contents']]  # kept in inbound/
    assert queued(aws) == []
    assert _rows(aws) == before  # no dedupe row and no counter, the deployment's "deferred" included
    metrics.add_metric.assert_any_call(name='EmailDeferredFrozen', unit='Count', value=1)
    return key


@pytest.mark.parametrize('mark', [None, DEFAULT, 'not-a-workspace'], ids=['no-mark', 'marked', 'malformed-mark'])
def test_while_the_freeze_stands_an_alias_email_waits_and_nothing_is_written(aws, frozen, monkeypatch, lambda_context,
                                                                           mark):
    if mark is not None:
        frozen.workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: mark})
    _waits(aws, frozen, f'feedback@{DOMAIN}', monkeypatch, lambda_context)


def test_while_the_freeze_stands_a_workspaces_own_email_waits_too(aws, frozen, monkeypatch, lambda_context):
    _waits(aws, frozen, f'acme@{DOMAIN}', monkeypatch, lambda_context)


def _released(aws, frozen, monkeypatch, lambda_context) -> list[dict]:
    """One alias email waits while frozen; then the freeze row goes (the close, or a rollback) and its message comes
    back: assert it is decided this time; the processing queue's messages."""
    _waits(aws, frozen, f'feedback@{DOMAIN}', monkeypatch, lambda_context)
    frozen.workspaces.delete_item(Key=FREEZE_KEY)
    answer, _key = _run(aws, frozen, f'feedback@{DOMAIN}', monkeypatch, lambda_context)
    assert answer == {'batchItemFailures': []}
    return queued(aws)


def test_once_the_close_lifts_the_freeze_the_waiting_email_is_decided_for_default_once(aws, frozen, monkeypatch,
                                                                                      lambda_context):
    frozen.workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})  # the close: the mark stays
    messages = _released(aws, frozen, monkeypatch, lambda_context)
    assert [(m.get('workspace_id'), m['source_channel']) for m in messages] == [(DEFAULT, 'feedback')]


def test_once_a_rollback_lifts_the_freeze_with_no_mark_the_waiting_email_is_the_deployments(aws, frozen, monkeypatch,
                                                                                           lambda_context):
    [message] = _released(aws, frozen, monkeypatch, lambda_context)
    assert ('workspace_id' in message, message['source_channel']) == (False, 'feedback')


def test_a_freeze_row_that_cannot_be_read_fails_the_record_never_read_as_no_freeze(aws, routed_ctx, monkeypatch,
                                                                                lambda_context):
    ctx = replace(routed_ctx, workspaces=FailingRead(routed_ctx.workspaces, FREEZE_KEY))
    logger = MagicMock()
    monkeypatch.setattr(handler, 'logger', logger)
    before = _rows(aws)

    answer, key = _run(aws, ctx, f'feedback@{DOMAIN}', monkeypatch, lambda_context)

    assert answer == {'batchItemFailures': [{'itemIdentifier': 'm0'}]}
    logger.exception.assert_called_once()
    assert key in [o['Key'] for o in aws['s3'].list_objects_v2(Bucket=BUCKET)['Contents']]
    assert (queued(aws), _rows(aws)) == ([], before)


def test_the_freeze_retry_outlasts_the_longest_freeze_within_the_queues_receives():
    """A freeze lasts at most its run's steps outside the hold and the hold's cap (shared/migration_freeze.py); each
    retry is one receive, and the email still needs ``LEFT_AFTER_THE_FREEZE`` of them, all within the intake queue's
    ``maxReceiveCount`` (LOCKSTEP: lib/stacks/email-intake.ts). A freeze that outlives it sends the email to the
    alarmed intake DLQ, redriven once the row is gone."""
    [receives] = re.findall(r'export const INTAKE_MAX_RECEIVE_COUNT = (\d+);', EMAIL_INTAKE_STACK.read_text())
    # A freeze that starts just before a receive is seen at its start and once per retry to its end, both ends
    # counted: floor(T / retry) + 1 receives.
    retries = (OUTSIDE_THE_HOLD_SECONDS + HOLD_CAP_SECONDS) // handler.FREEZE_RETRY_SECONDS + 1
    assert retries + LEFT_AFTER_THE_FREEZE <= int(receives)
    assert handler.FREEZE_RETRY_SECONDS <= handler.MAX_VISIBILITY_SECONDS

"""One read of M3's freeze row per email (7.595.00's landing review, the owner's yes 2026-12-15): the intake reads it
first (``deployment_context``, so a standing freeze decides nothing), and ``route_marked`` takes that answer instead of
reading the row again. Before the move, after it and while frozen, one strongly consistent GetItem of the freeze row
goes per email; the outcome in each state is as before. Its own file, so the freeze deferral tests' accepted entries
keep their digest."""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import replace
from typing import Any

import pytest

from email_intake import handler
from email_intake.test.conftest import BUCKET, DOMAIN, mail, put_email, queued
from email_intake.test.test_freeze_deferral import _Visibility
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.workspace_routing import route_marked

DEFAULT = 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'
INTAKE_QUEUE = 'https://sqs.us-east-1.amazonaws.com/123456789012/test-intake'


class CountedReads:
    """voc-workspaces with each GetItem counted by its key (its pk and sk), every other call passed through."""

    def __init__(self, table: Any) -> None:
        self._table = table
        self.reads: Counter[tuple[str, str]] = Counter()

    def get_item(self, **kwargs: Any) -> dict:
        self.reads[(kwargs['Key']['pk'], kwargs['Key']['sk'])] += 1
        return self._table.get_item(**kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._table, name)


FREEZE = (FREEZE_KEY['pk'], FREEZE_KEY['sk'])


@pytest.fixture
def counted(routed_ctx, monkeypatch) -> Any:
    """Default active; voc-workspaces' reads counted; the handler's intake queue named."""
    routed_ctx.workspaces.put_item(Item={'pk': f'WS#{DEFAULT}', 'sk': 'META', 'slug': 'default', 'status': 'active'})
    monkeypatch.setenv('INTAKE_QUEUE_URL', INTAKE_QUEUE)
    return replace(routed_ctx, workspaces=CountedReads(routed_ctx.workspaces), sqs=_Visibility(routed_ctx.sqs))


def _email(aws, ctx, monkeypatch, lambda_context) -> dict:
    """One alias email through the worker (SES's notification on the intake queue); its answer."""
    receipt = {'action': {'type': 'S3', 'bucketName': BUCKET, 'objectKey': 'inbound/new.eml'},
               'recipients': [f'feedback@{DOMAIN}']}
    record = {'messageId': 'm0', 'receiptHandle': 'handle-0',
              'body': json.dumps({'notificationType': 'Received', 'receipt': receipt})}
    put_email(aws, 'new.eml', key='inbound/new.eml', raw=mail(f'feedback@{DOMAIN}'))
    monkeypatch.setattr(handler, '_context', lambda: ctx)
    return handler.lambda_handler({'Records': [record]}, lambda_context)


def test_before_the_move_one_freeze_read_and_the_email_is_the_deployments(aws, counted, monkeypatch, lambda_context):
    answer = _email(aws, counted, monkeypatch, lambda_context)

    [message] = queued(aws)
    assert (answer, 'workspace_id' in message) == ({'batchItemFailures': []}, False)
    assert counted.workspaces.reads[FREEZE] == 1


def test_after_the_move_one_freeze_read_and_the_email_is_defaults(aws, counted, monkeypatch, lambda_context):
    counted.workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})

    answer = _email(aws, counted, monkeypatch, lambda_context)

    assert (answer, [m.get('workspace_id') for m in queued(aws)]) == ({'batchItemFailures': []}, [DEFAULT])
    assert counted.workspaces.reads[FREEZE] == 1


def test_while_frozen_one_freeze_read_and_the_email_waits(aws, counted, monkeypatch, lambda_context):
    counted.workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})
    counted.workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})

    answer = _email(aws, counted, monkeypatch, lambda_context)

    assert (answer, queued(aws)) == ({'batchItemFailures': [{'itemIdentifier': 'm0'}]}, [])
    assert counted.workspaces.reads[FREEZE] == 1


def test_route_marked_given_the_freeze_answer_reads_no_freeze_row(routed_ctx):
    """The intake's call: the freeze answer it already read is taken as it is."""
    routed_ctx.workspaces.put_item(Item={'pk': f'WS#{DEFAULT}', 'sk': 'META', 'slug': 'default', 'status': 'active'})
    routed_ctx.workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})
    table = CountedReads(routed_ctx.workspaces)

    routed = route_marked(table, frozen=False)

    assert (routed.ws if routed else None, table.reads[FREEZE]) == (DEFAULT, 0)


def test_route_marked_unasked_reads_the_freeze_row_itself(routed_ctx):
    """Every other caller (the webhooks' old address): the row is read as before, and a standing freeze is no move."""
    routed_ctx.workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})
    routed_ctx.workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    table = CountedReads(routed_ctx.workspaces)

    routed = route_marked(table)

    assert (routed, table.reads[FREEZE]) == (None, 1)

"""After the close, email to the deployment's aliases is default's (7.586.00, the route split's slice C3, question 9;
docs/multi-workspace.md (e4) and "Email intake per workspace").

Once M3's cut-over marked the move and writes are open (a mark row naming default, no freeze row;
shared/workspace_routing.py ``route_marked``), the part of an email the deployment would decide (a deployment alias,
a local part no workspace claims) is decided for default instead: default's dedupe rows, caps, counters, source
profile and ``ws/{d}/raw/email_intake/``, queued stamped with default, its channel the alias it was sent to. Default's
own "address on" switch is not asked. An email naming both an alias and default's own address is decided once, for
default, with the alias's channel (default 5). A mark naming no workspace, a default missing or not active, or a read
that fails raises before anything is decided: SQS brings the email back, then the alarmed DLQ keeps it; never decided
for the deployment, never dropped; so does a worker without voc-workspaces, which cannot tell the move, and each
logs one fixed line with the operator's step. While the freeze stands, and with no mark, nothing changes.
"""
from __future__ import annotations

import json
from dataclasses import replace
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from email_intake import handler, intake
from email_intake.test.conftest import BUCKET, DAY, DOMAIN, WS_A, mail, put_email, queued
from email_intake.test.test_workspace_inboxes import _process, raw_copies
from shared import email_intake_settings as inbox
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.workspace_routing import Unroutable, inbox_claim_key

DEFAULT = 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'


@pytest.fixture
def moved(workspaces) -> Any:
    """Default active, the mark naming it, no freeze row: the deployment moved and writes are open. Default has no
    inbox settings row and claims no address (its own switch is never asked for the aliases)."""
    workspaces.put_item(Item={'pk': f'WS#{DEFAULT}', 'sk': 'META', 'slug': 'default', 'status': 'active'})
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})
    return workspaces


def _s3_record(key: str) -> dict:
    """The intake queue's record of an S3 event naming ``key`` (no envelope: routed on its headers)."""
    return {'messageId': 'm0', 'body': json.dumps({'Records': [{'s3': {'bucket': {'name': BUCKET},
                                                                       'object': {'key': key}}}]})}


def _rows(aws) -> tuple[list[dict], list[dict]]:
    return aws['watermarks'].scan()['Items'], aws['aggregates'].scan()['Items']


def _defaults_count(aws, counter: str) -> int:
    """Default's day counter ``counter``."""
    return int(aws['aggregates'].get_item(Key=inbox.workspace_stats_key(DEFAULT, DAY))['Item'][counter])


def _deployments_rows(aws) -> list[str]:
    """Every row in the deployment's own email keys: its dedupe rows, its day's counters."""
    watermarks, _aggregates = _rows(aws)
    old = [row['source'] for row in watermarks if row['source'].startswith('email_intake#')]
    return old + (['stats'] if 'Item' in aws['aggregates'].get_item(Key=inbox.stats_key(DAY)) else [])


@pytest.mark.parametrize('local', ['feedback', 'someone'], ids=['alias', 'unclaimed'])
@pytest.mark.usefixtures('moved')
def test_once_moved_an_alias_email_is_decided_for_default_in_its_own_keys(aws, routed_ctx, local):
    outcome = _process(aws, routed_ctx, mail(f'{local}@{DOMAIN}'))
    assert outcome.status == 'accepted'
    assert [(m.get('workspace_id'), m['source_channel']) for m in queued(aws)] == [(DEFAULT, local)]
    watermarks, _aggregates = _rows(aws)
    assert watermarks
    assert all(row['source'].startswith(f'WS#{DEFAULT}#email_intake#') for row in watermarks)
    assert _defaults_count(aws, 'accepted') == 1
    assert _deployments_rows(aws) == []


@pytest.mark.usefixtures('moved')
def test_once_moved_the_raw_copy_is_under_defaults_prefix_by_its_own_profile(aws, routed_ctx, monkeypatch):
    # (default's own profile allows a copy; the deployment's has none, so its built-in redact would keep none)
    keys = raw_copies(aws, routed_ctx, monkeypatch, DEFAULT, mail(f'feedback@{DOMAIN}'))
    assert len(keys) == 1
    assert keys[0].startswith(f'ws/{DEFAULT}/raw/email_intake/')


@pytest.mark.usefixtures('moved')
def test_once_moved_defaults_caps_apply_not_the_deployments(aws, routed_ctx):
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(DEFAULT), 'daily_cap': 1, 'sender_daily_cap': 20,
                                     'daily_model_calls': 400})
    aws['aggregates'].put_item(Item={**inbox.workspace_stats_key(DEFAULT, DAY), 'received': 1})
    with pytest.raises(intake.DailyCapError) as caught:
        _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}'))
    assert [state.workspace.ws for state in caught.value.states if state.workspace] == [DEFAULT]
    assert queued(aws) == []


@pytest.mark.usefixtures('moved')
def test_once_moved_a_dropped_email_is_counted_on_defaults_counters(aws, routed_ctx):
    # (a guard drops it before any routing: the move is read first, so even this count is default's)
    raw = mail(f'feedback@{DOMAIN}').replace(b'From:', b'Auto-Submitted: auto-replied\nFrom:', 1)
    assert _process(aws, routed_ctx, raw).reason == 'auto_reply'
    assert _defaults_count(aws, 'dropped_auto_reply') == 1
    assert _deployments_rows(aws) == []


@pytest.mark.usefixtures('moved')
def test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters(aws, routed_ctx, monkeypatch):
    key = put_email(aws, 'new.eml')
    monkeypatch.setattr(handler, 'MAX_RAW_BYTES', 10)
    assert handler._handle_record(routed_ctx, _s3_record(key)) is True
    assert _defaults_count(aws, 'dropped_too_large') == 1
    assert _deployments_rows(aws) == []


@pytest.mark.usefixtures('moved')
def test_an_email_to_an_alias_and_defaults_own_address_is_decided_once_for_default(aws, routed_ctx):
    aws['aggregates'].put_item(Item={**inbox_claim_key('default'), 'workspace_id': DEFAULT})
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(DEFAULT), inbox.ADDRESS_ENABLED: True})
    outcome = _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}, default@{DOMAIN}'))
    assert outcome.status == 'accepted'
    # (once, for default, its channel the alias's: default's own address is kept out of it, as any claimed one is)
    assert [(m.get('workspace_id'), m['source_channel']) for m in queued(aws)] == [(DEFAULT, 'feedback')]
    assert _defaults_count(aws, 'accepted') == 1
    # (decided once: no second decision of default's own, which would read as a duplicate on default's counters)
    stats = aws['aggregates'].get_item(Key=inbox.workspace_stats_key(DEFAULT, DAY))['Item']
    assert [name for name in stats if name.startswith('deduped')] == []


@pytest.mark.usefixtures('moved')
def test_once_moved_an_email_without_an_envelope_naming_an_alias_and_defaults_address_is_defaults(aws, routed_ctx):
    """Without an envelope, an email whose headers name a workspace inbox is kept for its envelope (E3); once moved,
    one naming an alias and default's own address is decided for default from its headers (default 5 leaves no
    workspace target to keep it for)."""
    aws['aggregates'].put_item(Item={**inbox_claim_key('default'), 'workspace_id': DEFAULT})
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(DEFAULT), inbox.ADDRESS_ENABLED: True})
    raw = mail(f'feedback@{DOMAIN}, default@{DOMAIN}')
    outcome = intake.process_email(raw, put_email(aws, 'new.eml', raw=raw), routed_ctx)
    assert outcome.status == 'accepted'
    assert [(m.get('workspace_id'), m['source_channel']) for m in queued(aws)] == [(DEFAULT, 'feedback')]


@pytest.mark.usefixtures('moved')
def test_once_moved_an_email_to_defaults_own_address_alone_is_its_own_as_before(aws, routed_ctx):
    aws['aggregates'].put_item(Item={**inbox_claim_key('default'), 'workspace_id': DEFAULT})
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(DEFAULT), inbox.ADDRESS_ENABLED: True})
    _process(aws, routed_ctx, mail(f'default@{DOMAIN}'))
    assert [(m.get('workspace_id'), m['source_channel']) for m in queued(aws)] == [(DEFAULT, 'default')]


@pytest.mark.usefixtures('moved')
def test_once_moved_another_workspaces_address_beside_an_alias_is_still_its_own(aws, routed_ctx):
    _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}, acme@{DOMAIN}'))
    channels = {m.get('workspace_id'): m['source_channel'] for m in queued(aws)}
    assert channels == {DEFAULT: 'feedback', WS_A: 'acme'}


@pytest.mark.parametrize('fault', ['malformed', 'no-workspace', 'deleting', 'missing'])
def test_a_mark_or_default_that_routes_nowhere_raises_and_writes_nothing(aws, routed_ctx, moved, fault):
    if fault == 'malformed':
        moved.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    elif fault == 'no-workspace':
        moved.put_item(Item=dict(MARK_KEY))
    elif fault == 'deleting':
        moved.put_item(Item={'pk': f'WS#{DEFAULT}', 'sk': 'META', 'slug': 'default', 'status': 'deleting'})
    else:
        moved.delete_item(Key={'pk': f'WS#{DEFAULT}', 'sk': 'META'})
    before = _rows(aws)
    with pytest.raises(Unroutable):
        _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}, acme@{DOMAIN}'))
    assert queued(aws) == []
    assert _rows(aws) == before


class _Counted:
    """voc-workspaces behind a recorder of each GetItem's key."""

    def __init__(self, table: Any) -> None:
        self._table = table
        self.keys: list[dict[str, str]] = []

    def get_item(self, **kwargs: Any) -> dict:
        self.keys.append(kwargs['Key'])
        return self._table.get_item(**kwargs)


@pytest.mark.parametrize('state', ['not-moved', 'frozen', 'moved'])
def test_the_move_is_read_once_per_email(aws, routed_ctx, moved, state):
    """Round 2: the handler reads the move once and ``process_email`` keeps it: one GetItem before any migration (the
    mark), two while frozen (the mark, the freeze row), three once moved (and default's ``META``)."""
    if state == 'not-moved':
        moved.delete_item(Key=MARK_KEY)
    elif state == 'frozen':
        moved.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    counted = _Counted(moved)
    key = put_email(aws, 'new.eml')
    assert handler._handle_record(replace(routed_ctx, workspaces=counted), _s3_record(key)) is True
    default_meta = {'pk': f'WS#{DEFAULT}', 'sk': 'META'}
    assert counted.keys == {'not-moved': [MARK_KEY], 'frozen': [MARK_KEY, FREEZE_KEY],
                            'moved': [MARK_KEY, FREEZE_KEY, default_meta]}[state]


class _FailingMark:
    """voc-workspaces whose mark cannot be read."""

    def __init__(self, table: Any) -> None:
        self._table = table

    def get_item(self, **kwargs: Any) -> dict:
        if kwargs['Key'] == MARK_KEY:
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
        return self._table.get_item(**kwargs)


def _kept_on_the_queue(aws, ctx, lambda_context, monkeypatch) -> MagicMock:
    """Run one S3 event's record through the worker; assert it failed with the email kept and nothing written; the
    worker's logger."""
    key = put_email(aws, 'new.eml')
    monkeypatch.setattr(handler, '_context', lambda: ctx)
    logger = MagicMock()
    monkeypatch.setattr(handler, 'logger', logger)
    before = _rows(aws)
    assert handler.lambda_handler({'Records': [_s3_record(key)]}, lambda_context) == {
        'batchItemFailures': [{'itemIdentifier': 'm0'}]}
    assert key in [o['Key'] for o in aws['s3'].list_objects_v2(Bucket=BUCKET)['Contents']]
    assert queued(aws) == []
    assert _rows(aws) == before
    return logger


def test_a_mark_that_cannot_be_read_fails_the_record_and_keeps_the_email(aws, routed_ctx, moved, lambda_context,
                                                                          monkeypatch):
    logger = _kept_on_the_queue(aws, replace(routed_ctx, workspaces=_FailingMark(moved)), lambda_context, monkeypatch)
    logger.exception.assert_called_once()


@pytest.mark.parametrize('marked', [DEFAULT, 'not-a-workspace'], ids=['default', 'malformed'])
def test_while_the_freeze_stands_an_alias_email_is_the_deployments_as_before(aws, routed_ctx, moved, marked):
    moved.put_item(Item={**MARK_KEY, MIGRATED_TO: marked})
    moved.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}'))
    [message] = queued(aws)
    assert 'workspace_id' not in message
    assert int(aws['aggregates'].get_item(Key=inbox.stats_key(DAY))['Item']['accepted']) == 1


def test_with_no_mark_an_alias_email_is_the_deployments_as_before(aws, routed_ctx, moved):
    moved.delete_item(Key=MARK_KEY)
    _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}'))
    [message] = queued(aws)
    assert 'workspace_id' not in message
    assert message['source_channel'] == 'feedback'


def test_without_voc_workspaces_the_move_cannot_be_told_and_the_email_stays_on_the_queue(aws, ctx, lambda_context,
                                                                                          monkeypatch):
    """7.586.00, round 1: no ``WORKSPACES_TABLE`` fails closed (every deployed stack sets it), never the deployment's."""
    logger = _kept_on_the_queue(aws, replace(ctx, workspaces=None), lambda_context, monkeypatch)
    logger.error.assert_called_once_with(handler.NO_TABLE_LINE)
    assert handler.NO_TABLE_LINE.startswith('Email kept on the queue: WORKSPACES_TABLE is not configured')
    assert handler.NO_TABLE_LINE.endswith('set the table on the function, then redrive the DLQ')
    logger.exception.assert_not_called()


def test_a_mark_that_routes_nowhere_is_logged_with_what_to_do(aws, routed_ctx, moved, lambda_context, monkeypatch):
    """Round 1: one fixed sentence (its cause, where the email is, the operator's step), no address."""
    moved.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    logger = _kept_on_the_queue(aws, routed_ctx, lambda_context, monkeypatch)
    logger.error.assert_called_once_with(handler.UNROUTABLE_LINE)
    assert handler.UNROUTABLE_LINE.startswith(
        "Email kept on the queue: the cut-over's mark names no workspace, or default is not active")
    assert 'held in the intake DLQ' in handler.UNROUTABLE_LINE
    assert handler.UNROUTABLE_LINE.endswith(
        "correct the mark (MIGRATION#mark in voc-workspaces) or default's workspace, then redrive the DLQ")
    assert '@' not in handler.UNROUTABLE_LINE
    logger.exception.assert_not_called()

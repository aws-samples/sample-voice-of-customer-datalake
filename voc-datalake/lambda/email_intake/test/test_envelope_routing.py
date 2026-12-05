"""An email is a workspace's only when SES delivered it to that workspace's address (E3; docs/multi-workspace.md,
"Email intake per workspace").

SES's receipt notification (the rule's S3 action publishes it to the intake topic, which hands it to the intake queue)
names the envelope recipients, ``receipt.recipients``: the addresses the email was delivered to, a Bcc'd one included.
They alone route: a workspace address in the visible To/Cc that the envelope does not name is never that workspace's,
and a Bcc'd one is. A notification without an envelope (an S3 event queued before E3) decides only the deployment's
aliases and unclaimed local parts; a header naming a claimed address there is no one's.
"""
from __future__ import annotations

import json
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest

from email_intake import handler, intake
from email_intake.intake import MAX_WORKSPACES_PER_EMAIL
from email_intake.test.conftest import BUCKET, DOMAIN, WS_A, WS_B, mail, put_email, queued
from shared import email_intake_settings as inbox
from shared.workspace_routing import inbox_claim_key

OUTSIDE: Final = 'someone@customer.example'


def _decide(aws, ctx, raw: bytes, envelope: list[str] | None) -> Any:
    key = put_email(aws, 'new.eml', raw=raw)
    return intake.process_email(raw, key, ctx, envelope=envelope)


def _owners(aws) -> list[str]:
    return sorted(message.get('workspace_id', '') for message in queued(aws))


def _ses_notification(key: str, recipients: list[str], *, bucket: str = BUCKET, kind: str = 'Received',
                      action: str = 'S3') -> str:
    """SES's receipt notification for an S3 action, as the topic delivers it raw to the intake queue."""
    return json.dumps({
        'notificationType': kind,
        'mail': {'messageId': key.rpartition('/')[2], 'destination': [OUTSIDE]},
        'receipt': {'recipients': recipients, 'action': {
            'type': action, 'bucketName': bucket, 'objectKeyPrefix': handler.INBOUND_PREFIX, 'objectKey': key}},
    })


def test_a_bccd_workspace_address_is_that_workspaces(aws, routed_ctx):
    outcome = _decide(aws, routed_ctx, mail(OUTSIDE), [f'acme@{DOMAIN}'])
    assert outcome.status == 'accepted'
    [message] = queued(aws)
    assert (message['workspace_id'], message['source_channel']) == (WS_A, 'acme')


def test_a_visible_workspace_address_the_envelope_does_not_name_is_never_that_workspaces(aws, routed_ctx):
    _decide(aws, routed_ctx, mail(f'acme@{DOMAIN}'), [f'bikes@{DOMAIN}'])
    assert _owners(aws) == [WS_B]


def test_a_visible_workspace_address_beside_an_envelope_of_the_deployment_stays_out_of_the_workspace(aws, routed_ctx):
    _decide(aws, routed_ctx, mail(f'acme@{DOMAIN}'), [f'feedback@{DOMAIN}'])
    assert _owners(aws) == ['']


def test_an_envelope_naming_two_workspaces_decides_the_email_in_each_on_its_own(aws, routed_ctx):
    _decide(aws, routed_ctx, mail(OUTSIDE), [f'acme@{DOMAIN}', f'bikes@{DOMAIN}'])
    assert _owners(aws) == [WS_A, WS_B]
    sources = {item['source'].split('#email_intake#')[0] for item in aws['watermarks'].scan()['Items']}
    assert sources == {f'WS#{WS_A}', f'WS#{WS_B}'}


def test_an_envelope_address_is_matched_without_its_tag_and_case(aws, routed_ctx):
    _decide(aws, routed_ctx, mail(OUTSIDE), [f'ACME+support@{DOMAIN.upper()}'])
    assert _owners(aws) == [WS_A]


def test_an_envelope_recipient_at_another_domain_routes_nowhere_but_the_deployment(aws, routed_ctx):
    _decide(aws, routed_ctx, mail(f'acme@{DOMAIN}'), ['acme@other.example'])
    assert _owners(aws) == ['']


def test_a_bccd_deployment_alias_names_the_deployments_channel(aws, routed_ctx):
    _decide(aws, routed_ctx, mail(OUTSIDE), [f'bugs@{DOMAIN}'])
    [message] = queued(aws)
    assert 'workspace_id' not in message
    assert message['source_channel'] == 'bugs'


def test_without_an_envelope_an_email_naming_a_workspace_inbox_is_kept_undecided(aws, routed_ctx):
    outcome = _decide(aws, routed_ctx, mail(f'acme@{DOMAIN}, feedback@{DOMAIN}'), None)
    assert (outcome.status, outcome.reason) == ('kept', 'no_envelope')
    assert queued(aws) == []
    assert aws['watermarks'].scan()['Items'] == []


def test_without_an_envelope_the_deployments_aliases_are_decided_as_before(aws, routed_ctx):
    _decide(aws, routed_ctx, mail(f'someone@{DOMAIN}, feedback@{DOMAIN}'), None)
    [message] = queued(aws)
    assert 'workspace_id' not in message
    assert message['source_channel'] == 'feedback'


def test_a_paused_workspaces_address_is_never_the_deployments_channel(aws, routed_ctx):
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(WS_A), inbox.ADDRESS_ENABLED: False})
    _decide(aws, routed_ctx, mail(OUTSIDE), [f'acme@{DOMAIN}', f'someone@{DOMAIN}'])
    [message] = queued(aws)
    assert 'workspace_id' not in message
    assert message['source_channel'] == 'someone'


def test_the_first_five_workspaces_in_the_envelopes_order_are_decided(aws, routed_ctx, workspaces):
    spaces = [(f'team{n}', f'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7E{n}') for n in range(MAX_WORKSPACES_PER_EMAIL + 2)]
    for local, ws in spaces:
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'slug': local, 'status': 'active'})
        aws['aggregates'].put_item(Item={**inbox_claim_key(local), 'workspace_id': ws})
        aws['aggregates'].put_item(Item={**inbox.workspace_config_key(ws), inbox.ADDRESS_ENABLED: True})
    envelope = [f'{local}@{DOMAIN}' for local, _ws in reversed(spaces)]
    _decide(aws, routed_ctx, mail(OUTSIDE), envelope)
    assert _owners(aws) == sorted(ws for _local, ws in list(reversed(spaces))[:MAX_WORKSPACES_PER_EMAIL])


def test_an_empty_envelope_is_delivered_nowhere_at_the_domain(aws, routed_ctx):
    body = json.loads(_ses_notification('inbound/abc', []))
    assert handler.notified_emails(json.dumps(body)) == [(BUCKET, 'inbound/abc', ())]
    body['receipt']['recipients'] = [7]
    assert handler.notified_emails(json.dumps(body)) == [(BUCKET, 'inbound/abc', ())]
    outcome = _decide(aws, routed_ctx, mail(f'acme@{DOMAIN}'), [])
    assert (outcome.status, _owners(aws)) == ('accepted', [''])


def test_an_ses_notification_names_its_object_and_its_envelope():
    body = _ses_notification('inbound/abc123', [f'acme@{DOMAIN}', f'feedback@{DOMAIN}'])
    assert handler.notified_emails(body) == [(BUCKET, 'inbound/abc123', (f'acme@{DOMAIN}', f'feedback@{DOMAIN}'))]


def test_an_s3_event_names_its_object_without_an_envelope():
    body = json.dumps({'Records': [{'s3': {'bucket': {'name': BUCKET}, 'object': {'key': 'inbound/a%2Bb'}}}]})
    assert handler.notified_emails(body) == [(BUCKET, 'inbound/a+b', None)]


@pytest.mark.parametrize('body', [
    _ses_notification('inbound/abc', [f'acme@{DOMAIN}'], kind='AMAZON_SES_SETUP_NOTIFICATION'),
    _ses_notification('inbound/abc', [f'acme@{DOMAIN}'], action='Lambda'),
    _ses_notification('inbound-raw/abc', [f'acme@{DOMAIN}']),
    _ses_notification('inbound/AMAZON_SES_SETUP_NOTIFICATION', [f'acme@{DOMAIN}']),
    json.dumps({'notificationType': 'Received', 'receipt': 'not an object'}),
    'not json',
], ids=['setup', 'another-action', 'another-prefix', 'setup-object', 'malformed', 'not-json'])
def test_any_other_notification_names_no_email(body):
    assert handler.notified_emails(body) == []


def test_an_envelope_that_is_not_a_list_of_addresses_is_no_envelope():
    body = json.loads(_ses_notification('inbound/abc', []))
    body['receipt']['recipients'] = f'acme@{DOMAIN}'
    assert handler.notified_emails(json.dumps(body)) == [(BUCKET, 'inbound/abc', None)]
    body['receipt']['recipients'] = [f'acme@{DOMAIN}', 7]
    assert handler.notified_emails(json.dumps(body)) == [(BUCKET, 'inbound/abc', (f'acme@{DOMAIN}',))]


def test_the_worker_routes_an_ses_notification_on_its_envelope(aws, routed_ctx, lambda_context):
    key = put_email(aws, 'new.eml', key='inbound/abc123', raw=mail(f'bikes@{DOMAIN}'))
    event = {'Records': [{'messageId': 'm0', 'receiptHandle': 'r0',
                          'body': _ses_notification(key, [f'acme@{DOMAIN}'])}]}
    with patch.object(handler, '_context', return_value=routed_ctx):
        assert handler.lambda_handler(event, lambda_context) == {'batchItemFailures': []}
    assert _owners(aws) == [WS_A]


def test_the_worker_ignores_an_ses_notification_for_another_bucket(aws, routed_ctx, lambda_context):
    key = put_email(aws, 'new.eml', key='inbound/abc123', raw=mail(OUTSIDE))
    event = {'Records': [{'messageId': 'm0', 'body': _ses_notification(key, [f'acme@{DOMAIN}'], bucket='elsewhere')}]}
    with patch.object(handler, '_context', return_value=routed_ctx):
        assert handler.lambda_handler(event, lambda_context) == {'batchItemFailures': []}
    assert queued(aws) == []


def _s3_event(key: str) -> dict:
    return {'messageId': 'm1', 'receiptHandle': 'r1',
            'body': json.dumps({'Records': [{'s3': {'bucket': {'name': BUCKET}, 'object': {'key': key}}}]})}


def test_the_worker_leaves_a_kept_email_in_inbound_and_its_message_comes_back(aws, routed_ctx, lambda_context,
                                                                              monkeypatch):
    monkeypatch.setenv('INTAKE_QUEUE_URL', 'https://sqs.example/intake')
    routed_ctx.sqs = MagicMock(wraps=routed_ctx.sqs)
    routed_ctx.sqs.change_message_visibility = MagicMock()
    key = put_email(aws, 'new.eml', key='inbound/abc123', raw=mail(f'acme@{DOMAIN}'))
    with patch.object(handler, '_context', return_value=routed_ctx):
        failed = handler.lambda_handler({'Records': [_s3_event(key)]}, lambda_context)
        assert failed == {'batchItemFailures': [{'itemIdentifier': 'm1'}]}
        assert key in [o['Key'] for o in aws['s3'].list_objects_v2(Bucket=BUCKET)['Contents']]
        routed_ctx.sqs.change_message_visibility.assert_called_once_with(
            QueueUrl='https://sqs.example/intake', ReceiptHandle='r1', VisibilityTimeout=handler.KEPT_RETRY_SECONDS)
        # (the cut-over's overlap: its SES notification decides it on its envelope; the kept message's retry is done)
        ses = {'Records': [{'messageId': 'm0', 'receiptHandle': 'r0', 'body': _ses_notification(key, [f'acme@{DOMAIN}'])}]}
        assert handler.lambda_handler(ses, lambda_context) == {'batchItemFailures': []}
        assert handler.lambda_handler({'Records': [_s3_event(key)]}, lambda_context) == {'batchItemFailures': []}
    assert _owners(aws) == [WS_A]


def test_an_email_queued_both_ways_in_the_cut_over_is_decided_once(aws, routed_ctx, lambda_context):
    key = put_email(aws, 'new.eml', key='inbound/abc123', raw=mail(f'feedback@{DOMAIN}'))
    ses = {'messageId': 'm0', 'receiptHandle': 'r0', 'body': _ses_notification(key, [f'feedback@{DOMAIN}'])}
    with patch.object(handler, '_context', return_value=routed_ctx):
        for record in (_s3_event(key), ses):
            assert handler.lambda_handler({'Records': [record]}, lambda_context) == {'batchItemFailures': []}
    assert _owners(aws) == ['']

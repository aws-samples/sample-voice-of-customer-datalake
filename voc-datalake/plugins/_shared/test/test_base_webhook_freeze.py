"""M3's freeze on the webhooks (M3-2, 7.551.00; plugins/_shared/base_webhook.py ``handle``).

A verified deployment-wide delivery answers the retryable 503 ``deployment_moving`` with ``Retry-After`` while the
freeze stands, or while it cannot be read, and archives and queues nothing, and so does a delivery routed to the
workspace the cut-over's mark names (or to any workspace while the mark cannot be read); another workspace's
delivery goes on; without the freeze everything is as before.
"""
import json
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from _shared.test.webhook_fixtures import webhook_event, webhook_parsing
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING
from shared.workspace_routing import RoutedWorkspace
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
ITEM = {'id': '1', 'text': 'Review 1', 'created_at': '2025-01-01T00:00:00Z'}
freeze = freeze_fixtures.freeze


def _workspace_webhook():
    from _shared.base_webhook import BaseWebhook

    class WorkspaceWebhook(BaseWebhook):
        def parse_webhook_payload(self, body, headers):
            del body, headers  # the one item, whatever was delivered
            return [dict(ITEM)]

    with patch('_shared.base_webhook._read_credentials', return_value={}):
        return WorkspaceWebhook(RoutedWorkspace(WorkspaceScope(WS)))


def _workspace_event() -> dict:
    return {**webhook_event(body='{}'), 'pathParameters': {'plugin': 'test_source', 'ws': WS}}


@pytest.mark.parametrize('answer', [True, ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem')],
                         ids=['frozen', 'unreadable'])
@pytest.mark.usefixtures('webhook_aws')
def test_a_deployment_wide_delivery_is_refused_and_nothing_is_archived_or_queued(webhook_aws, freeze, answer):
    freeze(answer)
    webhook = webhook_parsing([ITEM])
    with patch('_shared.base_webhook.emit_audit_event') as audit, \
            patch.object(webhook, 'normalize_item', side_effect=AssertionError('archived')):
        result = webhook.handle(webhook_event(body='{}'), None)
    assert result['statusCode'] == 503
    assert result['headers'] == {'Retry-After': '60'}
    # The APIs' own body (shared/deployment_freeze.py `DeploymentMoving.body()`: one builder).
    assert json.loads(result['body']) == MOVING
    webhook_aws.sqs.send_message_batch.assert_not_called()
    audit.assert_called_once_with('webhook.rejected', webhook.source_platform, False,
                                  {'reason': 'deployment_moving', 'ip_address': '1.2.3.4'})


@pytest.mark.parametrize('mark', [None, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'], ids=['no-mark', 'another-marked'])
@pytest.mark.usefixtures('webhook_aws')
def test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked(webhook_aws, freeze, mark):
    reads = freeze(True, mark=mark)
    webhook_aws.sqs.send_message_batch.return_value = {'Successful': [{'Id': '0'}], 'Failed': []}
    webhook = _workspace_webhook()
    with patch('_shared.base_webhook.emit_audit_event', new=MagicMock()), patch('_shared.sqs_utils.metrics'):
        result = webhook.handle(_workspace_event(), None)
    assert (result['statusCode'], json.loads(result['body'])['items_processed']) == (200, 1)
    assert reads.count == 1     # read with the mark, to know whether the delivery's workspace is the marked one


@pytest.mark.parametrize('mark', [WS, ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem')],
                         ids=['marked', 'mark-unreadable'])
@pytest.mark.usefixtures('webhook_aws')
def test_a_delivery_routed_to_the_marked_workspace_is_refused_and_nothing_is_archived_or_queued(webhook_aws, freeze,
                                                                                                mark):
    """The cut-over's mark names the delivery's workspace (or cannot be read): the same 503 as the deployment's."""
    freeze(True, mark=mark)
    webhook = _workspace_webhook()
    with patch('_shared.base_webhook.emit_audit_event') as audit, \
            patch.object(webhook, 'normalize_item', side_effect=AssertionError('archived')):
        result = webhook.handle(_workspace_event(), None)
    assert (result['statusCode'], result['headers'], json.loads(result['body'])) == (503, {'Retry-After': '60'}, MOVING)
    webhook_aws.sqs.send_message_batch.assert_not_called()
    audit.assert_called_once_with('webhook.rejected', webhook.source_platform, False,
                                  {'reason': 'deployment_moving', 'ip_address': '1.2.3.4'})


@pytest.mark.usefixtures('webhook_aws')
def test_without_the_freeze_a_deployment_wide_delivery_is_as_before(webhook_aws, freeze):
    freeze(False)
    webhook_aws.sqs.send_message_batch.return_value = {'Successful': [{'Id': '0'}], 'Failed': []}
    webhook = webhook_parsing([ITEM])
    with patch('_shared.base_webhook.emit_audit_event', new=MagicMock()), patch('_shared.sqs_utils.metrics'):
        result = webhook.handle(webhook_event(body='{}'), None)
    assert result['statusCode'] == 200
    assert webhook_aws.sqs.send_message_batch.call_count == 1


@pytest.mark.usefixtures('webhook_aws')
def test_a_refused_delivery_is_still_the_bad_signatures_401_before_any_freeze_read(freeze):
    """A delivery that routes nowhere is answered as a bad signature first: the freeze says nothing to the sender."""
    from _shared.base_webhook import BaseWebhook

    class Refused(BaseWebhook):
        def parse_webhook_payload(self, body, headers):
            del body, headers  # never reached: the delivery is refused first
            return []

    reads = freeze(True)
    result = Refused(refused=True).handle(_workspace_event(), None)
    assert result['statusCode'] == 401
    assert reads.count == 0

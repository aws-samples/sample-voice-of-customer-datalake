"""A webhook without ``WORKSPACES_TABLE`` (7.592.00, docs/multi-workspace.md (e4), the webhooks' precondition of
``run --apply``): it cannot tell M3's freeze or the cut-over's mark, so a delivery on the deployment's address is never
served deployment-wide, before the move or after it. ``_marked_delivery`` routes it nowhere (no table, no mark to
read), and ``handle``'s freeze check (shared/deployment_freeze.py ``refusal``, M3-2) fails closed on the freeze it
cannot read: the retryable 503, nothing archived or queued, logged and counted as ``DeploymentFreezeUnreadable``.

The suite's conftest puts a "not frozen" FreezeCache in place of the real one (plugins/conftest.py); these tests put
the real reads back, so the path they pin is the deployed one."""
import json
from typing import cast
from unittest.mock import MagicMock, patch

import pytest

from _shared.test.webhook_fixtures import webhook_event, webhook_parsing
from shared import deployment_freeze, tables
from shared.test.freeze_fixtures import MOVING

ITEM = {'id': '1', 'text': 'Review 1', 'created_at': '2025-01-01T00:00:00Z'}


@pytest.fixture
def no_workspaces_table(monkeypatch) -> None:
    """No ``WORKSPACES_TABLE`` in the container, and the deployed freeze cache (its reads of voc-workspaces)."""
    monkeypatch.delenv('WORKSPACES_TABLE', raising=False)
    monkeypatch.setattr(tables, '_cache', {})  # no table an earlier test cached
    monkeypatch.setattr(deployment_freeze, 'FREEZE', deployment_freeze.FreezeCache(
        deployment_freeze._read_freeze_row, read_mark=deployment_freeze._read_mark_row,
        read_guard=deployment_freeze._read_guard_row))


@pytest.mark.usefixtures('no_workspaces_table')
def test_without_the_workspaces_table_a_deployment_wide_delivery_is_refused_and_nothing_is_kept(webhook_aws):
    from _shared import base_webhook

    event = webhook_event(body='{}')
    with patch.object(base_webhook, 'logger') as logger:
        assert base_webhook.delivery_workspace(event) == (False, None)  # routed nowhere: handle's check decides
    logger.warning.assert_called_once_with(base_webhook.NO_TABLE_REFUSED)  # the operator is told the cause
    webhook = webhook_parsing([ITEM])
    with patch('_shared.base_webhook.emit_audit_event') as audit, \
            patch.object(webhook, 'normalize_item', side_effect=AssertionError('archived')), \
            patch('shared.logging.metrics') as metrics:
        result = webhook.handle(event, None)

    assert (result['statusCode'], result['headers']) == (503, {'Retry-After': '60'})
    assert json.loads(result['body']) == MOVING
    webhook_aws.sqs.send_message_batch.assert_not_called()
    assert cast(MagicMock, webhook._s3).mock_calls == []  # no raw archive (the fixture's S3 double)
    audit.assert_called_once_with('webhook.rejected', webhook.source_platform, False,
                                  {'reason': 'deployment_moving', 'ip_address': '1.2.3.4'})
    metrics.add_metric.assert_any_call(name='DeploymentFreezeUnreadable', unit='Count', value=1)


@pytest.mark.usefixtures('no_workspaces_table')
def test_without_the_workspaces_table_every_delivery_is_refused_again(webhook_aws):
    """A failed read is not kept (shared/deployment_freeze.py): each delivery reads again and is refused again, and
    none slips through."""
    webhook = webhook_parsing([ITEM])
    with patch('_shared.base_webhook.emit_audit_event', new=MagicMock()):
        codes = [webhook.handle(webhook_event(body='{}'), None)['statusCode'] for _ in range(3)]

    assert codes == [503, 503, 503]
    webhook_aws.sqs.send_message_batch.assert_not_called()

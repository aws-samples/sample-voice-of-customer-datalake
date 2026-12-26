"""A person's brief preferences in a workspace (8.00.00, 3h-S10, shared/briefing_subscription.py): their own rows of
the workspace's brief partition, the mailed link naming the workspace, and the one SNS subscription of their address
removed with the last scope that mails it."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from shared import briefing_prefs as prefs
from shared import briefing_store as store
from shared import briefing_subscription as subscription
from shared.project_access import Caller
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01M9ARCS2EFQAKPB5HH2WG2Q6T')
NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
ANA = Caller(subject='sub-ana', username='ana')


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setenv('ALLOWED_ORIGIN', 'https://voc.example.com')
    with mock_aws():
        yield create_pk_sk_table('aggregates', boto3.resource('dynamodb', region_name='us-east-1'))


def test_subscribing_in_a_workspace_writes_only_its_rows_and_links_to_it(table):
    view = subscription.put_preferences(table, ANA, {'enabled': True, 'hour': 7}, NOW, workspace=A,
                                        site_path='/workspace/example-air')
    assert (view['enabled'], view['hour']) == (True, 7)
    row = table.get_item(Key=store.subscriber_key('sub-ana', workspace=A))['Item']
    assert row['site_url'] == 'https://voc.example.com/workspace/example-air'
    assert 'Item' in table.get_item(Key=prefs.preferences_key('sub-ana', workspace=A))
    assert 'Item' not in table.get_item(Key=store.subscriber_key('sub-ana', workspace=None))
    assert 'Item' not in table.get_item(Key=prefs.preferences_key('sub-ana', workspace=None))


def test_the_deployments_preferences_are_not_the_workspaces(table):
    subscription.put_preferences(table, ANA, {'hour': 6}, NOW, workspace=None)
    assert subscription.get_preferences(table, 'sub-ana', workspace=A)['hour'] == prefs.DEFAULT_HOUR
    assert subscription.get_preferences(table, 'sub-ana', workspace=None)['hour'] == 6


def test_turning_email_off_in_the_only_scope_that_mails_unsubscribes(table):
    """8.00.00 (shared/briefing_mail.py): the address's one subscription is removed with the last scope that mails
    it; one that still mails another scope keeps it (test_briefing_mail_scopes.py)."""
    table.put_item(Item={**prefs.preferences_key('sub-ana', workspace=A), 'enabled': True, 'email': True,
                         'subscription_arn': 'arn:aws:sns:us-east-1:1:voc-briefing:s', 'email_status': 'confirmed'})
    with patch.object(subscription, 'unsubscribe') as unsubscribe:
        view = subscription.put_preferences(table, ANA, {'email': False}, NOW, workspace=A)
    unsubscribe.assert_called_once_with('arn:aws:sns:us-east-1:1:voc-briefing:s')
    assert view['email_status'] == prefs.EMAIL_OFF


def test_turning_email_off_outside_a_workspace_unsubscribes_as_before(table):
    table.put_item(Item={**prefs.preferences_key('sub-ana', workspace=None), 'enabled': True, 'email': True,
                         'subscription_arn': 'arn:aws:sns:us-east-1:1:voc-briefing:s', 'email_status': 'confirmed'})
    with patch.object(subscription, 'unsubscribe') as unsubscribe:
        subscription.put_preferences(table, ANA, {'email': False}, NOW, workspace=None)
    unsubscribe.assert_called_once_with('arn:aws:sns:us-east-1:1:voc-briefing:s')

"""A person's brief preferences in a workspace (8.00.00, 3h-S10, shared/briefing_subscription.py): their own rows of
the workspace's brief partition, the mailed link naming the workspace, and the one SNS subscription of their address
removed with the last scope that mails it."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

import pytest

from shared import briefing_prefs as prefs
from shared import briefing_store as store
from shared import briefing_subscription as subscription
from shared.project_access import Caller
from shared.test.moto_tables import moto_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01M9ARCS2EFQAKPB5HH2WG2Q6T')
NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
ANA = Caller(subject='sub-ana', username='ana')


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setenv('ALLOWED_ORIGIN', 'https://voc.example.com')
    yield from moto_pk_sk_table('aggregates')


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


def test_a_save_that_loses_its_race_never_unsubscribes_first(table):
    """review 8.00.00 settings-models-02: turning email off in the last scope unsubscribed BEFORE its conditional save;
    when another tab's save won meanwhile (another scope joining the same subscription), the retry could not undo
    it, and the winner's row named a deleted subscription. Now the unsubscribe follows the save that says so."""
    table.put_item(Item={**prefs.preferences_key('sub-ana', workspace=A), 'enabled': True, 'email': True,
                         'subscription_arn': 'arn:aws:sns:us-east-1:1:voc-briefing:s', 'email_status': 'confirmed'})
    calls: list[str] = []
    real_save = subscription.mail.save

    def save(*args, **kwargs):
        calls.append('save')
        return False if calls.count('save') == 1 else real_save(*args, **kwargs)

    with patch.object(subscription, 'unsubscribe', side_effect=lambda _arn: calls.append('unsubscribe')), \
            patch.object(subscription.mail, 'save', side_effect=save):
        subscription.put_preferences(table, ANA, {'email': False}, NOW, workspace=A)
    assert calls == ['save', 'save', 'unsubscribe']

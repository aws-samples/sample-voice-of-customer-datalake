"""Each scope's brief email is its own choice on the person's one subscription (8.00.00, shared/briefing_mail.py).

SNS keeps one subscription per address and topic, so the subscription's filter policy lists the scopes that mail the
person: turning email on in a workspace adds it, turning it off removes it, the last one off removes the subscription,
and the deployment's off no longer takes a workspace's mail with it. On moto's SNS and DynamoDB."""
from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from shared import briefing_mail as mail
from shared import briefing_prefs as prefs
from shared import briefing_subscription as subscription
from shared.deployment_freeze import FreezeState
from shared.project_access import Caller
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01M9ARCS2EFQAKPB5HH2WG2Q6T')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
ANA = Caller(subject='sub-ana', username='ana')
ON = {'enabled': True, 'email': True}
OFF = {'email': False}


@dataclass
class World:
    table: Any
    sns: Any
    topic: str
    inactive: set[str]
    state: list[FreezeState | None]

    def subscriptions(self) -> list[dict[str, Any]]:
        return self.sns.list_subscriptions_by_topic(TopicArn=self.topic)['Subscriptions']

    def scopes(self) -> list[str]:
        """The one subscription's filter's scopes."""
        (only,) = self.subscriptions()
        policy = self.sns.get_subscription_attributes(SubscriptionArn=only['SubscriptionArn'])['Attributes']
        return json.loads(policy['FilterPolicy'])['scope']

    def person(self) -> mail.Mail:
        found = mail.read(self.table, 'sub-ana')
        assert found is not None
        return found

    def put(self, changes: dict[str, Any], workspace: WorkspaceScope | None) -> dict[str, Any]:
        return subscription.put_preferences(self.table, ANA, changes, NOW, workspace=workspace)


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> Iterator[World]:
    with mock_aws():
        sns = boto3.client('sns', region_name='us-east-1')
        topic = sns.create_topic(Name='voc-briefing')['TopicArn']
        monkeypatch.setenv('BRIEFING_TOPIC_ARN', topic)
        monkeypatch.setattr(subscription, '_clients', {'sns': sns})
        inactive: set[str] = set()
        state: list[FreezeState | None] = [FreezeState(frozen=False)]
        with patch.object(subscription, 'verified_email', return_value='ana@example.com'), \
                patch.object(subscription, '_is_active', side_effect=lambda ws: ws not in inactive), \
                patch.object(subscription.deployment_freeze, 'move_state', side_effect=lambda: state[0]), \
                patch.object(subscription.deployment_freeze, 'read_may_write', return_value=True):
            yield World(create_pk_sk_table('aggregates', boto3.resource('dynamodb', region_name='us-east-1')),
                        sns, topic, inactive, state)


def test_two_workspaces_share_one_subscription_whose_filter_lists_both(world: World) -> None:
    world.put(ON, A)
    world.put(ON, B)
    assert (len(world.subscriptions()), world.scopes()) == (1, sorted([A.ws, B.ws]))


def test_one_workspace_off_narrows_the_filter_and_the_last_off_unsubscribes(world: World) -> None:
    world.put(ON, A)
    world.put(ON, B)
    assert world.put(OFF, A)['email_status'] == prefs.EMAIL_OFF
    assert world.scopes() == [B.ws]
    world.put(OFF, B)
    assert (world.subscriptions(), world.person().arn, world.person().scopes) == ([], None, frozenset())


def test_the_deployments_email_off_leaves_a_workspaces_mail(world: World) -> None:
    world.put(ON, None)
    world.put(ON, A)
    world.put(OFF, None)
    assert world.scopes() == [A.ws]


def test_a_second_scope_joins_the_confirmed_subscription_as_confirmed(world: World) -> None:
    world.put(ON, A)
    with patch.object(subscription, 'confirmation_status', return_value=prefs.EMAIL_CONFIRMED):
        assert world.put(ON, B)['email_status'] == prefs.EMAIL_CONFIRMED


def test_a_subscription_made_before_8_is_adopted_with_the_deployments_scope(world: World) -> None:
    legacy = world.sns.subscribe(TopicArn=world.topic, Protocol='email', Endpoint='ana@example.com',
                                 Attributes={'FilterPolicy': json.dumps({'sub': ['sub-ana']})},
                                 ReturnSubscriptionArn=True)['SubscriptionArn']
    world.table.put_item(Item={**prefs.preferences_key('sub-ana', workspace=None), **ON, 'subscription_arn': legacy,
                               'endpoint_hash': subscription.endpoint_hash('ana@example.com'),
                               'email_status': 'confirmed'})
    world.put(ON, A)
    assert (world.subscriptions()[0]['SubscriptionArn'], world.scopes()) == (legacy, sorted(['deployment', A.ws]))


def test_after_the_move_defaults_own_off_also_lets_go_of_the_deployments_scope(world: World) -> None:
    world.put(ON, None)
    world.state[0] = FreezeState(frozen=False, marked=A.ws, moved=True)
    world.table.put_item(Item={**prefs.preferences_key('sub-ana', workspace=A), **ON,
                               'subscription_arn': world.person().arn, 'email_status': 'confirmed'})
    world.put(OFF, A)
    assert world.subscriptions() == []


def test_a_workspace_no_longer_active_is_pruned_from_the_filter(world: World) -> None:
    world.put(ON, A)
    world.put(ON, B)
    world.inactive.add(B.ws)
    world.put(ON, None)
    assert world.scopes() == sorted(['deployment', A.ws])


def test_a_changed_address_moves_every_scope_to_the_new_one(world: World) -> None:
    world.put(ON, A)
    world.put(ON, B)
    with patch.object(subscription, 'verified_email', return_value='ana@new.example.com'):
        world.put(ON, A)
    (only,) = world.subscriptions()
    assert (only['Endpoint'], world.scopes()) == ('ana@new.example.com', sorted([A.ws, B.ws]))


def test_a_save_that_lost_a_race_reads_again_and_keeps_both_scopes(world: World) -> None:
    world.put(ON, A)
    real_save = mail.save
    raced: list[bool] = []

    def save_once_late(table: Any, sub: str, before: mail.Mail, after: mail.Mail, now_iso: str) -> bool:
        if not raced:  # another save lands B first
            raced.append(True)
            assert real_save(table, sub, before, before.joined(B.ws), now_iso)
            return False
        return real_save(table, sub, before, after, now_iso)

    with patch.object(mail, 'save', side_effect=save_once_late):
        world.put(ON, None)
    assert set(world.person().scopes) == {A.ws, B.ws, 'deployment'}


def test_a_filter_sns_refuses_now_is_kept_stale_and_applied_on_a_later_read(world: World) -> None:
    world.put(ON, A)
    with patch.object(subscription, 'apply_filter', return_value=subscription.FILTER_STALE):
        world.put(ON, B)
    assert (world.person().filter_stale, world.scopes()) == (True, [A.ws])
    subscription.get_preferences(world.table, 'sub-ana', workspace=B)
    assert (world.person().filter_stale, world.scopes()) == (False, sorted([A.ws, B.ws]))


@pytest.mark.parametrize(('workspace', 'state', 'expected'), [
    (None, FreezeState(frozen=False), ['deployment']),
    (A, FreezeState(frozen=False), [A.ws]),
    (A, FreezeState(frozen=False, marked=A.ws, moved=True), [A.ws, 'deployment']),
    (B, FreezeState(frozen=False, marked=A.ws, moved=True), [B.ws]),
    (A, None, [A.ws, 'deployment']),
    (A, FreezeState(frozen=False, moved=None), [A.ws, 'deployment']),
])
def test_a_message_names_its_scope_and_defaults_copy(workspace: WorkspaceScope | None, state: FreezeState | None,
                                                    expected: list[str]) -> None:
    assert mail.message_scopes(workspace, state) == expected

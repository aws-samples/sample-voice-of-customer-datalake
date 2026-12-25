"""A workspace's morning brief (8.00.00, 3h-S10): built from that workspace's own rows, stored in its own partition
(``WS#{ws}#BRIEF``), only for a member, and dispatched per workspace; the deployment's brief is unchanged."""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta
from typing import Any
from unittest.mock import MagicMock

import boto3
import pytest
from boto3.dynamodb.conditions import Key

from briefing import build, handler, writer
from briefing.dispatch import dispatch
from briefing.test.conftest import CATEGORIES, NOW, _create
from briefing.todos import Reader
from shared import briefing_prefs as prefs
from shared import briefing_store as store
from shared.briefing_requests import build_message
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope

WS_A = 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'
WS_B = 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6V'
A, B = WorkspaceScope(WS_A), WorkspaceScope(WS_B)
DAY = NOW.strftime('%Y-%m-%d')
ANA = Reader(sub='sub-ana', username='ana', name='Ana', is_admin=False)


def _request(workspace: WorkspaceScope | None) -> build.BuildRequest:
    return build.BuildRequest(sub='sub-ana', username='ana', reason='refresh', workspace=workspace)


@pytest.fixture
def tables(world) -> build.Tables:
    """The brief world with voc-workspaces: A and B active, Ana a member of A only."""
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    workspaces = _create(resource, 'test-workspaces', {})
    for ws in (WS_A, WS_B):
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': 'active', 'name': ws, 'slug': ws})
    workspaces.put_item(Item={'pk': f'WS#{WS_A}', 'sk': 'MEMBER#sub-ana', 'role': 'editor'})
    return replace(world.tables, workspaces=workspaces)


@pytest.fixture
def org_cards(monkeypatch) -> list[Any]:
    """What each org layer's model call is given (the providers' cards), and model answers with no words."""
    seen: list[Any] = []

    def write_org(cards, _grounding, _day):
        seen.append(list(cards))
        return writer.Words(cards=list(cards), extra=[], headline='', summary='', model_calls=1)

    monkeypatch.setattr(build, 'write_org', write_org)
    monkeypatch.setattr(writer, 'converse', MagicMock(return_value=json.dumps(
        {'headline': 'Morning', 'summary': '', 'cards': []})))
    monkeypatch.setattr(build, 'lookup_reader', lambda *_: ANA)
    monkeypatch.setattr('shared.grounding._recall', lambda *_, **__: [])
    return seen


def _counts(tables: build.Tables, prefix: str, per_day: int) -> None:
    for days_ago in range(7):
        day = (NOW - timedelta(days=days_ago)).strftime('%Y-%m-%d')
        tables.aggregates.put_item(Item={'pk': f'{prefix}METRIC#daily_category#shipping', 'sk': day,
                                         'count': per_day})


def _whats_new(cards: list[Any]) -> int:
    [card] = [c for c in cards if c.kind == 'whats_new']
    return int(card.facts['current'])


def _partition(tables: build.Tables, pk: str) -> list[dict]:
    return tables.aggregates.query(KeyConditionExpression=Key('pk').eq(pk))['Items']


class TestBuildInAWorkspace:
    def test_the_brief_counts_the_workspaces_own_reviews_and_lands_in_its_own_partition(self, tables, org_cards):
        tables.aggregates.put_item(Item={**settings_key(WS_A, 'categories'), 'categories': CATEGORIES})
        _counts(tables, '', 3)
        _counts(tables, f'WS#{WS_A}#', 9)
        _counts(tables, f'WS#{WS_B}#', 50)
        result = build.build_for_user(tables, _request(A), NOW)
        assert result['outcome'] == 'built'
        assert _whats_new(org_cards[0]) == 63
        row = store.latest_brief(tables.aggregates, 'sub-ana', workspace=A)
        assert row is not None
        assert (row['pk'], row['sk'], row['day'], row['status']) == (
            f'WS#{WS_A}#BRIEF', f'USER#sub-ana#{DAY}', DAY, 'ready')
        assert store.latest_brief(tables.aggregates, 'sub-ana', workspace=None) is None
        assert _partition(tables, f'WS#{WS_B}#BRIEF') == []

    def test_the_deployments_brief_still_counts_the_deployments_reviews(self, tables, org_cards):
        tables.aggregates.put_item(Item={'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': CATEGORIES})
        _counts(tables, '', 3)
        _counts(tables, f'WS#{WS_A}#', 9)
        build.build_for_user(tables, _request(None), NOW)
        assert _whats_new(org_cards[0]) == 21
        assert store.latest_brief(tables.aggregates, 'sub-ana', workspace=None) is not None
        assert _partition(tables, f'WS#{WS_A}#BRIEF') == []

    def test_a_person_who_is_no_member_gets_no_brief_of_that_workspace(self, tables, org_cards):
        result = build.build_for_user(tables, _request(B), NOW)
        assert result['outcome'] == 'reader_gone'
        assert org_cards == []
        [row] = _partition(tables, f'WS#{WS_B}#BRIEF')
        assert row['status'] == 'failed'

    @pytest.mark.usefixtures('org_cards')
    def test_the_preferences_read_are_the_workspaces_own(self, tables):
        tables.aggregates.put_item(Item={**prefs.preferences_key('sub-ana', workspace=None), 'language': 'de'})
        tables.aggregates.put_item(Item={**prefs.preferences_key('sub-ana', workspace=A), 'language': 'fr'})
        build.build_for_user(tables, _request(A), NOW)
        row = store.latest_brief(tables.aggregates, 'sub-ana', workspace=A)
        assert row is not None
        assert row['language'] == 'fr'


class TestDispatchPerWorkspace:
    def _subscribe(self, tables: build.Tables, workspace: WorkspaceScope | None, sub: str) -> None:
        tables.aggregates.put_item(Item={**store.subscriber_key(sub, workspace=workspace), 'sub': sub,
                                         'username': sub, 'hour': 8, 'time_zone': 'UTC'})

    def test_a_workspaces_pass_queues_only_its_own_subscribers_naming_it(self, world, tables):
        self._subscribe(tables, A, 'sub-ana')
        self._subscribe(tables, B, 'sub-bea')
        self._subscribe(tables, None, 'sub-dee')
        summary = dispatch(tables.aggregates, world.sqs, world.queue_url, NOW, workspace=A)
        assert summary == {'subscribers': 1, 'queued': 1}
        [message] = world.sqs.receive_message(QueueUrl=world.queue_url).get('Messages', [])
        assert json.loads(message['Body']) == {'kind': 'build', 'sub': 'sub-ana', 'username': 'sub-ana',
                                               'reason': 'scheduled', 'workspace_id': WS_A}
        untouched = tables.aggregates.get_item(Key=store.subscriber_key('sub-bea', workspace=B))['Item']
        assert 'last_day' not in untouched

    def test_the_deployments_pass_reads_only_the_deployments_index(self, world, tables):
        self._subscribe(tables, A, 'sub-ana')
        self._subscribe(tables, None, 'sub-dee')
        assert dispatch(tables.aggregates, world.sqs, world.queue_url, NOW, workspace=None) == {
            'subscribers': 1, 'queued': 1}
        [message] = world.sqs.receive_message(QueueUrl=world.queue_url).get('Messages', [])
        assert 'workspace_id' not in json.loads(message['Body'])


class TestTheQueueMessage:
    def test_a_message_naming_a_workspace_builds_in_it(self):
        request = handler.parse_request(build_message('sub-ana', 'ana', 'refresh', workspace=A))
        assert request is not None
        assert request.workspace == A

    def test_a_message_naming_no_workspace_id_is_dropped_never_built_as_the_deployments(self):
        body = json.dumps({'kind': 'build', 'sub': 'sub-ana', 'username': 'ana', 'reason': 'refresh',
                           'workspace_id': 'not-a-workspace'})
        assert handler.parse_request(body) is None

    def test_the_site_link_comes_from_the_workspaces_own_subscriber_row(self, tables):
        tables.aggregates.put_item(Item={**store.subscriber_key('sub-ana', workspace=A),
                                         'site_url': f'https://voc.example.com/workspace/{WS_A}'})
        tables.aggregates.put_item(Item={**store.subscriber_key('sub-ana', workspace=None),
                                         'site_url': 'https://voc.example.com'})
        assert handler._site_url(tables.aggregates, _request(A)) == f'https://voc.example.com/workspace/{WS_A}'


class TestStoreKeys:
    def test_two_workspaces_and_the_deployment_never_share_a_brief_key(self):
        keys = {json.dumps(store.brief_key('sub-ana', DAY, workspace=w), sort_keys=True) for w in (None, A, B)}
        assert len(keys) == 3

    def test_a_workspaces_latest_brief_never_reads_another_persons(self, tables):
        for sub in ('sub-ana', 'sub-anabel'):
            tables.aggregates.put_item(Item={**store.brief_key(sub, DAY, workspace=A), 'day': DAY,
                                             'status': 'ready', 'headline': sub})
        row = store.latest_brief(tables.aggregates, 'sub-ana', workspace=A)
        assert row is not None
        assert row['headline'] == 'sub-ana'

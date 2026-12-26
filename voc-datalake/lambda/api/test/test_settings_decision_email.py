"""GET/PUT /settings/my-decision-email (G258, shared/agent_decision_mail_routes.py) and its rows
(shared/agent_decision_mail.py), against a moto aggregates table.

The owner's rules held here: opt-in per person, off by default; stored per user and per scope (a workspace's rows are
its own partition, never another's); a person's own choice (never a delegated caller); refused (403) and shown as
unavailable on a deployment without ``-c emailFrom``; once per run per person (a conditional row); at most
``MAX_PER_DAY`` a day per person. The workspace path's isolation through the route is cross_workspace_worlds.py's."""
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws

import settings_handler
from settings_handler import lambda_handler
from shared import agent_decision_mail as mail
from shared.exceptions import AuthorizationError, ValidationError
from shared.ingest_tables import scoped_calls
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import OutOfScopeError, WorkspaceScope

USER = {'sub': 'user-sub', 'cognito:username': 'bob', 'cognito:groups': 'users'}
DELEGATED = {'sub': 'mcp:tok_1', 'voc:acting_subject': 'user-sub', 'cognito:groups': 'users'}
PATH = '/settings/my-decision-email'
WS_A = WorkspaceScope('ws_01HZY5W2X3C4V5B6N7M8K9J0H1')
WS_B = WorkspaceScope('ws_01HZY5W2X3C4V5B6N7M8K9J0H2')
NOW = datetime(2026, 12, 26, 9, 30, tzinfo=UTC)
ON = {mail.ENABLED_ENV: mail.ENABLED_VALUE, 'ALLOWED_ORIGIN': 'https://app.example.invalid'}


@pytest.fixture
def table():
    with mock_aws():
        table = create_pk_sk_table('test-aggregates')
        with patch.object(settings_handler, 'aggregates_table', table):
            yield table


@pytest.fixture
def email_on():
    with patch.dict('os.environ', ON):
        yield


def _call(api_gateway_event, lambda_context, method, body=None, claims=USER):
    return call_route(lambda_handler, api_gateway_event, lambda_context, method=method, path=PATH, body=body,
                      claims=claims)


@pytest.mark.usefixtures('table')
class TestRoutes:
    def test_off_by_default_and_unavailable_without_email_from(self, api_gateway_event, lambda_context):
        with patch.dict('os.environ', {mail.ENABLED_ENV: ''}):
            response, body = _call(api_gateway_event, lambda_context, 'GET')
        assert response['statusCode'] == 200
        assert body == {'available': False, 'enabled': False, 'language': 'en', 'updated_at': None}

    def test_a_put_is_refused_without_email_from_and_writes_nothing(self, api_gateway_event, lambda_context, table):
        with patch.dict('os.environ', {mail.ENABLED_ENV: ''}):
            response, body = _call(api_gateway_event, lambda_context, 'PUT', {'enabled': True})
        assert (response['statusCode'], body['error']) == (403, mail.NOT_AVAILABLE)
        assert table.scan()['Items'] == []

    @pytest.mark.usefixtures('email_on')
    def test_a_person_turns_it_on_for_themselves(self, api_gateway_event, lambda_context, table):
        response, body = _call(api_gateway_event, lambda_context, 'PUT', {'enabled': True, 'language': 'de'})
        assert response['statusCode'] == 200
        assert (body['available'], body['enabled'], body['language']) == (True, True, 'de')
        stored = table.get_item(Key={'pk': 'AGENTMAIL', 'sk': 'USER#user-sub'})['Item']
        assert (stored['sub'], stored['username'], stored['enabled'], stored['language'], stored['site_url']) == (
            'user-sub', 'bob', True, 'de', 'https://app.example.invalid')
        _, read = _call(api_gateway_event, lambda_context, 'GET')
        assert read == body

    @pytest.mark.usefixtures('email_on')
    def test_turning_it_off_keeps_the_row_and_its_language(self, api_gateway_event, lambda_context, table):
        _call(api_gateway_event, lambda_context, 'PUT', {'enabled': True, 'language': 'ja'})
        _, body = _call(api_gateway_event, lambda_context, 'PUT', {'enabled': False})
        assert (body['enabled'], body['language']) == (False, 'ja')
        assert table.get_item(Key={'pk': 'AGENTMAIL', 'sk': 'USER#user-sub'})['Item']['enabled'] is False

    @pytest.mark.usefixtures('email_on')
    @pytest.mark.parametrize('body', [{}, {'enabled': 'yes'}, {'language': 'xx'}, {'enabled': True, 'email': 'a@b.c'}])
    def test_a_bad_body_is_400_and_writes_nothing(self, api_gateway_event, lambda_context, table, body):
        response, _ = _call(api_gateway_event, lambda_context, 'PUT', body)
        assert response['statusCode'] == 400
        assert table.scan()['Items'] == []

    @pytest.mark.usefixtures('email_on')
    def test_a_delegated_caller_can_neither_read_nor_change_it(self, api_gateway_event, lambda_context, table):
        for method, body in (('GET', None), ('PUT', {'enabled': True})):
            response, _ = _call(api_gateway_event, lambda_context, method, body, claims=DELEGATED)
            assert response['statusCode'] == 403
        assert table.scan()['Items'] == []


class TestRows:
    def test_the_scopes_partitions_are_their_own(self):
        assert mail.partition(workspace=None) == 'AGENTMAIL'
        assert mail.partition(workspace=WS_A) == f'WS#{WS_A.ws}#AGENTMAIL'
        assert mail.preference_key('s1', workspace=WS_A)['pk'] != mail.preference_key('s1', workspace=WS_B)['pk']

    @pytest.mark.parametrize(('body', 'changes'), [
        ({'enabled': True}, {'enabled': True}), ({'language': 'pl'}, {'language': 'pl'}),
        ({'enabled': False, 'language': 'en'}, {'enabled': False, 'language': 'en'})])
    def test_valid_changes(self, body, changes):
        assert mail.validate_changes(body) == changes

    @pytest.mark.parametrize('body', [{}, {'enabled': 1}, {'language': 'EN'}, {'other': True}])
    def test_invalid_changes(self, body):
        with pytest.raises(ValidationError):
            mail.validate_changes(body)

    def test_a_workspace_opt_in_is_written_and_read_in_its_own_partition_only(self, table):
        with patch.dict('os.environ', ON):
            mail.put_preference(table, sub='s1', username='ada', changes={'enabled': True}, now=NOW, workspace=WS_A,
                                site_url='https://app.example.invalid/workspace/acme')
        assert [row['sub'] for row in mail.opted_in(table, workspace=WS_A)] == ['s1']
        assert list(mail.opted_in(table, workspace=WS_B)) == []
        assert list(mail.opted_in(table, workspace=None)) == []
        assert mail.get_preference(table, 's1', workspace=WS_B) is None

    def test_a_put_is_refused_where_email_is_off(self, table):
        with patch.dict('os.environ', {mail.ENABLED_ENV: ''}), pytest.raises(AuthorizationError):
            mail.put_preference(table, sub='s1', username='ada', changes={'enabled': True}, now=NOW, workspace=None,
                                site_url='')

    def test_only_rows_that_are_on_and_name_their_own_key_are_candidates(self, table):
        table.put_item(Item={**mail.preference_key('on', workspace=None), 'sub': 'on', 'enabled': True})
        table.put_item(Item={**mail.preference_key('off', workspace=None), 'sub': 'off', 'enabled': False})
        # A row whose key names one person and whose body names another is never a candidate.
        table.put_item(Item={**mail.preference_key('mallory', workspace=None), 'sub': 'on', 'enabled': True})
        table.put_item(Item={**mail.sent_key('run_1', 'on', workspace=None), 'sub': 'on', 'enabled': True})
        assert [row['sk'] for row in mail.opted_in(table, workspace=None)] == ['USER#on']

    def test_a_runs_email_to_a_person_is_claimed_once(self, table):
        assert mail.claim_run(table, 'run_1', 's1', now=NOW, workspace=WS_A) is True
        assert mail.claim_run(table, 'run_1', 's1', now=NOW, workspace=WS_A) is False
        assert mail.claim_run(table, 'run_1', 's2', now=NOW, workspace=WS_A) is True
        assert mail.claim_run(table, 'run_2', 's1', now=NOW, workspace=WS_A) is True
        stored = table.get_item(Key=mail.sent_key('run_1', 's1', workspace=WS_A))['Item']
        assert int(stored['ttl']) == int((NOW + mail.SENT_TTL).timestamp())

    def test_a_person_gets_at_most_max_per_day(self, table):
        allowed = [mail.count_today(table, 's1', now=NOW, workspace=None) for _ in range(mail.MAX_PER_DAY + 2)]
        assert allowed == [True] * mail.MAX_PER_DAY + [False, False]
        # Another person, and the next day, count on their own.
        assert mail.count_today(table, 's2', now=NOW, workspace=None) is True
        assert mail.count_today(table, 's1', now=NOW.replace(day=27), workspace=None) is True

    def test_a_workspace_view_refuses_another_workspaces_key(self, table):
        with pytest.raises(OutOfScopeError):
            scoped_calls(table, WS_A).get_item(Key=mail.preference_key('s1', workspace=WS_B))

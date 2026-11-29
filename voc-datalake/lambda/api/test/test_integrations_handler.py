"""
Tests for integrations_handler.py - /integrations/*, /sources/* endpoints.
Manages API credentials and data source schedules.
"""
import json
from unittest.mock import patch

import pytest
from handler_events_fixtures import call_route
from integrations_fixtures import CLOSED_CIRCUIT

from integrations_handler import lambda_handler
from shared.scraper_limits import MAX_SCRAPERS, MAX_URLS_PER_SCRAPER, MAX_WEBSCRAPER_CONFIGS_BYTES


class TestGetIntegrationStatus:
    """Tests for GET /integrations/status endpoint."""

    @patch('integrations_handler.secretsmanager')
    @pytest.mark.usefixtures("plugin_secret_defaults")
    def test_returns_integration_status_for_all_sources(
        self, mock_secrets, api_gateway_event, lambda_context
    ):
        """Returns configuration status for all integrations.

        The stored value is `webscraper_configs`, the key the webscraper manifest
        declares and CDK actually seeds, set here to something a human would have
        entered. This test previously used `webscraper_api_key` — a key no
        manifest declares and nothing writes — so it asserted a status the
        deployed system could never report.
        """
        # Arrange
        mock_secrets.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'webscraper_configs': '[{"id": "s1", "url": "https://example.test"}]',
            })
        }

        import os
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/integrations/status',
        )

        # Assert
        assert response['statusCode'] == 200
        assert 'webscraper' in body
        assert body['webscraper']['configured'] is True

    @patch('integrations_handler.secretsmanager')
    @pytest.mark.usefixtures("plugin_secret_defaults")
    def test_returns_unconfigured_when_no_credentials(
        self, mock_secrets, api_gateway_event, lambda_context
    ):
        """Returns unconfigured status when no credentials set."""
        # Arrange
        mock_secrets.get_secret_value.return_value = {
            'SecretString': json.dumps({})
        }

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/integrations/status',
        )

        # Assert
        assert response['statusCode'] == 200
        assert body['webscraper']['configured'] is False



class TestGetCredentials:
    """Tests for GET /integrations/<source>/credentials endpoint."""

    @patch('integrations_handler.secretsmanager')
    def test_returns_matching_credentials(
        self, mock_secrets, api_gateway_event, lambda_context
    ):
        """Returns only key-value pairs matching the requested keys."""
        # Arrange
        mock_secrets.get_secret_value.return_value = {
            'SecretString': json.dumps({
                'app_reviews_android_app_name': 'my-app',
                'app_reviews_android_package_name': 'com.example.app',
                'unrelated_key': 'should-not-appear',
            })
        }

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET',
            path='/integrations/app_reviews_android/credentials',
            path_params={'source': 'app_reviews_android'},
            query_params={'keys': 'app_name,package_name'},
        )

        # Assert
        assert response['statusCode'] == 200
        assert body == {'app_name': 'my-app', 'package_name': 'com.example.app'}

    @patch('integrations_handler.secretsmanager')
    def test_returns_empty_object_when_no_saved_credentials(
        self, mock_secrets, api_gateway_event, lambda_context
    ):
        """Returns empty object when source has no saved credentials."""
        # Arrange
        mock_secrets.get_secret_value.return_value = {
            'SecretString': json.dumps({})
        }

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET',
            path='/integrations/app_reviews_ios/credentials',
            path_params={'source': 'app_reviews_ios'},
            query_params={'keys': 'app_id,app_name'},
        )

        # Assert
        assert response['statusCode'] == 200
        assert body == {}





def _put_webscraper_configs(event, context, configs: str):
    """PUT /integrations/webscraper/credentials with one `configs` value."""
    return call_route(lambda_handler, event, context, method='PUT', path='/integrations/webscraper/credentials',
                      path_params={'source': 'webscraper'}, body={'configs': configs})


class TestUpdateCredentials:
    """Tests for PUT /integrations/<source>/credentials endpoint."""

    @pytest.mark.parametrize('configs', [
        '[{"id": "s1", "base_url": "http://169.254.169.254/latest/meta-data"}]',
        '[{"id": "s1", "base_url": "", "urls": ["https://ok.example.com", "http://10.0.0.5/"]}]',
    ])
    @patch('integrations_handler.secretsmanager')
    def test_refuses_webscraper_configs_with_a_blocked_url(
        self, mock_secrets, configs, api_gateway_event, lambda_context,
    ):
        """#27: the scraper list saved here is fetched by the ingestor, so every URL in it is
        judged like POST /scrapers judges it, before anything is written."""
        blocked = {'http://169.254.169.254/latest/meta-data', 'http://10.0.0.5/'}
        with patch('integrations_handler.validate_url',
                   side_effect=lambda url: (url not in blocked, 'private address')):
            response, body = _put_webscraper_configs(api_gateway_event, lambda_context, configs)

        assert response['statusCode'] == 400
        assert 'Scraper URL rejected' in json.dumps(body)
        mock_secrets.put_secret_value.assert_not_called()

    @pytest.mark.parametrize('configs', [
        json.dumps([{'id': f's{i}'} for i in range(MAX_SCRAPERS + 1)]),
        json.dumps([{'id': 's1', 'urls': [f'https://ok.example.com/{i}' for i in range(MAX_URLS_PER_SCRAPER + 1)]}]),
        json.dumps([{'id': 's1', 'note': 'x' * MAX_WEBSCRAPER_CONFIGS_BYTES}]),
    ], ids=['too-many-scrapers', 'too-many-urls', 'too-large'])
    @patch('integrations_handler.secretsmanager')
    def test_refuses_an_oversized_webscraper_configs_value_before_any_url_check(
        self, mock_secrets, configs, api_gateway_event, lambda_context,
    ):
        with patch('integrations_handler.validate_url', return_value=(True, '')) as check:
            response, _body = _put_webscraper_configs(api_gateway_event, lambda_context, configs)

        assert response['statusCode'] == 400
        check.assert_not_called()
        mock_secrets.put_secret_value.assert_not_called()

    @pytest.mark.parametrize('configs', ['not json', '{"id": "s1"}', '["s1"]'])
    @patch('integrations_handler.secretsmanager')
    def test_refuses_webscraper_configs_that_are_not_a_list_of_scrapers(
        self, mock_secrets, configs, api_gateway_event, lambda_context,
    ):
        response, _body = _put_webscraper_configs(api_gateway_event, lambda_context, configs)

        assert response['statusCode'] == 400
        mock_secrets.put_secret_value.assert_not_called()

    @patch('integrations_handler.secretsmanager')
    def test_saves_webscraper_configs_whose_urls_pass_the_policy(
        self, mock_secrets, api_gateway_event, lambda_context,
    ):
        mock_secrets.get_secret_value.return_value = {'SecretString': '{}'}
        configs = '[{"id": "s1", "base_url": "https://reviews.example.com/p/1"}]'
        with patch('integrations_handler.validate_url', return_value=(True, '')) as check:
            response, _body = _put_webscraper_configs(api_gateway_event, lambda_context, configs)

        assert response['statusCode'] == 200
        check.assert_called_once_with('https://reviews.example.com/p/1')
        stored = json.loads(mock_secrets.put_secret_value.call_args.kwargs['SecretString'])
        assert stored['webscraper_configs'] == configs

    @patch('integrations_handler.secretsmanager')
    def test_updates_credentials_successfully(
        self, mock_secrets, api_gateway_event, lambda_context
    ):
        """Updates integration credentials in Secrets Manager."""
        # Arrange
        mock_secrets.get_secret_value.return_value = {
            'SecretString': json.dumps({'existing_key': 'existing_value'})
        }
        mock_secrets.put_secret_value.return_value = {}

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='PUT',
            path='/integrations/webscraper/credentials',
            path_params={'source': 'webscraper'},
            body={
                'webscraper_api_key': 'new_key',
            },
        )

        # Assert
        assert response['statusCode'] == 200
        assert body['success'] is True
        mock_secrets.put_secret_value.assert_called_once()

    @patch('integrations_handler.secretsmanager')
    def test_preserves_existing_credentials(
        self, mock_secrets, api_gateway_event, lambda_context
    ):
        """Preserves existing credentials when updating."""
        # Arrange
        existing_secrets = {'webscraper_api_key': 'existing_key'}
        mock_secrets.get_secret_value.return_value = {
            'SecretString': json.dumps(existing_secrets)
        }
        mock_secrets.put_secret_value.return_value = {}

        event = api_gateway_event(
            method='PUT',
            path='/integrations/webscraper/credentials',
            path_params={'source': 'webscraper'},
            body={'webscraper_configs': '[]'}
        )

        # Act
        lambda_handler(event, lambda_context)

        # Assert
        assert mock_secrets.put_secret_value.called
        call_args = mock_secrets.put_secret_value.call_args
        saved_secrets = json.loads(call_args[1]['SecretString'])
        assert saved_secrets['webscraper_api_key'] == 'existing_key'
        assert saved_secrets['webscraper_webscraper_configs'] == '[]'


class TestWebscraperConfigsReservedNames:
    """A scraper's name is its items' source id (``source_platform_override``), and the whole list saved here is the
    one ``POST /scrapers`` edits: a new scraper, or one renamed, cannot take the id of a whole-file folder
    (shared/source_profiles.py ``RESERVED_SOURCE_IDS``), with ``POST /scrapers``'s words; a scraper stored under one
    keeps saving, by its id."""

    REFUSED = 'is reserved for whole-file uploads; choose another name'

    def _put(self, configs, stored, api_gateway_event, lambda_context):
        """PUT the list ``configs`` over a secret holding ``stored`` (a list, or a raw string); (status, body, written)."""
        raw = stored if isinstance(stored, str) else json.dumps(stored)
        with patch('integrations_handler.secretsmanager') as secrets:
            secrets.get_secret_value.return_value = {'SecretString': json.dumps({'webscraper_configs': raw})}
            response, body = _put_webscraper_configs(api_gateway_event, lambda_context, json.dumps(configs))
        written = secrets.put_secret_value.call_args.kwargs['SecretString'] if secrets.put_secret_value.called else None
        return response['statusCode'], body, written

    def test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name(
            self, api_gateway_event, lambda_context):
        status, body, written = self._put([{'id': 's1', 'name': 'csv_upload'}], [], api_gateway_event, lambda_context)
        assert (status, body.get('error'), written) == (400, f'The name "csv_upload" {self.REFUSED}', None)

    def test_a_new_scraper_named_json_upload_is_a_400_that_says_to_choose_another_name(
            self, api_gateway_event, lambda_context):
        status, body, written = self._put([{'id': 's1', 'name': 'json_upload'}], [], api_gateway_event, lambda_context)
        assert (status, body.get('error'), written) == (400, f'The name "json_upload" {self.REFUSED}', None)

    def test_a_scraper_renamed_to_json_upload_is_a_400(self, api_gateway_event, lambda_context):
        stored = [{'id': 's1', 'name': 'Garden shop reviews'}]
        status, body, written = self._put([{'id': 's1', 'name': 'json_upload'}], stored,
                                          api_gateway_event, lambda_context)
        assert (status, body.get('error'), written) == (400, f'The name "json_upload" {self.REFUSED}', None)

    def test_a_new_id_taking_a_stored_scrapers_csv_upload_name_is_a_400(self, api_gateway_event, lambda_context):
        """The name is kept by the scraper that holds it, not by the list: another id cannot take it."""
        stored = [{'id': 's1', 'name': 'csv_upload'}]
        configs = [*stored, {'id': 's2', 'name': 'csv_upload'}]
        status, _, written = self._put(configs, stored, api_gateway_event, lambda_context)
        assert (status, written) == (400, None)

    def test_a_config_with_no_id_named_csv_upload_is_a_400_over_a_stored_one(self, api_gateway_event, lambda_context):
        """A config with no id keeps no name, even over a stored config with no id under the same name."""
        stored = [{'name': 'csv_upload'}]
        status, _, written = self._put([{'name': 'csv_upload'}], stored, api_gateway_event, lambda_context)
        assert (status, written) == (400, None)

    def test_a_swap_that_gives_another_id_the_stored_csv_upload_name_is_a_400(self, api_gateway_event, lambda_context):
        stored = [{'id': 's1', 'name': 'csv_upload'}, {'id': 's2', 'name': 'Garden shop reviews'}]
        configs = [{'id': 's1', 'name': 'Garden shop reviews'}, {'id': 's2', 'name': 'csv_upload'}]
        status, _, written = self._put(configs, stored, api_gateway_event, lambda_context)
        assert (status, written) == (400, None)

    def test_a_reserved_name_is_a_400_when_the_stored_list_cannot_be_read(self, api_gateway_event, lambda_context):
        """A stored value that is not a list of scrapers keeps no name: the reserved one is refused (the safe side)."""
        status, _, written = self._put([{'id': 's1', 'name': 'csv_upload'}], 'not json',
                                       api_gateway_event, lambda_context)
        assert (status, written) == (400, None)

    def test_a_stored_scraper_named_csv_upload_still_saves_with_the_whole_list(self, api_gateway_event, lambda_context):
        stored = [{'id': 's1', 'name': 'csv_upload'}, {'id': 's2', 'name': 'Garden shop reviews'}]
        configs = [*stored, {'id': 's3', 'name': 'Bakery reviews'}]
        status, _, written = self._put(configs, stored, api_gateway_event, lambda_context)
        assert (status, json.loads(json.loads(written or '{}').get('webscraper_configs', 'null'))) == (200, configs)



class TestGetSourcesStatus:
    """Tests for GET /sources/status endpoint."""

    @pytest.fixture(autouse=True)
    def _enabled_sources(self, monkeypatch):
        """The ENABLED_SOURCES CDK renders from `pluginStatus` (issue #256)."""
        monkeypatch.setenv('ENABLED_SOURCES', json.dumps(['webscraper', 'app_reviews_ios', 'synthetic_reviews']))

    @patch('integrations_handler.events_client')
    def test_the_default_list_is_the_enabled_plugins_plus_manual_import(
        self, mock_events, api_gateway_event, lambda_context
    ):
        """Issue #256: every enabled plugin is reported, none hardcoded."""
        mock_events.exceptions.ResourceNotFoundException = type(
            'ResourceNotFoundException', (Exception,), {}
        )
        mock_events.describe_rule.side_effect = mock_events.exceptions.ResourceNotFoundException()

        _, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/sources/status',
        )

        assert list(body['sources']) == ['webscraper', 'app_reviews_ios', 'synthetic_reviews', 'manual_import']

    @patch('integrations_handler.events_client')
    def test_returns_status_for_all_sources(
        self, mock_events, api_gateway_event, lambda_context
    ):
        """Returns schedule status for all data sources."""
        # Arrange
        def describe_rule_side_effect(Name):
            if 'webscraper' in Name:
                return {'State': 'ENABLED', 'ScheduleExpression': 'rate(1 hour)'}
            raise mock_events.exceptions.ResourceNotFoundException({}, 'describe_rule')

        mock_events.describe_rule.side_effect = describe_rule_side_effect
        mock_events.exceptions.ResourceNotFoundException = type(
            'ResourceNotFoundException', (Exception,), {}
        )

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/sources/status',
        )

        # Assert
        assert response['statusCode'] == 200
        assert 'sources' in body
        assert body['sources']['webscraper']['enabled'] is True

    @patch('integrations_handler.events_client')
    def test_handles_missing_rules_gracefully(
        self, mock_events, api_gateway_event, lambda_context
    ):
        """Returns exists=False for non-existent rules."""
        # Arrange
        mock_events.exceptions.ResourceNotFoundException = type(
            'ResourceNotFoundException', (Exception,), {}
        )
        mock_events.describe_rule.side_effect = mock_events.exceptions.ResourceNotFoundException()

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/sources/status',
        )

        # Assert
        assert response['statusCode'] == 200
        assert body['sources']['webscraper']['exists'] is False

    @staticmethod
    def _webscraper_status_when_describe_fails(mock_events, api_gateway_event, lambda_context, code, message):
        """GET /sources/status with DescribeRule raising *code*; returns the webscraper entry (200 asserted)."""
        from botocore.exceptions import ClientError

        mock_events.exceptions.ResourceNotFoundException = type(
            'ResourceNotFoundException', (Exception,), {}
        )
        mock_events.describe_rule.side_effect = ClientError(
            {'Error': {'Code': code, 'Message': message}}, 'DescribeRule'
        )
        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/sources/status',
        )
        assert response['statusCode'] == 200
        return body['sources']['webscraper']

    @patch('integrations_handler.events_client')
    def test_reports_a_source_without_a_granted_rule_as_not_scheduled(
        self, mock_events, api_gateway_event, lambda_context
    ):
        """AccessDenied on DescribeRule (no rule granted by name) reads as "not scheduled"."""
        webscraper = self._webscraper_status_when_describe_fails(
            mock_events, api_gateway_event, lambda_context, 'AccessDeniedException', 'not authorized',
        )
        assert (webscraper['enabled'], webscraper['exists']) == (False, False)
        assert 'error' not in webscraper

    @patch('integrations_handler.events_client')
    def test_reports_any_other_describe_failure_as_an_error(
        self, mock_events, api_gateway_event, lambda_context
    ):
        """Only AccessDenied joins ResourceNotFound; a throttle stays a per-source error."""
        webscraper = self._webscraper_status_when_describe_fails(
            mock_events, api_gateway_event, lambda_context, 'ThrottlingException', 'slow down',
        )
        assert webscraper['error'] == 'Failed to retrieve status'
        assert 'exists' not in webscraper


class TestEnableSource:
    """Tests for PUT /sources/<source>/enable endpoint."""

    @patch('integrations_handler.events_client')
    def test_enables_source_successfully(
        self, mock_events, api_gateway_event, lambda_context
    ):
        """Enables EventBridge rule for data source."""
        # Arrange
        mock_events.enable_rule.return_value = {}

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='PUT',
            path='/sources/webscraper/enable',
            path_params={'source': 'webscraper'},
        )

        # Assert
        assert response['statusCode'] == 200
        assert body['success'] is True
        assert body['enabled'] is True
        mock_events.enable_rule.assert_called_once_with(Name='voc-ingest-webscraper-schedule')



class TestDisableSource:
    """Tests for PUT /sources/<source>/disable endpoint."""

    @patch('integrations_handler.events_client')
    def test_disables_source_successfully(
        self, mock_events, api_gateway_event, lambda_context
    ):
        """Disables EventBridge rule for data source."""
        # Arrange
        mock_events.disable_rule.return_value = {}

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='PUT',
            path='/sources/webscraper/disable',
            path_params={'source': 'webscraper'},
        )

        # Assert
        assert response['statusCode'] == 200
        assert body['success'] is True
        assert body['enabled'] is False
        mock_events.disable_rule.assert_called_once_with(Name='voc-ingest-webscraper-schedule')




class TestSourcesStatusDescribesRulesInParallel:
    """GET /sources/status describes its rules concurrently (E2E F10).

    The loop was serial: the response waited for each DescribeRule in turn. The
    barrier below only releases when MAX_PARALLEL_RULE_DESCRIBES calls are in flight at
    once (it resets after each group), so a serial loop times out on the first call and
    reports an error entry for every source instead of its schedule.
    """

    SOURCES = ('webscraper', 'app_reviews_ios', 'synthetic_reviews', 'github_issues')

    @patch('integrations_handler.events_client')
    def test_rules_are_described_in_parallel_groups_of_the_cap(self, mock_events, api_gateway_event, lambda_context):
        import threading

        import integrations_handler
        barrier = threading.Barrier(integrations_handler.MAX_PARALLEL_RULE_DESCRIBES, timeout=5)
        mock_events.exceptions.ResourceNotFoundException = type('ResourceNotFoundException', (Exception,), {})

        def describe_rule(**_kwargs):
            barrier.wait()
            return {'State': 'ENABLED', 'ScheduleExpression': 'rate(30 minutes)'}

        mock_events.describe_rule.side_effect = describe_rule

        _, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/sources/status',
            query_params={'sources': ','.join(self.SOURCES)},
        )

        assert list(body['sources']) == list(self.SOURCES)
        assert all(entry == {
            'enabled': True, 'schedule': 'rate(30 minutes)', 'exists': True,
            'rule_name': entry['rule_name'], 'circuit': CLOSED_CIRCUIT,
        } for entry in body['sources'].values())

    @patch('integrations_handler.events_client')
    def test_order_and_per_source_outcomes_are_unchanged(self, mock_events, api_gateway_event, lambda_context):
        not_found = type('ResourceNotFoundException', (Exception,), {})
        mock_events.exceptions.ResourceNotFoundException = not_found

        def describe_rule(Name):
            if 'webscraper' in Name:
                return {'State': 'DISABLED', 'ScheduleExpression': 'rate(1 hour)'}
            if 'synthetic' in Name:
                raise RuntimeError('throttled')
            raise not_found()

        mock_events.describe_rule.side_effect = describe_rule

        _, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/sources/status',
            query_params={'sources': 'synthetic_reviews,manual_import,webscraper,app_reviews_ios'},
        )

        assert list(body['sources']) == ['synthetic_reviews', 'manual_import', 'webscraper', 'app_reviews_ios']
        assert body['sources']['synthetic_reviews'] == {
            'enabled': False, 'error': 'Failed to retrieve status', 'circuit': CLOSED_CIRCUIT,
        }
        assert body['sources']['manual_import'] == {'enabled': False, 'exists': False, 'circuit': CLOSED_CIRCUIT}
        assert body['sources']['webscraper']['enabled'] is False
        assert body['sources']['webscraper']['exists'] is True
        assert body['sources']['app_reviews_ios'] == {'enabled': False, 'exists': False, 'circuit': CLOSED_CIRCUIT}

"""Create-never-overwrites and stale-update refusals on POST /scrapers and POST /integrations/{source}/apps
(tenet 4; shared/config_write_guard.py, docs/scrapers.md → Write rules). `mode` is required since 8.00.00: a save
without it is a 400 naming it, and nothing is read or written."""
import json
from unittest.mock import patch

import pytest
from handler_events_fixtures import call_route

import integrations_handler
import scrapers_handler
from shared import config_write_guard as guard
from shared.exceptions import ConflictError, NotFoundError, ValidationError
from shared.test.deployment_tables import no_watermarks_table

_no_watermarks_table = pytest.fixture(no_watermarks_table, autouse=True, name='_no_watermarks_table')

STORED_SCRAPER = {'id': 's1', 'name': 'Example Air reviews'}
STORED_APPS = [{'id': 'a1', 'app_name': 'Example Air', 'app_id': '123'}]


def _scrapers(api_gateway_event, lambda_context, body, stored=(STORED_SCRAPER,)):
    secret = {'SecretString': json.dumps({'webscraper_configs': json.dumps(list(stored))})}
    with patch.object(scrapers_handler, 'secretsmanager') as client, \
            patch.object(scrapers_handler, 'put_secret_json') as put, \
            patch.object(scrapers_handler, 'validate_url', return_value=(True, '')):
        client.get_secret_value.return_value = secret
        response, answer = call_route(scrapers_handler.lambda_handler, api_gateway_event, lambda_context,
                                      method='POST', path='/scrapers', body=body)
    written = json.loads(put.call_args.args[2]['webscraper_configs']) if put.call_args else None
    return response['statusCode'], answer, written


def _apps(api_gateway_event, lambda_context, body, stored):
    secret = {'SecretString': json.dumps({'app_reviews_ios_configs': json.dumps(stored)})}
    with patch.object(integrations_handler, 'secretsmanager') as client, \
            patch.object(integrations_handler, 'put_secret_json') as put:
        client.get_secret_value.return_value = secret
        response, answer = call_route(integrations_handler.lambda_handler, api_gateway_event, lambda_context,
                                      method='POST', path='/integrations/app_reviews_ios/apps',
                                      path_params={'source': 'app_reviews_ios'}, body=body)
    return response['statusCode'], answer, put.called


class TestScrapers:
    def test_a_create_of_an_existing_id_is_409_and_writes_nothing(self, api_gateway_event, lambda_context):
        status, answer, written = _scrapers(api_gateway_event, lambda_context,
                                            {'scraper': {'id': 's1'}, 'mode': 'create'})
        assert status == 409
        assert 'never overwrites' in answer['error']
        assert written is None

    def test_an_update_of_a_missing_id_is_404(self, api_gateway_event, lambda_context):
        status, _, written = _scrapers(api_gateway_event, lambda_context, {'scraper': {'id': 'nope'}, 'mode': 'update'})
        assert (status, written) == (404, None)

    def test_a_stale_update_is_409(self, api_gateway_event, lambda_context):
        status, answer, written = _scrapers(api_gateway_event, lambda_context, {
            'scraper': {'id': 's1', 'name': 'B'}, 'mode': 'update', 'base_etag': 'not-the-etag'})
        assert status == 409
        assert 'changed since it was read' in answer['error']
        assert written is None

    def test_a_current_update_is_saved_without_its_etag(self, api_gateway_event, lambda_context):
        edited = {**STORED_SCRAPER, 'name': 'B', 'etag': guard.etag(STORED_SCRAPER)}
        status, _, written = _scrapers(api_gateway_event, lambda_context, {
            'scraper': edited, 'mode': 'update', 'base_etag': guard.etag(STORED_SCRAPER)})
        assert status == 200
        assert written == [{'id': 's1', 'name': 'B'}]

    @pytest.mark.parametrize('body', [{'scraper': {'id': 's1', 'name': 'C'}},
                                      {'scraper': {'id': 's1', 'name': 'C'}, 'mode': None},
                                      {'scraper': {'id': 's2'}, 'mode': 'replace'}])
    def test_no_mode_or_another_one_is_a_400_naming_it_and_writes_nothing(self, api_gateway_event, lambda_context,
                                                                           body):
        # (8.00.00) Before, no mode was the upsert every older client relied on.
        status, answer, written = _scrapers(api_gateway_event, lambda_context, body)
        assert (status, answer['error'], written) == (400, guard.MODE_REQUIRED, None)
        assert guard.MODE_REQUIRED == "mode is required: 'create' or 'update'"

    def test_the_list_carries_each_etag(self, api_gateway_event, lambda_context):
        secret = {'SecretString': json.dumps({'webscraper_configs': json.dumps([STORED_SCRAPER])})}
        with patch.object(scrapers_handler, 'secretsmanager') as client:
            client.get_secret_value.return_value = secret
            _, answer = call_route(scrapers_handler.lambda_handler, api_gateway_event, lambda_context,
                                   method='GET', path='/scrapers')
        assert answer['scrapers'] == [{**STORED_SCRAPER, 'etag': guard.etag(STORED_SCRAPER)}]


class TestAppConnectors:
    @pytest.mark.parametrize('app', [
        {'app_name': ' example air ', 'app_id': '999'},
        {'app_name': 'Other', 'app_id': '123'},
        {'id': 'a1', 'app_name': 'Renamed'},
    ])
    def test_a_create_of_the_same_app_is_409(self, api_gateway_event, lambda_context, app):
        status, answer, written = _apps(api_gateway_event, lambda_context, {'app': app, 'mode': 'create'}, STORED_APPS)
        assert status == 409
        assert 'already exists' in answer['error']
        assert written is False

    def test_a_create_names_the_app_already_stored_not_the_new_name(self, api_gateway_event, lambda_context):
        _, answer, _ = _apps(api_gateway_event, lambda_context,
                             {'app': {'app_name': 'Other', 'app_id': '123'}, 'mode': 'create'}, STORED_APPS)
        assert answer['error'] == ('The app connector "Example Air" (123) already exists; nothing was saved. '
                                   'A create never overwrites.')

    def test_a_review_page_create_names_the_stored_page_and_its_url(self):
        stored = {'id': 'w1', 'app_name': 'Trustpilot - Acme', 'url': 'https://www.trustpilot.com/review/acme.example'}
        sent = {'app_name': 'Acme again', 'url': 'https://WWW.trustpilot.com/review/acme.example '}
        with pytest.raises(ConflictError) as refused:
            integrations_handler._check_app_write('web_reviews', [stored], sent, None, 'create', None)
        assert refused.value.message == ('The review page "Trustpilot - Acme" (https://www.trustpilot.com/review/'
                                         'acme.example) already exists; nothing was saved. A create never overwrites.')

    def test_a_missing_update_names_the_app_sent(self):
        with pytest.raises(NotFoundError) as refused:
            integrations_handler._check_app_write('app_reviews_ios', [], {'id': 'x', 'app_name': 'New'}, None,
                                                  'update', None)
        assert refused.value.message == 'The app connector "New" does not exist; nothing was saved.'

    def test_a_new_app_is_created(self, api_gateway_event, lambda_context):
        status, _, written = _apps(api_gateway_event, lambda_context,
                                   {'app': {'app_name': 'Other', 'app_id': '456'}, 'mode': 'create'}, STORED_APPS)
        assert (status, written) == (200, True)

    def test_a_stale_update_is_409(self, api_gateway_event, lambda_context):
        status, _, written = _apps(api_gateway_event, lambda_context, {
            'app': {'id': 'a1', 'app_name': 'X'}, 'mode': 'update', 'base_etag': 'old'}, STORED_APPS)
        assert (status, written) == (409, False)


class TestAppConnectorsNeedAMode:
    @pytest.mark.parametrize('body', [{'app': {'app_name': 'New', 'app_id': '777'}},
                                      {'app': {'app_name': 'New', 'app_id': '777'}, 'mode': 'upsert'}])
    def test_no_mode_or_another_one_is_a_400_naming_it_and_writes_nothing(self, api_gateway_event, lambda_context,
                                                                           body):
        status, answer, written = _apps(api_gateway_event, lambda_context, body, STORED_APPS)
        assert (status, answer['error'], written) == (400, guard.MODE_REQUIRED, False)


class TestGuard:
    def test_the_etag_ignores_its_own_field(self):
        assert guard.etag({'id': 'x', 'etag': 'y'}) == guard.etag({'id': 'x'})

    def test_the_etag_ignores_key_order(self):
        assert guard.etag({'a': 1, 'b': 2}) == guard.etag({'b': 2, 'a': 1})

    def test_check_write(self):
        with pytest.raises(ConflictError):
            guard.check_write({'id': 'x'}, mode='create', base=None, what='X')
        with pytest.raises(NotFoundError):
            guard.check_write(None, mode='update', base=None, what='X')
        guard.check_write({'id': 'x'}, mode='update', base=None, what='X')
        guard.check_write(None, mode='create', base=None, what='X')

    def test_a_long_base_etag_is_400(self):
        with pytest.raises(ValidationError):
            guard.base_etag({'base_etag': 'x' * 65})

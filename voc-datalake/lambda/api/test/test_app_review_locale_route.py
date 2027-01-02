"""``POST /integrations/app_reviews_android/apps`` with the review locale the app form offers since 8.00.00 (``lang``,
``country``): stored in one shape, a malformed one a 400 with nothing written (shared/app_review_locale.py)."""
import json
from unittest.mock import MagicMock, patch

from handler_events_fixtures import call_route

from integrations_handler import lambda_handler

SOURCE = 'app_reviews_android'
APP = {'app_name': 'Example Air', 'package_name': 'com.exampleair.app'}


def _save(api_gateway_event, lambda_context, mock_secrets: MagicMock, app: dict):
    mock_secrets.get_secret_value.return_value = {'SecretString': json.dumps({})}
    return call_route(lambda_handler, api_gateway_event, lambda_context, method='POST',
                      path=f'/integrations/{SOURCE}/apps', path_params={'source': SOURCE},
                      body={'app': app, 'mode': 'create'})   # (a save names create or update: config_write_guard.py)


def _saved(mock_secrets: MagicMock) -> list:
    secret = json.loads(mock_secrets.put_secret_value.call_args.kwargs['SecretString'])
    return json.loads(secret[f'{SOURCE}_configs'])


@patch('integrations_handler.secretsmanager')
def test_the_locale_is_stored_cleaned(mock_secrets, api_gateway_event, lambda_context):
    response, body = _save(api_gateway_event, lambda_context, mock_secrets, {**APP, 'lang': ' KO', 'country': 'KR '})
    [saved] = _saved(mock_secrets)
    assert (response['statusCode'], body['app']['lang'], (saved['lang'], saved['country'])) == (200, 'ko', ('ko', 'kr'))


@patch('integrations_handler.secretsmanager')
def test_a_blank_locale_is_not_stored(mock_secrets, api_gateway_event, lambda_context):
    # (the ingestor's defaults, en / us, then apply: the connector reads as one saved before 8.00.00)
    response, _body = _save(api_gateway_event, lambda_context, mock_secrets, {**APP, 'lang': '', 'country': ' '})
    [saved] = _saved(mock_secrets)
    assert (response['statusCode'], 'lang' in saved, 'country' in saved) == (200, False, False)


@patch('integrations_handler.secretsmanager')
def test_a_malformed_locale_is_a_400_and_nothing_is_written(mock_secrets, api_gateway_event, lambda_context):
    response, body = _save(api_gateway_event, lambda_context, mock_secrets, {**APP, 'country': 'korea'})
    assert (response['statusCode'], 'country must be a two-letter country code' in json.dumps(body),
            mock_secrets.put_secret_value.called) == (400, True, False)

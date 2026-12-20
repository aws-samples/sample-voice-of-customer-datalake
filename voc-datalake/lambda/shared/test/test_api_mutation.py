"""Mutation hardening for `shared/api.py`.

`test_api.py` pins the validators' clamping, the window arithmetic, caller
identity extraction and the categories cache's happy path, but a mutation run
found a whole layer it never looked at:

* the resolver's ERROR CONTRACT. Every exception handler registered by
  `create_api_resolver` — the status code, the exact `{'success': False,
  'error': …}` body (plus `message` for 413), which logger method records it
  and with what prefix — was unobserved, so a handler could vanish (falling
  through to the `ApiError` catch-all, which logs a stack trace for a client
  mistake) or answer 401 for a validation error and every test passed.
* the CORS contract a browser sees: the default origin, the exact header
  allowlist, `expose_headers`, `max_age` and that credentials stay off.
* the redaction middleware: that `category_override.by_sub` is stripped from
  dict and list bodies and that non-JSON bodies pass through.
* `api_handler`'s decorator chain: which Powertools decorators wrap the
  handler and that cold starts are recorded.
* the WORDING of every refusal and log line, the constants other modules and
  the frontend size themselves against, `validate_bool` (not tested at all),
  and the categories cache's key, TTL boundary and empty-result caching.
"""
import importlib
import json
from collections.abc import Callable, Iterator
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock, call, patch

import pytest
from aws_lambda_powertools.event_handler import APIGatewayRestResolver, Response

from shared import api as api_module
from shared.api import (
    CATEGORIES_CACHE_TTL,
    DEFAULT_CATEGORIES,
    MAX_PERSONAS_PER_GENERATION,
    MAX_SELECTION_ENTRIES,
    MAX_SELECTION_ENTRY_CHARS,
    SEARCH_QUERY_MIN_LENGTH,
    api_handler,
    clear_categories_cache,
    create_api_resolver,
    create_cors_config,
    decimal_default,
    get_caller_subject,
    get_configured_categories,
    get_raw_categories_config,
    require_admin,
    validate_bool,
    validate_int,
    validate_string_list,
)
from shared.category_config import MAX_CATEGORIES
from shared.exceptions import (
    ApiError,
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    NotFoundError,
    PayloadTooLargeError,
    SecretUnreadableError,
    ServiceError,
    TooManyRequestsError,
    ValidationError,
)
from shared.ingest_schemas import MAX_CATEGORY_LENGTH, MAX_SOURCE_PLATFORM_LENGTH

ORIGIN = 'https://app.example'

CORS_HEADERS = {
    'Access-Control-Allow-Origin': [ORIGIN],
    'Access-Control-Allow-Headers': [
        ('Authorization,Content-Type,X-Amz-Date,X-Amz-Security-Token,X-Api-Key,X-Board-Workspace,X-Requested-With,'
         'X-Workspace-Id'),
    ],
    'Access-Control-Expose-Headers': ['Content-Type,ETag'],
    'Access-Control-Max-Age': ['300'],
}


def _event(path: str, method: str = 'GET') -> dict:
    """A minimal REST API Gateway proxy event for *path* from ORIGIN."""
    return {
        'httpMethod': method,
        'path': path,
        'resource': path,
        'headers': {'Origin': ORIGIN},
        'requestContext': {'requestId': 'r', 'httpMethod': method, 'path': path, 'resourcePath': path},
        'queryStringParameters': None,
        'multiValueQueryStringParameters': None,
        'pathParameters': None,
        'body': None,
        'isBase64Encoded': False,
    }


def _resolve(app: APIGatewayRestResolver, path: str, method: str = 'GET') -> dict:
    return app.resolve(_event(path, method), MagicMock())


def _app_with_route(path: str, handler: Callable[[], object]) -> APIGatewayRestResolver:
    """A resolver from `create_api_resolver(ORIGIN)` whose only GET route runs *handler*."""
    app = create_api_resolver(ORIGIN)
    app.get(path)(handler)
    return app


def _raising(exc: Exception) -> Callable[[], object]:
    def handler() -> object:
        raise exc
    return handler


class TestConstantsOtherModulesSizeThemselvesAgainst:
    """Each is referenced from another file (or the frontend) by value."""

    def test_personas_per_generation(self):
        assert MAX_PERSONAS_PER_GENERATION == 10

    def test_search_query_min_length(self):
        assert SEARCH_QUERY_MIN_LENGTH == 2

    def test_categories_cache_ttl_is_five_minutes(self):
        assert CATEGORIES_CACHE_TTL == 300

    def test_default_categories_in_order(self):
        assert DEFAULT_CATEGORIES == [
            'delivery', 'customer_support', 'product_quality', 'pricing',
            'website', 'app', 'billing', 'returns', 'communication', 'other',
        ]


class TestDecimalDefaultNamesTheOffendingType:
    def test_message_names_the_type(self):
        with pytest.raises(TypeError) as exc:
            json.dumps({'x': object()}, default=decimal_default)
        assert str(exc.value) == "Object of type <class 'object'> is not JSON serializable"

    def test_decimal_itself_still_encodes(self):
        assert json.dumps(Decimal('1.5'), default=decimal_default) == '1.5'


class TestValidateIntDefaultCeiling:
    def test_one_hundred_is_allowed_and_one_hundred_and_one_is_clamped(self):
        assert validate_int(100, default=1) == 100
        assert validate_int(101, default=1) == 100


class TestValidateBool:
    @pytest.mark.parametrize('default', [True, False])
    def test_absent_yields_the_default(self, default):
        assert validate_bool(None, default) is default

    @pytest.mark.parametrize('value', [True, False])
    def test_a_real_bool_is_returned_as_is(self, value):
        assert validate_bool(value, not value) is value

    @pytest.mark.parametrize(('value', 'type_name'), [
        ('false', 'str'),
        (0, 'int'),
        (1.0, 'float'),
        ([], 'list'),
    ])
    def test_anything_else_is_refused_naming_the_type_not_the_value(self, value, type_name):
        with pytest.raises(ValidationError) as exc:
            validate_bool(value, True, field='include_avatars')
        assert exc.value.message == f'include_avatars must be true or false, got {type_name}'

    def test_the_default_field_name_is_value(self):
        with pytest.raises(ValidationError) as exc:
            validate_bool('yes', False)
        assert exc.value.message == 'value must be true or false, got str'


class TestValidateStringList:
    """7.618.00: a research's selection lists, at the route and in step_initialize."""

    def test_absent_or_null_is_an_empty_list(self):
        assert validate_string_list(None, 'sources') == []

    def test_a_list_of_strings_is_returned_as_a_new_list(self):
        sent = ['app', '']
        kept = validate_string_list(sent, 'sources')
        assert (kept, kept is sent) == (['app', ''], False)

    @pytest.mark.parametrize(('value', 'type_name'), [('app', 'str'), ({}, 'dict'), (1, 'int'), (True, 'bool')])
    def test_a_value_that_is_no_list_is_refused_naming_its_type(self, value, type_name):
        with pytest.raises(ValidationError) as exc:
            validate_string_list(value, 'categories')
        assert exc.value.message == f'categories must be a list of strings, got {type_name}'

    @pytest.mark.parametrize('value', [['app', 1], [None], [['app']]])
    def test_a_list_holding_anything_but_strings_is_refused(self, value):
        with pytest.raises(ValidationError) as exc:
            validate_string_list(value, 'sentiments')
        assert exc.value.message == 'sentiments must be a list of strings'

    def test_the_caps_are_named_against_what_a_selection_can_hold(self):
        # 7.619.00: twice the most categories a deployment configures; the longest stored source or category.
        assert (MAX_SELECTION_ENTRIES, MAX_SELECTION_ENTRY_CHARS) == (
            2 * MAX_CATEGORIES, max(MAX_SOURCE_PLATFORM_LENGTH, MAX_CATEGORY_LENGTH))

    def test_a_list_at_both_caps_is_kept(self):
        at_caps = ['x' * MAX_SELECTION_ENTRY_CHARS] * MAX_SELECTION_ENTRIES
        assert validate_string_list(at_caps, 'sources') == at_caps

    def test_one_entry_past_the_count_cap_is_refused_before_any_entry_is_read(self):
        # Not strings: the count is checked first, so the type of the entries is never reached.
        with pytest.raises(ValidationError) as exc:
            validate_string_list([None] * (MAX_SELECTION_ENTRIES + 1), 'categories')
        assert exc.value.message == f'categories must hold at most {MAX_SELECTION_ENTRIES} entries'

    def test_an_entry_one_character_past_the_size_cap_is_refused(self):
        with pytest.raises(ValidationError) as exc:
            validate_string_list(['app', 'x' * (MAX_SELECTION_ENTRY_CHARS + 1)], 'sources')
        assert exc.value.message == f'sources entries must be at most {MAX_SELECTION_ENTRY_CHARS} characters'


class TestEveryRefusalNamesItsCause:
    def test_missing_identity(self):
        with pytest.raises(AuthorizationError) as exc:
            get_caller_subject({})
        assert exc.value.message == 'Caller identity could not be determined'

    def test_non_admin(self):
        event = {'requestContext': {'authorizer': {'claims': {'cognito:groups': 'users'}}}}
        with pytest.raises(AuthorizationError) as exc:
            require_admin(event)
        assert exc.value.message == 'Admin access required'


class TestCorsContract:
    @patch.dict('os.environ', {}, clear=True)
    def test_the_default_origin_is_the_vite_dev_server(self):
        assert create_cors_config()._allowed_origins == ['http://localhost:5173']

    def test_the_config_exactly(self):
        config = create_cors_config(ORIGIN)
        assert config._allowed_origins == [ORIGIN]
        assert config.allow_headers == {
            'Authorization', 'Content-Type', 'X-Amz-Date', 'X-Api-Key', 'X-Amz-Security-Token',
            'X-Requested-With', 'X-Workspace-Id', 'X-Board-Workspace',
        }
        assert config.expose_headers == ['Content-Type', 'ETag']
        assert config.max_age == 300
        assert config.allow_credentials is False

    def test_every_response_carries_exactly_these_cors_headers(self):
        result = _resolve(_app_with_route('/ok', lambda: {'ok': True}), '/ok')
        assert result['statusCode'] == 200
        headers = dict(result['multiValueHeaders'])
        assert {key: headers[key] for key in CORS_HEADERS} == CORS_HEADERS
        assert set(headers) - set(CORS_HEADERS) == {'Content-Type', 'ETag', 'Cache-Control', 'Vary', 'X-Content-Type-Options'}

    def test_preflight_is_answered_with_the_same_allowlist(self):
        result = _resolve(_app_with_route('/ok', lambda: {'ok': True}), '/ok', 'OPTIONS')
        assert result['statusCode'] == 204
        assert dict(result['multiValueHeaders']) == {
            'Access-Control-Allow-Methods': ['GET,OPTIONS'], **CORS_HEADERS, 'Vary': ['Origin'],
            'X-Content-Type-Options': ['nosniff']}


class _Teapot(ApiError):
    status_code = 418


class TestEveryErrorHandlerAnswersItsStatusBodyAndLogLine:
    @pytest.mark.parametrize(('exc_type', 'status', 'log_method', 'prefix'), [
        # Client errors log at INFO (the API working as designed), a refused authorization
        # included; server faults are ERROR/exception.
        (ValidationError, 400, 'info', 'Validation error'),
        (NotFoundError, 404, 'info', 'Not found'),
        (ConfigurationError, 500, 'error', 'Configuration error'),
        (SecretUnreadableError, 500, 'error', 'Configuration error'),
        (ServiceError, 500, 'exception', 'Service error'),
        (AuthorizationError, 403, 'info', 'Authorization error'),
        (ConflictError, 409, 'info', 'Conflict error'),
        (TooManyRequestsError, 429, 'info', 'Quota reached'),
        (ApiError, 500, 'exception', 'API error'),
        (_Teapot, 418, 'exception', 'API error'),
    ])
    def test_status_body_and_log(self, exc_type, status, log_method, prefix):
        app = _app_with_route('/fail', _raising(exc_type('it broke')))
        with patch('shared.api.logger') as logger:
            result = _resolve(app, '/fail')

        assert result['statusCode'] == status
        assert json.loads(result['body']) == {'success': False, 'error': 'it broke'}
        assert result['multiValueHeaders']['Content-Type'] == ['application/json']
        assert result['multiValueHeaders']['Access-Control-Allow-Origin'] == [ORIGIN]
        # Exactly one log line, through exactly this method: a vanished handler falls through to
        # the ApiError catch-all, which keeps the status but logs a stack trace instead.
        assert logger.mock_calls == [getattr(call, log_method)(f'{prefix}: it broke')]

    def test_an_errors_code_is_added_beside_success_and_error(self):
        app = _app_with_route('/fail', _raising(ConflictError('it broke', code='some_code')))
        with patch('shared.api.logger'):
            result = _resolve(app, '/fail')

        assert result['statusCode'] == 409
        assert json.loads(result['body']) == {'success': False, 'error': 'it broke', 'code': 'some_code'}

    def test_an_errors_details_are_added_beside_its_code_but_never_over_the_envelope(self):
        error = ValidationError('refused', code='answer_invalid',
                                details={'question_id': 'q_a', 'success': True, 'error': 'x', 'code': 'y'})
        app = _app_with_route('/fail', _raising(error))
        with patch('shared.api.logger'):
            result = _resolve(app, '/fail')
        assert json.loads(result['body']) == {'success': False, 'error': 'refused', 'code': 'answer_invalid',
                                              'question_id': 'q_a'}

    def test_payload_too_large_answers_both_keys_as_a_warning(self):
        app = _app_with_route('/big', _raising(PayloadTooLargeError('too big')))
        with patch('shared.api.logger') as logger:
            result = _resolve(app, '/big')

        assert result['statusCode'] == 413
        assert json.loads(result['body']) == {'success': False, 'error': 'too big', 'message': 'too big'}
        assert logger.mock_calls == [call.info('Payload too large: too big')]

    def test_no_client_error_answer_logs_above_info(self):
        # Every 4xx in the table is an answer the API gives on purpose: a new row at
        # WARNING would surface as noise in Administration -> System -> Logs.
        client_rows = [(exc, level) for exc, status, level, _label, _both in api_module._EXCEPTION_ANSWERS
                       if status is not None and 400 <= status < 500]
        assert client_rows, 'the table lists no client errors'
        assert [exc.__name__ for exc, level in client_rows if level != 'info'] == []


OVERRIDE = {'by_sub': 'cognito-sub', 'by_username': 'alice', 'at': '2026-01-01T00:00:00Z'}


class TestRedactionMiddleware:
    def test_by_sub_is_stripped_from_a_dict_body(self):
        app = _app_with_route('/item', lambda: {'id': 'f1', 'category_override': OVERRIDE})
        result = _resolve(app, '/item')
        assert result['statusCode'] == 200
        assert json.loads(result['body']) == {
            'id': 'f1',
            'category_override': {'by_username': 'alice', 'at': '2026-01-01T00:00:00Z'},
        }

    def test_by_sub_is_stripped_from_every_item_of_a_list_body(self):
        app = _app_with_route('/items', lambda: Response(
            status_code=200, content_type='application/json',
            body=[{'category_override': OVERRIDE}, {'plain': 1}],
        ))
        result = _resolve(app, '/items')
        assert json.loads(result['body']) == [
            {'category_override': {'by_username': 'alice', 'at': '2026-01-01T00:00:00Z'}},
            {'plain': 1},
        ]

    def test_a_text_body_passes_through_unchanged(self):
        app = _app_with_route('/text', lambda: Response(
            status_code=200, content_type='text/plain', body='by_sub stays: not JSON',
        ))
        result = _resolve(app, '/text')
        assert result['statusCode'] == 200
        assert result['body'] == 'by_sub stays: not JSON'

    def test_a_downstream_middleware_returning_a_plain_dict_is_passed_through(self):
        app = _app_with_route('/any', lambda: {'never': 'reached'})

        # Powertools types a middleware as returning Response, but `_call_route` converts
        # whatever the stack returns; this pins that the redaction step leaves such a value alone.
        def short_circuit(_app: APIGatewayRestResolver, _next_middleware: Callable[..., Any]) -> Any:
            return {'short': 'circuit'}

        app.use(middlewares=[short_circuit])
        result = _resolve(app, '/any')
        assert result['statusCode'] == 200
        assert json.loads(result['body']) == {'short': 'circuit'}


class TestApiHandlerAppliesEveryPowertoolsDecorator:
    def test_the_exact_chain_and_cold_start_capture(self):
        logger, tracer, metrics = MagicMock(), MagicMock(), MagicMock()

        def handler(_event: dict, _context: object) -> dict:
            return {'statusCode': 200}

        with patch('shared.api.logger', logger), patch('shared.api.tracer', tracer), patch('shared.api.metrics', metrics):
            wrapped = api_handler(handler)

        metrics.log_metrics.assert_called_once_with(capture_cold_start_metric=True)
        metrics.log_metrics.return_value.assert_called_once()
        inner = metrics.log_metrics.return_value.call_args.args[0]
        # measure_invocation_cost, then the model-profile scope (shared/model_profile.py), then the handler.
        assert inner.__wrapped__.__wrapped__ is handler
        assert inner({'e': 1}, None) == {'statusCode': 200}
        tracer.capture_lambda_handler.assert_called_once_with(metrics.log_metrics.return_value.return_value)
        logger.inject_lambda_context.assert_called_once_with(tracer.capture_lambda_handler.return_value)
        # Outermost: the e2e traffic tag (shared/e2e_tag.py), reset on every call before the context is injected.
        assert vars(wrapped)['__wrapped__'] is logger.inject_lambda_context.return_value
        wrapped({'headers': {'User-Agent': 'node voc-e2e/run-1'}}, None)
        logger.remove_keys.assert_called_once_with(['test_run'])
        logger.append_keys.assert_called_once_with(test_run='run-1')
        logger.inject_lambda_context.return_value.assert_called_once()


def _table_with(categories: list[dict] | None) -> MagicMock:
    table = MagicMock()
    table.get_item.return_value = {'Item': {'categories': categories}} if categories is not None else {}
    return table


@pytest.fixture
def clock() -> Iterator[MagicMock]:
    """Patch `shared.api.datetime` so `now().timestamp()` returns a settable float."""
    with patch('shared.api.datetime') as dt:
        now = dt.now.return_value
        now.timestamp.return_value = 1_000.0
        yield now.timestamp


class TestCategoriesCache:
    @pytest.fixture(autouse=True)
    def _clear(self):
        clear_categories_cache()
        yield
        clear_categories_cache()

    def test_reads_the_settings_row_by_its_exact_key(self):
        table = _table_with([{'name': 'a'}])
        get_raw_categories_config(table, workspace=None)
        table.get_item.assert_called_once_with(Key={'pk': 'SETTINGS#categories', 'sk': 'config'})

    def test_a_load_is_logged_with_its_count(self):
        with patch('shared.api.logger') as logger:
            get_raw_categories_config(_table_with([{'name': 'a'}, {'name': 'b'}, {'name': 'c'}]), workspace=None)
        logger.info.assert_called_once_with('Loaded 3 categories from settings')

    def test_a_failure_is_logged_with_its_text(self):
        table = MagicMock()
        table.get_item.side_effect = RuntimeError('DynamoDB error')
        with patch('shared.api.logger') as logger:
            assert get_raw_categories_config(table, workspace=None) == []
        logger.exception.assert_called_once_with('Could not fetch categories from settings: DynamoDB error')

    def test_an_empty_result_is_cached_too(self):
        table = _table_with(None)
        assert get_configured_categories(table, workspace=None) == DEFAULT_CATEGORIES
        assert get_configured_categories(table, workspace=None) == DEFAULT_CATEGORIES
        assert table.get_item.call_count == 1

    def test_the_cache_is_fresh_just_under_the_ttl_and_stale_at_it(self, clock):
        table = _table_with([{'name': 'a'}])
        get_raw_categories_config(table, workspace=None)
        clock.return_value = 1_000.0 + CATEGORIES_CACHE_TTL - 0.001
        get_raw_categories_config(table, workspace=None)
        assert table.get_item.call_count == 1
        clock.return_value = 1_000.0 + CATEGORIES_CACHE_TTL
        get_raw_categories_config(table, workspace=None)
        assert table.get_item.call_count == 2

    def test_an_expired_empty_cache_picks_up_newly_saved_categories(self, clock):
        table = _table_with(None)
        assert get_configured_categories(table, workspace=None) == DEFAULT_CATEGORIES
        table.get_item.return_value = {'Item': {'categories': [{'name': 'fresh'}]}}
        clock.return_value = 1_000.0 + CATEGORIES_CACHE_TTL
        assert get_configured_categories(table, workspace=None) == ['fresh']
        assert table.get_item.call_count == 2

    def test_clearing_empties_every_workspace_s_entry(self):
        get_raw_categories_config(_table_with([{'name': 'a'}]), workspace=None)
        assert api_module._categories_cache != {}
        clear_categories_cache()
        assert api_module._categories_cache == {}

    def test_a_fresh_import_starts_with_an_empty_cache(self):
        get_raw_categories_config(_table_with([{'name': 'a'}]), workspace=None)
        importlib.reload(api_module)
        assert api_module._categories_cache == {}

    def test_each_workspace_reads_and_caches_its_own_row(self):
        from shared.ws_repo import WorkspaceScope

        ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
        table = _table_with([{'name': 'a'}])
        get_raw_categories_config(table, workspace=None)
        get_raw_categories_config(table, workspace=WorkspaceScope(ws))
        get_raw_categories_config(table, workspace=WorkspaceScope(ws))
        assert [call.kwargs['Key'] for call in table.get_item.call_args_list] == [
            {'pk': 'SETTINGS#categories', 'sk': 'config'}, {'pk': f'WS#{ws}#SETTINGS#categories', 'sk': 'config'}]

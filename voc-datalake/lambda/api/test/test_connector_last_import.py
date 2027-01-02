"""When each connector and web scraper last finished a run, scheduled or by hand (shared/connector_last_import.py): the
watermark keys the ingestors write, read through the workspace layer in the request's scope (a workspace's own
``WS#…`` keys, refused outside it), and the two listings' fields (``GET /scrapers/connectors`` ``last_import_at``,
``GET /scrapers`` ``last_run``); a save never stores ``last_run``. A scheduled import writes no run row, so these
watermarks are its only record. (That a save never stores ``last_run``: test_scrapers_handler_mutation.py.)"""
from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from shared.config_write_guard import etag
from shared.connector_last_import import last_imports, last_run_key
from shared.ingest_tables import ingest_table
from shared.ws_repo import UnprocessedKeysError, WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
NAME = 'voc-watermarks'


class FakeWatermarks:
    """voc-watermarks as BatchGetItem answers it: ``rows`` by key; ``unprocessed`` keys held back ``holds`` times."""

    def __init__(self, rows: dict[str, str], unprocessed: tuple[str, ...] = (), holds: int = 1):
        self.name = NAME
        self.rows = rows
        self.unprocessed = set(unprocessed)
        self.holds = holds
        self.requests: list[dict[str, Any]] = []
        self.meta = SimpleNamespace(client=SimpleNamespace(batch_get_item=self._batch_get_item))

    def _batch_get_item(self, RequestItems: dict[str, Any]) -> dict[str, Any]:
        self.requests.append(RequestItems)
        asked = [key['source'] for key in RequestItems[NAME]['Keys']]
        held = [key for key in asked if key in self.unprocessed] if self.holds > 0 else []
        self.holds -= 1 if held else 0
        found = [{'source': key, 'value': self.rows[key]} for key in asked if key in self.rows and key not in held]
        answer: dict[str, Any] = {'Responses': {NAME: found}}
        if held:
            answer['UnprocessedKeys'] = {NAME: {**RequestItems[NAME], 'Keys': [{'source': k} for k in held]}}
        return answer


def _view(table: FakeWatermarks, scope: WorkspaceScope | None) -> Any:
    """``table`` as the route opens it: through the workspace layer (shared/ingest_tables.py)."""
    return ingest_table(scope, SimpleNamespace(Table=lambda _name: table), NAME, key='source')


class TestTheKeys:
    def test_each_connector_and_scraper_names_the_key_its_ingestor_writes(self):
        assert last_run_key('app_reviews_ios', {'app_name': ' Example Air '}) == 'Example Air_last_run'
        assert last_run_key('app_reviews_android', {'app_name': 'Our app'}) == 'Our app_last_run'
        assert last_run_key('web_reviews', {'id': 'web1', 'url': 'https://reviews.example/a'}) == 'target_web1_last_run'
        assert last_run_key('web_reviews', {'id': 7}) == 'target_7_last_run'
        url = 'https://reviews.example/globex'
        hashed = f'target_{hashlib.sha256(url.encode()).hexdigest()[:16]}_last_run'
        # The ingestor strips the URL before it hashes it (shared/web_review_targets.py validated_target).
        assert [last_run_key('web_reviews', {'url': url}), last_run_key('web_reviews', {'url': f' {url} '})] == [hashed, hashed]
        assert last_run_key('webscraper', {'id': 'sc1'}) == 'scraper_sc1_last_run'

    def test_a_config_the_ingestor_would_name_nothing_for_names_nothing(self):
        assert [last_run_key('app_reviews_ios', {}), last_run_key('web_reviews', {}), last_run_key('webscraper', {'id': ''}),
                last_run_key('webscraper', 'not a config'), last_run_key('s3_import', {'id': 'x'})] == [None] * 5


class TestTheRead:
    def test_reads_the_deployments_keys_and_answers_none_for_one_with_no_row(self):
        table = FakeWatermarks({'app_reviews_ios#Example Air_last_run': '2026-12-02T18:04:00+00:00'})
        found = last_imports(_view(table, None), [('app_reviews_ios', 'Example Air_last_run'), ('webscraper', 'scraper_sc1_last_run')])
        assert found == {('app_reviews_ios', 'Example Air_last_run'): '2026-12-02T18:04:00+00:00',
                         ('webscraper', 'scraper_sc1_last_run'): None}
        request = table.requests[0][NAME]
        assert (request['ProjectionExpression'], request['ConsistentRead']) == ('#s, #v', False)

    def test_reads_a_workspaces_own_keys_never_the_deployments(self):
        table = FakeWatermarks({'app_reviews_ios#Example Air_last_run': 'deployment',
                                f'WS#{WS}#app_reviews_ios#Example Air_last_run': 'workspace'})
        assert last_imports(_view(table, WorkspaceScope(WS)), [('app_reviews_ios', 'Example Air_last_run')]) == {
            ('app_reviews_ios', 'Example Air_last_run'): 'workspace'}
        assert [k['source'] for k in table.requests[0][NAME]['Keys']] == [f'WS#{WS}#app_reviews_ios#Example Air_last_run']

    def test_batches_by_one_hundred_and_asks_again_for_unprocessed_keys(self):
        wanted = [('webscraper', f'scraper_{n}_last_run') for n in range(101)]
        rows = {f'webscraper#scraper_{n}_last_run': f't{n}' for n in range(101)}
        table = FakeWatermarks(rows, unprocessed=('webscraper#scraper_0_last_run',))
        with patch('shared.batch_get.unprocessed_backoff'):
            found = last_imports(_view(table, None), wanted)
        assert (found[('webscraper', 'scraper_0_last_run')], found[('webscraper', 'scraper_100_last_run')]) == ('t0', 't100')
        assert [len(r[NAME]['Keys']) for r in table.requests] == [100, 1, 1]

    def test_keys_left_unprocessed_raise_never_a_none(self):
        table = FakeWatermarks({'webscraper#scraper_sc1_last_run': 't'}, unprocessed=('webscraper#scraper_sc1_last_run',), holds=99)
        with patch('shared.batch_get.unprocessed_backoff'), pytest.raises(UnprocessedKeysError):
            last_imports(_view(table, None), [('webscraper', 'scraper_sc1_last_run')])

    def test_refuses_a_key_that_is_not_a_last_run_watermark(self):
        with pytest.raises(ValueError, match='not a last-run watermark key'):
            last_imports(_view(FakeWatermarks({}), None), [('webscraper', 'scraper_sc1_newest_review')])


SCRAPER = {'id': 'sc1', 'name': 'Reviews', 'urls': ['https://reviews.example/a']}
SECRET = {
    'webscraper_configs': json.dumps([SCRAPER, 'not a config']),
    'app_reviews_ios_configs': json.dumps([{'id': 'ios1', 'app_name': 'Example Air', 'app_id': '123456789'}]),
    'app_reviews_android_configs': json.dumps([{'id': 'and1', 'app_name': 'Our app', 'package_name': 'com.example.app'}]),
    'web_reviews_configs': '[]',
}
ROWS = {'app_reviews_ios#Example Air_last_run': '2026-12-02T18:04:00+00:00', 'webscraper#scraper_sc1_last_run': '2026-12-02T06:00:00+00:00'}
USER = {'sub': 'user-1', 'email': 'user@example.com', 'cognito:groups': 'users'}


def _get(api_gateway_event, lambda_context, path: str, table: FakeWatermarks | None):
    from scrapers_handler import lambda_handler
    # No table: the Lambda as it runs with no WATERMARKS_TABLE (``_watermarks`` answers None).
    opened = None if table is None else _view(table, None)
    with patch('scrapers_handler.SECRETS_ARN', 'arn:secret'), patch('scrapers_handler.secretsmanager') as secrets, \
            patch('scrapers_handler._watermarks', return_value=opened), patch('shared.batch_get.unprocessed_backoff'):
        secrets.get_secret_value.return_value = {'SecretString': json.dumps(SECRET)}
        response = lambda_handler(api_gateway_event(method='GET', path=path, claims=USER), lambda_context)
    return response['statusCode'], json.loads(response['body'])


class TestTheListings:
    def test_each_connector_says_when_it_last_imported_null_when_never(self, api_gateway_event, lambda_context):
        status, body = _get(api_gateway_event, lambda_context, '/scrapers/connectors', FakeWatermarks(ROWS))
        assert status == 200
        assert [(c['id'], c['last_import_at']) for c in body['connectors']] == [
            ('ios1', '2026-12-02T18:04:00+00:00'), ('and1', None)]

    def test_each_scraper_says_when_it_last_ran_outside_its_etag_and_a_non_object_is_listed_as_it_was(
            self, api_gateway_event, lambda_context):
        status, body = _get(api_gateway_event, lambda_context, '/scrapers', FakeWatermarks(ROWS))
        assert status == 200
        assert body['scrapers'] == [{**SCRAPER, 'etag': etag(SCRAPER), 'last_run': '2026-12-02T06:00:00+00:00'}, 'not a config']

    def test_no_watermarks_table_leaves_the_field_out(self, api_gateway_event, lambda_context):
        from scrapers_handler import lambda_handler
        with patch('scrapers_handler.SECRETS_ARN', 'arn:secret'), patch('scrapers_handler.secretsmanager') as secrets, \
                patch.dict('os.environ', {'WATERMARKS_TABLE': ''}):
            secrets.get_secret_value.return_value = {'SecretString': json.dumps(SECRET)}
            response = lambda_handler(api_gateway_event(method='GET', path='/scrapers/connectors', claims=USER), lambda_context)
        assert all('last_import_at' not in c for c in json.loads(response['body'])['connectors'])

    def test_a_workspaces_listing_reads_its_own_keys_through_the_real_wiring(self, api_gateway_event, lambda_context):
        # The route's own _watermarks: WATERMARKS_TABLE, the request's scope and the watermarks' partition key.
        import scrapers_handler
        table = FakeWatermarks({f'WS#{WS}#app_reviews_ios#Example Air_last_run': 'workspace time'})
        with patch('scrapers_handler.SECRETS_ARN', 'arn:secret'), patch('scrapers_handler.secretsmanager') as secrets, \
                patch.dict('os.environ', {'WATERMARKS_TABLE': NAME}), \
                patch('scrapers_handler.get_dynamodb_resource', return_value=SimpleNamespace(Table=lambda _name: table)), \
                patch.object(scrapers_handler._request, 'scope', return_value=WorkspaceScope(WS)):
            secrets.get_secret_value.return_value = {'SecretString': json.dumps(SECRET)}
            response = scrapers_handler.lambda_handler(
                api_gateway_event(method='GET', path='/scrapers/connectors', claims=USER), lambda_context)
        assert [(c['id'], c['last_import_at']) for c in json.loads(response['body'])['connectors']] == [
            ('ios1', 'workspace time'), ('and1', None)]
        assert all(k['source'].startswith(f'WS#{WS}#') for r in table.requests for k in r[NAME]['Keys'])

    def test_a_failed_read_leaves_the_field_out_and_the_list_whole(self, api_gateway_event, lambda_context):
        def throttled(**_: object) -> dict[str, Any]:
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'm'}}, 'BatchGetItem')

        table = FakeWatermarks({})
        table.meta.client.batch_get_item = throttled
        _, body = _get(api_gateway_event, lambda_context, '/scrapers/connectors', table)
        assert [c['id'] for c in body['connectors']] == ['ios1', 'and1']
        assert all('last_import_at' not in c for c in body['connectors'])

    def test_keys_left_unprocessed_leave_the_field_out_never_null(self, api_gateway_event, lambda_context):
        table = FakeWatermarks(ROWS, unprocessed=('app_reviews_ios#Example Air_last_run',), holds=99)
        _, body = _get(api_gateway_event, lambda_context, '/scrapers/connectors', table)
        assert all('last_import_at' not in c for c in body['connectors'])

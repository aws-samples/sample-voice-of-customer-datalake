"""8.00.00 (G13): in a workspace, ``GET /sources/status`` answers each plugin's newest scheduled run there.

A run the tick fanned out to a workspace writes its own row, ``WS#{ws}#SCHEDULED_RUN#{plugin}`` /
``{started_at}#{run id}`` (plugins/_shared/base_ingestor.py ``_record_scheduled_run``), and ends it with the run's
errors (exception types and per-app lines). The workspace's admins read no system log, so the batch status names
that run as ``scheduled_run``: the workspace's own partition only (never another workspace's, never the
deployment's), the newest row, ``never_run`` without one, ``unknown`` for a read that failed, and nothing without a
workspace. These run against a moto table in the aggregates key shape.
"""
from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from handler_events_fixtures import call_route
from integrations_fixtures import stub_rule_lookup
from moto import mock_aws

import integrations_handler as h
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
SCOPE = WorkspaceScope(WS)


@pytest.fixture
def aggregates() -> Iterator:
    with mock_aws():
        table = create_pk_sk_table('test-aggregates')
        with patch.object(h, '_aggregates', return_value=table):
            yield table


def _in(scope: WorkspaceScope | None):
    """The request's resolved scope (``_request.scope``), as the workspace middleware leaves it."""
    return patch.object(h._request, 'scope', return_value=scope)


def _put_run(table, pk: str, started: str, **fields) -> None:
    table.put_item(Item={'pk': pk, 'sk': f'{started}#0a1b2c3d', 'started_at': started, **fields})


class TestTheWorkspacesScheduledRuns:
    def test_the_newest_row_of_the_workspaces_own_partition_with_its_errors(self, aggregates):
        own = f'WS#{WS}#SCHEDULED_RUN#app_reviews_ios'
        _put_run(aggregates, own, '2026-11-15T08:00:00+00:00', status='completed', items_found=4,
                 completed_at='2026-11-15T08:01:00+00:00', errors=[])
        _put_run(aggregates, own, '2026-11-15T09:00:00+00:00', status='completed', items_found=2,
                 completed_at='2026-11-15T09:01:00+00:00', errors=['Example Air: 3 storefronts failed (HTTP 403 x3)'])
        # Newer rows of another workspace and of the deployment: never this workspace's answer.
        _put_run(aggregates, f'WS#{OTHER_WS}#SCHEDULED_RUN#app_reviews_ios', '2026-11-15T10:00:00+00:00',
                 status='error', errors=['RuntimeError'])
        _put_run(aggregates, 'SCHEDULED_RUN#app_reviews_ios', '2026-11-15T10:00:00+00:00', status='error')

        with _in(SCOPE):
            runs = h._scheduled_runs(['app_reviews_ios'])

        assert runs == {'app_reviews_ios': {
            'status': 'completed', 'started_at': '2026-11-15T09:00:00+00:00',
            'completed_at': '2026-11-15T09:01:00+00:00', 'items_found': 2,
            'errors': ['Example Air: 3 storefronts failed (HTTP 403 x3)'],
        }}

    def test_a_run_under_way_says_running_and_names_no_run_id(self, aggregates):
        _put_run(aggregates, f'WS#{WS}#SCHEDULED_RUN#webscraper', '2026-11-15T09:00:00+00:00', status='running')

        with _in(SCOPE):
            run = h._scheduled_runs(['webscraper'])['webscraper']

        assert (run['status'], 'execution_id' in run) == ('running', False)

    @pytest.mark.usefixtures('aggregates')
    def test_a_plugin_that_never_ran_there_says_so(self):
        with _in(SCOPE):
            assert h._scheduled_runs(['webscraper', 'github_issues']) == {
                'webscraper': {'status': 'never_run'}, 'github_issues': {'status': 'never_run'}}

    def test_a_failed_read_degrades_that_entry_only(self, aggregates):
        _put_run(aggregates, f'WS#{WS}#SCHEDULED_RUN#webscraper', '2026-11-15T09:00:00+00:00', status='completed')
        real = h.run_status

        def flaky(table, pk, *args, **kwargs):
            if pk.endswith('#github_issues'):
                raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'Query')
            return real(table, pk, *args, **kwargs)

        with _in(SCOPE), patch.object(h, 'run_status', side_effect=flaky):
            runs = h._scheduled_runs(['webscraper', 'github_issues'])

        assert runs['github_issues'] == {'status': 'unknown'}
        assert runs['webscraper']['status'] == 'completed'

    def test_without_a_workspace_nothing_is_read(self):
        table = MagicMock()
        with _in(None), patch.object(h, '_aggregates', return_value=table):
            assert h._scheduled_runs(['webscraper']) == {}
        table.query.assert_not_called()


@pytest.fixture
def events() -> Iterator[MagicMock]:
    with patch.object(h, 'events_client') as client:
        stub_rule_lookup(client)
        yield client


@pytest.mark.usefixtures('plugin_secret_defaults', 'events')
class TestTheBatchStatusCarriesThem:
    def test_each_source_read_gets_its_scheduled_run_beside_its_circuit(self, api_gateway_event, lambda_context):
        run = {'status': 'error', 'started_at': '2026-11-15T09:00:00+00:00', 'completed_at': None, 'items_found': 0,
               'errors': ['RuntimeError']}
        with patch.object(h, '_scheduled_runs', return_value={'webscraper': run}) as read, \
                patch.object(h, '_circuit_states', return_value={}):
            response, body = call_route(h.lambda_handler, api_gateway_event, lambda_context, method='GET',
                                        path='/sources/status', query_params={'sources': 'webscraper,not_a_plugin'})

        assert response['statusCode'] == 200
        read.assert_called_once_with(['webscraper'])  # the plugins of the request only
        assert body['sources']['webscraper']['scheduled_run'] == run
        assert 'scheduled_run' not in body['sources']['not_a_plugin']

    def test_without_a_workspace_the_answer_is_as_before(self, api_gateway_event, lambda_context):
        with patch.object(h, '_circuit_states', return_value={}):
            _response, body = call_route(h.lambda_handler, api_gateway_event, lambda_context, method='GET',
                                         path='/sources/status', query_params={'sources': 'webscraper'})

        assert 'scheduled_run' not in body['sources']['webscraper']

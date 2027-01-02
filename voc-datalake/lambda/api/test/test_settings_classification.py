"""/settings/dimensions, /settings/sources and /settings/erasure (settings_handler), against moto."""
import hashlib
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws

import settings_handler
from settings_handler import lambda_handler
from shared import lineage_owed, source_erasure
from shared.feedback_types import feedback_type_dimension
from shared.source_erasure import STALE_AFTER, source_lock_key
from shared.test.moto_tables import create_aggregates_table_with_metric_index

BASIS = 'GDPR art. 17 request #123'
USER_CLAIMS = {'sub': 'user-1', 'cognito:username': 'casey', 'cognito:groups': 'users'}
DIMENSIONS = [{'key': 'product', 'label': 'Product', 'values': [{'name': 'App'}, {'name': 'Web'}]}]
# No window (7.133.00): a source's window is the platform's (PUT /settings/retention-windows), never a profile's.
PROFILE = {'id': 'support_tickets', 'label': 'Support', 'pii': 'redact', 'restricted': True,
           'dimension_defaults': {'product': 'App'}, 'tags': ['support']}


@pytest.fixture
def table():
    with mock_aws():
        moto_table = create_aggregates_table_with_metric_index('test-aggregates-settings-classification')
        with patch.object(settings_handler, 'aggregates_table', moto_table), \
             patch.object(settings_handler, 'RETENTION_FUNCTION', 'voc-retention'):
            yield moto_table


@pytest.fixture
def invoke():
    """The async invoke of the retention worker, recorded."""
    with patch.object(settings_handler, 'invoke_lambda_async', MagicMock()) as recorded:
        yield recorded


@pytest.fixture
def route(api_gateway_event, lambda_context):
    """``route(method, path, body=None, claims=None)`` -> ``(response, decoded body)``."""
    return lambda method, path, **event: call_route(
        lambda_handler, api_gateway_event, lambda_context, method=method, path=path, **event)


@pytest.mark.usefixtures('table')
class TestDimensions:
    def test_round_trip(self, route):
        response, body = route('PUT', '/settings/dimensions', body={'dimensions': DIMENSIONS})
        assert response['statusCode'] == 200
        assert body['success'] is True
        assert body['dimensions'][0]['infer'] is True
        _, body = route('GET', '/settings/dimensions', claims=USER_CLAIMS)
        assert [d['key'] for d in body['dimensions']] == ['feedback_type', 'product']
        assert body['updated_at']

    def test_nothing_configured_answers_only_the_built_in_feedback_type(self, route):
        _, body = route('GET', '/settings/dimensions')
        assert body == {'dimensions': [feedback_type_dimension()], 'updated_at': None}

    def test_invalid_is_400(self, route):
        response, body = route('PUT', '/settings/dimensions', body={'dimensions': [{'key': 'category'}]})
        assert response['statusCode'] == 400
        assert 'reserved' in body['error']

    def test_admin_only(self, route):
        response, _ = route('PUT', '/settings/dimensions', body={'dimensions': []}, claims=USER_CLAIMS)
        assert response['statusCode'] == 403

    def test_a_corrupt_row_reads_as_only_the_built_in_ones(self, route, table):
        table.put_item(Item={'pk': 'SETTINGS#dimensions', 'sk': 'config', 'dimensions': 'x'})
        _, body = route('GET', '/settings/dimensions')
        assert [d['key'] for d in body['dimensions']] == ['feedback_type']


@pytest.mark.usefixtures('table')
class TestSources:
    def test_admin_sees_full_profiles_and_others_the_public_view(self, route):
        route('PUT', '/settings/dimensions', body={'dimensions': DIMENSIONS})
        response, body = route('PUT', '/settings/sources', body={'sources': [PROFILE]})
        assert response['statusCode'] == 200
        assert body['sources'] == [PROFILE]
        _, body = route('GET', '/settings/sources')
        assert body['sources'] == [PROFILE]
        _, body = route('GET', '/settings/sources', claims=USER_CLAIMS)
        assert body['sources'] == [{'id': 'support_tickets', 'label': 'Support', 'restricted': True}]

    def test_defaults_must_name_configured_dimensions(self, route):
        response, body = route('PUT', '/settings/sources', body={'sources': [PROFILE]})
        assert response['statusCode'] == 400
        assert 'unknown dimension' in body['error']

    def test_a_retention_period_is_refused_in_a_profile(self, route):
        """7.133.00: the window and its basis are the platform's (api/test/test_retention_windows_routes.py)."""
        route('PUT', '/settings/dimensions', body={'dimensions': DIMENSIONS})
        response, body = route('PUT', '/settings/sources', body={'sources': [{**PROFILE, 'retention_days': 365}]})
        assert response['statusCode'] == 400
        assert body['error'] == ('Source "support_tickets": retention windows are the platform\'s retention defaults, '
                                 'set through PUT /settings/retention-windows, so a source profile cannot set '
                                 'retention_days')

    def test_a_corrupt_dimensions_row_is_500_on_save(self, route, table):
        table.put_item(Item={'pk': 'SETTINGS#dimensions', 'sk': 'config', 'dimensions': 'x'})
        response, _ = route('PUT', '/settings/sources', body={'sources': []})
        assert response['statusCode'] == 500

    def test_admin_only(self, route):
        response, _ = route('PUT', '/settings/sources', body={'sources': []}, claims=USER_CLAIMS)
        assert response['statusCode'] == 403

    def test_a_new_source_named_csv_upload_is_a_400_that_says_to_choose_another_id(self, route):
        response, body = route('PUT', '/settings/sources', body={'sources': [{'id': 'csv_upload'}]})
        assert (response['statusCode'], 'choose another id' in body['error']) == (400, True)

    def test_a_list_keeping_a_stored_csv_upload_profile_still_saves(self, route, table):
        table.put_item(Item={'pk': 'SETTINGS#sources', 'sk': 'config', 'sources': [{'id': 'csv_upload'}]})
        response, body = route('PUT', '/settings/sources', body={'sources': [{'id': 'csv_upload'}, {'id': 'web'}]})
        assert (response['statusCode'], [source['id'] for source in body['sources']]) == (200, ['csv_upload', 'web'])

    def test_the_model_pass_is_stored_only_when_on_and_only_as_a_boolean(self, route):
        """(8.00.00, G122) ``pii_llm``: opt-in, kept only when true; anything but a boolean is a 400."""
        response, body = route('PUT', '/settings/sources', body={'sources': [
            {'id': 'de_reviews', 'pii': 'redact', 'pii_llm': True}, {'id': 'web', 'pii': 'redact', 'pii_llm': False}]})
        assert response['statusCode'] == 200
        assert [source.get('pii_llm') for source in body['sources']] == [True, None]
        assert 'pii_llm' not in body['sources'][1]
        _, public = route('GET', '/settings/sources', claims=USER_CLAIMS)
        assert all('pii_llm' not in source for source in public['sources'])
        response, body = route('PUT', '/settings/sources', body={'sources': [{'id': 'web', 'pii_llm': 'yes'}]})
        assert (response['statusCode'], body['error']) == (400, 'Source "web" pii_llm must be true or false')


@pytest.mark.usefixtures('table')
class TestErasure:
    def test_start_stores_only_the_hash_and_invokes_the_worker(self, route, invoke, table):
        response, body = route('POST', '/settings/erasure',
                               body={'field': 'email', 'legal_basis': BASIS, 'value': ' account.manager@example.com ', 'source': 'support_tickets'})
        assert response['statusCode'] == 202
        job = body['job']
        assert job['job_id'].startswith('er_')
        assert job['status'] == 'queued'
        assert job['value_hash'] == hashlib.sha256(b'account.manager@example.com').hexdigest()
        assert (job['deleted_items'], job['deleted_objects'], job['source']) == (0, 0, 'support_tickets')
        invoke.assert_called_once_with(
            'voc-retention', {'mode': 'erase', 'job_id': job['job_id'], 'value': 'account.manager@example.com'})
        stored = table.get_item(Key={'pk': 'JOB#erasure', 'sk': job['job_id']})['Item']
        assert 'account.manager@example.com' not in str(stored)

    @pytest.mark.usefixtures('invoke')
    @pytest.mark.parametrize('body', [
        {'field': 'name', 'value': 'x', 'legal_basis': BASIS},
        {'field': 'author', 'value': '  ', 'legal_basis': BASIS},
        {'field': 'author', 'value': 'x' * 1001, 'legal_basis': BASIS},
        {'field': 'author', 'value': 'x', 'source': 'Bad Id', 'legal_basis': BASIS},
        {'field': 'source_id', 'value': 'x1', 'legal_basis': BASIS},
        {'field': 'csv_row_id', 'value': 'row-7', 'source': '', 'legal_basis': BASIS},
    ])
    def test_invalid_requests_are_400(self, route, body):
        response, _ = route('POST', '/settings/erasure', body=body)
        assert response['statusCode'] == 400

    @pytest.mark.parametrize('basis', [None, '', '   ', 7, 'b' * 301])
    def test_an_erasure_without_a_legal_basis_is_400_and_starts_nothing(self, route, invoke, table, basis):
        body = {'field': 'author', 'value': 'Account manager', **({} if basis is None else {'legal_basis': basis})}
        response, answer = route('POST', '/settings/erasure', body=body)
        assert response['statusCode'] == 400
        assert 'legal_basis' in answer['error']
        invoke.assert_not_called()
        assert table.scan()['Count'] == 0

    @pytest.mark.usefixtures('invoke')
    def test_the_legal_basis_is_stored_trimmed_on_the_job_and_shown_in_its_view(self, route, table):
        response, body = route('POST', '/settings/erasure',
                               body={'field': 'author', 'value': 'Account manager', 'legal_basis': f'  {BASIS} '})
        assert (response['statusCode'], body['job']['legal_basis']) == (202, BASIS)
        stored = table.get_item(Key={'pk': 'JOB#erasure', 'sk': body['job']['job_id']})['Item']
        assert stored['legal_basis'] == BASIS
        _, listed = route('GET', '/settings/erasure')
        assert listed['jobs'][0]['legal_basis'] == BASIS

    @pytest.mark.usefixtures('invoke')
    def test_the_starter_sub_is_kept_for_its_end_notice_and_never_shown(self, route, table):
        _, body = route('POST', '/settings/erasure', body={'field': 'author', 'value': 'Account manager', 'legal_basis': BASIS})
        stored = table.get_item(Key={'pk': 'JOB#erasure', 'sk': body['job']['job_id']})['Item']
        assert stored['started_by_sub']
        _, listed = route('GET', '/settings/erasure')
        assert 'started_by_sub' not in body['job']
        assert 'started_by_sub' not in listed['jobs'][0]

    def test_the_job_view_carries_every_copy_counter_and_the_files_needing_review(self):
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'status': 'completed', 'deleted_radar_items': 2, 'artifacts_marked': 3,
            'files_needing_review': {'count': 1, 'keys': ['raw/csv_upload/2026/01/01/j.csv']}})
        assert (view['deleted_items'], view['deleted_radar_items'], view['artifacts_marked']) == (0, 2, 3)
        assert view['files_needing_review'] == {'count': 1, 'keys': ['raw/csv_upload/2026/01/01/j.csv'], 'more': False}
        assert 'files_needing_review' not in settings_handler.erasure_job_view({'job_id': 'er_000000000002'})

    def test_the_job_view_says_when_a_job_waits_for_the_migration(self):
        """7.332.00: a running job waiting for the migration lock carries its row's note to the panel."""
        view = settings_handler.erasure_job_view({'job_id': 'er_000000000001', 'status': 'running',
                                                  'waiting_for': 'migration_lock'})
        assert view['waiting_for'] == 'migration_lock'
        assert 'waiting_for' not in settings_handler.erasure_job_view({'job_id': 'er_000000000002'})

    def test_the_job_view_says_when_a_job_started_and_until_when_its_exports_wait(self):
        """8.00.00 (FX5): the worker's claim time and a waiting exports phase's end reach the panel's banner."""
        view = settings_handler.erasure_job_view({'job_id': 'er_000000000001', 'status': 'running', 'phase': 'exports',
                                                  'started_at': '2026-12-30T09:40:09+00:00',
                                                  'waiting_until': '2026-12-30T09:56:09+00:00'})
        assert (view['started_at'], view['phase'], view['waiting_until']) == (
            '2026-12-30T09:40:09+00:00', 'exports', '2026-12-30T09:56:09+00:00')
        assert 'waiting_until' not in settings_handler.erasure_job_view({'job_id': 'er_000000000002'})

    def test_the_job_view_carries_both_review_lists_with_their_more_flag(self):
        """7.97.00 (3g-ui): the job row's `more` (the 200 keys kept are not all) and its `files_not_checked`, the product
        documents the erasure could not judge, reach the panel; a list the row does not hold is left out."""
        docs = ['ws/ws_1/projects/p_1/product_docs/a.md']
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'status': 'completed',
            'files_needing_review': {'count': 200, 'keys': ['raw/csv_upload/2026/01/01/j.csv'], 'more': True},
            'files_not_checked': {'count': 1, 'keys': [*docs, 7], 'more': False}})
        assert view['files_needing_review'] == {'count': 200, 'keys': ['raw/csv_upload/2026/01/01/j.csv'], 'more': True}
        assert view['files_not_checked'] == {'count': 1, 'keys': docs, 'more': False}
        bare = settings_handler.erasure_job_view({'job_id': 'er_000000000002', 'files_not_checked': 'not a list'})
        assert 'files_not_checked' not in bare
        assert 'files_needing_review' not in bare

    def test_the_job_view_carries_the_runs_holding_a_reached_engineering_run(self):
        """(7.582.00's landing review) The live child runs that held an ended engineering run the erasure reached, by
        their ids (jobs/retention/runs.py ``HOLDING_RUNS``), and how many runs they held: the runs to wait for."""
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'status': 'completed', 'engineering_runs_held_by_child': 1,
            'engineering_runs_holding': {'count': 1, 'keys': ['01JE00000000000000000000C0', 3], 'more': False}})
        assert view['engineering_runs_holding'] == {'count': 1, 'keys': ['01JE00000000000000000000C0'], 'more': False}
        assert view['engineering_runs_held_by_child'] == 1
        assert 'engineering_runs_holding' not in settings_handler.erasure_job_view({'job_id': 'er_000000000002'})

    def test_the_job_view_says_whether_lineage_is_owed_and_why(self):
        """7.93.00 (3g-d2): the registries check, an owed lineage pass with its reason, and a replay."""
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'review_registries': 'not_backfilled', 'lineage_owed': True,
            'incomplete_reason': 'owed', 'lineage_owed_replayed': True,
            'lineage_owed_reason': 'not_backfilled', 'lineage_owed_mode': 'erase'})
        assert (view['review_registries'], view['lineage_owed'], view['incomplete_reason'],
                view['lineage_owed_replayed']) == ('not_backfilled', True, 'owed', True)
        # 7.97.00 (3g-ui, q-6): the reason's code and the run's mode, which the panel translates.
        assert (view['lineage_owed_reason'], view['lineage_owed_mode']) == ('not_backfilled', 'erase')

    @pytest.mark.parametrize(('row', 'code'), [
        ({'incomplete_reason': lineage_owed.OWE_FAILED_REASON, 'review_registries': 'complete'}, 'owe_failed'),
        ({'incomplete_reason': 'owed', 'review_registries': 'incomplete'}, 'incomplete'),
        ({'incomplete_reason': 'owed', 'review_registries': 'not_backfilled'}, 'not_backfilled'),
        ({'incomplete_reason': 'owed', 'review_registries': 'complete'}, 'failed_before_marks'),
        ({'incomplete_reason': 'owed'}, 'not_backfilled'),
    ])
    def test_an_older_owing_row_gets_its_code_from_its_words_and_registries(self, row, code):
        """7.97.00 (3g-ui round 3, s2-1): a 7.93/7.94 row owes with no code; the view derives it as the worker would,
        so an owe that could not be recorded never reads as a code a later run could resolve."""
        view = settings_handler.erasure_job_view({'job_id': 'er_000000000001', 'lineage_owed': True, **row})
        assert view['lineage_owed_reason'] == code
        assert 'lineage_owed_reason' not in settings_handler.erasure_job_view({'job_id': 'er_000000000002', **row})

    def test_a_code_the_view_does_not_know_is_derived_again(self):
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'lineage_owed': True, 'lineage_owed_reason': 'later',
            'incomplete_reason': lineage_owed.OWE_FAILED_REASON})
        assert view['lineage_owed_reason'] == 'owe_failed'

    def test_the_job_view_reads_a_malformed_count_as_0_and_never_fails(self):
        """7.97.00 (q-11): a counter or a list's count the row holds in another shape reads 0, the list kept."""
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'deleted_items': 'many', 'participants_erased': -2, 'deleted_objects': float('inf'),
            'deleted_radar_items': True, 'participants_not_erased': True,
            'files_not_checked': {'count': 'lots', 'keys': ['a'], 'more': 'yes'}})
        assert (view['deleted_items'], view['deleted_objects'], view.get('participants_erased')) == (0, 0, None)
        # A flag stored where a counter belongs is no count (bool is an int in Python).
        assert (view['deleted_radar_items'], view.get('participants_not_erased')) == (0, None)
        assert view['files_not_checked'] == {'count': 0, 'keys': ['a'], 'more': False}

    def test_the_job_view_carries_the_deidentified_rows_once_there_are_some(self):
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'board_items_deidentified': 2, 'member_rows_deidentified': 3})
        assert (view['board_items_deidentified'], view['member_rows_deidentified']) == (2, 3)
        bare = settings_handler.erasure_job_view({'job_id': 'er_000000000002'})
        assert 'board_items_deidentified' not in bare
        assert 'member_rows_deidentified' not in bare

    def test_the_job_view_carries_the_deidentified_pin_replies_once_there_are_some(self):
        """7.98.00 (3g-pin): the pins whose replies named the address, on the job row once above 0."""
        view = settings_handler.erasure_job_view({'job_id': 'er_000000000001', 'pin_replies_deidentified': 4})
        assert view['pin_replies_deidentified'] == 4
        assert 'pin_replies_deidentified' not in settings_handler.erasure_job_view({'job_id': 'er_000000000002'})

    def test_the_job_view_says_how_many_deleted_items_were_a_workspaces(self):
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'deleted_items': 3, 'deleted_workspace_items': 2})
        assert (view['deleted_items'], view['deleted_workspace_items']) == (3, 2)
        assert 'deleted_workspace_items' not in settings_handler.erasure_job_view({'job_id': 'er_000000000002'})

    def test_the_job_view_says_whether_the_deployments_projects_were_walked(self):
        """7.48.00 (3g-d): an admin finds the jobs to submit again from the job's API view (and, since 7.97.00, the panel)."""
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'deployment_projects_walked': False, 'deployment_rows_found': 'scan',
            'pins_walked': False})
        assert (view['deployment_projects_walked'], view['deployment_rows_found'], view['pins_walked']) == (False, 'scan', False)
        bare = settings_handler.erasure_job_view({'job_id': 'er_000000000002'})
        assert [name for name in bare if name.startswith('deployment_')] == []

    def test_the_job_view_says_whether_the_participants_were_reached_and_how_many_were_erased(self):
        """7.72.00 (3g2): the participants an erasure by email erased, and whether it looked in voc-participants."""
        view = settings_handler.erasure_job_view({
            'job_id': 'er_000000000001', 'participants_walked': True, 'participants_complete': False,
            'participants_erased': 3, 'participants_not_erased': 1})
        assert (view['participants_walked'], view['participants_complete'], view['participants_erased'],
                view['participants_not_erased']) == (True, False, 3, 1)
        assert settings_handler.erasure_job_view({'job_id': 'er_000000000002', 'participants_walked': False})[
            'participants_walked'] is False
        bare = settings_handler.erasure_job_view({'job_id': 'er_000000000003'})
        assert [name for name in bare if name.startswith('participants_')] == []

    @pytest.mark.usefixtures('invoke')
    @pytest.mark.parametrize('field', ['source_id', 'csv_row_id'])
    def test_an_id_erasure_names_its_source(self, route, field):
        response, body = route('POST', '/settings/erasure', body={'field': field, 'legal_basis': BASIS, 'value': 'x1'})
        assert (response['statusCode'], body['error']) == (400, f'source is required when field is {field}')
        response, body = route('POST', '/settings/erasure', body={'field': field, 'legal_basis': BASIS, 'value': 'x1', 'source': 'tickets'})
        assert (response['statusCode'], body['job']['source']) == (202, 'tickets')

    @pytest.mark.usefixtures('invoke')
    def test_admin_only(self, route):
        response, _ = route('POST', '/settings/erasure', body={'field': 'author', 'legal_basis': BASIS, 'value': 'x'}, claims=USER_CLAIMS)
        assert response['statusCode'] == 403
        response, _ = route('GET', '/settings/erasure', claims=USER_CLAIMS)
        assert response['statusCode'] == 403

    def test_a_failed_invoke_fails_the_job(self, route, invoke):
        invoke.side_effect = RuntimeError('down')
        response, _ = route('POST', '/settings/erasure', body={'field': 'author', 'legal_basis': BASIS, 'value': 'x'})
        assert response['statusCode'] == 500
        _, body = route('GET', '/settings/erasure')
        assert [job['status'] for job in body['jobs']] == ['failed']
        assert body['jobs'][0]['error'] == 'Could not start the erasure worker'

    @pytest.mark.usefixtures('invoke')
    def test_the_list_is_newest_first(self, route, table):
        for n in range(3):
            table.put_item(Item={'pk': 'JOB#erasure', 'sk': f'er_00000000000{n}', 'job_id': f'er_00000000000{n}',
                                 'status': 'completed', 'deleted_items': n})
        _, body = route('GET', '/settings/erasure')
        assert [job['deleted_items'] for job in body['jobs']] == [2, 1, 0]

    def test_without_the_worker_configured(self, route):
        with patch.object(settings_handler, 'RETENTION_FUNCTION', ''):
            response, _ = route('POST', '/settings/erasure', body={'field': 'author', 'legal_basis': BASIS, 'value': 'x'})
        assert response['statusCode'] == 500


def _counted(table, source: str) -> None:
    """A source the aggregator has counted (one METRIC#daily_source# row)."""
    table.put_item(Item={'pk': f'METRIC#daily_source#{source}', 'sk': '2026-01-01', 'metric_type': 'source',
                         'count': 3})


def _whole(source_id: str, **extra) -> dict:
    return {'field': 'source', 'value': source_id, 'confirm': source_id, 'legal_basis': BASIS, **extra}


@pytest.mark.usefixtures('table')
class TestWholeSourceErasure:
    def test_a_confirmed_known_source_starts_a_source_job(self, route, invoke, table):
        _counted(table, 'web_trustpilot_example_air')
        response, body = route('POST', '/settings/erasure', body=_whole('web_trustpilot_example_air'))
        assert response['statusCode'] == 202
        job = body['job']
        assert (job['field'], job['source']) == ('source', 'web_trustpilot_example_air')
        assert job['value_hash'] == hashlib.sha256(b'web_trustpilot_example_air').hexdigest()
        invoke.assert_called_once_with('voc-retention', {
            'mode': 'erase', 'job_id': job['job_id'], 'value': 'web_trustpilot_example_air'})

    @pytest.mark.usefixtures('invoke')
    def test_a_configured_profile_is_known_without_counted_data(self, route, table):
        table.put_item(Item={'pk': 'SETTINGS#sources', 'sk': 'config', 'sources': [{'id': 'support_tickets'}]})
        response, _ = route('POST', '/settings/erasure', body=_whole('support_tickets'))
        assert response['statusCode'] == 202

    @pytest.mark.usefixtures('invoke')
    @pytest.mark.parametrize(('body', 'error'), [
        ({'field': 'source', 'value': 'tickets', 'legal_basis': BASIS}, 'confirm must repeat the source id'),
        (_whole('tickets', confirm='ticket'), 'confirm must repeat the source id'),
        (_whole('tickets', confirm='TICKETS'), 'confirm must repeat the source id'),
        (_whole('tickets', source='web'), 'source must equal value when field is source'),
        (_whole('Bad Id'), 'value must be a source id when field is source'),
        (_whole('nobody'), 'Unknown source'),
    ])
    def test_an_unconfirmed_or_unknown_source_is_400(self, route, invoke, table, body, error):
        _counted(table, 'tickets')
        response, answer = route('POST', '/settings/erasure', body=body)
        assert (response['statusCode'], answer['error']) == (400, error)
        invoke.assert_not_called()

    @pytest.mark.usefixtures('invoke')
    @pytest.mark.parametrize('status', ['queued', 'running'])
    def test_a_live_erasure_of_the_source_is_409(self, route, table, status):
        _counted(table, 'tickets')
        table.put_item(Item={'pk': 'JOB#erasure', 'sk': 'er_000000000001', 'job_id': 'er_000000000001',
                             'status': status, 'field': 'author', 'source': 'tickets',
                             'created_at': datetime.now(UTC).isoformat()})
        response, _ = route('POST', '/settings/erasure', body=_whole('tickets'))
        assert response['statusCode'] == 409

    @pytest.mark.usefixtures('invoke')
    def test_a_finished_other_source_or_stalled_job_does_not_block(self, route, table):
        _counted(table, 'tickets')
        stalled = (datetime.now(UTC) - timedelta(hours=2)).isoformat()
        for n, (status, source, moved) in enumerate([
            ('completed', 'tickets', datetime.now(UTC).isoformat()),
            ('running', 'web', datetime.now(UTC).isoformat()),
            ('running', 'tickets', stalled),
        ]):
            table.put_item(Item={'pk': 'JOB#erasure', 'sk': f'er_00000000000{n}', 'job_id': f'er_00000000000{n}',
                                 'status': status, 'field': 'source', 'source': source,
                                 'created_at': stalled, 'progress_at': moved})
        response, _ = route('POST', '/settings/erasure', body=_whole('tickets'))
        assert response['statusCode'] == 202

    @pytest.mark.usefixtures('invoke')
    def test_the_list_names_the_erasable_sources(self, route, table):
        _counted(table, 'web_trustpilot_example_air')
        table.put_item(Item={'pk': 'SETTINGS#sources', 'sk': 'config', 'sources': [{'id': 'support_tickets'}]})
        _, body = route('GET', '/settings/erasure')
        assert body['sources'] == ['support_tickets', 'web_trustpilot_example_air']

    @pytest.mark.usefixtures('invoke')
    def test_a_whole_source_erasure_is_admin_only(self, route, table):
        _counted(table, 'tickets')
        response, _ = route('POST', '/settings/erasure', body=_whole('tickets'), claims=USER_CLAIMS)
        assert response['statusCode'] == 403


def _lock_row(table, source: str) -> dict:
    """``source``'s erasure lock row (fails the test when there is none)."""
    item = table.get_item(Key=source_lock_key(source)).get('Item')
    assert isinstance(item, dict)
    return item


@pytest.mark.usefixtures('table')
class TestWholeSourceErasureLock:
    """The conditional lock row closes the race the live-job check leaves open."""

    @pytest.mark.usefixtures('invoke')
    def test_a_start_takes_the_lock_and_the_job_list_never_shows_it(self, route, table):
        _counted(table, 'tickets')
        response, body = route('POST', '/settings/erasure', body=_whole('tickets'))
        assert response['statusCode'] == 202
        lock = _lock_row(table, 'tickets')
        assert lock['job_id'] == body['job']['job_id']
        assert 'released_at' not in lock
        _, listed = route('GET', '/settings/erasure')
        assert [job['job_id'] for job in listed['jobs']] == [body['job']['job_id']]

    def test_a_second_concurrent_start_is_409_and_starts_nothing(self, route, invoke, table):
        """Both passed the live-job check (no job row yet); the held lock refuses the second."""
        _counted(table, 'tickets')
        table.put_item(Item={**source_lock_key('tickets'), 'source': 'tickets', 'job_id': 'er_000000000009',
                             'locked_at': datetime.now(UTC).isoformat()})
        response, body = route('POST', '/settings/erasure', body=_whole('tickets'))
        assert (response['statusCode'], body['error']) == (409, 'An erasure of this source is already running')
        invoke.assert_not_called()
        assert _lock_row(table, 'tickets')['job_id'] == 'er_000000000009'
        _, listed = route('GET', '/settings/erasure')
        assert listed['jobs'] == []

    @pytest.mark.usefixtures('invoke')
    def test_a_stale_or_released_lock_is_taken_over(self, route, table):
        _counted(table, 'tickets')
        _counted(table, 'web')
        stale = (datetime.now(UTC) - STALE_AFTER - timedelta(minutes=1)).isoformat()
        table.put_item(Item={**source_lock_key('tickets'), 'source': 'tickets', 'job_id': 'er_000000000001',
                             'locked_at': stale})
        table.put_item(Item={**source_lock_key('web'), 'source': 'web', 'job_id': 'er_000000000002',
                             'locked_at': datetime.now(UTC).isoformat(), 'released_at': stale})
        for source in ('tickets', 'web'):
            response, body = route('POST', '/settings/erasure', body=_whole(source))
            assert response['statusCode'] == 202
            lock = _lock_row(table, source)
            assert lock['job_id'] == body['job']['job_id']
            assert 'released_at' not in lock

    def test_a_failed_invoke_releases_the_lock(self, route, invoke, table):
        _counted(table, 'tickets')
        invoke.side_effect = RuntimeError('down')
        response, _ = route('POST', '/settings/erasure', body=_whole('tickets'))
        assert response['statusCode'] == 500
        assert _lock_row(table, 'tickets')['released_at']
        invoke.side_effect = None
        response, _ = route('POST', '/settings/erasure', body=_whole('tickets'))
        assert response['statusCode'] == 202

    @pytest.mark.usefixtures('invoke')
    def test_an_id_erasure_takes_no_lock(self, route, table):
        response, _ = route('POST', '/settings/erasure', body={'field': 'author', 'legal_basis': BASIS, 'value': 'x'})
        assert response['statusCode'] == 202
        assert table.scan()['Count'] == 1


@pytest.mark.usefixtures('table')
class TestKnownSourcesCache:
    def test_counted_sources_are_deduped_keys_only_and_read_once_per_ttl(self, table):
        for day in ('2026-01-01', '2026-01-02', '2026-01-03'):
            table.put_item(Item={'pk': 'METRIC#daily_source#tickets', 'sk': day, 'metric_type': 'source'})
        _counted(table, 'web')
        query = MagicMock(wraps=table.query)
        with patch.object(table, 'query', query):
            assert source_erasure.known_sources(table, ['support']) == ['support', 'tickets', 'web']
            assert source_erasure.known_sources(table, []) == ['tickets', 'web']
        assert query.call_count == 1
        assert query.call_args.kwargs['ProjectionExpression'] == 'pk'

    def test_the_memo_expires_after_its_ttl(self, table):
        _counted(table, 'tickets')
        with patch.object(source_erasure.time, 'monotonic', return_value=1_000.0):
            assert source_erasure.known_sources(table, []) == ['tickets']
        _counted(table, 'web')
        with patch.object(source_erasure.time, 'monotonic', return_value=1_030.0):
            assert source_erasure.known_sources(table, []) == ['tickets']
        later = 1_000.0 + source_erasure.KNOWN_SOURCES_TTL_SECONDS + 1
        with patch.object(source_erasure.time, 'monotonic', return_value=later):
            assert source_erasure.known_sources(table, []) == ['tickets', 'web']

    def test_the_memo_holds_at_most_its_cap_of_scopes_the_oldest_written_going_first(self):
        """7.613.00's review: every workspace's admin now fills an entry (``person_sources``), so the warm container's memo
        is bounded: at most ``COUNTED_SOURCES_MAX_SCOPES`` entries, the oldest written dropped first."""
        cap = source_erasure.COUNTED_SOURCES_MAX_SCOPES
        tables = [MagicMock(name=f't{n}', query=MagicMock(return_value={'Items': []})) for n in range(cap + 5)]
        for n, fake in enumerate(tables):
            fake.name = f'voc-aggregates-{n}'
        with patch.object(source_erasure.time, 'monotonic', return_value=1_000.0):
            for fake in tables:
                source_erasure.known_sources(fake, [])
        names = [key.split('#')[0] for key in source_erasure.counted_sources_cache]
        assert (len(names), names[0], names[-1]) == (cap, f'voc-aggregates-{5}', f'voc-aggregates-{cap + 4}')

    def test_an_expired_entry_leaves_the_memo_when_another_is_written(self, table):
        _counted(table, 'tickets')
        other = MagicMock(query=MagicMock(return_value={'Items': []}))
        other.name = 'voc-aggregates-other'
        with patch.object(source_erasure.time, 'monotonic', return_value=1_000.0):
            source_erasure.known_sources(table, [])
        later = 1_000.0 + source_erasure.KNOWN_SOURCES_TTL_SECONDS + 1
        with patch.object(source_erasure.time, 'monotonic', return_value=later):
            source_erasure.known_sources(other, [])
        assert [key.split('#')[0] for key in source_erasure.counted_sources_cache] == ['voc-aggregates-other']


def test_an_erasure_jobs_rekey_secret_is_never_in_its_view():
    """B5: the job row's own secret (``rekey_key``, the key of the +1s it re-keys: jobs/retention/runs.py
    ``claim_erasure_job``) is not one of the view's fields, so the settings route never answers it."""
    secret = 'ab' * 32
    view = settings_handler.erasure_job_view({'job_id': 'er_000000000001', 'status': 'running',
                                              'rekey_key': secret})
    assert view['job_id'] == 'er_000000000001'
    assert 'rekey_key' not in view
    assert secret not in str(view)

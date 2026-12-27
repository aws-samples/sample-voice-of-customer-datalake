"""A design reference's read tells whoever started it that it ended (8.00.00, G260; docs/realtime.md → Channels).

The settings API names the read's starter in the worker's event (``started_by``): the verified caller's sub, from the
request's authorizer claims, never a field of the body. Each worker that ends a read (the settings worker twin's
``process_reference_event``, on both of its paths, and the live-website capture) sends that person
``{type: 'job', job_id: <ref id>, job_type: 'design_reference', status}`` on their ``jobs`` channel
(shared/design_references.py ``notify_reference_read``, through shared/job_notices.py), so the design system section
re-reads the references at once. An event naming nobody, or a read that never ran (skipped), tells no one.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import MagicMock, call, patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws

import settings_handler
from settings_handler import lambda_handler
from shared import design_references, job_notices
from shared.project_request_scope import DEPLOYMENT
from shared.test.moto_tables import create_pk_sk_table

REF_ID: Final = 'ref_0123456789ab'
STARTER: Final = 'sub-ada'
ADMIN: Final = {'sub': 'admin-sub', 'cognito:username': 'alice', 'cognito:groups': 'admins'}
#: The settings worker's refresh event, naming its starter (the deployment's reference: no workspace_id).
EVENT: Final = {'action': 'design_reference_refresh', 'ref_id': REF_ID, 'started_by': STARTER}
REFERENCE: Final = {'id': REF_ID, 'kind': 'github', 'status': 'pending', 'url': 'https://github.com/acme/ui'}


def _notice(status: str) -> Any:
    """The publish a notice of ``status`` is: STARTER's jobs channel, ids and the status only."""
    return call('jobs', STARTER, {'type': 'job', 'job_id': REF_ID, 'job_type': 'design_reference', 'status': status})


@pytest.fixture
def published():
    """The Event API publish, recorded (shared/realtime.py: what job_notices.notify sends through)."""
    with patch.object(job_notices.realtime, 'publish', return_value=True) as publish:
        yield publish


# ── notify_reference_read ─────────────────────────────────────────────────────────────────────────────────────────

class TestNotifyReferenceRead:
    def test_the_starter_hears_the_reads_end_on_their_jobs_channel(self, published):
        design_references.notify_reference_read(EVENT, REF_ID, 'ready')
        assert published.call_args_list == [_notice('ready')]

    @pytest.mark.parametrize('event', [
        {'action': 'design_reference_refresh', 'ref_id': REF_ID},
        {**EVENT, 'started_by': ''},
        {**EVENT, 'started_by': 42},
    ], ids=['no starter', 'empty', 'not a string'])
    def test_an_event_naming_nobody_tells_no_one(self, published, event):
        design_references.notify_reference_read(event, REF_ID, 'ready')
        published.assert_not_called()

    def test_the_job_type_and_the_events_field_are_the_ones_the_spa_and_the_api_use(self):
        assert (design_references.DESIGN_REFERENCE_JOB_TYPE, design_references.STARTED_BY_FIELD) == (
            'design_reference', 'started_by')


# ── process_reference_event: both paths ───────────────────────────────────────────────────────────────────────────

@pytest.fixture
def stored(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """The deployment's reference REF_ID is stored (the read finds it); its outcome writes are recorded."""
    monkeypatch.setattr(design_references, 'get_reference',
                        lambda _table, ref_id, *, workspace: dict(REFERENCE) if ref_id == REF_ID and workspace is None
                        else None)
    record = MagicMock(name='record_outcome')
    monkeypatch.setattr(design_references, 'record_outcome', record)
    return record


class TestTheSettingsWorkersRead:
    @pytest.mark.usefixtures('stored')
    @pytest.mark.parametrize('status', ['ready', 'error'])
    def test_a_processed_read_tells_its_starter_its_status(self, published, monkeypatch, status):
        processed: list = []
        monkeypatch.setattr(design_references, 'process_reference',
                            lambda _table, item, _deps: processed.append(item['id']) or {'status': status})
        answer = design_references.process_reference_event(MagicMock(), EVENT, lambda _scope, _kind: MagicMock())
        assert (answer, processed, published.call_args_list) == ({'status': status}, [REF_ID], [_notice(status)])

    def test_a_read_whose_collaborator_is_unavailable_records_the_error_and_tells_its_starter(
            self, published, stored, monkeypatch):
        monkeypatch.setattr(design_references, 'process_reference',
                            MagicMock(side_effect=AssertionError('nothing is read without its collaborators')))

        def unavailable(_scope: object, _kind: object) -> design_references.ProcessDeps:
            raise design_references.DepsUnavailable('The design-tool tokens could not be read; try Fetch again')

        answer = design_references.process_reference_event(MagicMock(), EVENT, unavailable)
        assert answer == {'status': 'error'}
        assert stored.call_args.args[2]['status'] == 'error'
        assert published.call_args_list == [_notice('error')]

    @pytest.mark.usefixtures('stored')
    def test_a_processed_read_nobody_started_tells_no_one(self, published, monkeypatch):
        monkeypatch.setattr(design_references, 'process_reference', lambda *_args: {'status': 'ready'})
        event = {key: value for key, value in EVENT.items() if key != 'started_by'}
        assert design_references.process_reference_event(MagicMock(), event, lambda *_args: MagicMock()) == {
            'status': 'ready'}
        published.assert_not_called()

    @pytest.mark.parametrize('event', [
        {**EVENT, 'ref_id': 'ref_0000000000ff'},
        {**EVENT, 'workspace_id': 'junk'},
    ], ids=['no such reference', 'no valid workspace'])
    @pytest.mark.usefixtures('stored')
    def test_a_skipped_read_tells_no_one(self, published, event):
        answer = design_references.process_reference_event(MagicMock(), event, lambda *_args: MagicMock())
        assert answer == {'status': 'skipped'}
        published.assert_not_called()

    def test_an_archived_reference_is_skipped_and_tells_no_one(self, published, monkeypatch):
        monkeypatch.setattr(design_references, 'get_reference',
                            lambda *_args, **_kwargs: {**REFERENCE, 'status': 'archived'})
        answer = design_references.process_reference_event(MagicMock(), EVENT, lambda *_args: MagicMock())
        assert answer == {'status': 'skipped'}
        published.assert_not_called()


# ── The settings API: started_by is the verified caller ──────────────────────────────────────────────────────────

@pytest.fixture
def table():
    """The aggregates table (moto) behind the handler, with the deployment's github and website references."""
    with mock_aws():
        aggregates = create_pk_sk_table('test-aggregates')
        for ref_id, kind, url in ((REF_ID, 'github', 'https://github.com/acme/ui'),
                                  ('ref_0000000000b1', 'website', 'https://www.example.com/')):
            aggregates.put_item(Item={'pk': 'SETTINGS#design_system', 'sk': f'REF#{ref_id}', 'id': ref_id,
                                      'kind': kind, 'title': 't', 'url': url, 'status': 'ready',
                                      'created_at': '2026-12-01T00:00:00+00:00'})
        with patch.object(settings_handler, 'aggregates_table', aggregates):
            yield aggregates


@pytest.fixture
def invoke():
    with patch.object(settings_handler, 'invoke_lambda_async') as mock_invoke, \
            patch.object(settings_handler, 'DESIGN_CAPTURE_FUNCTION', 'voc-design-capture'), \
            patch.dict('os.environ', {'AWS_LAMBDA_FUNCTION_NAME': 'voc-settings-api'}):
        yield mock_invoke


def _call(api_gateway_event, lambda_context, method: str, path: str, body: dict | None = None) -> tuple[dict, Any]:
    return call_route(lambda_handler, api_gateway_event, lambda_context, method=method, path=path, body=body,
                      claims=ADMIN)


@pytest.mark.usefixtures('table')
class TestTheStarterTheApiNames:
    def test_a_new_links_read_names_the_verified_caller_never_the_bodys_field(
            self, api_gateway_event, lambda_context, invoke):
        response, body = _call(api_gateway_event, lambda_context, 'POST', '/settings/design-system/references', {
            'kind': 'github', 'title': 'Repo', 'url': 'https://github.com/acme/other', 'started_by': 'sub-mallory'})
        assert response['statusCode'] == 201
        invoke.assert_called_once_with('voc-settings-api', {
            'action': 'design_reference_refresh', 'ref_id': body['reference']['id'], 'started_by': 'admin-sub'})

    def test_a_refresh_names_the_verified_caller_never_the_bodys_field(self, api_gateway_event, lambda_context, invoke):
        response, _ = _call(api_gateway_event, lambda_context, 'POST',
                            f'/settings/design-system/references/{REF_ID}/refresh', {'started_by': 'sub-mallory'})
        assert response['statusCode'] == 202
        invoke.assert_called_once_with('voc-settings-api', {
            'action': 'design_reference_refresh', 'ref_id': REF_ID, 'started_by': 'admin-sub'})

    def test_a_websites_refresh_names_the_verified_caller_to_the_capture(
            self, api_gateway_event, lambda_context, invoke):
        response, _ = _call(api_gateway_event, lambda_context, 'POST',
                            '/settings/design-system/references/ref_0000000000b1/refresh')
        assert response['statusCode'] == 202
        invoke.assert_called_once_with('voc-design-capture', {
            'action': 'design_capture', 'ref_id': 'ref_0000000000b1', 'started_by': 'admin-sub'})


class TestStartingWithoutAStarter:
    def test_a_start_naming_nobody_puts_no_started_by_in_the_event(self, monkeypatch):
        monkeypatch.setenv('AWS_LAMBDA_FUNCTION_NAME', 'voc-settings-api')
        monkeypatch.delenv('ASSIST_WORKER_FUNCTION', raising=False)
        with patch.object(settings_handler, 'invoke_lambda_async') as invoke:
            settings_handler._start_reference_refresh(MagicMock(), REF_ID, 'github', DEPLOYMENT)
        invoke.assert_called_once_with('voc-settings-api', {'action': 'design_reference_refresh', 'ref_id': REF_ID})

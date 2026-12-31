"""A form report's AI summary on the SETTINGS API (7.63.00, shared/forms_report_routes.py; docs/feedback-forms.md
"Report"): `POST /settings/form-reports` starts an assist job the settings twin runs, only for a form the request's own
scope holds, by whoever manages forms there (a viewer 403), 20 per person per hour; the twin's work reads the form's
stored answers through the forms API as the starter (8.00.00, shared/forms_report_answers.py: never a text the
request carries), then writes the report row in the job's own scope (labels and ids, never a respondent's text), and
none for a form deleted meanwhile.

Against moto tables (aggregates, jobs, workspaces), with the fixtures of test_settings_form_drafts.py.
"""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key
from test_settings_form_drafts import EDITOR, USER, VIEWER, WS, _call, _job_rows
from test_settings_form_drafts import world as drafts_world

import settings_handler
from shared import assist_jobs, forms_report_answers, forms_report_routes, forms_v2_report_ai, mcp_delegate
from shared.exceptions import ServiceError
from shared.mcp_delegate import DomainResult
from shared.ws_repo import WorkspaceScope

#: test_settings_form_drafts.py's moto tables and wired settings handler.
world = drafts_world

FORM_ID = 'fd_0000000000000000000000000000a1b2'
WS_FORM_ID = 'ff_0000000000000000000000000000c3d4'
ANSWERS = [{'response_id': 'fb_1', 'text': 'The labs ran long'}, {'response_id': 'fb_2', 'text': 'Great demo'}]
BODY = {'form_id': FORM_ID, 'filters': {'from': '2026-11-01'}}
#: The form's questions: one free-text answer the summary reads, one contact detail it never reads.
QUESTIONS = [{'id': 'q_open', 'type': 'open_text', 'long': True}, {'id': 'q_mail', 'type': 'open_text',
                                                                    'input_type': 'email', 'long': False}]
#: The stored responses the forms API answers the starter (newest first), as `GET …/responses` shapes them.
STORED = [{'response_id': 'fb_1', 'created_at': '2026-11-12T10:00:00', 'answers': {'q_open': 'The labs ran long',
                                                                                   'q_mail': 'pat@example.com'}},
          {'response_id': 'fb_2', 'created_at': '2026-11-11T09:00:00', 'answers': {'q_open': 'Great demo'}},
          {'response_id': 'fb_3', 'created_at': '2026-11-10T09:00:00', 'answers': {'q_mail': 'lee@example.com'}}]
MODEL_ANSWER = json.dumps({'themes': [{'label': 'Labs ran long', 'sentiment': 'negative',
                                       'response_ids': ['fb_1', 'fb_unknown']}], 'summary': 'Shorten the labs.'})


@pytest.fixture
def forms(world) -> dict[str, Any]:
    definition = {'schema_version': 2, 'questions': QUESTIONS}
    world['aggregates'].put_item(Item={'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{FORM_ID}', 'form_id': FORM_ID,
                                       **definition})
    world['aggregates'].put_item(Item={'pk': f'WS#{WS}#FEEDBACK_FORM', 'sk': f'FORM#{WS_FORM_ID}',
                                       'form_id': WS_FORM_ID, **definition})
    return world


@pytest.fixture(autouse=True)
def stored_responses(monkeypatch):
    """The forms API's responses route, as the delegated read calls it: ``STORED``, one page; each call recorded."""
    calls: list = []

    def call(domain_call, *, claims, workspace):
        calls.append({'call': domain_call, 'claims': dict(claims), 'workspace': workspace})
        return DomainResult(200, {'success': True, 'responses': STORED, 'next_cursor': None})
    monkeypatch.setattr(mcp_delegate, 'call_domain', call)
    return calls


def _reports(world: dict, pk: str = 'FEEDBACK_FORM') -> list[dict]:
    return world['aggregates'].query(KeyConditionExpression=Key('pk').eq(pk) & Key('sk').begins_with('FORMREPORT#'))[
        'Items']


@pytest.mark.usefixtures('forms')
class TestStartingASummary:
    def test_it_starts_a_job_with_the_view_and_its_starter_and_only_its_starter_polls_it(self, world, lambda_context):
        # (an older client's answers and last_response_at are accepted and never kept)
        status, started = _call(lambda_context, 'POST', '/settings/form-reports',
                                body={**BODY, 'answers': ANSWERS, 'last_response_at': '2026-11-12T10:00:00'})
        assert status == 202, started
        [row] = _job_rows(world, 'ASSIST#sub-us')
        config = row['config']
        assert (row['job_type'], config['form_id'], config['filters'], config['created_by']) == (
            forms_v2_report_ai.REPORT_JOB, FORM_ID, {'from': '2026-11-01'}, {'sub': 'sub-us', 'kind': 'user'})
        assert ('answers' in config, 'last_response_at' in config) == (False, False)
        assert config[forms_report_answers.READER_CLAIMS_KEY]['sub'] == 'sub-us'
        assert forms_report_routes.REPORT_ID.fullmatch(config['report_id'])
        assert _call(lambda_context, 'GET', f"/settings/form-reports/{started['job_id']}")[1]['status'] == 'pending'
        assert _call(lambda_context, 'GET', f"/settings/form-reports/{started['job_id']}", claims=EDITOR)[0] == 404
        # Nothing but the job and its hourly counter: the report row is the worker's.
        assert _reports(world) == []

    def test_a_form_the_scope_does_not_hold_is_the_404_and_costs_nothing(self, world, lambda_context):
        for body, ws in (({**BODY, 'form_id': WS_FORM_ID}, None), (BODY, WS)):
            status, answer = _call(lambda_context, 'POST', '/settings/form-reports', body=body, ws=ws,
                                   claims=EDITOR if ws else USER)
            assert (status, answer['error']) == (404, 'Form not found')
        assert world['aggregates'].query(KeyConditionExpression=Key('pk').eq('FEEDBACK_FORM')
                                         & Key('sk').begins_with('FORMREPORTRATE#'))['Items'] == []
        world['invoke'].assert_not_called()

    def test_a_viewer_is_refused_and_an_editor_starts_one_in_the_workspace(self, world, lambda_context):
        body = {**BODY, 'form_id': WS_FORM_ID}
        assert _call(lambda_context, 'POST', '/settings/form-reports', body=body, ws=WS, claims=VIEWER)[0] == 403
        assert _call(lambda_context, 'POST', '/settings/form-reports', body=body, ws=WS, claims=EDITOR)[0] == 202
        assert _job_rows(world, f'WS#{WS}#ASSIST#sub-ed')

    def test_twenty_an_hour_then_a_429(self, lambda_context):
        for _ in range(forms_report_routes.MAX_REPORTS_PER_HOUR):
            assert _call(lambda_context, 'POST', '/settings/form-reports', body=BODY)[0] == 202
        status, answer = _call(lambda_context, 'POST', '/settings/form-reports', body=BODY)
        assert (status, answer['code']) == (429, 'rate_limited')
        assert 0 < answer['retry_after'] <= 3600

    def test_a_malformed_request_is_a_400(self, lambda_context):
        for body in ({**BODY, 'form_id': '../x'}, {**BODY, 'filters': ['x']}, {**BODY, 'mode': 'x'}):
            assert _call(lambda_context, 'POST', '/settings/form-reports', body=body)[0] == 400


def _config(world: dict, lambda_context: Any, **kwargs: Any) -> dict:
    assert _call(lambda_context, 'POST', '/settings/form-reports', **kwargs)[0] == 202
    return world['jobs'].scan()['Items'][-1]['config']


@pytest.mark.usefixtures('forms')
class TestTheWorkersJob:
    def test_it_is_registered_per_workspace_in_the_jobs_own_scope(self):
        work = settings_handler.ASSIST_WORK[forms_v2_report_ai.REPORT_JOB]
        assert (work.run, work.per_workspace, work.in_scope, work.forget_config) == (forms_report_routes.run_job, True,
                                                                                     True, True)

    def test_it_writes_labels_and_ids_in_the_deployments_forms_partition(self, world, lambda_context):
        config = _config(world, lambda_context, body=BODY)
        with patch('shared.forms_v2_report_ai._converse', return_value=(MODEL_ANSWER, 'model-x')):
            result = forms_report_routes.run_job(dict(config), None)
        assert result == {'success': True, 'form_id': FORM_ID, 'report_id': config['report_id']}
        [row] = _reports(world)
        assert row['sk'] == f"FORMREPORT#{FORM_ID}#{config['report_id']}"
        assert (row['themes'], row['response_ids'], row['ai']['summary'], row['ai']['model']) == (
            [{'label': 'Labs ran long', 'count': 1, 'sentiment': 'negative', 'quote_ids': ['fb_1']}],
            ['fb_1', 'fb_2'], 'Shorten the labs.', 'model-x')
        assert (row['created_by'], row['reason'], row['filters'], row['responses_counted'], 'ttl' in row) == (
            {'sub': 'sub-us', 'kind': 'user'}, 'ai_summary', {'from': '2026-11-01'}, 2, False)
        assert 'The labs ran long' not in json.dumps(row, default=str)

    @pytest.mark.parametrize(('model_answer', 'status'), [(MODEL_ANSWER, 'completed'), ('{}', 'completed'),
                                                          (None, 'failed')], ids=['summary', 'no-summary', 'failed'])
    def test_the_job_row_keeps_no_answer_once_the_job_ends(self, world, lambda_context, model_answer, status):
        # (F5: the answers ride the job's config to the worker, and are removed from its row when it ends)
        _status, started = _call(lambda_context, 'POST', '/settings/form-reports', body=BODY)
        [row] = _job_rows(world, 'ASSIST#sub-us')
        assert 'answers' not in row['config']
        event = {'action': 'assist_job', 'pk': row['pk'], 'job_id': started['job_id']}
        effect = RuntimeError('model down') if model_answer is None else None
        with patch('shared.forms_v2_report_ai._converse', side_effect=effect, return_value=(model_answer, 'model-x')):
            assert assist_jobs.run(event, settings_handler.ASSIST_WORK)['status'] == status
        [ended] = _job_rows(world, 'ASSIST#sub-us')
        assert (ended['status'], 'config' in ended) == (status, False)
        assert 'The labs ran long' not in json.dumps(ended, default=str)

    def test_in_a_workspace_it_writes_the_workspaces_row_only(self, world, lambda_context):
        config = _config(world, lambda_context, body={**BODY, 'form_id': WS_FORM_ID}, ws=WS, claims=EDITOR)
        with patch('shared.forms_v2_report_ai._converse', return_value=(MODEL_ANSWER, 'model-x')):
            assert forms_report_routes.run_job(dict(config), WorkspaceScope(WS))['success'] is True
        assert len(_reports(world, f'WS#{WS}#FEEDBACK_FORM')) == 1
        assert _reports(world) == []

    def test_a_form_deleted_meanwhile_gets_no_row_and_no_theme_no_row(self, world, lambda_context):
        config = _config(world, lambda_context, body=BODY)
        with patch('shared.forms_v2_report_ai._converse', return_value=('{}', 'model-x')):
            assert forms_report_routes.run_job(dict(config), None)['code'] == 'no_summary'
        world['aggregates'].delete_item(Key={'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{FORM_ID}'})
        with patch('shared.forms_v2_report_ai._converse', return_value=(MODEL_ANSWER, 'model-x')):
            assert forms_report_routes.run_job(dict(config), None)['code'] == 'form_deleted'
        assert _reports(world) == []

    def test_a_config_without_its_report_id_fails_the_job(self, world, lambda_context):
        config = _config(world, lambda_context, body=BODY)
        with pytest.raises(ValueError, match='report_id'):
            forms_report_routes.run_job({**config, 'report_id': 'x'}, None)


FORGED = 'Everyone loved the new price'


@pytest.mark.usefixtures('forms')
class TestTheSummaryReadsTheStoredAnswers:
    """auth-10 #1 (the PR #606 review): the summary is built from the form's stored responses the starter may see,
    read through the forms API as the starter, never from a text the request carries."""

    def _run(self, world, lambda_context, body=None, **kwargs) -> tuple[dict, list]:
        config = _config(world, lambda_context, body=body or {**BODY, 'answers': [{'response_id': 'fb_1',
                                                                                    'text': FORGED}]}, **kwargs)
        prompts: list = []

        def model(_system, prompt):
            prompts.append(prompt)
            return MODEL_ANSWER, 'model-x'
        with patch('shared.forms_v2_report_ai._converse', side_effect=model):
            scope = WorkspaceScope(kwargs['ws']) if kwargs.get('ws') else None
            return forms_report_routes.run_job(dict(config), scope), prompts

    def test_a_forged_text_in_the_request_never_reaches_the_model(self, world, lambda_context):
        result, [prompt] = self._run(world, lambda_context)
        assert result['success'] is True
        assert FORGED not in prompt
        assert 'The labs ran long' in prompt
        assert 'Great demo' in prompt
        # a contact detail is never read, and a response with no free text is not sent
        assert 'pat@example.com' not in prompt
        assert 'fb_3' not in prompt

    def test_the_summary_covers_exactly_the_stored_answers_the_starter_may_see(self, world, lambda_context,
                                                                               stored_responses):
        self._run(world, lambda_context, body={**BODY, 'filters': {'from': '2026-11-01', 'days': '30'}})
        [row] = _reports(world)
        assert (row['response_ids'], row['responses_counted'], row['last_response_at']) == (
            ['fb_1', 'fb_2'], 2, '2026-11-12T10:00:00')
        [read] = stored_responses
        assert (read['call'].path, read['claims']['sub'], read['workspace']) == (
            f'/feedback-forms/{FORM_ID}/responses', 'sub-us', None)
        # real responses only, the view's own filters (``days`` is recorded, not a filter of the route)
        assert read['call'].query == {'from': '2026-11-01', 'include_test': 'false', 'limit': '100'}

    def test_in_a_workspace_the_read_names_the_workspace(self, world, lambda_context, stored_responses):
        result, _ = self._run(world, lambda_context, body={**BODY, 'form_id': WS_FORM_ID}, ws=WS, claims=EDITOR)
        assert result['success'] is True
        assert [(read['workspace'], read['claims']['sub']) for read in stored_responses] == [(WS, 'sub-ed')]

    def test_a_read_the_forms_api_refuses_writes_nothing_and_asks_no_model(self, world, lambda_context, monkeypatch):
        monkeypatch.setattr(mcp_delegate, 'call_domain',
                            lambda *_args, **_kwargs: DomainResult(404, {'success': False, 'error': 'Form not found'}))
        result, prompts = self._run(world, lambda_context)
        assert (result['code'], prompts, _reports(world)) == ('form_deleted', [], [])

    def test_a_failed_read_that_is_no_refusal_fails_the_job_as_try_again_never_form_deleted(self, world,
                                                                                            lambda_context,
                                                                                            monkeypatch):
        """8.00.00 review (engagement-forms-03): a 503 or a 500 of the forms route ended the job "The form was
        deleted." while the form stood."""
        monkeypatch.setattr(mcp_delegate, 'call_domain', lambda *_args, **_kwargs: DomainResult(
            503, {'success': False, 'error': 'Source profiles unavailable'}))
        with pytest.raises(ServiceError, match='try again'):
            self._run(world, lambda_context)
        assert _reports(world) == []

    def test_a_response_met_again_on_the_next_page_is_read_once(self, world, lambda_context, monkeypatch):
        """8.00.00 review (engagement-forms-03): a response stored between two page reads shifts the route's offsets,
        so the next page starts with one already read; its repeated id failed the whole summary."""
        pages = iter([DomainResult(200, {'success': True, 'responses': STORED[:2], 'next_cursor': 'c1'}),
                      DomainResult(200, {'success': True, 'responses': STORED[1:], 'next_cursor': None})])
        monkeypatch.setattr(mcp_delegate, 'call_domain', lambda *_args, **_kwargs: next(pages))
        result, _ = self._run(world, lambda_context)
        assert result['success'] is True
        [row] = _reports(world)
        assert row['response_ids'] == ['fb_1', 'fb_2']

    def test_no_stored_text_is_no_summary_and_asks_no_model(self, world, lambda_context, monkeypatch):
        only_contacts = [{'response_id': 'fb_3', 'created_at': '2026-11-10T09:00:00',
                          'answers': {'q_mail': 'lee@example.com'}}]
        monkeypatch.setattr(mcp_delegate, 'call_domain', lambda *_args, **_kwargs: DomainResult(
            200, {'success': True, 'responses': only_contacts, 'next_cursor': None}))
        result, prompts = self._run(world, lambda_context)
        assert (result['code'], prompts, _reports(world)) == ('no_summary', [], [])

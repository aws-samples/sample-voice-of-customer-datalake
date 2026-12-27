"""8.01.00 (G180): the routes leave the feedback-board flag out, so the job inherits it from what it builds on, for an
autonomous caller that names none, "Pursue" and a merge that names none; a person's request keeps its default, off
(shared/feature_request_context.py, docs/project-workspace.md → Feature requests from the feedback boards)."""
import json
from typing import Any
from unittest.mock import patch

import pytest
from admin_live import a_live_project_for_admins  # noqa: F401  (autouse: a live project for admins, 7.197.00)

from shared import decision_records
from shared.category_access import CategoryScope

SCOPE = CategoryScope(all=True, categories=frozenset())


def _config(api_gateway_event, lambda_context, path: str, body: dict[str, Any], *, autonomous: bool) -> dict:
    from projects_handler import lambda_handler
    event = api_gateway_event(method='POST', path=path, path_params={'project_id': 'p1'}, body=body)
    with patch('projects_handler._inherits_board_requests', return_value=autonomous), \
            patch('projects_handler.category_gate.scope_for_event', return_value=SCOPE), \
            patch('projects_handler._require_project_exists'), \
            patch('projects_handler._methodology_items', return_value=[]), \
            patch('projects_handler.ensure_research_feedback'), \
            patch('projects_handler.ensure_document_feedback'), \
            patch('projects_handler.create_job', return_value=('job-1', {})) as create_job, \
            patch('projects_handler.invoke_lambda_async'), \
            patch('projects_handler.boto3.client'), \
            patch.dict('os.environ', {'RESEARCH_STATE_MACHINE_ARN': 'arn:sm:research',
                                      'DOCUMENT_STATE_MACHINE_ARN': ''}):
        response = lambda_handler(event, lambda_context)
    assert response['statusCode'] == 200, json.loads(response['body'])
    return create_job.call_args.args[3]


@pytest.mark.parametrize(('autonomous', 'flag'), [(True, None), (False, False)])
def test_a_document_request_naming_no_flag(api_gateway_event, lambda_context, autonomous, flag):
    config = _config(api_gateway_event, lambda_context, '/projects/p1/document', {'doc_type': 'prd'},
                     autonomous=autonomous)
    assert config['data_sources'].get('feature_requests', None) is flag
    assert ('feature_requests' in config['data_sources']) is not autonomous


def test_a_named_flag_is_kept_for_every_caller(api_gateway_event, lambda_context):
    config = _config(api_gateway_event, lambda_context, '/projects/p1/document',
                     {'doc_type': 'prd', 'data_sources': {'feature_requests': False}}, autonomous=True)
    assert config['data_sources']['feature_requests'] is False


@pytest.mark.parametrize(('autonomous', 'present'), [(True, False), (False, True)])
def test_a_research_request_naming_no_flag(api_gateway_event, lambda_context, autonomous, present):
    config = _config(api_gateway_event, lambda_context, '/projects/p1/research', {'question': 'Why?'},
                     autonomous=autonomous)
    assert ('include_feature_requests' in config) is present


@pytest.mark.parametrize(('body', 'expected'), [
    ({}, None), ({'include_feature_requests': True}, True), ({'include_feature_requests': False}, False),
])
def test_a_merge_inherits_unless_it_names_the_flag(api_gateway_event, lambda_context, body, expected):
    config = _config(api_gateway_event, lambda_context, '/projects/p1/documents/merge',
                     {'document_ids': ['d1', 'd2'], **body}, autonomous=False)
    assert config.get('include_feature_requests') is expected
    assert 'feature_request_board_ids' not in config


def test_a_merge_refuses_a_flag_that_is_no_bool(api_gateway_event, lambda_context):
    from projects_handler import lambda_handler
    event = api_gateway_event(method='POST', path='/projects/p1/documents/merge', path_params={'project_id': 'p1'},
                              body={'include_feature_requests': 'yes'})
    with patch('projects_handler.category_gate.scope_for_event', return_value=SCOPE), \
            patch('projects_handler.create_job') as create_job:
        assert lambda_handler(event, lambda_context)['statusCode'] == 400
    create_job.assert_not_called()


def test_pursue_seeds_a_prfaq_that_inherits_the_flag():
    item = {'document_id': 'dec_1', 'title': 'Go', 'decision': {'verdict': decision_records.VERDICT_PURSUE,
                                                               'rationale': 'Families'}}
    config = decision_records.pursue_doc_config(item, {})
    assert 'feature_requests' not in config['data_sources']

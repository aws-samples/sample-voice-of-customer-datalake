"""8.00.00 (G179): a job's start records its caller's way of working on the job's config, and its writer on the
artifact (shared/artifact_ai_mode.py), for the leadership view's With AI split (docs/leadership-view.md)."""
import json
from typing import Any
from unittest.mock import patch

import pytest
from admin_live import a_live_project_for_admins  # noqa: F401  (autouse: a live project for admins, 7.197.00)

from shared import ai_mode
from shared.artifact_ai_mode import requester_mode as real_requester_mode
from shared.category_access import CategoryScope

SCOPE = CategoryScope(all=True, categories=frozenset())


def _started_config(api_gateway_event, lambda_context, path: str, body: dict[str, Any],
                    claims: dict | None = None) -> dict | None:
    from projects_handler import lambda_handler
    event = api_gateway_event(method='POST', path=path, path_params={'project_id': 'p1'}, body=body, claims=claims)
    with patch('shared.artifact_ai_mode.requester_mode', real_requester_mode), \
            patch('projects_handler.category_gate.scope_for_event', return_value=SCOPE), \
            patch('projects_handler._require_project_exists'), \
            patch('projects_handler._methodology_items', return_value=[]), \
            patch('projects_handler.ensure_document_feedback'), \
            patch('projects_handler.ensure_persona_feedback'), \
            patch('projects_handler.create_job', return_value=('job-1', {})) as create_job, \
            patch('projects_handler.invoke_lambda_async') as invoke, \
            patch.dict('os.environ', {'DOCUMENT_STATE_MACHINE_ARN': ''}):
        response = lambda_handler(event, lambda_context)
    assert response['statusCode'] in (200, 202), json.loads(response['body'])
    config = create_job.call_args.args[3] if create_job.call_args else None
    # The worker gets the same config the job row holds.
    assert config is not None
    assert config in [value for value in invoke.call_args.args[1].values()]
    return config


@pytest.mark.parametrize('mode', ['human_driven', 'ai_assisted', 'ai_driven'])
def test_a_persona_job_records_the_caller_s_way_of_working(api_gateway_event, lambda_context, mode):
    stored = ai_mode.AiMode(mode=mode, unlocked=frozenset(), saved=True)
    with patch('shared.ai_mode.get_ai_mode', return_value=stored):
        config = _started_config(api_gateway_event, lambda_context, '/projects/p1/personas/generate', {})
    assert config is not None
    assert config['ai_mode'] == mode


def test_a_client_sent_way_of_working_is_replaced_by_the_server_s(api_gateway_event, lambda_context):
    stored = ai_mode.AiMode(mode='ai_assisted', unlocked=frozenset(), saved=True)
    with patch('shared.ai_mode.get_ai_mode', return_value=stored):
        config = _started_config(api_gateway_event, lambda_context, '/projects/p1/document',
                                 {'doc_type': 'prd', 'ai_mode': 'ai_driven'})
    assert config is not None
    assert config['ai_mode'] == 'ai_assisted'


def test_a_failed_read_records_none_and_still_starts_the_job(api_gateway_event, lambda_context):
    from botocore.exceptions import ClientError
    refused = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with patch('shared.ai_mode.get_ai_mode', side_effect=refused):
        config = _started_config(api_gateway_event, lambda_context, '/projects/p1/personas/generate',
                                 {'ai_mode': 'ai_driven'})
    assert config is not None
    assert 'ai_mode' not in config

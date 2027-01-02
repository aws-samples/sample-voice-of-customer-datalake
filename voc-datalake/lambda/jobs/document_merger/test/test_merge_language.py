"""8.00.00 (Q4): the merge prompt asks for the document in the merge's ``response_language`` (the SPA sends the
reader's), the way the generator's prompts do (shared/prompts.py ``get_response_language_instruction``, on the system
prompt); before, the language decided only the illustrative quotes' marks (Q3)."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

from shared.prompts import get_response_language_instruction

pytestmark = pytest.mark.usefixtures('mock_jobs_table')


def _system_prompt(mock_dynamodb, lambda_context, sample_job_event, mock_converse, output_type: str,
                   **config: Any) -> str:
    from jobs.document_merger.handler import lambda_handler
    documents = [{'sk': 'PRD#doc_1', 'document_id': 'doc_1', 'document_type': 'prd', 'title': 'a', 'content': 'A.'},
                 {'sk': 'PRD#doc_2', 'document_id': 'doc_2', 'document_type': 'prd', 'title': 'b', 'content': 'B.'}]
    mock_dynamodb['table'].query.return_value = {'Items': documents}
    mock_converse.return_value = 'Merged.'
    event = {**sample_job_event, 'merge_config': {
        'output_type': output_type, 'title': 'Merged', 'instructions': 'Combine',
        'selected_document_ids': ['doc_1', 'doc_2'], 'selected_persona_ids': [], 'use_feedback': False, **config}}
    with patch('jobs.document_merger.handler.create_counted_project_child',
               return_value={'document_id': 'd1', 'title': 'Merged'}):
        lambda_handler(event, lambda_context)
    return mock_converse.call_args.kwargs['system_prompt']


@pytest.mark.parametrize('output_type', ['prd', 'prfaq', 'custom'])
def test_the_prompt_asks_for_the_requested_language(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse, output_type):
    from jobs.document_merger.handler import SYSTEM_PROMPTS
    prompt = _system_prompt(mock_dynamodb, lambda_context, sample_job_event, mock_converse, output_type,
                            response_language='es')
    assert prompt.startswith(SYSTEM_PROMPTS[output_type])
    assert prompt.endswith(get_response_language_instruction('es'))
    assert 'Spanish (es)' in prompt


@pytest.mark.parametrize('config', [{}, {'response_language': 'en'}, {'response_language': ''},
                                    {'response_language': 7}])
def test_english_or_no_language_leaves_the_prompt_as_it_was(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse, config):
    from jobs.document_merger.handler import SYSTEM_PROMPTS
    assert _system_prompt(mock_dynamodb, lambda_context, sample_job_event, mock_converse, 'prd',
                          **config) == SYSTEM_PROMPTS['prd']

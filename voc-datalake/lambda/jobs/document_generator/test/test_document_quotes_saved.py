"""Both save paths of a generated PR/FAQ or PRD check its quotations against the reviews its prompts held (8.00.00,
Q1; shared/document_quotes.py): one invocation, and the Step Functions gather → run_step → save, which stashes the
evidence and the language beside the step prompts. The counts are on the methodology block."""
from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from jobs.document_generator import handler as H
from jobs.document_generator.test.test_sentence_citations import (
    JOB,
    _assemble_and_save,
    _build_steps,
    _generated_item,
    _Scratch,
)
from shared.prompts import load_prompt_file
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

REVIEWS = [{'feedback_id': 'fb_a', 'original_text': 'The checkout page froze twice and I lost my whole basket',
            'source_platform': 'webscraper', 'sentiment_label': 'negative'}]
VERBATIM = '"the checkout page froze twice and I lost my whole basket"'
INVENTED = '"I booked a whole family trip in under two minutes"'
MARK = '(illustrative quote)'


@pytest.mark.usefixtures('empty_deployment_tables', 'mock_jobs_table', 'mock_prompt_steps')
def test_a_prd_generated_in_one_invocation_has_its_quotations_checked(
        mock_dynamodb, mock_converse_chain, prd_generation_event, lambda_context):
    mock_dynamodb['table'].query.return_value = {'Items': []}
    mock_converse_chain.return_value = ['Problem.', 'Solution.', f'One wrote {VERBATIM}. Maria said {INVENTED}.']
    item = _generated_item(mock_dynamodb, prd_generation_event, lambda_context, REVIEWS)
    assert item['content'] == f'One wrote {VERBATIM}[fb:fb_a]. Maria said {INVENTED} {MARK}.'
    assert item['methodology']['quotes'] == {'checked': 2, 'verbatim': 1, 'illustrative': 1}


def _gathered() -> tuple[_Scratch, MagicMock, MagicMock]:
    """The gather step of a Spanish PRD over ``REVIEWS``: its scratch, chain spec and tables."""
    scratch, spec, tables = _Scratch(), MagicMock(), MagicMock()
    spec.build_steps.return_value = [{'s': 1}]
    context = H.format_feedback_for_llm(REVIEWS)
    sample = H.FeedbackSample(context, 1, False, ('fb_a',), ('fb_a',))
    gathered = H.GatheredContext(context, 'PE', {'sources': ['webscraper']}, sample)
    _build_steps(scratch, spec, tables, gathered, {'doc_type': 'prd', 'title': 'T', 'response_language': 'es'},
                 methodology={'step': 'prd'})
    return scratch, spec, tables


def _save(scratch: _Scratch, spec: MagicMock, tables: MagicMock) -> dict:
    scratch.put(H._scratch_key(JOB, 'result_0'), f'Citó {VERBATIM}. Dijo {INVENTED}.')
    spec.assemble.side_effect = lambda output: (output.results[0], {})
    s3 = MagicMock()
    fields = _assemble_and_save(scratch, spec, tables, s3)
    cleaned = s3.delete_objects.call_args.kwargs['Delete']['Objects']
    assert {'Key': H._scratch_key(JOB, 'quote_evidence')} in cleaned
    return fields


def test_the_step_functions_save_checks_the_quotations_with_the_evidence_the_gather_step_stashed():
    scratch, spec, tables = _gathered()
    stashed = json.loads(scratch.objects[H._scratch_key(JOB, 'quote_evidence')])
    assert stashed['response_language'] == 'es'
    assert [pair[0] for pair in stashed['reviews']] == ['fb_a']
    fields = _save(scratch, spec, tables)
    assert fields['content'] == f'Citó {VERBATIM}[fb:fb_a]. Dijo {INVENTED} (cita ilustrativa).'
    assert fields['methodology'] == {'step': 'prd', 'quotes': {'checked': 2, 'verbatim': 1, 'illustrative': 1}}


def test_an_execution_gathered_before_the_evidence_was_stashed_is_saved_unchecked():
    scratch, spec, tables = _gathered()
    del scratch.objects[H._scratch_key(JOB, 'quote_evidence')]
    fields = _save(scratch, spec, tables)
    assert fields['content'] == f'Citó {VERBATIM}. Dijo {INVENTED}.'
    assert 'quotes' not in fields['methodology']


@pytest.mark.parametrize(('name', 'steps'), [
    ('prfaq-generation.json', ('customer_thinking', 'press_release', 'customer_faq', 'internal_faq')),
    ('prd-generation.json', ('problem_analysis', 'solution_design', 'prd_document'))])
def test_every_step_is_told_a_quotation_is_a_reviews_words_or_illustrative(name, steps):
    loaded = load_prompt_file(name)['steps']
    for step in steps:
        assert 'QUOTING CUSTOMERS:' in loaded[step]['system_prompt'], step
        assert 'word for word' in loaded[step]['system_prompt'], step
    if name == 'prfaq-generation.json':
        customer_quote = loaded['press_release']['user_prompt_template']
        assert 'illustrative quote in the voice of one of the personas' in customer_quote
        assert 'never to a real customer' in customer_quote

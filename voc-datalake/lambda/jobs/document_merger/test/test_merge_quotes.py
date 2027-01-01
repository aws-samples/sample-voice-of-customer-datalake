"""8.00.00 (Q3): a merged PR/FAQ or PRD has its quotations checked like a generated one (shared/document_quotes.py
``checked_merge``): a quotation found word for word in the reviews the merge prompt held is attributed, any other is
marked illustrative, and one a merged document marked or cited keeps its mark or citation; the result's methodology
block counts them (docs/project-workspace.md → Lineage, "Its quotations are checked")."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.usefixtures('mock_jobs_table')

REAL = 'the checkout page froze twice before my payment went through'
INVENTED = 'I would happily pay more for a smoother checkout every single time'
MARK = '(illustrative quote)'
REVIEWS = [
    {'feedback_id': 'fb_real', 'source_platform': 'webscraper', 'sentiment_label': 'negative',
     'original_text': f'Honestly {REAL}, so I nearly gave up.'},
    {'feedback_id': 'fb_long', 'source_platform': 'webscraper', 'sentiment_label': 'neutral',
     'original_text': 'x' * 260 + ' the words past the prompt are never shown to the model at all'},
]


def _doc(document_id: str, sk: str, content: str) -> dict[str, Any]:
    return {'sk': f'{sk}#{document_id}', 'document_id': document_id, 'document_type': sk.lower(),
            'title': document_id, 'version': 1, 'content': content}


def _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse, answer: str, *,
           documents: list[dict[str, Any]] | None = None, output_type: str = 'prd', use_feedback: bool = True,
           **config: Any) -> dict[str, Any]:
    from jobs.document_merger.handler import lambda_handler
    documents = documents or [_doc('doc_1', 'PRD', 'First.'), _doc('doc_2', 'PRFAQ', 'Second.')]
    mock_dynamodb['table'].query.return_value = {'Items': documents}
    mock_converse.return_value = answer
    event = {**sample_job_event, 'merge_config': {
        'output_type': output_type, 'title': 'Merged', 'instructions': 'Combine',
        'selected_document_ids': [doc['document_id'] for doc in documents], 'selected_persona_ids': [],
        'use_feedback': use_feedback, **config}}
    with patch('jobs.document_merger.handler.query_feedback_by_date', return_value=list(REVIEWS)):
        lambda_handler(event, lambda_context)
    return mock_dynamodb['table'].put_item.call_args.kwargs['Item']


def test_a_verbatim_quote_is_attributed_and_an_invented_one_marked(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse,
                  f'One said "{REAL.capitalize()}."\n\nAnother: "{INVENTED}".')
    assert f'"{REAL.capitalize()}."[fb:fb_real]' in item['content']
    assert f'"{INVENTED}" {MARK}' in item['content']
    assert item['methodology']['quotes'] == {'checked': 2, 'verbatim': 1, 'illustrative': 1, 'carried': 0}
    assert item['methodology']['step'] == 'prd'
    assert item['methodology']['evidence'] == 2


def test_the_words_past_what_the_prompt_showed_are_no_evidence(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    quote = 'the words past the prompt are never shown to the model'
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse, f'A review: "{quote}".')
    assert f'"{quote}" {MARK}' in item['content']
    assert '[fb:fb_long]' not in item['content']


def test_without_reviews_in_the_prompt_every_new_quotation_is_marked(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse, f'She said "{REAL}".',
                  use_feedback=False)
    assert f'"{REAL}" {MARK}' in item['content']
    assert item['methodology']['quotes'] == {'checked': 1, 'verbatim': 0, 'illustrative': 1, 'carried': 0}
    assert item['methodology']['evidence'] == 0
    assert 'no_evidence' in {warning['code'] for warning in item['methodology']['warnings']}


def test_a_quotation_a_merged_document_marked_or_cited_keeps_its_mark_or_citation(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    documents = [_doc('doc_1', 'PRD', f'Voice: "{INVENTED}" {MARK}'),
                 _doc('doc_2', 'PRFAQ', f'Quote: "{REAL}" [fb:fb_real]')]
    # The model dropped both the mark and the citation.
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse,
                  f'Voice: "{INVENTED}"\n\nQuote: "{REAL}"', documents=documents)
    assert f'"{INVENTED}" {MARK}' in item['content']
    assert f'"{REAL}"[fb:fb_real]' in item['content']
    assert item['methodology']['quotes'] == {'checked': 2, 'verbatim': 0, 'illustrative': 0, 'carried': 2}


def test_a_carried_citation_is_restored_only_for_a_review_the_merge_lists(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    documents = [_doc('doc_1', 'PRD', f'Quote: "{REAL}" [fb:fb_elsewhere]'), _doc('doc_2', 'PRFAQ', 'Second.')]
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse, f'Quote: "{REAL}"',
                  documents=documents)
    assert 'fb_elsewhere' not in item['content']


def test_a_bare_quotation_of_a_merged_document_is_judged_as_the_merges_own(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    documents = [_doc('doc_1', 'PRD', f'Voice: "{INVENTED}"'), _doc('doc_2', 'PRFAQ', 'Second.')]
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse, f'Voice: "{INVENTED}"',
                  documents=documents)
    assert f'"{INVENTED}" {MARK}' in item['content']
    assert item['methodology']['quotes']['carried'] == 0


def test_the_mark_is_in_the_requested_language(mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse, f'"{INVENTED}"',
                  output_type='prfaq', response_language='es')
    assert f'"{INVENTED}" (cita ilustrativa)' in item['content']
    assert item['methodology']['step'] == 'prfaq'


def test_a_custom_merge_is_not_checked(mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    from jobs.document_merger.handler import lambda_handler
    mock_dynamodb['table'].query.return_value = {'Items': [_doc('doc_1', 'PRD', 'a'), _doc('doc_2', 'PRD', 'b')]}
    mock_converse.return_value = f'"{INVENTED}"'
    event = {**sample_job_event, 'merge_config': {
        'output_type': 'custom', 'title': 'Notes', 'instructions': 'Combine',
        'selected_document_ids': ['doc_1', 'doc_2'], 'selected_persona_ids': [], 'use_feedback': False}}
    with patch('jobs.document_merger.handler.create_counted_project_child',
               return_value={'document_id': 'd1', 'title': 'Notes'}) as create:
        lambda_handler(event, lambda_context)
    item = create.call_args.args[3]('d1')
    assert item['content'] == f'"{INVENTED}"'
    assert 'methodology' not in item


def test_a_mark_wins_over_a_citation_when_two_merged_documents_disagree():
    from shared.document_quotes import checked_merge
    merged, counts = checked_merge([f'"{REAL}"[fb:fb_real]', f'"{REAL}" {MARK}'], f'"{REAL}"', [], ['fb_real'])
    assert merged == f'"{REAL}" {MARK}'
    assert counts.carried == 1

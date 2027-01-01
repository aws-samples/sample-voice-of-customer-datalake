"""8.00.00 (Q4): a merge's citations stay in its lineage (shared/citation_lineage.py; TENETS.md D4, D5).

A merge carries ``[fb:<id>]`` citations from the documents it merges. Retention's lineage pass reaches an artifact by
the ids it lists (``input_feedback_ids``), never by its text, so a carried citation whose review the merge did not
list escaped an erasure of that review. Now a citation of a review a merged document lists joins the merge's lineage,
after the reviews its prompt held, and a citation of any other review is removed."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.usefixtures('mock_jobs_table')

REAL = 'the checkout page froze twice before my payment went through'
REVIEWS = [{'feedback_id': 'fb_prompt', 'source_platform': 'webscraper', 'sentiment_label': 'negative',
            'original_text': f'Honestly {REAL}, so I nearly gave up.'}]


def _doc(document_id: str, sk: str, content: str, listed: list[str] | None = None) -> dict[str, Any]:
    return {'sk': f'{sk}#{document_id}', 'document_id': document_id, 'document_type': sk.lower(),
            'title': document_id, 'version': 1, 'content': content,
            **({'input_feedback_ids': listed} if listed is not None else {})}


DOCUMENTS = [_doc('doc_1', 'PRD', 'Checkout is slow [fb:fb_carried].', ['fb_carried', 'fb_uncited']),
             _doc('doc_2', 'PRFAQ', 'Second.', ['fb_other'])]


def _event(sample_job_event: dict, output_type: str, documents: list[dict[str, Any]]) -> dict:
    return {**sample_job_event, 'merge_config': {
        'output_type': output_type, 'title': 'Merged', 'instructions': 'Combine',
        'selected_document_ids': [doc['document_id'] for doc in documents], 'selected_persona_ids': [],
        'use_feedback': True}}


def _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse, answer: str, *,
           documents: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    from jobs.document_merger.handler import lambda_handler
    documents = documents if documents is not None else DOCUMENTS
    mock_dynamodb['table'].query.return_value = {'Items': documents}
    mock_converse.return_value = answer
    with patch('jobs.document_merger.handler.query_feedback_by_date', return_value=list(REVIEWS)):
        lambda_handler(_event(sample_job_event, 'prd', documents), lambda_context)
    return mock_dynamodb['table'].put_item.call_args.kwargs['Item']


def test_a_carried_citation_of_a_merged_documents_review_joins_the_merges_lineage(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse,
                  'Checkout is slow [fb:fb_carried]. Payments fail [fb:fb_prompt].')
    assert item['content'] == 'Checkout is slow [fb:fb_carried]. Payments fail [fb:fb_prompt].'
    # The prompt's reviews first; only the merged documents' reviews the text still cites after them.
    assert item['input_feedback_ids'] == ['fb_prompt', 'fb_carried']
    # What the prompt held is still counted as the merge's own evidence.
    assert item['derivation']['feedback_count'] == 1
    assert item['methodology']['evidence'] == 1


def test_a_citation_of_a_review_no_merged_document_lists_is_removed(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse,
                  'Checkout is slow [fb:fb_nowhere]. Payments fail [fb:fb_prompt].')
    # (the citation alone is removed, as a focus group's: shared/focus_group_documents.py ``cited_only``)
    assert item['content'] == 'Checkout is slow . Payments fail [fb:fb_prompt].'
    assert item['input_feedback_ids'] == ['fb_prompt']


def test_a_carried_quotations_citation_is_restored_when_a_merged_document_lists_its_review(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    documents = [_doc('doc_1', 'PRD', f'Quote: "{REAL}" [fb:fb_carried]', ['fb_carried']),
                 _doc('doc_2', 'PRFAQ', 'Second.')]
    # The model dropped the citation of the quotation it carried.
    item = _merge(mock_dynamodb, lambda_context, sample_job_event, mock_converse, f'Quote: "{REAL}"',
                  documents=documents)
    assert f'"{REAL}"[fb:fb_carried]' in item['content']
    assert item['input_feedback_ids'] == ['fb_prompt', 'fb_carried']


def test_a_custom_merge_keeps_its_citations_to_its_lineage_too(
        mock_dynamodb, lambda_context, sample_job_event, mock_converse):
    from jobs.document_merger.handler import lambda_handler
    mock_dynamodb['table'].query.return_value = {'Items': DOCUMENTS}
    mock_converse.return_value = 'Slow [fb:fb_carried]. Invented [fb:fb_nowhere].'
    built: list[dict[str, Any]] = []

    def create(_table, _project, _kind, build, **_kwargs):
        built.append(build('d1'))
        return built[0]

    with patch('jobs.document_merger.handler.query_feedback_by_date', return_value=list(REVIEWS)), \
            patch('jobs.document_merger.handler.create_counted_project_child', side_effect=create):
        lambda_handler(_event(sample_job_event, 'custom', DOCUMENTS), lambda_context)
    assert built[0]['content'] == 'Slow [fb:fb_carried]. Invented .'
    assert built[0]['input_feedback_ids'] == ['fb_prompt', 'fb_carried']

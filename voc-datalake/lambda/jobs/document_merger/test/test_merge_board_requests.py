"""8.01.00 (G180): a merge reads the feedback boards' requests as it names them, or, naming none, when a document or
persona it merges was made from them; the ids that reached its prompt are its ``derivation``'s
(shared/feature_request_context.py, docs/project-workspace.md → Feature requests from the feedback boards)."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from shared.feature_request_evidence import FeatureRequestEvidence

REQUEST = {'request_id': 'fr_00000000000000bb', 'board_id': 'brd_sales', 'title': 'Family seating',
           'description': 'Seat families together', 'status': 'planned', 'supporters': 3}
FROM_BOARDS = {'derivation': {'input_feature_request_ids': ['fr_00000000000000aa']}}


def _merge(mock_dynamodb, lambda_context, sample_job_event, documents: list[dict[str, Any]],
           named: dict[str, Any]) -> tuple[MagicMock, dict]:
    from jobs.document_merger.handler import lambda_handler
    mock_dynamodb['table'].query.return_value = {'Items': documents}
    load = MagicMock(return_value=FeatureRequestEvidence([REQUEST], 1, False))
    event = {**sample_job_event, 'merge_config': {
        'output_type': 'prd', 'title': 'Merged PRD', 'instructions': 'Combine',
        'selected_document_ids': ['doc_1', 'doc_2'], 'selected_persona_ids': [], 'use_feedback': False, **named}}
    with patch('shared.feature_request_context.load_feature_request_evidence', load):
        lambda_handler(event, lambda_context)
    return load, mock_dynamodb['table'].put_item.call_args.kwargs['Item']


@pytest.mark.usefixtures('mock_jobs_table', 'mock_converse')
@pytest.mark.parametrize(('from_boards', 'named', 'reads'), [
    (True, {}, True), (False, {}, False), (True, {'include_feature_requests': False}, False),
    (False, {'include_feature_requests': True}, True),
])
def test_a_merge_reads_the_boards_as_named_or_as_what_it_merges_did(
        mock_dynamodb, lambda_context, sample_job_event, mock_project_documents, mock_converse,
        from_boards, named, reads):
    first, second = mock_project_documents
    documents = [{**first, **(FROM_BOARDS if from_boards else {})}, second]
    load, item = _merge(mock_dynamodb, lambda_context, sample_job_event, documents, named)
    assert load.called is reads
    assert ('[FR:fr_00000000000000bb]' in mock_converse.call_args.kwargs['prompt']) is reads
    assert item['derivation'].get('input_feature_request_ids') == (['fr_00000000000000bb'] if reads else None)

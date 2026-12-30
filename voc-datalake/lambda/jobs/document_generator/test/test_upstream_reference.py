"""A PRD reads the whole of its PR/FAQ (8.00.00 fix, seen live on the workspace agents' runs).

Every selected reference document reached the prompt as its first 3,000 characters, the PR/FAQ a PRD is written
from too: an agent's PR/FAQ of about 16,000 characters arrived as its press release's opening, and the PRD said "The
PR/FAQ text was not included in this input". The methodology's upstream document (shared/methodology.py UPSTREAM)
now keeps UPSTREAM_DOCUMENT_CHARS when the model's window holds it; every other reference keeps 3,000.
"""
from unittest.mock import MagicMock, patch

import pytest

from jobs.document_generator import handler as H

LONG = 30000
PRFAQ = {'sk': 'PRFAQ#p1', 'document_id': 'p1', 'title': 'The PR/FAQ', 'content': 'f' * LONG}
RESEARCH = {'sk': 'RESEARCH#r1', 'document_id': 'r1', 'title': 'Research', 'content': 'r' * LONG}
PRD = {'sk': 'PRD#d1', 'document_id': 'd1', 'title': 'Old PRD', 'content': 'd' * LONG}


def _block(document: dict, doc_config: dict) -> str:
    text, sources, _ = H._reference_documents([document], doc_config, upstream_chars=H.UPSTREAM_DOCUMENT_CHARS)
    assert [s['document_id'] for s in sources] == [document['document_id']]
    return text


def _expected(document: dict, chars: int) -> str:
    return f"## Reference Documents\n\n### {document['title']}\n{document['content'][:chars]}"


@pytest.mark.parametrize(('doc_type', 'document', 'chars'), [
    pytest.param('prd', PRFAQ, H.UPSTREAM_DOCUMENT_CHARS, id='prd-reads-its-prfaq-whole'),
    pytest.param('prd', RESEARCH, H.REFERENCE_DOCUMENT_CHARS, id='prd-research-stays-capped'),
    pytest.param('prd', PRD, H.REFERENCE_DOCUMENT_CHARS, id='an-older-prd-is-no-upstream'),
    pytest.param('prfaq', PRFAQ, H.REFERENCE_DOCUMENT_CHARS, id='a-prfaq-is-not-its-own-upstream'),
    pytest.param('prfaq', PRD, H.REFERENCE_DOCUMENT_CHARS, id='a-prd-is-downstream-of-a-prfaq'),
])
def test_only_the_upstream_document_keeps_more_of_its_text(doc_type, document, chars):
    assert _block(document, {'doc_type': doc_type}) == _expected(document, chars)


def test_a_config_without_a_doc_type_is_a_prd_as_the_job_reads_it():
    assert _block(PRFAQ, {}) == _expected(PRFAQ, H.UPSTREAM_DOCUMENT_CHARS)


@pytest.mark.parametrize(('window', 'chars'), [
    pytest.param(200_000, H.UPSTREAM_DOCUMENT_CHARS, id='claude-window'),
    pytest.param(H.UPSTREAM_DOCUMENT_MIN_WINDOW, H.UPSTREAM_DOCUMENT_CHARS, id='at-the-threshold'),
    pytest.param(H.UPSTREAM_DOCUMENT_MIN_WINDOW - 1, H.REFERENCE_DOCUMENT_CHARS, id='a-small-custom-model'),
])
def test_the_upstream_share_follows_the_window(window, chars):
    assert H.upstream_document_chars(window) == chars


@pytest.mark.parametrize(('window', 'chars'), [
    pytest.param(200_000, H.UPSTREAM_DOCUMENT_CHARS, id='claude-window'),
    pytest.param(32_000, H.REFERENCE_DOCUMENT_CHARS, id='a-small-custom-model'),
])
def test_the_gather_step_sizes_the_share_from_the_documents_surface(window, chars):
    config = {'doc_type': 'prd', 'data_sources': {'documents': True, 'feedback': False},
              'selected_document_ids': ['p1']}
    with patch.object(H, 'surface_context_window_tokens', return_value=window) as resolve, \
            patch.object(H, '_project_rows', return_value=[PRFAQ]), \
            patch.object(H, '_board_requests', return_value=MagicMock(section='', ids=())):
        gathered = H._gather_context(MagicMock(), None, None, 'proj_1', config, workspace=None)
    resolve.assert_called_once_with('documents')
    assert gathered.feedback_context == _expected(PRFAQ, chars)

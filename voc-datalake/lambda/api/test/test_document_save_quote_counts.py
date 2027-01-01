"""8.00.00 (Q3): a person's save or restore of a PR/FAQ or PRD no longer copies the quotation counts
(``methodology.quotes``) of the version it was made from, which described a text the person may have changed; the
reviews they were checked against are not stored on a version, so the new version has no counts rather than stale
ones, and the person's text is never marked (shared/document_quotes.py ``without_quote_counts``). Against moto,
through the functions the routes call."""
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws
from moto_helpers import pk_sk_table

from shared.document_versions import persist_versioned_document

PROJECT = 'proj-1'
NOW = '2026-05-01T00:00:00+00:00'
QUOTES = {'checked': 2, 'verbatim': 1, 'illustrative': 1}
BLOCK = {'step': 'prd', 'skipped': [], 'warnings': [], 'evidence': 12, 'quotes': QUOTES}
INVENTED = '"I would happily pay more for a smoother checkout every single time"'


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects_table = pk_sk_table('quote-count-projects')
        projects_table.put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': 'META', 'project_id': PROJECT,
                                      'document_count': 0})
        with patch('projects.projects_table', projects_table):
            yield projects_table


def _generated_prd(table: Any, methodology: dict[str, Any] | None = None) -> dict:
    return persist_versioned_document(table, PROJECT, 'prd', 'Launch', 'job_1', {
        'content': '# v1 "the checkout page froze twice before my payment went through"[fb:fb_1]',
        'created_at': '2026-04-01T00:00:00+00:00', 'methodology': methodology or BLOCK,
        'input_feedback_ids': ['fb_1'],
    }, workspace=None)


def _edit(document_id: str, content: str) -> dict:
    from projects import update_document
    return update_document(PROJECT, document_id, {'content': content}, workspace=None)['document']


def test_a_persons_save_keeps_the_block_but_not_its_quotation_counts(table):
    v1 = _generated_prd(table)
    v2 = _edit(v1['document_id'], f'# v2 {INVENTED}')
    assert 'quotes' not in v2['methodology']
    assert v2['methodology'] == {key: value for key, value in BLOCK.items() if key != 'quotes'}
    # The person's text is saved as written: nothing is marked.
    assert v2['content'] == f'# v2 {INVENTED}'
    assert v1['methodology']['quotes'] == QUOTES


def test_a_restore_drops_the_counts_too(table):
    v1 = _generated_prd(table)
    v2 = _edit(v1['document_id'], '# v2 text')
    from projects import restore_document
    v3 = restore_document(PROJECT, v2['document_id'], v1['document_id'], {}, actor={'sub': 'u1', 'kind': 'user'},
                          workspace=None)['document']
    assert v3['content'] == v1['content']
    assert 'quotes' not in v3['methodology']
    assert v3['methodology']['evidence'] == 12


def test_a_persons_save_of_a_revision_proposal_drops_the_counts(table):
    from shared.document_history import edit_document
    v1 = _generated_prd(table)
    saved = edit_document(table, PROJECT, v1, {'content': f'# v2 {INVENTED}'}, now=NOW, workspace=None,
                          revise={'edited_by': {'sub': 'u1', 'kind': 'user'}, 'revise_job_id': 'job_r'})['document']
    assert saved['edit_kind'] == 'revise'
    assert 'quotes' not in saved['methodology']
    assert saved['content'] == f'# v2 {INVENTED}'


def test_a_block_without_counts_is_kept_as_it_is(table):
    block = {'step': 'prd', 'skipped': [], 'warnings': [], 'evidence': 3}
    v1 = _generated_prd(table, block)
    assert _edit(v1['document_id'], '# v2')['methodology'] == block


@pytest.mark.parametrize('row', [{}, {'methodology': None}, {'methodology': 'not a block'},
                                 {'methodology': {'step': 'prd'}}])
def test_a_row_without_counts_is_copied_unchanged(row):
    from shared.document_quotes import without_quote_counts
    copy = without_quote_counts(row)
    assert copy == row
    assert copy is not row


def test_a_retried_save_without_an_edit_id_is_one_version_however_its_quotes_were_judged(table):
    """REVIEW-3 documents-01: the digest standing in for a missing ``edit_id`` was taken of the CHECKED text, so a
    retry whose quotation was judged otherwise (the evidence read cut by its time budget on one try) appended a second
    version. It is taken of the text the request sent."""
    v1 = _generated_prd(table)
    sent = f'# v2 {INVENTED}'
    judged = iter([f'# v2 {INVENTED} (illustrative quote)', sent])
    with patch('projects._checked_text', side_effect=lambda _document, _content, _saver: (next(judged), None)):
        first, retried = _edit(v1['document_id'], sent), _edit(v1['document_id'], sent)
    assert retried['document_id'] == first['document_id']
    assert retried['content'] == first['content']

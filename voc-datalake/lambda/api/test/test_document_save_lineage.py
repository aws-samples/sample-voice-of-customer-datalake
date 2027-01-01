"""8.00.00 (Q4): what a save of a document's text is checked for (shared/document_save_checks.py), against moto,
through the functions the routes call.

- Its citations stay in its lineage (TENETS.md D4, D5; shared/citation_lineage.py): a citation the writer adds joins
  the document's ``input_feedback_ids`` when they may see that review, else it is removed, so an erasure of any review
  the text cites reaches the document (retention's lineage pass reads the list, never the text). A restore does the
  same with the version it brings back.
- An autonomous writer's PR/FAQ or PRD (an MCP client, a plan step, an agent) has its quotations checked against the
  document's own reviews, re-read with the writer's own access (tenet 3: enforced in the API), and counted; a
  person's text is never marked and carries no counts (Q3)."""
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws
from moto_helpers import feedback_by_id_table, pk_sk_table

from shared.document_versions import persist_versioned_document

PROJECT = 'proj-1'
REAL = 'the checkout page froze twice before my payment went through'
HIDDEN = 'the refund took three weeks and nobody answered my emails'
INVENTED = 'I would happily pay more for a smoother checkout every single time'
MARK = '(illustrative quote)'
#: The caller's access: delivery only (so the billing review is hidden from them).
DELIVERY_ONLY = {'all': False, 'categories': ['delivery']}
BLOCK = {'step': 'prd', 'skipped': [], 'warnings': [], 'evidence': 2}


def _review(feedback_id: str, category: str, text: str) -> dict[str, Any]:
    return {'pk': 'SOURCE#web', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
            'gsi4pk': f'FEEDBACK#{feedback_id}', 'source_platform': 'web', 'category': category,
            'original_text': f'Honestly {text}, so I nearly gave up.'}


@pytest.fixture
def tables() -> Iterator[tuple[Any, Any]]:
    with mock_aws():
        projects_table = pk_sk_table('save-lineage-projects')
        projects_table.put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': 'META', 'project_id': PROJECT,
                                      'document_count': 0})
        feedback = feedback_by_id_table('save-lineage-feedback')
        for row in (_review('fb_1', 'delivery', REAL), _review('fb_seen', 'delivery', 'late again'),
                    _review('fb_hidden', 'billing', HIDDEN)):
            feedback.put_item(Item=row)
        with patch('projects.projects_table', projects_table), patch('projects.feedback_table', feedback):
            yield projects_table, feedback


def _prd(table: Any, content: str, ids: list[str], job: str = 'job_1') -> dict:
    return persist_versioned_document(table, PROJECT, 'prd', 'Launch', job, {
        'content': content, 'created_at': '2026-04-01T00:00:00+00:00', 'methodology': BLOCK,
        'input_feedback_ids': ids}, workspace=None)


def _saver(*, autonomous: bool = False, scope: dict | None = None):
    from projects import document_saver
    return document_saver(lambda: scope or DELIVERY_ONLY, workspace=None, autonomous=autonomous)


def _edit(document_id: str, content: str, **saver: Any) -> dict:
    from projects import update_document
    return update_document(PROJECT, document_id, {'content': content}, workspace=None,
                           saver=_saver(**saver))['document']


# ── Citations stay in the lineage ────────────────────────────────────────────────────────────────────────────────

def test_a_citation_the_writer_adds_of_a_review_they_may_see_joins_the_lineage(tables):
    v1 = _prd(tables[0], 'Slow [fb:fb_1].', ['fb_1'])
    v2 = _edit(v1['document_id'], 'Slow [fb:fb_1]. Late [fb:fb_seen].')
    assert v2['content'] == 'Slow [fb:fb_1]. Late [fb:fb_seen].'
    assert v2['input_feedback_ids'] == ['fb_1', 'fb_seen']
    assert v1['input_feedback_ids'] == ['fb_1']


@pytest.mark.parametrize('cited', ['fb_hidden', 'fb_missing'])
def test_a_citation_of_a_review_the_writer_may_not_see_or_that_is_not_there_is_removed(tables, cited):
    v1 = _prd(tables[0], 'Slow [fb:fb_1].', ['fb_1'])
    v2 = _edit(v1['document_id'], f'Slow [fb:fb_1]. Refunds [fb:{cited}].')
    assert v2['content'] == 'Slow [fb:fb_1]. Refunds .'
    assert v2['input_feedback_ids'] == ['fb_1']


def test_a_citation_the_earlier_version_already_held_is_kept_and_listed_without_a_read(tables):
    # Written before every save kept its text to its lineage: the citation is the document's own.
    v1 = _prd(tables[0], 'Refunds [fb:fb_hidden].', ['fb_1'])
    v2 = _edit(v1['document_id'], 'Refunds are slow [fb:fb_hidden].')
    assert v2['content'] == 'Refunds are slow [fb:fb_hidden].'
    assert v2['input_feedback_ids'] == ['fb_1', 'fb_hidden']


def test_a_custom_documents_row_keeps_the_grown_lineage(tables):
    from projects import create_document
    created = create_document(PROJECT, {'title': 'Notes', 'content': 'Late [fb:fb_seen]. Refunds [fb:fb_hidden].'},
                              workspace=None, saver=_saver())['document']
    assert created['content'] == 'Late [fb:fb_seen]. Refunds .'
    assert created['input_feedback_ids'] == ['fb_seen']
    saved = _edit(created['document_id'], 'Late [fb:fb_seen]. Slow [fb:fb_1].')
    assert saved['input_feedback_ids'] == ['fb_seen', 'fb_1']
    stored = tables[0].get_item(Key={'pk': created['pk'], 'sk': created['sk']})['Item']
    assert stored['input_feedback_ids'] == ['fb_seen', 'fb_1']


def test_a_restore_lists_the_reviews_the_version_it_brings_back_cites(tables):
    v1 = _prd(tables[0], 'Slow [fb:fb_1].', ['fb_1'])
    v2 = _prd(tables[0], 'Late [fb:fb_seen].', ['fb_seen'], job='job_2')
    from projects import restore_document
    v3 = restore_document(PROJECT, v2['document_id'], v1['document_id'], {}, actor={'sub': 'u1', 'kind': 'user'},
                          workspace=None, saver=_saver())['document']
    assert v3['content'] == 'Slow [fb:fb_1].'
    assert v3['input_feedback_ids'] == ['fb_seen', 'fb_1']


@pytest.mark.usefixtures('tables')
def test_a_hand_written_prd_lists_the_reviews_its_text_cites():
    from projects import create_document
    body = {'document_type': 'prd', 'title': 'Launch', 'content': 'Late [fb:fb_seen]. Refunds [fb:fb_hidden].',
            'cited_feedback_ids': ['fb_1']}
    created = create_document(PROJECT, body, workspace=None, saver=_saver())['document']
    assert created['content'] == 'Late [fb:fb_seen]. Refunds .'
    assert created['input_feedback_ids'] == ['fb_1', 'fb_seen']
    assert created['methodology']['evidence'] == 2
    assert 'quotes' not in created['methodology']


# ── An autonomous writer's quotations ────────────────────────────────────────────────────────────────────────────

def test_an_autonomous_save_checks_its_new_quotations_against_the_documents_reviews(tables):
    v1 = _prd(tables[0], f'Voice: "{INVENTED}" {MARK}', ['fb_1'])
    v2 = _edit(v1['document_id'], f'Voice: "{INVENTED}"\n\nOne said "{REAL}".\n\nAnother: "{HIDDEN}".',
               autonomous=True)
    # Carried: its mark put back. Verbatim in the document's review: attributed.
    assert f'"{INVENTED}" {MARK}' in v2['content']
    assert f'"{REAL}"[fb:fb_1].' in v2['content']
    # Not in a review the document lists (and hidden from the writer): marked, never attributed.
    assert f'"{HIDDEN}" {MARK}' in v2['content']
    assert 'fb_hidden' not in v2['content']
    assert v2['methodology']['quotes'] == {'checked': 3, 'verbatim': 1, 'illustrative': 1, 'carried': 1}


def test_a_listed_review_the_writer_may_not_see_is_no_evidence(tables):
    v1 = _prd(tables[0], 'Refunds.', ['fb_1', 'fb_hidden'])
    v2 = _edit(v1['document_id'], f'One said "{HIDDEN}".', autonomous=True)
    assert f'"{HIDDEN}" {MARK}' in v2['content']
    assert '[fb:fb_hidden]' not in v2['content']


def test_a_review_left_unread_by_the_budget_is_no_evidence(tables):
    v1 = _prd(tables[0], 'Slow.', ['fb_1'])
    with patch('projects.SAVE_EVIDENCE_SECONDS', 0.0):
        v2 = _edit(v1['document_id'], f'One said "{REAL}".', autonomous=True)
    assert f'"{REAL}" {MARK}' in v2['content']
    assert v2['methodology']['quotes']['verbatim'] == 0


def test_a_persons_save_is_never_marked_and_carries_no_counts(tables):
    v1 = _prd(tables[0], 'Slow.', ['fb_1'])
    v2 = _edit(v1['document_id'], f'One said "{INVENTED}".')
    assert v2['content'] == f'One said "{INVENTED}".'
    assert 'quotes' not in v2['methodology']


@pytest.mark.usefixtures('tables')
def test_an_autonomous_hand_written_prd_has_its_quotations_checked():
    from projects import create_document
    body = {'document_type': 'prd', 'title': 'Launch', 'content': f'One said "{REAL}". Voice: "{INVENTED}".',
            'cited_feedback_ids': ['fb_1']}
    created = create_document(PROJECT, body, workspace=None, saver=_saver(autonomous=True))['document']
    assert '[fb:fb_1]' in created['content']
    assert f'"{INVENTED}" {MARK}' in created['content']
    assert created['methodology']['quotes'] == {'checked': 2, 'verbatim': 1, 'illustrative': 1, 'carried': 0}

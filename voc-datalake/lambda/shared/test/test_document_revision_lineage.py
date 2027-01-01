"""Revise from comments keeps a PR/FAQ's or PRD's citations to its lineage (8.00.00, Q4; TENETS.md D4, D5;
shared/document_revision.py ``_citable`` and ``_revised``, shared/citation_lineage.py): a change may cite the
document's own reviews and those its text already cites; a citation of any other review, which the pass's prompt never
held, is removed from the change; an applied version lists every review its text cites, so an erasure of one reaches
it (retention's lineage pass reads the list, never the text)."""
from __future__ import annotations

import pytest

from shared import document_comments as dc
from shared import document_revision as rev
from shared.converse import ConverseResult
from shared.test.revision_fixtures import projects_holding, revision_answer, revision_change

SERIES_ID = 'ser_' + 'd' * 24
#: ``fb_legacy`` is cited by the text but not listed: a citation written before every save kept text to its lineage.
CONTENT = '# PRD\n\nCheckout is slow [fb:fb1].\n\nRefunds are late [fb:fb_legacy].\n\nIt costs ten dollars.'
DOCUMENT = {'pk': 'PROJECT#p1', 'sk': 'PRD#d1', 'document_id': 'd1', 'document_type': 'prd', 'version': 1,
            'title': 'Launch (v1)', 'base_title': 'Launch', 'content': CONTENT, 'input_feedback_ids': ['fb1', 'fb2']}


@pytest.fixture
def table():
    with projects_holding(DOCUMENT) as projects:
        yield projects


def _run(table, before: str, after: str, *, outcome: str = rev.OUTCOME_PROPOSAL):
    author = dc.user_author('owner-sub', 'Olive')
    item = dc.thread_item(project_id='p1', series_id=SERIES_ID, document=DOCUMENT, author=author,
                          text='Back it up', anchor=None, extra=None, workspace=None)
    item.update(status=dc.STATUS_RESOLVED, replies=[])
    dc.put_thread(table, item, workspace=None)
    reply = revision_answer([{'thread': 'T1', 'text': 'Done.'}], [revision_change(before, after)])

    def invoke(_prompt, _system):
        return ConverseResult(text=reply, model_id='m')

    return rev.run_revision(table, project_id='p1', series_id=SERIES_ID, document=DOCUMENT, document_type='prd',
                            wanted=None, outcome=outcome, revise_id='rid1',
                            actor={'sub': 'owner-sub', 'kind': 'user'}, evidence=[], invoke=invoke, workspace=None)


def test_a_change_citing_a_review_the_document_never_read_loses_that_citation(table):
    result = _run(table, 'It costs ten dollars.', 'It costs ten dollars [fb:fb2], and invented [fb:fb_other].')
    assert [change['after'] for change in result['changes']] == [
        'It costs ten dollars [fb:fb2], and invented .']


def test_an_applied_version_lists_a_review_its_text_already_cited(table):
    result = _run(table, 'It costs ten dollars.', 'It costs nine dollars [fb:fb2] [fb:fb_other].',
                  outcome=rev.OUTCOME_APPLIED)
    stored = table.get_item(Key={'pk': 'PROJECT#p1', 'sk': f'PRD#{result["applied_version"]["document_id"]}'})['Item']
    assert 'fb_other' not in stored['content']
    assert '[fb:fb_legacy]' in stored['content']
    assert stored['input_feedback_ids'] == ['fb1', 'fb2', 'fb_legacy']

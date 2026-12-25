"""A product source's row holds only fields the workspace export classifies (7.619.00).

shared/product_sources.py ``_interview_row`` sets an interview's proposal and voice session by item assignment, and
shared/product_source_worker.py ``_ready`` spreads a link's read into the fields that make a source ready and sets its
page count so: the static check (jobs/workspace_export/test/test_project_fields.py) cannot read either. So both are
run here, with every field they can add."""
from unittest.mock import patch

from jobs.workspace_export.project_fields import EXCLUDED, EXPORTED
from shared import product_source_worker as worker
from shared import product_sources as ps
from shared.library_extract import Extraction
from shared.product_source_links import PageReading


def test_every_field_an_interview_source_gets_is_exported_or_excluded():
    answers = ps.InterviewAnswers(text='We sell to clinics.', mode='voice', created_by={'sub': 'sub-1', 'kind': 'user'},
                                  proposal_id='prop_1', session_id='voice_1')
    row = ps._interview_row('proj-1', 'doc_1', answers, answers.text, workspace=None, truncated=False)
    assert {'proposal_id', 'session_id'} <= set(row)
    assert sorted(set(row) - EXPORTED - EXCLUDED) == []


def test_every_field_a_read_link_makes_its_source_ready_with_is_exported_or_excluded():
    page = PageReading(Extraction('Clinic pricing', pages=2, truncated=True), 'https://example.com/pricing', 'Pricing',
                       'text/html', 14)
    item = {'doc_id': 'doc_1', 'source_kind': 'url', 'url': 'https://example.com/p'}
    with patch('shared.product_source_links.read_page', return_value=page), \
            patch.object(worker, '_still_claimed', return_value=True), patch.object(worker, 'put_text'), \
            patch.object(worker, 'settle', return_value=True) as settle:
        assert worker._read_source('projects', 'proj-1', item, 'token-1', None) == 'done'
    fields = settle.call_args.args[3]
    assert {'final_url', 'fetched_at', 'pages'} <= set(fields)
    assert sorted(set(fields) - EXPORTED - EXCLUDED) == []

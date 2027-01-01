"""A PRD's writing step reads the PR/FAQ it is written from (8.00.00, seen on the workspace agents' live runs).

Each chain step reads only the previous step's output (``{previous}``), and the reference documents ride in the
first step's CUSTOMER FEEDBACK block, so the step that writes the PRD (``prd_document``) read the solution design and
never the PR/FAQ: live, its prompt was 4,400-6,400 input tokens beside the first step's 70,000, and the agents' PRDs
said "The agreed PR/FAQ was not included with this request". The upstream documents now reach every writing step too.
"""
import json
from unittest.mock import MagicMock, patch

import pytest

from jobs.document_generator import handler as H
from shared.document_writer_brief import UPSTREAM_HEADING, with_upstream_documents
from shared.prompts import get_prd_generation_steps, get_prfaq_generation_steps
from shared.test.chain_prompts import step_prompt

PRFAQ_TEXT = 'The press release of the PR/FAQ. [fb:abc] ' * 400
PRFAQ = {'sk': 'PRFAQ#p1', 'document_id': 'p1', 'title': 'The PR/FAQ', 'content': PRFAQ_TEXT}
RESEARCH = {'sk': 'RESEARCH#r1', 'document_id': 'r1', 'title': 'Research', 'content': 'research text ' * 300}
OLDER_PRD = {'sk': 'PRD#d1', 'document_id': 'd1', 'title': 'Old PRD', 'content': 'old prd ' * 300}


def _gather(documents: list[dict], *, doc_type: str = 'prd', selected: list[str] | None = None) -> H.GatheredContext:
    config = {'doc_type': doc_type, 'data_sources': {'documents': True, 'feedback': False},
              'selected_document_ids': selected if selected is not None else [d['document_id'] for d in documents]}
    with patch.object(H, 'surface_context_window_tokens', return_value=1_000_000), \
            patch.object(H, '_project_rows', side_effect=lambda _t, _p, prefixes, **_: [
                r for r in documents if str(r['sk']).startswith(tuple(prefixes))]), \
            patch.object(H, '_board_requests', return_value=MagicMock(section='', ids=())):
        return H._gather_context(MagicMock(), None, None, 'proj_1', config, workspace=None)


def _prd_steps(upstream: str) -> dict[str, str]:
    steps = with_upstream_documents(get_prd_generation_steps('IDEA', 'PERSONAS', 'FEEDBACK'), upstream)
    return {step['step_name']: step_prompt(step) for step in steps}


def test_a_prds_gathered_context_carries_its_prfaq_as_the_upstream_document_and_nothing_else():
    gathered = _gather([PRFAQ, RESEARCH, OLDER_PRD])
    assert gathered.upstream_documents == f'### The PR/FAQ\n{PRFAQ_TEXT}'
    assert gathered.upstream_documents in gathered.feedback_context   # the first step reads the same text
    assert 'research text' not in gathered.upstream_documents
    assert 'old prd' not in gathered.upstream_documents


@pytest.mark.parametrize('documents', [[RESEARCH], [OLDER_PRD], []], ids=['research', 'an-older-prd', 'none'])
def test_a_prd_with_no_prfaq_among_its_references_has_no_upstream_document(documents):
    assert _gather(documents).upstream_documents == ''


def test_a_prfaq_has_no_upstream_document_whatever_it_references():
    assert _gather([PRFAQ, OLDER_PRD], doc_type='prfaq').upstream_documents == ''


def test_a_prfaq_past_the_reference_cap_never_reaches_any_step():
    others = [{'sk': f'RESEARCH#r{i}', 'document_id': f'r{i}', 'title': f'R{i}', 'content': 'r'}
              for i in range(H.REFERENCE_DOCUMENT_CAP)]
    gathered = _gather([*others, PRFAQ])   # the PR/FAQ is the fourth selected: the cap leaves it out
    assert gathered.upstream_documents == ''
    assert PRFAQ_TEXT not in gathered.feedback_context


def test_a_prd_that_selects_another_document_does_not_read_an_unselected_prfaq():
    assert _gather([PRFAQ, RESEARCH], selected=['r1']).upstream_documents == ''


def test_the_step_that_writes_the_prd_reads_the_prfaq_and_the_analysis_steps_do_not_twice():
    upstream = f'### The PR/FAQ\n{PRFAQ_TEXT}'
    users = _prd_steps(upstream)
    # (8.00.00) before the step's own prompt; the PRD's one writing step reads it uncached (shared_prefixes_only)
    assert users['prd_document'].startswith(f'{UPSTREAM_HEADING}\n{upstream}\n\n')
    assert UPSTREAM_HEADING not in users['problem_analysis']
    assert UPSTREAM_HEADING not in users['solution_design']


def test_no_upstream_leaves_every_step_as_it_was():
    steps = get_prfaq_generation_steps('IDEA', 'PERSONAS', 'FEEDBACK')
    assert with_upstream_documents(steps, '') is steps
    assert _prd_steps('') == {s['step_name']: s['user'] for s in get_prd_generation_steps('IDEA', 'PERSONAS',
                                                                                          'FEEDBACK')}


def test_the_stepped_job_stashes_writing_steps_that_read_the_prfaq():
    """The Step Functions path (gather, then one step per invocation) builds the steps it stashes the same way."""
    gathered = H.GatheredContext('FEEDBACK', 'PERSONAS', {}, H.FeedbackSample('', 0, False),
                                 upstream_documents='### The PR/FAQ\nPRFAQ BODY')
    stashed: dict[str, str] = {}
    with patch.object(H, 'get_dynamodb_resource'), patch.object(H, 'JobContext'), \
            patch.object(H, 'get_versioned_document_by_allocation', return_value=None), \
            patch.object(H, '_chain_inputs', return_value=(gathered, 'PRODUCT', False, None)), \
            patch.object(H, '_derivation', return_value={}), patch.object(H, '_final_methodology', return_value={}), \
            patch.object(H, '_put_text', side_effect=stashed.__setitem__):
        H._build_steps('proj_1', 'job_1', {'doc_type': 'prd', 'title': 'T'}, workspace=None)
    steps = json.loads(stashed[H._scratch_key('job_1', 'steps')])
    readers = [step['step_name'] for step in steps if 'PRFAQ BODY' in step_prompt(step)]
    assert readers == ['prd_document']

"""A prototype is built from its whole PRD, PR/FAQ and prior version, within one budget (8.00.00).

The build cut its PRD and PR/FAQ at 12,000 characters (agents' PRDs run 17,000-23,000) and a revision's prior HTML at
24,000, so a revision rewrote the whole prototype from a fragment of it. They now share the prototype surface's budget
(shared/prompt_budget.py, its 32,000-token answer reserved), whole when they fit; one cut is followed by a note.
"""
from unittest.mock import MagicMock, patch

import pytest

from jobs.document_generator import handler as H
from shared.prompt_budget import prompt_char_budget
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

PROJECT, JOB = 'proj_1', 'job_1'
PRD = {'document_id': 'p1', 'content': 'P' * 23_000}
PRFAQ = {'document_id': 'f1', 'content': 'F' * 16_000}
PRIOR = '<html>' + 'h' * 150_000 + '</html>'
TEMPLATE = '{project_name}|{prd_section}|{prfaq_section}'


def _build_prompt(window: int) -> str:
    sources = {'source_prd_id': PRD, 'source_prfaq_id': PRFAQ}
    converse = MagicMock(return_value='RAW')
    patches = {
        'surface_context_window_tokens': MagicMock(return_value=window),
        'get_versioned_document_by_allocation': MagicMock(return_value=None),
        'versioned_document_id': MagicMock(return_value='doc_new'),
        '_source_document': MagicMock(side_effect=lambda *a, **_scope: sources[a[4]]),
        '_visual_brief_section': MagicMock(return_value=('', [])),
        '_product_context_section': MagicMock(return_value=('', False)),
        '_base_prototype': MagicMock(return_value={'document_id': 'b1'}),
        '_prior_prototype_html': MagicMock(return_value=PRIOR),
        '_prototype_org_sections': MagicMock(return_value=('', '')),
        '_extract_html': MagicMock(return_value='<html>ok</html>'),
        '_with_pin_widget': MagicMock(return_value='<html>pinned</html>'),
        'card_to_carry': MagicMock(return_value=None),
        '_put_prototype_html': MagicMock(return_value={'s3_key': 'k'}),
        'persist_versioned_document': MagicMock(return_value={'document_id': 'doc_new', 'title': 'T'}),
    }
    with patch.multiple(H, PROTOTYPE_HTML_USER_TEMPLATE=TEMPLATE, **patches), \
            patch('shared.converse.converse', converse):
        H._generate_prototype(MagicMock(), MagicMock(), PROJECT, JOB,
                              {'feedback': 'make it blue', 'base_prototype_id': 'b1'}, workspace=None)
    return converse.call_args.kwargs['prompt']


@pytest.mark.parametrize('window', [1_000_000, 200_000], ids=['1m-window', '200k-window'])
def test_a_revision_reads_its_whole_prd_prfaq_and_150k_prior_prototype(window):
    prompt = _build_prompt(window)
    assert f"PRD:\n{PRD['content']}|" in prompt
    assert f"PR/FAQ:\n{PRFAQ['content']}" in prompt
    assert f'EXISTING PROTOTYPE (revise this):\n{PRIOR}' in prompt
    assert 'clipped for this prompt' not in prompt


def test_on_a_small_window_the_sources_are_cut_fairly_flagged_and_inside_the_budget():
    window = 40_000  # a custom model: 40,000 characters for all three, so each gets about a third
    budget = prompt_char_budget(window, output_tokens=H.PROTOTYPE_MAX_TOKENS)
    prompt = _build_prompt(window)
    assert '(The PRD above is clipped for this prompt: its first ' in prompt
    assert '(The PR/FAQ above is clipped for this prompt: its first ' in prompt
    assert '(The existing prototype above is clipped for this prompt: its first ' in prompt
    assert len(prompt) <= budget


def test_the_budget_reserves_the_prototype_answer():
    with patch.object(H, 'surface_context_window_tokens', return_value=1_000_000):
        assert H._prototype_budget() == (1_000_000 - 32_000 - 24_000) // 2 * 4  # 1,888,000 characters

"""The persona review, the walkthrough draft and the Validate criteria read their documents whole (8.00.00).

Each cut its document at a fixed length (60,000, 12,000 and 40,000 characters). They now read it within the budget of
the documents surface's model (shared/prompt_budget.py; the window pinned by shared/test/prompt_window.py), and a
document larger than the whole budget is cut with a note after its DATA block.
"""
import json

import pytest
from moto import mock_aws

from shared import document_review as dr
from shared import prototype_walkthrough_draft as walkthrough
from shared import validation_ai
from shared.prompt_budget import prompt_char_budget
from shared.test.moto_tables import create_pk_sk_table

NOTE = 'above is clipped for this prompt'
SMALL_WINDOW = 32_000  # a custom model: 32,000 characters for the whole prompt


def _review_prompt(table, content: str) -> str:
    prompts: list[str] = []

    def invoke(prompt, _system):
        prompts.append(prompt)
        return json.dumps({'stance': 'mixed', 'verdict': 'ok', 'comments': []})

    dr.run_review(table, project_id='p1', series_id='ser_' + 'b' * 24,
                  document={'document_id': 'd1', 'version': 1, 'content': content}, document_type='prd',
                  personas=[{'persona_id': 'per1', 'name': 'P'}], invoke=invoke, workspace=None)
    return prompts[0]


@pytest.fixture
def table():
    with mock_aws():
        yield create_pk_sk_table('projects')


def test_a_persona_review_reads_a_70k_prd_whole(table):
    assert 'x' * 70_000 in _review_prompt(table, 'x' * 70_000)  # it was cut at 60,000


def test_a_persona_review_of_a_document_past_the_budget_is_cut_and_noted(table, pinned_prompt_window):
    pinned_prompt_window.return_value = SMALL_WINDOW
    prompt = _review_prompt(table, 'x' * 150_000)
    assert 'x' * 150_000 not in prompt
    assert f'</document>\n(The document {NOTE}: its first ' in prompt


def test_a_walkthrough_reads_its_whole_prd_and_prfaq():
    prompt = walkthrough.user_prompt({'title': 'T', 'screens': []}, [('PRD', 'd' * 23_000), ('PR/FAQ', 'f' * 16_000)])
    assert 'PRD:\n' + 'd' * 23_000 in prompt  # each was cut at 12,000
    assert 'PR/FAQ:\n' + 'f' * 16_000 in prompt
    assert NOTE not in prompt


def test_a_walkthrough_past_the_budget_shares_it_and_notes_each_cut(pinned_prompt_window):
    pinned_prompt_window.return_value = SMALL_WINDOW
    prompt = walkthrough.user_prompt({'title': 'T', 'screens': []}, [('PRD', 'd' * 90_000), ('PR/FAQ', 'f' * 2_000)])
    assert 'PR/FAQ:\n' + 'f' * 2_000 in prompt  # the short one stays whole
    assert f'(The PRD {NOTE}: its first ' in prompt
    assert len(prompt) <= prompt_char_budget(SMALL_WINDOW, output_tokens=walkthrough.MAX_TOKENS)


def test_validate_reads_the_whole_prd_for_its_criteria(monkeypatch):
    prompts: list[str] = []

    def invoke(prompt, *_rest):
        prompts.append(prompt)
        return '{"criteria": [{"text": "Quick to find"}]}'

    monkeypatch.setattr(validation_ai, 'default_invoke', invoke)
    validation_ai.extract_criteria('p' * 45_000)  # it was cut at 40,000
    assert 'p' * 45_000 in prompts[0]
    assert NOTE not in prompts[0]

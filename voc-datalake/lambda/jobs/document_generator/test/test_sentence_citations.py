"""A generated PR/FAQ or PRD carries per-sentence ``[fb:<id>]`` citations (G138; TENETS.md D4; shared/document_citations.py).

The chain's prompts number the reviews they hold and ask the model to mark each sentence with the numbers it rests
on (``[Review N]``); both save paths (one invocation, and the Step Functions gather → run_step → save) resolve the
marks against what each number named, so the stored document's sentences trace to their reviews.
"""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from jobs.document_generator import handler as H
from shared.document_lineage import cited_sentences
from shared.prompts import load_prompt_file
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

REVIEWS = [{'feedback_id': f'fb_{name}', 'original_text': f'review {name}', 'source_platform': 'webscraper',
            'sentiment_label': 'negative'} for name in ('a', 'b', 'c')]
PROJECT, JOB = 'proj_1', 'job_1'


@pytest.mark.usefixtures('empty_deployment_tables')  # the labels' settings reads, under moto
def test_the_feedback_sample_records_what_each_review_number_names():
    with patch.object(H, 'query_feedback_by_date', return_value=REVIEWS):
        sample = H._feedback_context(MagicMock(), {}, workspace=None)
    assert '### Review 3' in sample.context
    assert sample.review_ids == sample.input_ids == ('fb_a', 'fb_b', 'fb_c')


def _generated_item(mock_dynamodb: dict, event: dict, context: object, reviews: list[dict]) -> dict:
    """One invocation of the chain over ``reviews`` (the handler's run succeeded): the stored document's item."""
    with patch.object(H, 'query_feedback_by_date', return_value=reviews):
        result = H.lambda_handler(event, context)
    assert result['success'] is True
    return mock_dynamodb['table'].put_item.call_args.kwargs['Item']


@pytest.mark.usefixtures('empty_deployment_tables', 'mock_jobs_table', 'mock_prompt_steps')
def test_a_prd_generated_in_one_invocation_is_stored_with_its_sentence_citations(
        mock_dynamodb, mock_converse_chain, prd_generation_event, lambda_context):
    mock_dynamodb['table'].query.return_value = {'Items': []}
    mock_converse_chain.return_value = [
        'Checkout stalls. [Review 1]', 'Fix the queue. [Review 2]',
        'Checkout stalls for many. [Review 1, 3] Made up. [Review 9] Invented. [fb:zzz]',
    ]
    item = _generated_item(mock_dynamodb, prd_generation_event, lambda_context, REVIEWS)
    assert item['content'] == 'Checkout stalls for many. [fb:fb_a][fb:fb_c] Made up. Invented.'
    assert item['analysis'] == {'problem': 'Checkout stalls. [fb:fb_a]', 'solution': 'Fix the queue. [fb:fb_b]'}
    assert item['input_feedback_ids'] == ['fb_a', 'fb_b', 'fb_c']
    sentences, _ = cited_sentences(item['content'])
    assert sentences == [{'index': 0, 'text': 'Checkout stalls for many.', 'feedback_ids': ['fb_a', 'fb_c']}]


class _Scratch:
    """The claim-check bucket, in memory: what the gather step stashes, the save step reads."""

    def __init__(self) -> None:
        self.objects: dict[str, str] = {}

    def put(self, key: str, text: str) -> str:
        self.objects[key] = text
        return key

    def get(self, key: str) -> str:
        return self.objects[key]


def _build_steps(scratch: _Scratch, spec: MagicMock, tables: MagicMock, gathered: object, body: dict,
                 methodology: dict | None = None) -> None:
    """The gather step of PRD ``JOB`` over ``gathered`` (its stashes in ``scratch``), ``methodology`` its final block."""
    with patch.multiple(H, _put_text=scratch.put, _get_text=scratch.get, get_dynamodb_resource=tables,
                        JobContext=MagicMock(), _chain_doc_type=MagicMock(return_value=spec),
                        get_versioned_document_by_allocation=MagicMock(return_value=None),
                        _chain_inputs=MagicMock(return_value=(gathered, 'PC', False, H.Grounding())),
                        _derivation=MagicMock(return_value={}),
                        _final_methodology=MagicMock(return_value=methodology or {}),
                        payload_fields=MagicMock(return_value={})):
        H._build_steps(PROJECT, JOB, body, workspace=None)


def _assemble_and_save(scratch: _Scratch, spec: MagicMock, tables: MagicMock, s3: MagicMock | None = None) -> dict:
    """The save step of PRD ``JOB`` from what ``scratch`` holds: the fields it stored (``s3`` the scratch bucket's
    client, to read its clean-up)."""
    saved = MagicMock(return_value={'document_id': 'prd_1', 'title': 'T'})
    with patch.multiple(H, _get_text=scratch.get, get_dynamodb_resource=tables, JobContext=MagicMock(),
                        _chain_doc_type=MagicMock(return_value=spec),
                        get_versioned_document_by_allocation=MagicMock(return_value=None),
                        persist_versioned_document=saved, _s3=MagicMock(return_value=s3 or MagicMock()),
                        update_job_status=MagicMock(), logger=MagicMock()):
        H._assemble_and_save(PROJECT, JOB, 'prd', 'T', 'idea', 1, workspace=None)
    return saved.call_args.args[5]


def test_the_step_functions_save_resolves_the_marks_with_the_numbers_the_gather_step_stashed():
    scratch = _Scratch()
    sample = H.FeedbackSample('### Review 1 ...', 3, False, ('fb_a', 'fb_c'), ('fb_a', '', 'fb_c'))
    gathered = H.GatheredContext('FB', 'PE', {'sources': ['webscraper']}, sample)
    spec = MagicMock()
    spec.build_steps.return_value = [{'s': 1}]
    tables = MagicMock()
    _build_steps(scratch, spec, tables, gathered, {'doc_type': 'prd', 'title': 'T'})
    assert json.loads(scratch.objects[H._scratch_key(JOB, 'review_numbers')]) == {'reviews': ['fb_a', '', 'fb_c']}

    scratch.put(H._scratch_key(JOB, 'result_0'), 'Slow. [Review 1] Gone. [Review 2] Late. [Review 3]')
    spec.assemble.side_effect = lambda output: (output.results[0], {'problem': output.results[0]})
    fields = _assemble_and_save(scratch, spec, tables)
    assert fields['content'] == 'Slow. [fb:fb_a] Gone. Late. [fb:fb_c]'
    assert fields['analysis'] == {'problem': 'Slow. [fb:fb_a] Gone. Late. [fb:fb_c]'}


@pytest.mark.parametrize('stashed', [None, '{"reviews": "fb_a"}', '[1]', '{"reviews": ["fb_a", 7]}'])
def test_review_numbers_that_cannot_be_read_back_resolve_nothing_or_only_what_they_name(stashed):
    """An execution gathered before 8.00.00 stashed none: its marks resolve to nothing and go, never to a guess."""
    objects = {} if stashed is None else {H._scratch_key(JOB, 'review_numbers'): stashed}
    with patch.object(H, '_get_text', side_effect=objects.__getitem__), patch.object(H, 'logger'):
        numbers = H._read_review_numbers(JOB)
    assert numbers == (['fb_a', ''] if stashed == '{"reviews": ["fb_a", 7]}' else [])


# ── The prompts ────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(('name', 'first'), [('prd-generation.json', 'problem_analysis'),
                                             ('prfaq-generation.json', 'customer_thinking')])
def test_the_first_step_asks_for_review_marks_and_every_later_step_carries_them(name, first):
    steps = load_prompt_file(name)['steps']
    assert next(iter(steps)) == first
    assert '{feedback_context}' in steps[first]['user_prompt_template']
    assert '[Review 3]' in steps[first]['system_prompt']
    assert 'right after the sentence' in steps[first]['system_prompt']
    for step_name, step in list(steps.items())[1:]:
        assert '{feedback_context}' not in step['user_prompt_template'], step_name
        assert 'end it with the same marks' in step['system_prompt'], step_name
        assert 'Never invent a mark' in step['system_prompt'], step_name

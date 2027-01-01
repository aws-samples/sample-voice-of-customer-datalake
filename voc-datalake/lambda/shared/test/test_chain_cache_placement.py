"""(8.00.00) Where a document chain puts its prompt-cache points (shared/converse.py ``chain_step_request``,
shared/document_writer_brief.py ``shared_prefixes_only``).

Live (DEMO-3, 2026-12-31): a one-call step sent its whole prompt as the cached prefix, wrote it and never read it, and
the writing steps of one PR/FAQ each wrote the same evidence behind their own system prompt, so none read it. A point
now goes only where a later call reads the same bytes: the shared documents first, before anything a step has of its
own."""
from unittest.mock import MagicMock, patch

import pytest

from shared.converse import MIN_CACHE_PREFIX_CHARS, chain_step_request, converse_chain
from shared.document_writer_brief import (
    EVIDENCE_HEADING,
    UPSTREAM_HEADING,
    shared_prefixes_only,
    with_upstream_documents,
    with_writer_brief,
)
from shared.prompts import get_prd_generation_steps, get_prfaq_generation_steps
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

POINT = {'cachePoint': {'type': 'default'}}
#: Long enough to cache.
DOCS = 'D' * MIN_CACHE_PREFIX_CHARS
#: The agents' evidence block, long enough to cache once headed.
EVIDENCE = 'E' * MIN_CACHE_PREFIX_CHARS
WRITING_PRFAQ = ('press_release', 'customer_faq', 'internal_faq')


def _resp(text: str = 'done') -> dict:
    return {'output': {'message': {'content': [{'text': text}]}}, 'stopReason': 'end_turn',
            'usage': {'inputTokens': 1, 'outputTokens': 1}}


@pytest.fixture
def client():
    mock = MagicMock()
    mock.converse.return_value = _resp()
    with patch('shared.converse.get_bedrock_client', return_value=mock):
        yield mock


def _message_points(kwargs: dict) -> int:
    return sum(1 for message in kwargs['messages'] for block in message['content'] if 'cachePoint' in block)


class TestAStepNoOtherStepShares:
    def test_it_sends_its_prompt_whole_with_its_system_prompt_and_no_prefix(self):
        request = chain_step_request({'system': 'SYS', 'user': f'{DOCS} after {{previous}}'}, 'PREV')
        assert request == ('', 'SYS', f'{DOCS} after PREV')

    def test_a_one_call_step_carries_no_message_cache_point(self, client):
        converse_chain([{'system': 'SYS', 'user': DOCS, 'step_name': 'customer_thinking'}], surface='documents')
        kwargs = client.converse.call_args.kwargs
        assert kwargs['messages'] == [{'role': 'user', 'content': [{'text': DOCS}]}]
        assert _message_points(kwargs) == 0


class TestASharedPrefix:
    def test_the_step_system_prompt_follows_the_shared_documents_in_the_same_words(self):
        request = chain_step_request({'system': 'SYS', 'user': 'write {previous}', 'cache_prefix': DOCS}, 'PREV')
        assert request == (DOCS, '', 'SYS\n\nwrite PREV')

    def test_a_prefix_too_short_to_cache_keeps_the_system_prompt_in_place(self):
        short = 'D' * (MIN_CACHE_PREFIX_CHARS - 1)
        assert chain_step_request({'system': 'SYS', 'user': 'u', 'cache_prefix': short}, '') == (short, 'SYS', 'u')

    def test_the_shared_documents_precede_every_per_step_part_and_the_bytes_match(self, client):
        converse_chain([{'system': f'SYSTEM {n}', 'user': f'step {n} {{previous}}', 'cache_prefix': DOCS}
                        for n in range(3)], surface='documents')
        calls = [c.kwargs for c in client.converse.call_args_list]
        assert all('system' not in kwargs for kwargs in calls)  # nothing a step has of its own before the point
        assert [kwargs['messages'][0]['content'][:2] for kwargs in calls] == [[{'text': DOCS}, POINT]] * 3
        assert calls[2]['messages'][0]['content'][2] == {'text': 'SYSTEM 2\n\nstep 2 done'}


class TestWhichStepsKeepAPrefix:
    def test_only_a_prefix_two_steps_carry_stays_one(self):
        steps = shared_prefixes_only([{'user': 'a', 'cache_prefix': 'X'}, {'user': 'b', 'cache_prefix': 'X'},
                                      {'user': 'c', 'cache_prefix': 'Y'}, {'user': 'd'}])
        assert steps == [{'user': 'a', 'cache_prefix': 'X'}, {'user': 'b', 'cache_prefix': 'X'},
                         {'user': 'Yc'}, {'user': 'd'}]

    def test_a_prfaqs_writing_steps_share_the_evidence_and_its_first_step_has_none(self):
        steps = with_writer_brief(get_prfaq_generation_steps('IDEA', 'PERSONAS', 'FEEDBACK'),
                                  {'writer_context': EVIDENCE})
        prefixes = {s['step_name']: s.get('cache_prefix') for s in steps}
        assert prefixes['customer_thinking'] is None
        assert {prefixes[name] for name in WRITING_PRFAQ} == {f'{EVIDENCE_HEADING}\n{EVIDENCE}\n\n'}

    def test_a_prds_one_writing_step_reads_its_documents_in_its_prompt_uncached(self):
        upstream = f'### The PR/FAQ\n{DOCS}'
        steps = with_writer_brief(with_upstream_documents(
            get_prd_generation_steps('IDEA', 'PERSONAS', 'FEEDBACK'), upstream), {'writer_context': EVIDENCE})
        assert all('cache_prefix' not in step for step in steps)
        prd = next(step for step in steps if step['step_name'] == 'prd_document')
        assert prd['user'].startswith(f'{UPSTREAM_HEADING}\n{upstream}\n\n{EVIDENCE_HEADING}\n{EVIDENCE}\n\n')

    def test_a_prd_without_a_brief_still_settles_its_upstream_prefix(self):
        steps = with_writer_brief(with_upstream_documents(
            get_prd_generation_steps('IDEA', 'PERSONAS', 'FEEDBACK'), f'### The PR/FAQ\n{DOCS}'), {})
        assert all('cache_prefix' not in step for step in steps)

    def test_a_prfaq_chain_reads_the_evidence_the_press_release_wrote(self, client):
        steps = with_writer_brief(get_prfaq_generation_steps('IDEA', 'PERSONAS', 'FEEDBACK'),
                                  {'writer_context': EVIDENCE})
        converse_chain(steps, surface='documents')
        first, *writing = [c.kwargs for c in client.converse.call_args_list]
        assert _message_points(first) == 0
        evidence = {'text': f'{EVIDENCE_HEADING}\n{EVIDENCE}\n\n'}
        assert [kwargs['messages'][0]['content'][:2] for kwargs in writing] == [[evidence, POINT]] * 3
        assert all('system' not in kwargs for kwargs in writing)

"""Prompt caching in shared/converse.py (8.00.00): a ``cachePoint`` after the system prompt, and in a continuation
one text block per chunk of the answer so far with a point after the last, for a Claude 4 or later model only."""
import json
from unittest.mock import MagicMock, patch

import pytest

from shared.converse import (
    MIN_CACHE_PREFIX_CHARS,
    continuation_messages,
    converse,
    converse_chain,
    supports_prompt_cache,
    user_content,
)
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

#: The model settings and check a call reads from voc-aggregates, empty under moto (an xdist worker that loaded a module
#: setting AGGREGATES_TABLE would otherwise send them to AWS: the network guard).
pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

CLAUDE = 'global.anthropic.claude-sonnet-5-5'
POINT = {'cachePoint': {'type': 'default'}}


def _resp(text: str, stop_reason: str = 'end_turn') -> dict:
    return {'output': {'message': {'content': [{'text': text}]}}, 'stopReason': stop_reason,
            'usage': {'inputTokens': 10, 'outputTokens': 5, 'cacheReadInputTokens': 7, 'cacheWriteInputTokens': 3}}


class TestWhichModelsCache:
    @pytest.mark.parametrize('model_id', [
        'global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-haiku-5-5', 'us.anthropic.claude-opus-5-5',
        'anthropic.claude-sonnet-4-20250514-v1:0'])
    def test_a_claude_4_or_later_model(self, model_id):
        assert supports_prompt_cache(model_id)

    @pytest.mark.parametrize('model_id', [
        'us.amazon.nova-2-lite-v1:0', 'anthropic.claude-3-haiku-20240307-v1:0', 'openai.gpt-oss-120b-1:0'])
    def test_never_another_model(self, model_id):
        assert not supports_prompt_cache(model_id)


class TestTheRequestShape:
    @pytest.fixture
    def client(self):
        mock = MagicMock()
        with patch('shared.converse.get_bedrock_client', return_value=mock):
            yield mock

    def test_the_system_prompt_ends_with_a_cache_point_and_the_first_message_has_none(self, client):
        client.converse.return_value = _resp('done')
        converse('Write it', system_prompt='You write PRDs.', model_id=CLAUDE)
        kwargs = client.converse.call_args.kwargs
        assert kwargs['system'] == [{'text': 'You write PRDs.'}, POINT]
        assert kwargs['messages'] == [{'role': 'user', 'content': [{'text': 'Write it'}]}]

    def test_no_system_prompt_no_point(self, client):
        client.converse.return_value = _resp('done')
        converse('Write it', model_id=CLAUDE)
        assert 'system' not in client.converse.call_args.kwargs

    def test_another_model_gets_no_point(self, client):
        client.converse.return_value = _resp('done')
        converse('Write it', system_prompt='Sys', model_id='us.amazon.nova-2-lite-v1:0')
        assert client.converse.call_args.kwargs['system'] == [{'text': 'Sys'}]

    def test_the_chunks_are_blocks_with_a_point_after_the_last_from_the_second_continuation_on(self, client):
        client.converse.side_effect = [_resp('A', 'max_tokens'), _resp('B', 'max_tokens'), _resp('C')]
        assert converse('Write it', system_prompt='Sys', model_id=CLAUDE) == 'ABC'
        first, second, third = (c.kwargs for c in client.converse.call_args_list)
        assert len(first['messages']) == 1
        # (8.00.00) live, a first continuation went on in 1 of 32 steps: it would write for nothing
        assert second['messages'][1] == {'role': 'assistant', 'content': [{'text': 'A'}]}
        assert third['messages'][1] == {'role': 'assistant', 'content': [{'text': 'A'}, {'text': 'B'}, POINT]}
        assert third['messages'][0] == {'role': 'user', 'content': [{'text': 'Write it'}]}
        assert third['system'] == [{'text': 'Sys'}, POINT]

    def test_the_cache_counts_are_logged(self, client):
        client.converse.return_value = _resp('done')
        with patch('shared.converse.logger') as logger:
            converse('Write it', model_id=CLAUDE)
        lines = [c.args[0] for c in logger.info.call_args_list]
        assert ('[BEDROCK] Usage: input_tokens=10, output_tokens=5, cache_read_tokens=7, cache_write_tokens=3, '
                'stop_reason=end_turn') in lines


def test_a_continuation_without_cache_keeps_plain_blocks():
    messages = continuation_messages('P', ['A', 'B'], 'us.amazon.nova-2-lite-v1:0')
    assert messages[1] == {'role': 'assistant', 'content': [{'text': 'A'}, {'text': 'B'}]}
    assert messages[0] == {'role': 'user', 'content': [{'text': 'P'}]}
    assert messages[2]['role'] == 'user'


#: A prefix long enough to cache (Bedrock caches from about 1,024 tokens).
LONG = 'R' * MIN_CACHE_PREFIX_CHARS


def _points(kwargs: dict) -> int:
    blocks = [*kwargs.get('system', []), *(b for m in kwargs['messages'] for b in m['content'])]
    return sum(1 for block in blocks if 'cachePoint' in block)


class TestACachedPrefix:
    """(8.00.00) The large, repeated part of the user prompt, before a cache point; the varying part after it."""

    @pytest.fixture
    def client(self):
        mock = MagicMock()
        with patch('shared.converse.get_bedrock_client', return_value=mock):
            yield mock

    def test_the_prefix_comes_first_with_a_point_after_it(self, client):
        client.converse.return_value = _resp('done')
        converse('Now the question.', system_prompt='Sys', model_id=CLAUDE, cache_prefix=LONG)
        kwargs = client.converse.call_args.kwargs
        assert kwargs['messages'] == [{'role': 'user', 'content': [{'text': LONG}, POINT,
                                                                   {'text': 'Now the question.'}]}]
        assert _points(kwargs) == 2

    def test_another_model_reads_the_same_bytes_in_one_block(self, client):
        client.converse.return_value = _resp('done')
        converse('Q', model_id='us.amazon.nova-2-lite-v1:0', cache_prefix=LONG)
        assert client.converse.call_args.kwargs['messages'][0]['content'] == [{'text': f'{LONG}Q'}]

    def test_a_prefix_too_short_to_cache_is_one_block(self):
        short = 'R' * (MIN_CACHE_PREFIX_CHARS - 1)
        assert user_content('Q', short, CLAUDE) == [{'text': f'{short}Q'}]
        assert user_content('', LONG, CLAUDE) == [{'text': LONG}, POINT]

    def test_every_continuation_and_retry_repeats_the_prefix_and_stays_within_four_points(self, client):
        client.converse.side_effect = [_resp('A', 'max_tokens'), _resp('B', 'max_tokens'), _resp('C')]
        assert converse('Q', system_prompt='Sys', model_id=CLAUDE, cache_prefix=LONG) == 'ABC'
        calls = [c.kwargs for c in client.converse.call_args_list]
        assert {json.dumps(c['messages'][0]) for c in calls} == {json.dumps(
            {'role': 'user', 'content': [{'text': LONG}, POINT, {'text': 'Q'}]})}
        assert [_points(c) for c in calls] == [2, 2, 3]

    def test_the_writing_steps_of_one_document_send_the_same_prefix(self, client):
        client.converse.return_value = _resp('done')
        documents = f'DOCUMENTS\n{LONG}\n\n'
        converse_chain([{'user': 'analyse'}, {'user': 'write from {previous}', 'cache_prefix': documents},
                        {'user': 'faq from {previous}', 'cache_prefix': documents}], surface='documents')
        first_blocks = [c.kwargs['messages'][0]['content'][0]['text'] for c in client.converse.call_args_list]
        assert first_blocks[1] == first_blocks[2] == documents  # the bytes the second step cached, the third reads
        assert client.converse.call_args_list[0].kwargs['messages'][0]['content'] == [{'text': 'analyse'}]

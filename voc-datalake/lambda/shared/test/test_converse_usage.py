"""(8.00.00) The tokens a converse() call spent, on its ConverseResult: the AI judge records them as the evidence of
its decision (agents/judge.py)."""
from unittest.mock import MagicMock, patch

import pytest

from shared.converse import ConverseResult, converse_detailed
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

_HAIKU = 'global.anthropic.claude-haiku-4-5-20251001-v1:0'


def _reply(text: str, stop: str = 'end_turn', usage: object = None) -> dict:
    response: dict = {'output': {'message': {'content': [{'text': text}]}}, 'stopReason': stop}
    if usage is not None:
        response['usage'] = usage
    return response


@pytest.fixture
def client():
    mock_client = MagicMock()
    with patch('shared.converse.get_bedrock_client', return_value=mock_client), \
            patch('shared.converse.get_active_model_id', return_value=_HAIKU):
        yield mock_client


def test_one_turn_reports_its_usage(client):
    client.converse.return_value = _reply('ok', usage={'inputTokens': 120, 'outputTokens': 30})

    result = converse_detailed('hi', surface='documents')

    assert (result.input_tokens, result.output_tokens) == (120, 30)


def test_a_continued_answer_adds_every_turn(client):
    client.converse.side_effect = [
        _reply('part one ', stop='max_tokens', usage={'inputTokens': 100, 'outputTokens': 50}),
        _reply('part two', usage={'inputTokens': 160, 'outputTokens': 20}),
    ]

    result = converse_detailed('hi', surface='documents', max_continuations=1)

    assert result.text == 'part one part two'
    assert (result.input_tokens, result.output_tokens) == (260, 70)


@pytest.mark.parametrize('usage', [None, {'inputTokens': True, 'outputTokens': -3}, {}])
def test_no_usable_count_is_zero(client, usage):
    client.converse.return_value = _reply('ok', usage=usage)

    result = converse_detailed('hi', surface='documents')

    assert (result.input_tokens, result.output_tokens) == (0, 0)


def test_the_counts_do_not_make_two_answers_differ():
    assert ConverseResult(text='ok', input_tokens=1) == ConverseResult(text='ok', output_tokens=9)

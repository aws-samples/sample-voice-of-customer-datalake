"""The Settings model test's probes (7.65.00, shared/model_capacity.py ``probe_model(model_id, probe)``).

``basic`` is the request it always was; ``json`` asks for the object ``{"ok": true}`` and ``tools`` offers one tool
and asks for its call, through ConverseStream; an answer that is not what the probe asked for is ``probe_failed``.
Only allowlisted models are probed (8.00.00 removed ``-c customModels``). The stubbed clients:
model_capacity_fixtures.py.
"""
from __future__ import annotations

import pytest

from shared import model_capacity
from shared.model_config import clear_model_cache
from shared.test.model_capacity_fixtures import GLOBAL, OK_RESPONSE, OPUS55, quota_entry, stubbed_world


@pytest.fixture
def world(monkeypatch):
    clear_model_cache()
    with stubbed_world(monkeypatch) as created:
        yield created


def _answer(*content: dict) -> dict:
    return {**OK_RESPONSE, 'output': {'message': {'role': 'assistant', 'content': list(content)}}}


def _expected(model_id: str, prompt: str, *, max_tokens: int) -> dict:
    return {'modelId': model_id, 'messages': [{'role': 'user', 'content': [{'text': prompt}]}],
            'inferenceConfig': {'maxTokens': max_tokens}}


class TestJsonProbe:
    @pytest.mark.parametrize('text', ['OK', '{"ok": false}', '["ok"]', '{"ok": tr'])
    def test_fails_on_anything_else_with_its_latency(self, world, text):
        world.bedrock_stub.add_response('converse', _answer({'text': text}), None)
        result = model_capacity.probe_model(OPUS55, 'json')
        assert (result['status'], result['ok']) == ('probe_failed', False)
        assert result['latency_ms'] is not None
        assert result['message'] == model_capacity.STATUS_MESSAGES['probe_failed']

    def test_a_claude_model_takes_the_json_probe_with_its_quota(self, world):
        world.bedrock_stub.add_response('converse', _answer({'text': '{"ok": true}'}), _expected(
            OPUS55, model_capacity.JSON_PROBE_PROMPT, max_tokens=model_capacity.CHECK_PROBE_MAX_TOKENS))
        world.list_quotas([quota_entry(GLOBAL + 'Claude Opus 5.5', 5000)])
        result = model_capacity.probe_model(OPUS55, 'json')
        assert (result['status'], result['quota']) == ('available', {'name': GLOBAL + 'Claude Opus 5.5', 'tokens_per_minute': 5000})


class TestTheStreamedToolsProbe:
    """Every model may serve chat, so each is checked the way the assistant sends tools, through ConverseStream: a
    model can take tools on Converse yet not on ConverseStream (7.65.00)."""

    @staticmethod
    def _streaming(monkeypatch, events: list[dict]) -> list[dict]:
        sent: list[dict] = []

        class _Client:
            def converse_stream(self, **kwargs):
                sent.append(kwargs)
                return {'stream': iter(events)}

        monkeypatch.setattr(model_capacity, '_bedrock_probe_client', _Client)
        return sent

    @pytest.mark.usefixtures('world')
    def test_the_tools_check_streams(self, monkeypatch):
        sent = self._streaming(monkeypatch, [
            {'messageStart': {'role': 'assistant'}},
            {'contentBlockStart': {'start': {'toolUse': {'toolUseId': 't1', 'name': model_capacity.TOOLS_PROBE_TOOL}}}},
            {'messageStop': {'stopReason': 'tool_use'}}])
        result = model_capacity.probe_model(OPUS55, 'tools')
        assert [result['status'], sent[0]['toolConfig']] == ['available', model_capacity._PROBE_TOOL_CONFIG]

    @pytest.mark.usefixtures('world')
    def test_a_streamed_text_answer_fails_it(self, monkeypatch):
        self._streaming(monkeypatch, [{'contentBlockDelta': {'delta': {'text': 'I would call it.'}}}])
        assert model_capacity.probe_model(OPUS55, 'tools')['status'] == 'probe_failed'


class TestBasicProbe:
    def test_a_failing_model_is_classified(self, world):
        world.converse_error('ModelNotReadyException', 'warming up')
        assert model_capacity.probe_model(OPUS55)['status'] == 'not_ready'

    def test_a_model_outside_the_allowlist_has_no_quota_name(self):
        assert model_capacity.quota_name('amazon.nova-pro-v1:0') is None

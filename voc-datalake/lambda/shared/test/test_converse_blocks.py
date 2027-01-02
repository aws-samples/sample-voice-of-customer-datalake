"""``shared.converse.converse_blocks``: the one path for Converse calls whose turn is not plain text.

Persona import (image), design references (image) and email intake (attachments)
once built their own requests. Each former request
is written out below as the literal it was, and the new call must hand boto exactly
those kwargs (the callers' own suites pin the same requests from their side).
"""
from __future__ import annotations

import contextlib
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from email_intake import model_calls
from email_intake.mime import Attachment
from shared import model_config
from shared.converse import DEFAULT_MAX_RETRIES, build_blocks_request, converse_blocks
from shared.model_pick import NO_MODEL, NoModelAvailable

MODEL = 'global.anthropic.test-model'
NO_TEMPERATURE_MODEL = sorted(model_config._OMIT_TEMPERATURE_IDS)[0]
IMAGE = [{'image': {'format': 'png', 'source': {'bytes': b'img'}}}, {'text': 'Describe it.'}]


@pytest.fixture
def retry():
    """The shared retry policy, recorded and run once."""
    recorder = MagicMock(side_effect=lambda call, **_kwargs: call())
    with patch('shared.converse.bedrock_call_with_retry', recorder):
        yield recorder


def _client(answer: dict | None = None) -> Any:
    client = MagicMock()
    client.converse.return_value = answer if answer is not None else {'output': {'message': {'content': []}}}
    return client


class TestTheRequest:
    @pytest.mark.usefixtures('retry')
    def test_a_data_path_request_walks_past_a_model_gone_at_bedrock(self, monkeypatch):
        # (ingestion, never_refused: the passing model first; gone, the next one of the walk serves)
        from botocore.exceptions import ClientError

        from shared import model_fallback
        monkeypatch.setattr(model_fallback, 'cooldown_until', {})
        client = _client()
        gone = ClientError({'Error': {'Code': 'ResourceNotFoundException', 'Message': 'gone'}}, 'Converse')
        client.converse.side_effect = [gone, {'output': {'message': {'content': []}}}]
        with patch('shared.converse.resolved_model_id', return_value=MODEL), \
                patch('shared.converse._resolved_model', return_value=MODEL), \
                patch('shared.converse.data_path_chain',
                      return_value=((MODEL, NO_TEMPERATURE_MODEL), frozenset({MODEL}))), \
                contextlib.suppress(ClientError):  # (no walk: the request ends on the first model's error)
            converse_blocks(client, IMAGE, surface='utility', system_prompt='s', max_tokens=10, step_name='x',
                            never_refused=True)
        assert [call.kwargs['modelId'] for call in client.converse.call_args_list] == [MODEL, NO_TEMPERATURE_MODEL]

    def test_an_image_turn_carries_the_system_prompt_and_the_budget_only(self):
        assert build_blocks_request(MODEL, messages=[{'role': 'user', 'content': IMAGE}],
                                    system_prompt='S', max_tokens=100) == {
            'modelId': MODEL, 'system': [{'text': 'S'}],
            'messages': [{'role': 'user', 'content': IMAGE}], 'inferenceConfig': {'maxTokens': 100},
        }

    def test_a_temperature_is_sent_only_to_a_model_that_accepts_it(self):
        def config(model: str) -> dict:
            return build_blocks_request(model, messages=[], system_prompt='S', max_tokens=10,
                                        temperature=0.3)['inferenceConfig']
        assert config(MODEL) == {'maxTokens': 10, 'temperature': 0.3}
        assert config(NO_TEMPERATURE_MODEL) == {'maxTokens': 10}

    def test_no_system_block_without_a_system_prompt(self):
        kwargs = build_blocks_request(MODEL, messages=[], system_prompt='', max_tokens=10)
        assert 'system' not in kwargs

    def test_an_eu_deployment_sends_the_eu_profile(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv(model_config.INFERENCE_SCOPE_ENV, 'eu')
        assert build_blocks_request(MODEL, messages=[], system_prompt='', max_tokens=1)['modelId'] == \
            'eu.anthropic.test-model'


class TestTheCall:
    def test_the_surfaces_model_is_resolved_judged_and_the_raw_response_returned(self, retry):
        answer = {'output': {'message': {'content': [{'text': 'a design system'}]}}}
        client = _client(answer)
        with patch('shared.converse.resolved_model_id', return_value=MODEL) as model, \
                patch('shared.converse.fallback_chain', return_value=(MODEL,)) as walk:
            assert converse_blocks(client, IMAGE, surface='documents', system_prompt='S', max_tokens=5,
                                   step_name='step') is answer
        model.assert_called_once_with('documents')
        walk.assert_called_once_with(MODEL, 'documents', counted=True)  # (this call's own walk: a fall counted once)
        client.converse.assert_called_once_with(
            modelId=MODEL, system=[{'text': 'S'}], messages=[{'role': 'user', 'content': IMAGE}],
            inferenceConfig={'maxTokens': 5},
        )
        assert retry.call_args.kwargs == {'max_retries': DEFAULT_MAX_RETRIES, 'step_name': 'step',
                                          'call_label': 'the Bedrock call'}

    @pytest.mark.usefixtures('retry')
    def test_the_walks_first_model_is_sent_when_the_check_moved_the_call(self):
        client = _client()
        with patch('shared.converse.resolved_model_id', return_value=MODEL), \
                patch('shared.converse.fallback_chain', return_value=(NO_TEMPERATURE_MODEL, MODEL)):
            converse_blocks(client, IMAGE, surface='documents', system_prompt='S', max_tokens=5, step_name='step')
        assert client.converse.call_args.kwargs['modelId'] == NO_TEMPERATURE_MODEL

    @pytest.mark.usefixtures('retry')
    def test_a_resolved_model_id_is_used_as_given_while_the_check_lets_it_run(self):
        client = _client()
        with patch('shared.converse.get_active_model_id') as model, \
                patch('shared.converse.fallback_chain', return_value=(NO_TEMPERATURE_MODEL, MODEL)) as walk:
            converse_blocks(client, IMAGE, surface='documents', model_id=MODEL, system_prompt='S',
                            max_tokens=5, step_name='step')
        model.assert_not_called()
        # (the caller's resolution, call=True, counted its fall already: this walk counts nothing)
        walk.assert_called_once_with(MODEL, 'documents', counted=False)
        assert client.converse.call_args.kwargs['modelId'] == MODEL

    def test_the_checks_refusal_is_raised_before_any_model_call(self, retry):
        client = _client()
        with patch('shared.converse.resolved_model_id', return_value=MODEL), \
                patch('shared.converse.fallback_chain', side_effect=NoModelAvailable), \
                pytest.raises(NoModelAvailable) as refused:
            converse_blocks(client, IMAGE, surface='documents', system_prompt='S', max_tokens=5, step_name='step')
        assert refused.value.message == NO_MODEL
        client.converse.assert_not_called()
        retry.assert_not_called()

    def test_the_retry_policy_settings_pass_through(self, retry):
        with patch('shared.converse.resolved_model_id', return_value=MODEL), \
                patch('shared.converse.fallback_chain', return_value=(MODEL,)):
            converse_blocks(_client(), IMAGE, surface='utility', system_prompt='S', max_tokens=5,
                            max_retries=2, step_name='s', call_label='client.converse(image)')
        assert retry.call_args.kwargs == {'max_retries': 2, 'step_name': 's', 'call_label': 'client.converse(image)'}


class TestTheEmailAttachmentRequestIsUnchanged:
    """Formerly build_single_turn_request(temperature=None) with the blocks put before the text."""

    def test_every_attachment_then_the_fenced_subject_with_no_temperature(self, retry):
        client = _client({'output': {'message': {'content': [{'text': '[]'}]}}})
        attachments = [Attachment('invoice.pdf', 'application/pdf', 'document', 3, b'pdf'),
                       Attachment('shot.png', 'image/png', 'image', 3, b'png')]
        # (ingestion: the data path's walk, never refused by the check; one model here)
        with patch('shared.converse.resolved_model_id', return_value=MODEL) as model, \
                patch('shared.converse.data_path_chain', return_value=((MODEL,), frozenset({MODEL}))):
            model_calls.summarise_attachments(client, 'Hello', attachments)
        model.assert_called_once_with(model_calls.SURFACE)
        prompt = (f'{model_calls.data_block("email", "Subject: Hello")}\n\n'
                  'The attachments, in order:\n1. Attachment 1\n2. Attachment 2\n\nAnswer the JSON array.')
        client.converse.assert_called_once_with(
            modelId=MODEL,
            messages=[{'role': 'user', 'content': [
                {'document': {'format': 'pdf', 'name': 'Attachment 1', 'source': {'bytes': b'pdf'}}},
                {'image': {'format': 'png', 'source': {'bytes': b'png'}}},
                {'text': prompt},
            ]}],
            inferenceConfig={'maxTokens': model_calls._SUMMARY_MAX_TOKENS},
            system=[{'text': model_calls._SUMMARY_SYSTEM}],
        )
        assert retry.call_args.kwargs == {'max_retries': DEFAULT_MAX_RETRIES, 'step_name': 'email_attachments',
                                          'call_label': 'Converse (email attachments)'}

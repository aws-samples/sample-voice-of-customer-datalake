"""(7.607.00) Fable 5.2 in the Converse loop: a refusal goes on with Opus 5.5 in a new conversation, any other refusal is
a crash, never a session that ends as done; and the loop only ever appends to what it sent (Fable refuses a replayed
thinking block after any edit to the system prompt, the tools or an earlier turn)."""
import copy
import json
from typing import Any

import pytest

from engineering.runtime.harness.converse_loop import FALLBACK, REFUSALS, ConverseAdapter, ModelDeclined
from engineering.runtime.harness.ports import InboxMessage
from engineering.runtime.test.harness_fakes import FakeBedrock, World, opened, use, world
from engineering.runtime.test.harness_fakes import checkpoints as _checkpoints

FABLE = 'global.anthropic.claude-fable-5-2'
OPUS = 'global.anthropic.claude-opus-5-5'


class DecliningBedrock(FakeBedrock):
    """``FakeBedrock`` whose calls ``declines`` names (0 the first) stop as a refusal (Converse's ``content_filtered``),
    a scripted answer unspent."""

    def __init__(self, answers: list[list[dict[str, Any]]], declines: frozenset[int]) -> None:
        super().__init__(answers)
        self._declines = declines

    def converse(self, **request: Any) -> dict[str, Any]:
        if len(self.requests) in self._declines:
            self.requests.append(copy.deepcopy(request))
            return {'output': {'message': {'role': 'assistant', 'content': [{'text': 'I cannot help with that.'}]}},
                    'stopReason': 'content_filtered', 'usage': {'inputTokens': 100, 'outputTokens': 5}}
        return super().converse(**request)


def _declining(tmp_path: Any, *declines: int) -> tuple[World, DecliningBedrock, ConverseAdapter]:
    """A fixer's session, a Bedrock with no scripted answer that declines the calls ``declines`` names, and the
    Converse loop on Fable over it."""
    bedrock = DecliningBedrock([], declines=frozenset(declines))
    return world(tmp_path), bedrock, ConverseAdapter(bedrock, FABLE)


def _models(bedrock: FakeBedrock) -> list[str]:
    """The model each request went to, in turn."""
    return [request['modelId'] for request in bedrock.requests]


def test_fable_falls_back_to_opus_and_converse_names_a_refusal_content_filtered():
    assert {FABLE: OPUS} == FALLBACK
    # (botocore's bedrock-runtime StopReason has no 'refusal': Converse reports Claude's refusal as content_filtered)
    assert {'refusal', 'content_filtered'} == REFUSALS


def test_the_harnesss_refusals_are_the_product_extracts():
    # (the harness ships in the images without shared/, so it keeps its own copy: held here to the platform's)
    from shared.product_extract_model import REFUSAL_STOP_REASONS
    assert REFUSALS == REFUSAL_STOP_REASONS


def test_a_fable_refusal_goes_on_with_opus_in_a_new_conversation_from_the_notes(tmp_path):
    w = world(tmp_path)
    bedrock = DecliningBedrock([[use('save_checkpoint', 't1', notes='split the parser', plan=['test'])],
                                [use('finish', 't2', summary='fixed')]], declines=frozenset({1}))
    assert ConverseAdapter(bedrock, FABLE, effort='high').run(w.session) == 'done'
    assert _models(bedrock) == [FABLE, FABLE, OPUS]
    after = bedrock.requests[2]['messages']
    assert [message['role'] for message in after] == ['user']
    first = after[0]['content'][0]['text']
    assert f'{FABLE} declined to go on with this task, so you continue it on {OPUS} in a new conversation' in first
    assert f'{opened("checkpoint", w.session.context.fence)}\nsplit the parser' in first
    # The declined conversation, its thinking and its reply, are never sent again.
    assert 'I cannot help with that.' not in json.dumps(after)
    assert bedrock.requests[2]['additionalModelRequestFields']['output_config'] == {'effort': 'high'}
    status = json.loads((tmp_path / 'home' / '.voc' / 'status.json').read_text())
    assert set(status['tokens']) == {FABLE, OPUS}
    # (the save_checkpoint's, then the fallback's own before the new conversation)
    assert [state['notes'] for state in _checkpoints(w.store)] == ['split the parser', 'split the parser']


def test_a_fallback_is_on_the_status_report_at_once(tmp_path, monkeypatch):
    # (7.616.00) the run page's note: written when the session falls back, before the fallback's first call
    w = world(tmp_path)
    bedrock = DecliningBedrock([[use('finish', 't1', summary='fixed')]], declines=frozenset({0}))
    seen: list[Any] = []
    original = bedrock.converse

    def converse(**request: Any) -> dict[str, Any]:
        path = tmp_path / 'home' / '.voc' / 'status.json'
        seen.append(json.loads(path.read_text()).get('model_fallback') if path.exists() else None)
        return original(**request)

    monkeypatch.setattr(bedrock, 'converse', converse)
    assert ConverseAdapter(bedrock, FABLE).run(w.session) == 'done'
    assert seen == [None, {'from': FABLE, 'to': OPUS, 'why': 'refusal', 'turn': 0}]
    status = json.loads((tmp_path / 'home' / '.voc' / 'status.json').read_text())
    assert status['model_fallback'] == {'from': FABLE, 'to': OPUS, 'why': 'refusal', 'turn': 0}


def test_a_session_that_never_falls_back_reports_none(tmp_path):
    w = world(tmp_path)
    bedrock = DecliningBedrock([[use('finish', 't1', summary='fixed')]], declines=frozenset())
    assert ConverseAdapter(bedrock, FABLE).run(w.session) == 'done'
    assert 'model_fallback' not in json.loads((tmp_path / 'home' / '.voc' / 'status.json').read_text())


def test_a_restored_sessions_fallback_gives_its_notes_once(tmp_path):
    w = world(tmp_path)
    w.session.restored = {'position': {'turn': 4}, 'notes': 'tried the regex', 'plan': ['next']}
    w.session.remember(w.session.restored)
    bedrock = DecliningBedrock([[use('finish', 't1', summary='ok')]], declines=frozenset({0}))
    assert ConverseAdapter(bedrock, FABLE).run(w.session) == 'done'
    first = bedrock.requests[1]['messages'][0]['content'][0]['text']
    assert first.count('tried the regex') == 1
    assert f'{FABLE} declined to go on with this task' in first


def test_the_messages_the_refused_model_had_reach_the_fallback_and_are_done_only_once_it_saves(tmp_path):
    w = world(tmp_path)
    # A question taken on the turn Fable declines, and one it had a turn before: neither saved in its notes yet.
    w.inbox.queued = [[InboxMessage('question', 'Which file?', event_id='e-1')],
                      [InboxMessage('question', 'Is it the parser?', event_id='e-2')]]
    bedrock = DecliningBedrock([[use('list_files', 't1', path='')],
                                [use('save_checkpoint', 't2', notes='on it')], [use('finish', 't3', summary='ok')]],
                               declines=frozenset({1}))
    assert ConverseAdapter(bedrock, FABLE).run(w.session) == 'done'
    first = bedrock.requests[2]['messages'][0]['content'][0]['text']
    fence = w.session.context.fence
    assert first.count(opened('message:question', fence)) == 2
    assert 'Which file?' in first
    assert 'Is it the parser?' in first
    # (done once the fallback model saved its notes after having them, never at the fallback itself)
    assert w.inbox.finished == ['e-1', 'e-2']


def test_a_refusal_with_no_fallback_is_a_crash_after_a_checkpoint(tmp_path):
    w = world(tmp_path)
    bedrock = DecliningBedrock([[use('save_checkpoint', 't1', notes='half way')]], declines=frozenset({1}))
    with pytest.raises(ModelDeclined, match=f'{OPUS} declined the request'):
        ConverseAdapter(bedrock, OPUS).run(w.session)
    assert _checkpoints(w.store)[-1]['notes'] == 'half way'


def test_the_fallback_declining_too_is_a_crash(tmp_path):
    w, bedrock, adapter = _declining(tmp_path, 0, 1)
    with pytest.raises(ModelDeclined, match=f'{OPUS} declined the request'):
        adapter.run(w.session)
    assert _models(bedrock) == [FABLE, OPUS]


def test_a_session_falls_back_once_even_where_the_fallback_has_one(tmp_path, monkeypatch):
    from engineering.runtime.harness import converse_loop
    monkeypatch.setattr(converse_loop, 'FALLBACK', {FABLE: OPUS, OPUS: FABLE})
    w, bedrock, adapter = _declining(tmp_path, 0, 1, 2)
    with pytest.raises(ModelDeclined, match=f'{OPUS} declined the request'):
        adapter.run(w.session)
    assert _models(bedrock) == [FABLE, OPUS]


def test_a_thinking_block_goes_back_byte_for_byte_in_every_later_request(tmp_path):
    w = world(tmp_path)
    thought = {'reasoningContent': {'reasoningText': {'text': 'the split is off by one', 'signature': 'sig-1'}}}
    bedrock = FakeBedrock([[thought, use('read_file', 't1', path='src/parse.py')],
                           [use('list_files', 't2', path='')], [use('finish', 't3', summary='fixed')]])
    assert ConverseAdapter(bedrock, FABLE).run(w.session) == 'done'
    replies = [request['messages'][1] for request in bedrock.requests[1:]]
    assert [reply['content'][0] for reply in replies] == [thought, thought]
    assert json.dumps(replies[0], sort_keys=True) == json.dumps(replies[1], sort_keys=True)


def test_every_request_is_the_one_before_it_with_turns_appended(tmp_path):
    w = world(tmp_path)
    # A tool turn, a note from the inbox, a nudge, a cut reply asked again, then the finish.
    w.inbox.queued = [[], [InboxMessage('question', 'What is your state?')]]
    bedrock = FakeBedrock([[use('read_file', 't1', path='src/parse.py')], [{'text': 'Thinking it over.'}],
                           [use('finish', 't2', summary='fixed')]], cut=frozenset({2}))
    assert ConverseAdapter(bedrock, FABLE).run(w.session) == 'done'
    assert len(bedrock.requests) == 4
    assert opened('message:question', w.session.context.fence) in json.dumps(bedrock.requests[1]['messages'])
    for before, after in zip(bedrock.requests, bedrock.requests[1:], strict=False):
        assert after['system'] == before['system']
        assert after['toolConfig'] == before['toolConfig']
        assert after['messages'][:len(before['messages'])] == before['messages']

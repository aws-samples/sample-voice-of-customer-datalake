"""(8.00.00) Compaction inside a session: the Converse loop summarises the older part of its conversation in a fixed
format when the prompt nears its input budget, keeps the latest part as it was, fences both as data in a new
conversation, records the summary and prices its call; a context overflow is compacted and asked again, once; the
pause at ``MAX_INPUT_TOKENS`` stays the fallback."""
from __future__ import annotations

import copy
from typing import Any

from botocore.exceptions import ClientError

from engineering.runtime.harness import compaction
from engineering.runtime.harness.compaction import (
    COMPACTED,
    FILES_CHANGED,
    FILES_READ,
    SUMMARY_ASK,
    SUMMARY_SYSTEM,
    files_touched,
    names_overflow,
    split,
    summary_of,
)
from engineering.runtime.harness.converse_loop import MAX_INPUT_TOKENS, ConverseAdapter
from engineering.runtime.harness.transcript import Transcript
from engineering.runtime.test.harness_fakes import FakeBedrock, opened, use, world
from engineering.runtime.test.test_engineering_transcripts import PREFIX, CreateOnly
from engineering.views_thread import compaction_text

SUMMARY = '## Goal\n- Fix the parser.\n## Decisions\n- Split on whitespace.\n## Open items\n- Run the tests.'
#: An assistant reply long enough to be kept whole (about 22,500 tokens of text).
LONG = 'word ' * 18_000
OVERFLOW = ClientError({'Error': {'Code': 'ValidationException',
                                  'Message': 'Input is too long for requested model.'}}, 'ConverseStream')


class _Scripted(FakeBedrock):
    """The scripted replies, each with its own ``usage``; the requests ``refuse`` names (0 the first) refused for
    their context, a scripted reply unspent."""

    def __init__(self, answers: list[list[dict[str, Any]]], usages: list[dict[str, int]],
                 refuse: frozenset[int] = frozenset()) -> None:
        super().__init__(answers)
        self._usages = usages
        self._refuse = refuse
        self.sent = 0

    def converse(self, **request: Any) -> dict[str, Any]:
        self.sent += 1
        if self.sent - 1 in self._refuse:
            self.requests.append(copy.deepcopy(request))
            raise OVERFLOW
        answer = super().converse(**request)
        answer['usage'] = self._usages.pop(0) if self._usages else {'inputTokens': 1_000, 'outputTokens': 10}
        return answer


SMALL = {'inputTokens': 1_000, 'outputTokens': 10}


def _work() -> list[list[dict[str, Any]]]:
    """A read, a long reply with a write, a progress report: the conversation the budget's compaction finds."""
    return [[use('read_file', 't1', path='src/parse.py')],
            [{'text': LONG}, use('write_file', 't2', path='src/new.py', text='x = 1\n')],
            [use('report_progress', 't3', step='testing')]]


def _transcribed(tmp_path: Any) -> tuple[Any, CreateOnly]:
    w = world(tmp_path)
    store = CreateOnly()
    w.session.context.transcript = Transcript(store, PREFIX)
    return w, store


def _events(w: Any, store: CreateOnly, kind: str) -> list[dict[str, Any]]:
    w.session.context.transcript.flush()
    return [event for event in store.events() if event['kind'] == kind]


# -- near the input budget -----------------------------------------------------------------------------------------


def test_a_conversation_near_its_input_budget_is_compacted_in_place_and_goes_on(tmp_path):
    w, store = _transcribed(tmp_path)
    bedrock = _Scripted([*_work(), [{'text': SUMMARY}], [use('finish', 't5', summary='fixed')]],
                        [SMALL, SMALL, {'inputTokens': 2_000, 'cacheReadInputTokens': 98_000, 'outputTokens': 10},
                         {'inputTokens': 6_000, 'outputTokens': 400}, SMALL])
    assert ConverseAdapter(bedrock, 'model-a').run(w.session) == 'done'
    assert len(bedrock.requests) == 5
    summary_call, after = bedrock.requests[3], bedrock.requests[4]
    # The summary call: the older part as data, the fixed format asked, no tool.
    assert 'toolConfig' not in summary_call
    assert summary_call['system'][0]['text'].endswith(SUMMARY_SYSTEM)
    asked = summary_call['messages'][0]['content'][0]['text']
    assert opened('conversation', w.session.context.fence) in asked
    assert asked.endswith(SUMMARY_ASK)
    assert '[tool call read_file t1]' in asked
    assert LONG not in asked   # (the long reply is in the kept part)
    # The new conversation: one message, the opening, the summary with the files from the tool calls, the kept part.
    [first] = after['messages']
    text = first['content'][0]['text']
    assert text.startswith('Task task-1')
    assert COMPACTED in text
    assert opened('compaction:summary', w.session.context.fence) in text
    assert f'{FILES_READ}\n- src/parse.py\n\n{FILES_CHANGED}\n- src/new.py' in text
    # (the kept part's end, about KEEP_TOKENS: the long reply's start is left out, marked)
    assert opened('compaction:recent', w.session.context.fence) in text
    assert 'word ' * 14_000 in text
    assert '[... the earlier text left out]' in text
    assert '[tool call report_progress t3]' in text
    # The summary call's tokens are the session's too (its spend prices them), and the transcript says what happened.
    assert w.session.context.status.tokens['model-a']['in'] == 1_000 + 1_000 + 2_000 + 6_000 + 1_000
    [event] = _events(w, store, 'compaction')
    assert (event['why'], event['summarised_messages'], event['kept_messages']) == ('budget', 3, 4)
    assert event['prompt_tokens'] == 100_000
    assert event['files_changed'] == ['src/new.py']
    assert SUMMARY.splitlines()[0] in event['summary']
    calls = _events(w, store, 'model_call')
    assert [call.get('purpose') for call in calls] == [None, None, None, 'compaction', None]


def test_a_summary_off_its_format_leaves_the_conversation_and_the_pause_stays_the_fallback(tmp_path):
    w, store = _transcribed(tmp_path)
    bedrock = _Scripted([*_work(), [{'text': 'I did some things.'}]],
                        [SMALL, SMALL, {'inputTokens': MAX_INPUT_TOKENS, 'outputTokens': 10}, SMALL])
    assert ConverseAdapter(bedrock, 'model-a').run(w.session) == 'paused'
    assert len(bedrock.requests) == 4   # (the summary call, then the pause: no call on a compacted conversation)
    [failed] = _events(w, store, 'compaction_failed')
    assert failed['why'] == 'budget'
    assert 'left out a section' in failed['error']
    assert not _events(w, store, 'compaction')


def test_below_the_threshold_nothing_is_compacted(tmp_path):
    w = world(tmp_path)
    bedrock = _Scripted([*_work(), [use('finish', 't4', summary='fixed')]],
                        [SMALL, SMALL, {'inputTokens': compaction.COMPACT_AT - 1, 'outputTokens': 10}, SMALL])
    assert ConverseAdapter(bedrock, 'model-a').run(w.session) == 'done'
    assert len(bedrock.requests[3]['messages']) == 7   # (the same conversation, grown)


# -- a context overflow --------------------------------------------------------------------------------------------


def test_a_context_overflow_is_compacted_and_asked_again_once(tmp_path):
    w, store = _transcribed(tmp_path)
    bedrock = _Scripted([*_work()[:2], [{'text': SUMMARY}], [use('finish', 't5', summary='fixed')]],
                        [SMALL, SMALL, SMALL, SMALL], refuse=frozenset({2}))
    assert ConverseAdapter(bedrock, 'model-a').run(w.session) == 'done'
    # The refused call, the summary call, then the same turn asked again on the compacted conversation.
    assert len(bedrock.requests) == 5
    assert len(bedrock.requests[2]['messages']) == 5
    assert len(bedrock.requests[4]['messages']) == 1
    [event] = _events(w, store, 'compaction')
    assert (event['why'], event['prompt_tokens']) == ('overflow', None)


def test_an_overflow_that_cannot_be_compacted_or_still_does_not_fit_pauses(tmp_path):
    # The opening alone overflows: nothing to summarise, the pause.
    w = world(tmp_path / 'opening')
    alone = _Scripted([], [], refuse=frozenset({0}))
    assert ConverseAdapter(alone, 'model-a').run(w.session) == 'paused'
    assert alone.sent == 1
    # Compacted, and still too long: the pause, no third try.
    w = world(tmp_path / 'still')
    still = _Scripted([*_work()[:2], [{'text': SUMMARY}]], [SMALL, SMALL, SMALL], refuse=frozenset({2, 4}))
    assert ConverseAdapter(still, 'model-a').run(w.session) == 'paused'
    assert still.sent == 5


# -- the parts -----------------------------------------------------------------------------------------------------


def test_the_kept_part_starts_at_a_reply_so_no_result_is_kept_without_its_call():
    opening = {'role': 'user', 'content': [{'text': 'task'}]}
    small = [{'role': 'assistant', 'content': [{'text': 'a'}]}, {'role': 'user', 'content': [{'text': 'b'}]}]
    long_reply = {'role': 'assistant', 'content': [{'text': LONG}]}
    messages = [opening, *small, long_reply, {'role': 'user', 'content': [{'text': 'r'}]}, *small]
    assert split(messages) == 3
    assert messages[split(messages) or 0]['role'] == 'assistant'
    # (an end shorter than what is kept: compacting cannot help)
    assert split([opening, *small]) is None
    assert split([opening]) is None


def test_the_files_come_from_the_tool_calls_each_once_in_order():
    messages = [{'role': 'assistant', 'content': [use('read_file', 'a', path='b.py'), use('write_file', 'b', path='c.py'),
                                                  use('read_file', 'c', path='b.py'), use('run', 'd', argv=['ls']),
                                                  use('edit_file', 'e', path='a.py'), {'text': 'I changed z.py'}]}]
    assert files_touched(messages) == (['b.py'], ['c.py', 'a.py'])


def test_a_summary_takes_the_three_sections_in_order_then_the_files():
    assert summary_of(SUMMARY, [], ['x.py']) == (
        f'{SUMMARY}\n\n{FILES_READ}\n- (none)\n\n{FILES_CHANGED}\n- x.py')
    assert summary_of('Preamble.\n' + SUMMARY, ['a'], [])
    assert summary_of('## Goal\n## Open items\n## Decisions', [], []) is None   # (out of order)
    assert summary_of('## Goal\n## Decisions', [], []) is None


def test_only_a_validation_error_about_the_context_is_an_overflow():
    assert names_overflow(OVERFLOW)
    stream = ClientError({'Error': {'Code': 'validationException', 'Message': 'prompt is too long: 210000 tokens'}},
                         'ConverseStream')
    assert names_overflow(stream)
    assert not names_overflow(ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'too long a queue'}},
                                          'Converse'))
    assert not names_overflow(ClientError({'Error': {'Code': 'ValidationException',
                                                     'Message': 'the data retention mode'}}, 'Converse'))
    assert not names_overflow(RuntimeError('too long'))


def test_the_run_thread_says_a_compaction_and_a_failed_one():
    assert compaction_text({'kind': 'compaction', 'turn': 7, 'why': 'budget', 'summarised_messages': 9,
                            'kept_messages': 4}) == ('The conversation was compacted at turn 7 (it neared the input '
                                                     'budget): 9 older messages summarised, the latest 4 kept.')
    assert 'pauses at its input budget' in compaction_text({'kind': 'compaction_failed', 'turn': 2, 'why': 'overflow',
                                                            'error': 'cut'})

"""(8.00.00) The native harness's model calls stream (ConverseStream), bounded by their silences.

``stream.converse_streamed`` rebuilds Converse's answer from the events (text, tool calls, reasoning, stop reason,
usage with its cache counts); a call ends only when no event comes for ``STREAM_IDLE_SECONDS`` (or past
``STREAM_MAX_SECONDS`` in all), as ``ModelTimedOut``, never sent again; each event is liveness, so a reply that streams
longer than the stall rule never gets its task stopped."""
from __future__ import annotations

import threading
from collections.abc import Iterator
from dataclasses import replace
from typing import Any

import pytest
from botocore.exceptions import ClientError

from engineering.runtime.caps import Timings
from engineering.runtime.harness import main as harness_main
from engineering.runtime.harness import stream
from engineering.runtime.harness.converse_loop import ConverseAdapter, ModelTimedOut
from engineering.runtime.harness.model_wait import WAITING_ON_THE_MODEL, ModelWait
from engineering.runtime.liveness import judge
from engineering.runtime.ports import Lease
from engineering.runtime.test.harness_fakes import FakeBedrock, as_stream, checkpoints, use, world
from engineering.runtime.test.test_engineering_caps import SESSION as SUPERVISED
from engineering.runtime.test.test_engineering_harness_main import IDS, ClockedBoard


class _Client:
    """A ``bedrock-runtime``-shaped client whose ConverseStream answers ``events``."""

    def __init__(self, events: Any) -> None:
        self.events = events
        self.requests: list[dict[str, Any]] = []

    def converse_stream(self, **request: Any) -> dict[str, Any]:
        self.requests.append(request)
        return {'stream': self.events}


def _streamed(events: Any, **bounds: Any) -> dict[str, Any]:
    seen: list[int] = []
    answer = stream.converse_streamed(_Client(events), {'modelId': 'model-a'}, on_event=lambda: seen.append(1),
                                      **bounds)
    assert len(seen) == len(events)   # (each event is liveness)
    return answer


def _delta(index: int, **delta: Any) -> dict[str, Any]:
    return {'contentBlockDelta': {'contentBlockIndex': index, 'delta': delta}}


# -- the answer ------------------------------------------------------------------------------------------------------


def test_a_tool_use_stream_is_rebuilt_as_conversess_answer_its_input_from_its_json_parts():
    events = [{'messageStart': {'role': 'assistant'}},
              _delta(0, reasoningContent={'text': 'I should read '}), _delta(0, reasoningContent={'text': 'it.'}),
              _delta(0, reasoningContent={'signature': 'sig-1'}), {'contentBlockStop': {'contentBlockIndex': 0}},
              _delta(1, text='Reading '), _delta(1, text='the file.'), {'contentBlockStop': {'contentBlockIndex': 1}},
              {'contentBlockStart': {'contentBlockIndex': 2, 'start': {
                  'toolUse': {'toolUseId': 'tu-1', 'name': 'read_file'}}}},
              _delta(2, toolUse={'input': '{"pa'}), _delta(2, toolUse={'input': 'th": "src/parse.py"}'}),
              {'contentBlockStop': {'contentBlockIndex': 2}},
              {'messageStop': {'stopReason': 'tool_use'}},
              {'metadata': {'usage': {'inputTokens': 40, 'outputTokens': 12, 'cacheReadInputTokens': 3_000,
                                      'cacheWriteInputTokens': 600}, 'metrics': {'latencyMs': 900}}}]
    assert _streamed(events) == {
        'output': {'message': {'role': 'assistant', 'content': [
            {'reasoningContent': {'reasoningText': {'text': 'I should read it.', 'signature': 'sig-1'}}},
            {'text': 'Reading the file.'},
            {'toolUse': {'toolUseId': 'tu-1', 'name': 'read_file', 'input': {'path': 'src/parse.py'}}}]}},
        'stopReason': 'tool_use',
        'usage': {'inputTokens': 40, 'outputTokens': 12, 'cacheReadInputTokens': 3_000, 'cacheWriteInputTokens': 600},
        'metrics': {'latencyMs': 900}}


def test_redacted_reasoning_and_a_tool_call_with_no_input_keep_their_shape():
    events = [{'messageStart': {'role': 'assistant'}}, _delta(0, reasoningContent={'redactedContent': b'\x01\x02'}),
              {'contentBlockStart': {'contentBlockIndex': 1, 'start': {'toolUse': {'toolUseId': 't', 'name': 'finish'}}}},
              {'messageStop': {'stopReason': 'tool_use'}}, {'metadata': {'usage': {'inputTokens': 1, 'outputTokens': 1}}}]
    content = _streamed(events)['output']['message']['content']
    assert content == [{'reasoningContent': {'redactedContent': b'\x01\x02'}},
                       {'toolUse': {'toolUseId': 't', 'name': 'finish', 'input': {}}}]


@pytest.mark.parametrize('cut', ['messageStop', 'metadata'])
def test_a_stream_that_ends_before_its_stop_reason_or_its_usage_is_never_taken(cut):
    events = [event for event in as_stream({'output': {'message': {'role': 'assistant', 'content': [{'text': 'hi'}]}},
                                             'stopReason': 'end_turn', 'usage': {'inputTokens': 9, 'outputTokens': 1}})
              if cut not in event]
    with pytest.raises(stream.StreamIncomplete):
        _streamed(events)


def test_an_error_event_is_raised_as_it_came():
    def failing() -> Iterator[dict[str, Any]]:
        yield {'messageStart': {'role': 'assistant'}}
        raise ClientError({'Error': {'Code': 'ModelStreamErrorException', 'Message': 'broken'}}, 'ConverseStream')

    with pytest.raises(ClientError, match='broken'):
        stream.converse_streamed(_Client(failing()), {}, on_event=lambda: None)


def test_a_read_timeout_inside_the_stream_is_a_timed_out_stream():
    class ReadTimeoutError(Exception):
        """urllib3's, by name (the stream's reader sees it)."""

    def timing_out() -> Iterator[dict[str, Any]]:
        yield {'messageStart': {'role': 'assistant'}}
        raise ReadTimeoutError('read timed out')

    with pytest.raises(stream.StreamTimedOut, match='timed out reading'):
        stream.converse_streamed(_Client(timing_out()), {}, on_event=lambda: None)


# -- the bounds ------------------------------------------------------------------------------------------------------


class _SilentBedrock(FakeBedrock):
    """Starts its reply, then sends nothing until ``release``."""

    def __init__(self) -> None:
        super().__init__([])
        self.release = threading.Event()

    def converse_stream(self, **request: Any) -> dict[str, Any]:
        self.requests.append(request)
        release = self.release

        def silent() -> Iterator[dict[str, Any]]:
            yield {'messageStart': {'role': 'assistant'}}
            release.wait(5)

        return {'stream': silent()}


def test_a_stream_that_idles_ends_the_call_as_timed_out_its_work_saved_and_nothing_sent_again(tmp_path):
    w = world(tmp_path)
    bedrock = _SilentBedrock()
    try:
        with pytest.raises(ModelTimedOut, match=r'sent nothing for 0\.05 s'):
            ConverseAdapter(bedrock, 'model-a', stream=True, idle=0.05).run(w.session)
    finally:
        bedrock.release.set()
    assert len(bedrock.requests) == 1
    assert checkpoints(w.store)   # (the crash's checkpoint, before it was raised)
    assert stream.STREAM_IDLE_SECONDS == 300 == harness_main.STREAM_READ_TIMEOUT


def test_a_stream_past_its_overall_bound_ends_however_it_streams():
    ticks = iter(range(0, 10**6, 100))
    events = [{'messageStart': {'role': 'assistant'}}] + [_delta(0, text='x')] * 100
    with pytest.raises(stream.StreamTimedOut, match='streamed for more than 1800 s'):
        stream.converse_streamed(_Client(events), {}, on_event=lambda: None, clock=lambda: float(next(ticks)))


def test_the_agents_loop_streams_and_takes_the_same_answers_as_converse(tmp_path):
    answers = [[use('report_progress', 't1', step='reading')], [use('finish', 't2', summary='fixed')]]
    ends = []
    for streaming in (False, True):
        w = world(tmp_path / str(streaming))
        # (one fence for both sessions: the opening fences the knowledge pack and memory as data, with the session's
        # own random fence, 7.50.00)
        w.session.context.fence = '0123456789abcdef'
        bedrock = FakeBedrock([list(answer) for answer in answers])
        ends.append((ConverseAdapter(bedrock, 'model-a', stream=streaming).run(w.session),
                     w.session.context.status.tokens, [request['messages'] for request in bedrock.requests]))
    assert ends[0] == ends[1]
    assert ends[1][0] == 'done'


# -- liveness --------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize('renewed', [True, False], ids=['each-event-is-liveness', 'one-line-per-request'])
def test_a_reply_that_streams_longer_than_the_stall_rule_never_gets_its_task_stopped(tmp_path, monkeypatch, renewed):
    """A reply streamed for 25 minutes, an event every 30 seconds; the heartbeat beats once a minute, the supervisor
    judges every second. Each event renews the call's line (``ModelWait.streamed``): one line a minute, never stopped.
    With one line per request (as a Converse call), the task would be stopped mid-reply."""
    timings, now = Timings(), [0.0]
    board = ClockedBoard(clock=now)
    wait = ModelWait(after=harness_main.HEARTBEAT_SECONDS, clock=lambda: now[0])
    # Each event is taken (the call's thread tells the wait) before the fake clock moves on: the stream is read on a
    # thread of its own, which would otherwise run ahead of the events' handling.
    taken, renew = threading.Event(), wait.streamed

    def streamed() -> None:
        if renewed:
            renew()
        taken.set()

    monkeypatch.setattr(wait, 'streamed', streamed)
    supervised, verdicts = [SUPERVISED], []

    def spend(seconds: int) -> None:
        for _ in range(seconds):
            now[0] += 1
            if now[0] % harness_main.HEARTBEAT_SECONDS == 0:
                harness_main.beat(board, IDS, wait)
            lease = Lease(task_id='task-1', agent_id='fixer-1', renewed_at=board.renewed_at,
                          last_progress_at=board.progress_at)
            verdict = judge(supervised[0], lease, int(now[0]), timings)
            if verdict in ('ask_state', 'clear_ask'):
                supervised[0] = replace(supervised[0], asked_at=int(now[0]) if verdict == 'ask_state' else None)
            verdicts.append(verdict)

    class LongReply(FakeBedrock):
        def converse_stream(self, **request: Any) -> dict[str, Any]:
            self.requests.append(request)

            def paced() -> Iterator[dict[str, Any]]:
                yield {'messageStart': {'role': 'assistant'}}
                for _ in range(50):
                    assert taken.wait(5)
                    taken.clear()
                    spend(30)
                    yield _delta(0, text='more ')
                yield {'contentBlockStart': {'contentBlockIndex': 1, 'start': {
                    'toolUse': {'toolUseId': 't1', 'name': 'finish'}}}}
                yield _delta(1, toolUse={'input': '{"summary": "fixed"}'})
                yield {'messageStop': {'stopReason': 'tool_use'}}
                yield {'metadata': {'usage': {'inputTokens': 10, 'outputTokens': 20_000}}}

            return {'stream': paced()}

    w = world(tmp_path)
    w.session.context.model_wait = wait
    assert ConverseAdapter(LongReply([]), 'model-a', stream=True).run(w.session) == 'done'
    assert now[0] == 50 * 30 > timings.stall_after + timings.answer_window
    lines = [step for *_, step in board.progress_seen if step == WAITING_ON_THE_MODEL]
    if renewed:
        assert len(lines) == 25   # (one a minute while it streams, the first a minute after it was sent)
        assert not {'stalled', 'crashed'} & set(verdicts)
    else:
        assert (len(lines), 'stalled' in verdicts) == (1, True)

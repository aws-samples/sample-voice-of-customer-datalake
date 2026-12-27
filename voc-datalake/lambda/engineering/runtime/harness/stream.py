"""(8.00.00) A model call of the Converse loop made with ConverseStream, bounded by its silences.

Converse answers once the whole reply is written, so before 8.00.00 a call was bounded as a whole (a 600-second read
timeout): a long but healthy reply ended the session as ``ModelTimedOut``. ConverseStream sends the reply as it is
written, event by event (``messageStart``, ``contentBlockStart``, ``contentBlockDelta``, ``contentBlockStop``,
``messageStop``, ``metadata``), so a call is ended only when no event comes for ``STREAM_IDLE_SECONDS`` (300 s, the
harness's Bedrock client's read timeout too, ``main.bedrock_client``), and in all after ``STREAM_MAX_SECONDS``.

``converse_streamed`` rebuilds the answer Converse would have given (``{'output': {'message': ...}, 'stopReason',
'usage', 'metrics'}``): the text blocks, the tool calls with their input parsed from its JSON parts, the reasoning
blocks with their signature (sent back unchanged on the next turn) or their redacted content, the stop reason, and the
usage with its cache counts. A stream that ends before its ``messageStop`` and its ``metadata`` (its usage) is
``StreamIncomplete``: never a reply whose tokens would be counted as none. An error event (botocore raises it as the
stream is read: a ``ClientError``) is raised as it came, so the loop judges it as it judges a Converse error.

The stream is read on a thread of its own, its events handed over a queue, so the call's thread waits for the next one
at most the time left of both bounds; at the end, or on an error, the stream is closed, which ends that thread.
``on_event`` is told of each event (the model wait: a streaming call shows as alive while it streams,
``model_wait.ModelWait.streamed``).
"""
from __future__ import annotations

import contextlib
import json
import queue
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any, Final, Self

#: The longest silence of a streaming call: no event for this long and the call ends (``StreamTimedOut``).
STREAM_IDLE_SECONDS: Final = 300
#: The longest a streaming call runs in all, however it streams (a reply of ``converse_loop.MAX_TOKENS`` tokens,
#: thinking included, at about 18 tokens a second).
STREAM_MAX_SECONDS: Final = 1_800


class StreamTimedOut(RuntimeError):
    """No event for ``STREAM_IDLE_SECONDS``, or the call past ``STREAM_MAX_SECONDS`` (the loop raises it as
    ``converse_loop.ModelTimedOut``: a crash, never the call made again)."""


class StreamIncomplete(RuntimeError):
    """The stream ended before its stop reason or its usage: the reply is not taken, nor its tokens left uncounted."""


def is_read_timeout(error: BaseException) -> bool:
    """Whether ``error`` is a socket read timing out (botocore's or urllib3's ``ReadTimeoutError``, read by name: the
    stream's reader sees urllib3's, a request's start botocore's)."""
    return any(kind.__name__ == 'ReadTimeoutError' for kind in type(error).__mro__)


@dataclass
class _Block:
    """One content block as its events build it."""

    kind: str = 'text'
    parts: list[str] = field(default_factory=list)
    tool_id: str = ''
    name: str = ''
    signature: str = ''
    redacted: bytes = b''

    def content(self) -> dict[str, Any]:
        """The block as Converse gives it."""
        text = ''.join(self.parts)
        if self.kind == 'toolUse':
            return {'toolUse': {'toolUseId': self.tool_id, 'name': self.name, 'input': _tool_input(text)}}
        if self.kind == 'reasoning':
            if self.redacted and not text:
                return {'reasoningContent': {'redactedContent': self.redacted}}
            reasoning: dict[str, Any] = {'text': text, **({'signature': self.signature} if self.signature else {})}
            return {'reasoningContent': {'reasoningText': reasoning}}
        return {'text': text}


def _tool_input(text: str) -> dict[str, Any]:
    """A tool call's input from its streamed JSON: an object, else empty (a reply cut mid-call; the tool then refuses
    for its arguments, and a cut reply is never run: ``converse_loop.CUT``)."""
    if not text.strip():
        return {}
    try:
        parsed = json.loads(text)
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


@dataclass
class _Reply:
    """The answer the events build."""

    role: str = 'assistant'
    blocks: dict[int, _Block] = field(default_factory=dict)
    stop: str | None = None
    usage: dict[str, Any] | None = None
    metrics: dict[str, Any] = field(default_factory=dict)

    def add(self, event: Mapping[str, Any]) -> None:
        if 'messageStart' in event:
            self.role = str(event['messageStart'].get('role', 'assistant'))
        elif 'contentBlockStart' in event:
            start = event['contentBlockStart']
            tool = (start.get('start') or {}).get('toolUse')
            if isinstance(tool, Mapping):
                self.blocks[int(start.get('contentBlockIndex', 0))] = _Block(
                    kind='toolUse', tool_id=str(tool.get('toolUseId', '')), name=str(tool.get('name', '')))
        elif 'contentBlockDelta' in event:
            self._delta(event['contentBlockDelta'])
        elif 'messageStop' in event:
            self.stop = str(event['messageStop'].get('stopReason', ''))
        elif 'metadata' in event:
            metadata = event['metadata']
            self.usage = dict(metadata.get('usage') or {})
            self.metrics = dict(metadata.get('metrics') or {})

    def _delta(self, event: Mapping[str, Any]) -> None:
        index, delta = int(event.get('contentBlockIndex', 0)), event.get('delta') or {}
        if 'toolUse' in delta:
            self.blocks.setdefault(index, _Block(kind='toolUse')).parts.append(str(delta['toolUse'].get('input', '')))
        elif 'reasoningContent' in delta:
            block = self.blocks.setdefault(index, _Block(kind='reasoning'))
            reasoning = delta['reasoningContent']
            block.parts.append(str(reasoning.get('text', '')))
            block.signature += str(reasoning.get('signature', ''))
            redacted = reasoning.get('redactedContent')
            if isinstance(redacted, bytes | bytearray):
                block.redacted += bytes(redacted)
        elif 'text' in delta:
            self.blocks.setdefault(index, _Block()).parts.append(str(delta['text']))

    def answer(self) -> dict[str, Any]:
        if self.stop is None or self.usage is None:
            raise StreamIncomplete('the model\'s reply stream ended before its stop reason and its usage')
        content = [self.blocks[index].content() for index in sorted(self.blocks)]
        return {'output': {'message': {'role': self.role, 'content': content}}, 'stopReason': self.stop,
                'usage': self.usage, 'metrics': self.metrics}


class _Reader:
    """The stream read on a thread of its own, its events (or its end, or its error) handed over a queue; closed on
    leaving, which ends a read still under way."""

    def __init__(self, stream: Any) -> None:
        self._stream = stream
        self._queue: queue.Queue[tuple[str, Any]] = queue.Queue()

    def __enter__(self) -> Self:
        threading.Thread(target=self._read, daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        close = getattr(self._stream, 'close', None)
        if callable(close):
            with contextlib.suppress(Exception):
                close()

    def _read(self) -> None:
        try:
            for event in self._stream:
                self._queue.put(('event', event))
        except Exception as error:  # noqa: BLE001 - handed to the call's thread, which raises it
            self._queue.put(('error', error))
        else:
            self._queue.put(('end', None))

    def events(self, idle: float, overall: float, clock: Callable[[], float]) -> Iterator[Mapping[str, Any]]:
        """Each event as it comes: ``StreamTimedOut`` after ``idle`` seconds without one or ``overall`` in all
        (``clock``'s seconds); the stream's own error raised as it came (a read timeout as ``StreamTimedOut``)."""
        started = clock()
        while True:
            left = overall - (clock() - started)
            if left <= 0:
                raise StreamTimedOut(f'the model\'s reply streamed for more than {overall:g} s')
            try:
                kind, item = self._queue.get(timeout=min(idle, left))
            except queue.Empty:
                raise StreamTimedOut(f'the model sent nothing for {min(idle, left):g} s') from None
            if kind == 'end':
                return
            if kind == 'error':
                if is_read_timeout(item):
                    raise StreamTimedOut(f'the model\'s reply stream timed out reading: {item}') from item
                raise item
            yield item


def converse_streamed(client: Any, request: Mapping[str, Any], *, on_event: Callable[[], None],
                      idle: float = STREAM_IDLE_SECONDS, overall: float = STREAM_MAX_SECONDS,
                      clock: Callable[[], float] = time.monotonic) -> dict[str, Any]:
    """One ConverseStream call of ``request`` (Converse's fields) on ``client``, its answer in Converse's shape."""
    response = client.converse_stream(**request)
    reply = _Reply()
    with _Reader(response['stream']) as reader:
        for event in reader.events(idle, overall, clock):
            on_event()
            reply.add(event)
    return reply.answer()

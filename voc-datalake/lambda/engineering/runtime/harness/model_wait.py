"""A model call in flight counts as liveness (7.58.01, the review gate's R2-3).

The supervisor's stall rule (``runtime/liveness.py``) reads progress reports only: none for ``stall_after`` (10
minutes) and it asks the agent for its state, none within the answer window (3 minutes) after that and it stops the
task. A Converse call answers once its whole reply is written (``converse_loop.MAX_TOKENS``, thinking included), and a
reply cut at the cap is asked for again, so the native harness's model calls can keep an agent busy, not stalled, for
minutes on end: before 7.58.01 such a call could get its task stopped mid-call, and the paid call was lost.

The Converse loop holds ``ModelWait.calling`` around each call, and botocore says each request it sends for it
(``sent``, on ``before-send``: the call's first, or the same request sent again after a throttle or a server error,
each a request of its own; 7.63.00: never after a read timeout, ``main.bedrock_client``). The harness's heartbeat
(``main._heartbeat``, once a minute) reports ``WAITING_ON_THE_MODEL`` for a request still in flight ``after`` seconds
after it was sent: one line per request, so a short call reports nothing and a long one one line, never one a minute.
The harness's Bedrock timeouts bound how long a request can run after its line (``main.BEDROCK_READ_TIMEOUT``: a test
holds them inside the stall rule's window).

A report is one step from the call's end (``report``, 7.63.00): the line it sends has no ``waiting``, and a report
without it closes the wait on the lease, so a line sent after its call returned would close the wait the coordinator's
``wait_for_agents`` opens right after that call. The call's end waits for a report under way, and a report never
starts once the call has ended.

(8.00.00) An agent's call streams (``stream.py``): each event of its reply is liveness (``streamed``), so a reply that
streams for long gets a line every ``after`` seconds, and the call ends after ``stream.STREAM_IDLE_SECONDS`` without
an event, well inside the stall rule's window after its last line.
"""
from __future__ import annotations

import contextlib
import threading
import time
from collections.abc import Callable, Generator
from typing import Any, Final

#: The progress step the heartbeat reports for a request in flight (one board line: ``tools.progress_line``).
WAITING_ON_THE_MODEL: Final = 'waiting on the model'


class ModelWait:
    """The request in flight of the session's model call, as the heartbeat reads it (thread-safe: the call runs on the
    session's thread, the heartbeat on its own)."""

    def __init__(self, after: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._after = after
        self._clock = clock
        self._lock = threading.Lock()
        #: Held across a report (``report``: the request due, its line sent, marked reported) and by the call's end
        #: (``calling``), so no line of a call reaches the board after the call returned.
        self._reporting = threading.Lock()
        self._calling = False
        #: The requests sent so far; the one in flight's number and when it was sent (``clock``), None for none; and
        #: the last one whose line was reported.
        self._requests = 0
        self._sent: float | None = None
        self._reported = 0

    @contextlib.contextmanager
    def calling(self) -> Generator[None]:
        """Around one model call: its first request is sent now, and none is in flight once it returns or raises."""
        with self._lock:
            self._calling = True
        self.sent()
        try:
            yield
        finally:
            # (after a report under way, never between its look and its line: ``report``)
            with self._reporting, self._lock:
                self._calling, self._sent = False, None

    def sent(self, **_: Any) -> None:
        """A request of the call is sent (botocore's ``before-send`` handler: it returns None, so the request goes);
        it is reported once if it runs past ``after``. Outside a call, nothing."""
        with self._lock:
            if self._calling:
                self._requests += 1
                self._sent = self._clock()

    def streamed(self) -> None:
        """(8.00.00) An event of a streaming call's reply arrived (``stream.converse_streamed``): the call is alive.
        Once the request in flight has had its line, a new one is counted from now, so a reply that streams for long
        is reported again each ``after`` seconds (the stall rule never stops a task whose model is writing), and one
        that falls silent is not (its call ends at ``stream.STREAM_IDLE_SECONDS``). Outside a call, nothing."""
        with self._lock:
            if self._calling and self._sent is not None and self._reported == self._requests:
                self._requests += 1
                self._sent = self._clock()

    def due(self) -> int | None:
        """The request in flight to report now (its number, for ``reported``): sent at least ``after`` seconds ago,
        and not reported yet; None for none."""
        with self._lock:
            if self._sent is None or self._reported == self._requests or self._clock() - self._sent < self._after:
                return None
            return self._requests

    def reported(self, request: int) -> None:
        """Request ``request`` (``due``'s) was reported: it is not again (one that failed is, at the next look)."""
        with self._lock:
            self._reported = max(self._reported, request)

    def report(self, send: Callable[[], None]) -> None:
        """Report the request in flight that is due (``due``) with ``send`` (the board's line), then mark it reported,
        all while its call cannot end (``calling`` waits for it). ``send``'s error is raised, and the request is
        reported at the next look."""
        with self._reporting:
            request = self.due()
            if request is not None:
                send()
                self.reported(request)

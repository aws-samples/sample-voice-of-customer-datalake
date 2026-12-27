"""The harness's way to run anything: the session's own runner (``unit_runner``), never a shell of its own.

A repository command (a build, a test, a gate tool) goes to the runner as repository code, so it runs as
``code``, boxed in its own namespaces, without network (the dependency step alone has the registries,
before any other repository code); the agent's own git commands go as the agent's. The runner masks
credentials in every output before the harness sees it.
"""
from __future__ import annotations

import json
import time
import urllib.request
from collections.abc import Callable, Sequence
from typing import Any, Final

from engineering.runtime.checkout import CHECKOUT_DIR as CHECKOUT
from engineering.runtime.unit_runner import OUTPUT_STREAMS

#: The runner's agent API on loopback (unit_runner.AGENT_PORT): the one runner port the agent user may reach.
RUNNER_URL: Final = 'http://127.0.0.1:8081'
ENV: Final = '/usr/bin/env'
POLL_SECONDS: Final = 1.0
#: While a command runs, ``on_wait`` is called every this many polls (about a minute).
POLLS_PER_WAIT: Final = 60


class RunnerClient:
    """``run`` a command in the agent's session through its runner and wait for its result."""

    def __init__(self, base: str = RUNNER_URL, *, sleep: Callable[[float], None] = time.sleep,
                 opener: Callable[[urllib.request.Request], Any] | None = None) -> None:
        self._base = base
        self._sleep = sleep
        self._open = opener or _open_json

    def run(self, argv: Sequence[str], *, timeout_seconds: int, repository_code: bool = True,
            network: bool = False, in_checkout: bool = True,
            on_wait: Callable[[], None] | None = None) -> dict[str, Any]:
        """The command's result: ``exit_code``, ``stdout_tail``, ``stderr_tail``, ``duration_seconds``, ``timed_out``,
        and (8.00.00) each stream's size (``stdout_bytes``, ``stderr_bytes``) and its ``exec_id``, by which ``output``
        pages its whole streams.

        ``in_checkout`` runs it from the checkout (``env -C``: the runner starts every command in ``/work``);
        ``on_wait`` is called about once a minute while it runs (a long build is progress, not a stall).
        """
        command = [ENV, '-C', CHECKOUT, *argv] if in_checkout else list(argv)
        body = {'argv': command, 'timeout_seconds': timeout_seconds, 'repository_code': repository_code,
                'network': network}
        started = self._open(urllib.request.Request(f'{self._base}/exec', data=json.dumps(body).encode(),
                                                    method='POST', headers={'Content-Type': 'application/json'}))
        exec_id = str(started['exec_id'])
        polls = 0
        while True:
            answer = self._open(urllib.request.Request(f'{self._base}/exec/{exec_id}'))
            if answer.get('state') == 'done':
                return {**{key: value for key, value in answer.items() if key != 'state'}, 'exec_id': exec_id}
            polls += 1
            if on_wait is not None and polls % POLLS_PER_WAIT == 0:
                on_wait()
            self._sleep(POLL_SECONDS)

    def output(self, exec_id: str, stream: str, offset: int) -> dict[str, Any]:
        """(8.00.00) A page of a finished command's whole ``stream`` from byte ``offset``, as the runner answers it
        (``unit_runner.CommandJob.output``: ``{text, end, more, bytes}``); ``OSError`` for a refusal."""
        if not exec_id.isalnum() or stream not in OUTPUT_STREAMS or type(offset) is not int or offset < 0:
            raise ValueError('an exec id, stdout or stderr, and a byte offset from 0')
        answer = self._open(urllib.request.Request(f'{self._base}/exec/{exec_id}/output/{stream}?offset={offset}'))
        if not isinstance(answer, dict):
            raise OSError('the runner answered no page')
        return answer


def _open_json(request: urllib.request.Request) -> Any:
    # The runner on the session's own loopback (a constant URL, never one from the model or the repository).
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.loads(answer.read())

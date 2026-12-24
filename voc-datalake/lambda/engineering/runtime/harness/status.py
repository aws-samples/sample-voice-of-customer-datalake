"""The harness's own report for the run monitor: its step, its recent tool calls, its tokens per model (and, 7.58.00,
a Kiro session's credits: ``add_credits``; 7.616.00, its model fallback: ``fell_back``).

Written to ``~/.voc/status.json`` in the agent's home (the runner reads it without following links,
bounded and scrubbed: ``unit_runner.Runner.status``), atomically, after every model call and tool call.
"""
from __future__ import annotations

import json
import os
import tempfile
from collections import deque
from typing import Final

from engineering.runtime.interface import MICRO_CREDITS

MAX_RECENT: Final = 10


class StatusReport:
    def __init__(self, home: str) -> None:
        self._directory = os.path.join(home, '.voc')
        self.step = ''
        self.recent_tools: deque[str] = deque(maxlen=MAX_RECENT)
        #: ``{model_id: {'in': n, 'out': n}}``, cumulated over this session's life.
        self.tokens: dict[str, dict[str, int]] = {}
        #: (7.616.00) This harness's model fallback (``converse_loop._fall_back``): ``{from, to, why, turn}``; None
        #: while its model runs on.
        self.model_fallback: dict[str, str | int] | None = None

    def add_tokens(self, model_id: str, tokens_in: int, tokens_out: int) -> None:
        counts = self.tokens.setdefault(model_id, {'in': 0, 'out': 0})
        counts['in'] += tokens_in
        counts['out'] += tokens_out
        self.write()

    def add_credits(self, model_id: str, micro_credits: int) -> None:
        """(7.58.00) A Kiro turn's credits, in millionths (``interface.MICRO_CREDITS``), on the model's counts."""
        counts = self.tokens.setdefault(model_id, {'in': 0, 'out': 0})
        counts[MICRO_CREDITS] = counts.get(MICRO_CREDITS, 0) + micro_credits
        self.write()

    def fell_back(self, declined: str, to: str, why: str, turn: int) -> None:
        """(7.616.00) The session's model ``declined`` at ``turn`` and the session went on with ``to`` from there
        (``why``: ``refusal`` or ``retention_mode``), reported at once so the run page can say so."""
        self.model_fallback = {'from': declined, 'to': to, 'why': why, 'turn': turn}
        self.write()

    def tool(self, name: str) -> None:
        self.recent_tools.append(name)
        self.write()

    def at(self, step: str) -> None:
        self.step = step
        self.write()

    def write(self) -> None:
        os.makedirs(self._directory, mode=0o700, exist_ok=True)
        report: dict[str, object] = {'step': self.step, 'recent_tools': list(self.recent_tools), 'tokens': self.tokens}
        if self.model_fallback is not None:
            report['model_fallback'] = self.model_fallback
        body = json.dumps(report)
        fd, staged = tempfile.mkstemp(dir=self._directory, prefix='.status-')
        with os.fdopen(fd, 'w') as stream:
            stream.write(body)
        os.replace(staged, os.path.join(self._directory, 'status.json'))

"""The harness's own report for the run monitor: its step, its recent tool calls, its tokens per model (and, 7.58.00,
a Kiro session's credits: ``add_credits``; 7.616.00, its model fallback: ``fell_back``; 8.00.00, of each model's tokens
those of its calls within the model's long-context threshold, and its prompt cache's reads and writes: ``add_tokens``,
``within_standard``).

Written to ``~/.voc/status.json`` in the agent's home (the runner reads it without following links,
bounded and scrubbed: ``unit_runner.Runner.status``), atomically, after every model call and tool call.
"""
from __future__ import annotations

import json
import os
import tempfile
from collections import deque
from typing import Final

from engineering.runtime.interface import (
    CACHE_READ,
    CACHE_WRITE,
    MICRO_CREDITS,
    STANDARD_CACHE_READ,
    STANDARD_CACHE_WRITE,
    STANDARD_IN,
    STANDARD_OUT,
)

MAX_RECENT: Final = 10
#: (8.00.00) The long-context thresholds the cost caps price by: per model, the largest prompt (input, cache read and
#: cache write tokens) billed at its standard figures (shared/model_prices.py ``PRICE_LIST.long_context``, each tier's
#: ``from_tokens``; Haiku 5.5's from its Amazon Bedrock model card). The images ship the harness without shared/'s price
#: list, so the table is named here, held equal to it by test_engineering_long_context_calls.py. A model not here has
#: no threshold this harness judges: its calls are counted standard, and the caps price a tier with no named threshold
#: long whatever the harness says (``caps.TokenPrices.standard``).
LONG_CONTEXT_FROM: Final = {'global.anthropic.claude-haiku-5-5': 100_000}


def within_standard(model_id: str, prompt_tokens: int) -> bool:
    """Whether one call of ``model_id`` whose prompt held ``prompt_tokens`` is billed at the standard figures:
    shared/model_prices.py ``past_threshold``'s rule, per call (exactly the threshold is standard, one over it long)."""
    threshold = LONG_CONTEXT_FROM.get(model_id)
    return threshold is None or prompt_tokens <= threshold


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

    def add_tokens(self, model_id: str, tokens_in: int, tokens_out: int, cache_read: int = 0,
                   cache_write: int = 0) -> None:
        """One model call's tokens on its model's counts; (8.00.00) also on ``standard_in`` / ``standard_out`` when
        the call was within its model's long-context threshold (``within_standard``), judged on its whole prompt: its
        input, ``cache_read`` and ``cache_write`` (the call's prompt cache tokens, ``caching.py``). The cache tokens are
        counted too (``CACHE_READ``, ``CACHE_WRITE``, and their standard parts), each only once a call had some, so a
        session that never caches reports the shape it did before."""
        counts = self.tokens.setdefault(model_id, {'in': 0, 'out': 0})
        counts['in'] += tokens_in
        counts['out'] += tokens_out
        standard = within_standard(model_id, tokens_in + cache_read + cache_write)
        counts[STANDARD_IN] = counts.get(STANDARD_IN, 0) + (tokens_in if standard else 0)
        counts[STANDARD_OUT] = counts.get(STANDARD_OUT, 0) + (tokens_out if standard else 0)
        for kind, standard_kind, tokens in ((CACHE_READ, STANDARD_CACHE_READ, cache_read),
                                            (CACHE_WRITE, STANDARD_CACHE_WRITE, cache_write)):
            if tokens > 0:
                counts[kind] = counts.get(kind, 0) + tokens
                if standard:
                    counts[standard_kind] = counts.get(standard_kind, 0) + tokens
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

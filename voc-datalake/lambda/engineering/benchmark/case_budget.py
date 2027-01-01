"""A benchmark case's token budget and the session's running count (8.00.00, review engineering-12; the owner's decision
#13): what makes a benchmark's worst case a number the runtime can admit it on, and what it spent readable on every
way out.

- **A case's budget** (``CaseBudget``): the Converse client a case's loop calls, one per case and skill. A send goes only
  when its worst case still fits the case's budget (``limits.CASE_TOKENS_IN`` in, ``limits.CASE_TOKENS_OUT`` out): what
  the case already spent, by each answer's own usage, plus the send's request bytes as input tokens with
  ``INPUT_MARGIN_TOKENS`` (a token is at least a byte of the request's JSON) and its own ``maxTokens`` as output. One
  that does not fit is never sent (``CaseBudgetReached``: the case fails, as any candidate's error fails it,
  benchmark/runner.py), so no case spends past its budget, and the runtime admits a benchmark on its cases x 2 skills
  x that budget (runtime/benchmark_wiring.py). A send that raises may still be billed: it counts at its worst case.
- **The running count** (``RunningCount``): every case's tokens, both skills', added as each answer comes, and written
  after each change as a new, create-only object ``<n>.json`` under ``running_prefix(result_key)`` (the session's own
  agent keys; the workspace bucket refuses any overwrite), ``n`` from 1 with no gap (a write that fails is made again
  at the next change, under the same ``n``; one that landed though its answer was lost, which ``landed`` finds, counts
  as written and the totals go under ``n + 1``, so the count never freezes on the create-only refusal). Each holds the totals so far, so the last one holds them all; the runtime
  finds it without a listing (``latest``: a doubling probe, then a halving search) and books it whatever way the
  benchmark ended (runtime/benchmark_run.py).

The standard library only, so the agents' images ship it.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from engineering.benchmark.limits import CASE_TOKENS_IN, CASE_TOKENS_OUT

#: What one send's input may pass its request's bytes by (a tool's definition as the model reads it): the offline
#: driver's margin too (benchmark/drive.py ``INPUT_MARGIN_TOKENS``).
INPUT_MARGIN_TOKENS: Final = 10_000
#: The usage fields of an answer's input (the prompt cache's, which the benchmark does not use, counted all the same).
INPUT_USAGE: Final = ('inputTokens', 'cacheReadInputTokens', 'cacheWriteInputTokens')
#: The most running count objects one benchmark writes (a send each: far above cases x 2 skills x a loop's turns).
MAX_COUNTS: Final = 1 << 16
COUNT_SCHEMA: Final = 'voc-bench-tokens/1'


class CaseBudgetReached(Exception):
    """A send whose worst case does not fit its case's budget: never sent."""


def running_prefix(result_key: str) -> str:
    """Where a benchmark's running count objects go: beside its result, under the session's own agent keys
    (``…/_bench/attempt-1/v000001.json`` → ``…/_bench/attempt-1/v000001-tokens/``)."""
    stem = result_key.removesuffix('.json')
    return f'{stem}-tokens/'


def count_key(prefix: str, number: int) -> str:
    return f'{prefix}{number:06d}.json'


def count_body(tokens_in: int, tokens_out: int) -> bytes:
    return json.dumps({'schema': COUNT_SCHEMA, 'tokens_in': tokens_in, 'tokens_out': tokens_out}).encode()


def read_count(body: bytes) -> tuple[int, int] | None:
    """A running count object's totals, or None for one that is not one (never trusted past its shape)."""
    try:
        data = json.loads(body)
    except ValueError:
        return None
    if not isinstance(data, dict) or data.get('schema') != COUNT_SCHEMA:
        return None
    tokens_in, tokens_out = data.get('tokens_in'), data.get('tokens_out')
    if type(tokens_in) is not int or type(tokens_out) is not int or min(tokens_in, tokens_out) < 0:
        return None
    return tokens_in, tokens_out


def latest(read: Callable[[int], bytes | None]) -> tuple[int, int]:
    """The last running count's totals (``(0, 0)`` when none was written): ``read(n)`` answers object ``n``'s body, or
    None when it is not there. Objects ``1…N`` exist with no gap, so a doubling probe finds a bound past ``N`` and a
    halving search ``N`` itself, in about ``2 log N`` reads."""
    first = read(1)
    if first is None:
        return 0, 0
    low, high, body = 1, 2, first
    while high <= MAX_COUNTS and (probed := read(high)) is not None:
        low, high, body = high, high * 2, probed
    while high - low > 1:   # (low exists, high does not: the writer never passes MAX_COUNTS)
        middle = (low + high) // 2
        probed = read(middle)
        if probed is None:
            high = middle
        else:
            low, body = middle, probed
    counted = read_count(body)
    return counted if counted is not None else (0, 0)


@dataclass
class RunningCount:
    """Every case's tokens so far, written after each change (the module's doc); ``write(n, body)``: a create-only put
    that raises when it fails; ``landed(n)`` (optional): whether object ``n`` is there, asked after a failed write."""

    write: Callable[[int, bytes], None]
    landed: Callable[[int], bool] | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    written: int = 0

    def add(self, tokens_in: int, tokens_out: int) -> None:
        if not (tokens_in or tokens_out):
            return
        self.tokens_in += tokens_in
        self.tokens_out += tokens_out
        body = count_body(self.tokens_in, self.tokens_out)
        while self.written < MAX_COUNTS:
            number = self.written + 1
            try:
                self.write(number, body)
            except Exception:  # noqa: BLE001 - written again at the next change, under the same number (no gap)
                if not self._landed(number):
                    return
                # (REVIEW-3 engineering-01) It landed, its answer lost: every later write of ``number`` is refused
                # (create-only), so it counts as written and these totals go under the next number.
                self.written = number
                continue
            self.written = number
            return

    def _landed(self, number: int) -> bool:
        if self.landed is None:
            return False
        try:
            return self.landed(number)
        except Exception:  # noqa: BLE001 - not known to be there: written again at the next change, as before
            return False


def request_bytes(request: Mapping[str, Any]) -> int:
    """A Converse request's JSON bytes (a token is at least one of them): the offline driver's measure too
    (benchmark/drive.py)."""
    return len(json.dumps(request, default=str, ensure_ascii=False).encode())


def output_cap(request: Mapping[str, Any]) -> int | None:
    """A request's own ``maxTokens``, or None when it sets none (or not a positive whole number)."""
    config = request.get('inferenceConfig')
    cap = config.get('maxTokens') if isinstance(config, Mapping) else None
    return cap if type(cap) is int and cap > 0 else None


@dataclass
class CaseBudget:
    """One case's Converse client within its budget (the module's doc); ``count``: the session's running count."""

    client: Any
    count: RunningCount
    limit_in: int = CASE_TOKENS_IN
    limit_out: int = CASE_TOKENS_OUT
    spent_in: int = field(default=0, init=False)
    spent_out: int = field(default=0, init=False)

    def converse(self, **request: Any) -> Any:
        cap = output_cap(request)
        worst_in = request_bytes(request) + INPUT_MARGIN_TOKENS
        if cap is None:
            raise CaseBudgetReached('a send with no output cap is never made in a benchmark')
        if self.spent_in + worst_in > self.limit_in or self.spent_out + cap > self.limit_out:
            raise CaseBudgetReached(f'the case reached its budget ({self.limit_in} tokens in, {self.limit_out} out): '
                                    f'{self.spent_in} in and {self.spent_out} out spent, the next send could take '
                                    f'{worst_in} and {cap}')
        try:
            answer: object = self.client.converse(**request)
        except Exception:
            self._spend(worst_in, cap)   # (it may have been billed)
            raise
        usage = answer.get('usage') if isinstance(answer, Mapping) else None
        if not isinstance(usage, Mapping):
            self._spend(worst_in, cap)   # (an answer with no usage: at its worst case)
            return answer
        self._spend(sum(_whole(usage.get(name)) for name in INPUT_USAGE), _whole(usage.get('outputTokens')))
        return answer

    def _spend(self, tokens_in: int, tokens_out: int) -> None:
        self.spent_in += tokens_in
        self.spent_out += tokens_out
        self.count.add(tokens_in, tokens_out)


def _whole(value: object) -> int:
    return value if type(value) is int and value > 0 else 0

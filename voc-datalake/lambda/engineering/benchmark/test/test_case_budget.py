"""A benchmark case's token budget and the session's running count (8.00.00, review engineering-12; the owner's decision
#13; benchmark/case_budget.py): a send goes only when its worst case fits, every answer's tokens (and a failed send's
worst case) counted, the count written create-only with no gap, and its last object found by key alone."""
from __future__ import annotations

import contextlib
import json
from dataclasses import dataclass, field
from typing import Any

import pytest

from engineering.benchmark.case_budget import (
    INPUT_MARGIN_TOKENS,
    MAX_COUNTS,
    CaseBudget,
    CaseBudgetReached,
    RunningCount,
    count_body,
    count_key,
    latest,
    read_count,
    running_prefix,
)
from engineering.benchmark.limits import CASE_TOKENS_IN, CASE_TOKENS_OUT

REQUEST: dict[str, Any] = {'modelId': 'm', 'messages': [], 'inferenceConfig': {'maxTokens': 1_000}}
SIZE = len(json.dumps(REQUEST, ensure_ascii=False).encode())


@dataclass
class _Model:
    """A Converse client answering each send with ``usage`` (None: an answer without one), or raising ``error``."""

    usage: dict[str, int] | None = field(default_factory=lambda: {'inputTokens': 300, 'outputTokens': 40})
    error: Exception | None = None
    sends: int = 0

    def converse(self, **_request: Any) -> dict[str, Any]:
        self.sends += 1
        if self.error is not None:
            raise self.error
        return {} if self.usage is None else {'usage': self.usage}


@dataclass
class _Objects:
    """Create-only objects by number; ``fail``: the numbers whose next write fails once; ``lost``: the numbers whose
    next write lands but whose answer is lost (it raises all the same)."""

    bodies: dict[int, bytes] = field(default_factory=dict)
    fail: set[int] = field(default_factory=set)
    lost: set[int] = field(default_factory=set)

    def write(self, number: int, body: bytes) -> None:
        if number in self.fail:
            self.fail.discard(number)
            raise OSError('the write failed')
        if number in self.bodies:   # (create-only: the bucket refuses a second write, as S3's If-None-Match does)
            raise FileExistsError(number)
        self.bodies[number] = body
        if number in self.lost:
            self.lost.discard(number)
            raise TimeoutError('the answer was lost')


def _budget(model: _Model, objects: _Objects, **limits: int) -> CaseBudget:
    return CaseBudget(model, RunningCount(write=objects.write), **limits)


def test_each_answer_is_counted_by_its_usage_and_written_as_a_new_running_count() -> None:
    objects = _Objects()
    budget = _budget(_Model(usage={'inputTokens': 300, 'cacheReadInputTokens': 20, 'outputTokens': 40}), objects)
    budget.converse(**REQUEST)
    budget.converse(**REQUEST)
    assert (budget.spent_in, budget.spent_out) == (640, 80)
    assert [read_count(objects.bodies[number]) for number in sorted(objects.bodies)] == [(320, 40), (640, 80)]


def test_a_send_whose_worst_case_does_not_fit_is_never_made() -> None:
    model, objects = _Model(), _Objects()
    budget = _budget(model, objects, limit_in=SIZE + INPUT_MARGIN_TOKENS + 299, limit_out=10_000)
    budget.converse(**REQUEST)   # (its worst case fits: 0 spent)
    with pytest.raises(CaseBudgetReached, match='reached its budget'):
        budget.converse(**REQUEST)   # (300 spent + the send's worst case is past the input budget)
    assert model.sends == 1
    out = _budget(_Model(), _Objects(), limit_in=10**9, limit_out=999)
    with pytest.raises(CaseBudgetReached):
        out.converse(**REQUEST)   # (its maxTokens alone is past the output budget)


def test_a_send_with_no_output_cap_is_never_made() -> None:
    model = _Model()
    with pytest.raises(CaseBudgetReached, match='no output cap'):
        _budget(model, _Objects()).converse(modelId='m', messages=[])
    assert model.sends == 0


@pytest.mark.parametrize('model', [_Model(error=TimeoutError('no answer')), _Model(usage=None)],
                         ids=['raised', 'no-usage'])
def test_a_send_that_raises_or_says_no_usage_counts_at_its_worst_case(model: _Model) -> None:
    objects = _Objects()
    budget = _budget(model, objects)
    with contextlib.suppress(TimeoutError):   # (the raised one: its error goes on to the loop)
        budget.converse(**REQUEST)
    assert (budget.spent_in, budget.spent_out) == (SIZE + INPUT_MARGIN_TOKENS, 1_000)
    assert read_count(objects.bodies[1]) == (SIZE + INPUT_MARGIN_TOKENS, 1_000)


def test_a_write_that_fails_is_made_again_under_the_same_number_so_no_gap_opens() -> None:
    objects = _Objects(fail={2})
    count = RunningCount(write=objects.write)
    for _ in range(3):
        count.add(5, 1)
    count.add(0, 0)   # (nothing: nothing written)
    assert sorted(objects.bodies) == [1, 2]
    assert read_count(objects.bodies[2]) == (15, 3)   # (the failed second write's totals went with the third)


def test_a_write_that_landed_though_its_answer_was_lost_does_not_freeze_the_count() -> None:
    """(REVIEW-3 engineering-01) Object 2 landed but its put raised: every later write of 2 was refused, so the count
    froze at the first totals. With ``landed`` the next totals go under 3; without it, as before, under 2 again."""
    objects = _Objects(lost={2})
    count = RunningCount(write=objects.write, landed=lambda number: number in objects.bodies)
    for _ in range(3):
        count.add(5, 1)
    assert sorted(objects.bodies) == [1, 2, 3, 4]
    assert latest(objects.bodies.get) == (15, 3)
    frozen = _Objects(lost={2})
    count = RunningCount(write=frozen.write)
    for _ in range(3):
        count.add(5, 1)
    assert latest(frozen.bodies.get) == (10, 2)


def test_a_landed_check_that_cannot_answer_leaves_the_number_to_the_next_change() -> None:
    objects = _Objects(fail={2})

    def unknown(_number: int) -> bool:
        raise OSError('S3 could not say')

    count = RunningCount(write=objects.write, landed=unknown)
    for _ in range(3):
        count.add(5, 1)
    assert sorted(objects.bodies) == [1, 2]
    assert read_count(objects.bodies[2]) == (15, 3)


@pytest.mark.parametrize('written', [0, 1, 2, 3, 7, 8, 9, 100, 1_025])
def test_the_last_running_count_is_found_by_key_in_about_two_log_n_reads(written: int) -> None:
    bodies = {number: count_body(number, 2 * number) for number in range(1, written + 1)}
    reads: list[int] = []

    def read(number: int) -> bytes | None:
        reads.append(number)
        return bodies.get(number)

    assert latest(read) == ((written, 2 * written) if written else (0, 0))
    assert len(reads) <= 2 * max(written, 1).bit_length() + 2


def test_a_running_count_off_its_shape_reads_as_none() -> None:
    assert read_count(count_body(3, 4)) == (3, 4)
    for body in (b'not json', b'[]', json.dumps({'schema': 'other', 'tokens_in': 1, 'tokens_out': 1}).encode(),
                 json.dumps({'schema': 'voc-bench-tokens/1', 'tokens_in': -1, 'tokens_out': 1}).encode(),
                 json.dumps({'schema': 'voc-bench-tokens/1', 'tokens_in': True, 'tokens_out': 1}).encode()):
        assert read_count(body) is None
    assert latest(lambda number: b'not json' if number == 1 else None) == (0, 0)


def test_the_running_count_sits_beside_the_result_under_the_sessions_own_keys() -> None:
    result = 'ws/default/runs/r/fixer-999/commits/c/_bench/attempt-1/v000007.json'
    prefix = running_prefix(result)
    assert prefix == 'ws/default/runs/r/fixer-999/commits/c/_bench/attempt-1/v000007-tokens/'
    assert count_key(prefix, 12) == f'{prefix}000012.json'
    assert MAX_COUNTS < 10**6   # (six digits hold every number)


def test_a_cases_budget_is_the_limits() -> None:
    budget = _budget(_Model(), _Objects())
    assert (budget.limit_in, budget.limit_out) == (CASE_TOKENS_IN, CASE_TOKENS_OUT)

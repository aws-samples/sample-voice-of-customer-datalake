"""(8.00.00) Prompt caching in the native harness's Converse loop, and its accounting.

An agent's loop puts Converse cache points after the system prompt (which caches the tools with it) and at the end of
the last two user messages, never on a one-message conversation, and only for a model whose Amazon Bedrock model card
says it takes explicit cache points (``harness/caching.py``). The answer's cache reads and writes are counted per
model beside its input (``status.add_tokens``), kept by the runner and the session row, ledgered and priced at the
price list's cache figures (``caps.token_usd``), with the long-context split per call covering them too."""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from engineering.runtime import caps, interface, unit_runner
from engineering.runtime.harness import caching
from engineering.runtime.harness.converse_loop import MAX_INPUT_TOKENS, ConverseAdapter
from engineering.runtime.harness.status import StatusReport
from engineering.runtime.interface import (
    CACHE_READ,
    CACHE_WRITE,
    STANDARD_CACHE_READ,
    STANDARD_CACHE_WRITE,
    STANDARD_IN,
    STANDARD_OUT,
)
from engineering.runtime.runs import RunCaps, RunStore
from engineering.runtime.sessions import SessionStore
from engineering.runtime.test.conftest import RUN
from engineering.runtime.test.harness_fakes import FakeBedrock, use, world
from engineering.runtime.test.test_engineering_sessions import KEY, SESSION, _ledger
from engineering.spend import CACHE_READ_ROW, CACHE_WRITE_ROW, Usage, token_deltas
from shared.model_config import AGENT_ONLY_MODEL_IDS, ALLOWED_MODEL_IDS
from shared.model_prices import PRICE_LIST, STANDARD_TIER

SONNET = 'global.anthropic.claude-sonnet-5-5'
HAIKU = 'global.anthropic.claude-haiku-5-5'
PRICES = caps.TokenPrices()


def _points(blocks: list[dict[str, Any]]) -> int:
    return sum(1 for block in blocks if 'cachePoint' in block)


def _request_points(request: dict[str, Any]) -> tuple[int, list[int]]:
    """A request's cache points: after the system prompt, and per message."""
    return _points(request['system']), [_points(message['content']) for message in request['messages']]


class _Usages(FakeBedrock):
    """The scripted replies, each with its own ``usage``."""

    def __init__(self, answers: list[list[dict[str, Any]]], usages: list[dict[str, int]]) -> None:
        super().__init__(answers)
        self._usages = usages

    def converse(self, **request: Any) -> dict[str, Any]:
        answer = super().converse(**request)
        answer['usage'] = self._usages.pop(0)
        return answer


# -- which models ------------------------------------------------------------------------------------------------------


def test_every_claude_model_the_agents_may_run_takes_cache_points_by_its_card():
    agents = {model for model in ALLOWED_MODEL_IDS | AGENT_ONLY_MODEL_IDS if '.anthropic.' in model}
    assert agents
    assert {caching.base_model(model) for model in agents} <= set(caching.CACHE_POINTS)
    assert all(caching.caches(model) for model in agents)
    # (an eu. profile is the same model; another model is not cached)
    assert caching.caches('eu.anthropic.claude-sonnet-5-5')
    assert not caching.caches('amazon.nova-pro-v1:0')
    assert not caching.caches('model-a')
    # (the model cards' minimums, read 2026-12-26)
    assert caching.CACHE_POINTS['anthropic.claude-fable-5-2'] == 512
    assert caching.CACHE_POINTS['anthropic.claude-haiku-4-5-20251001-v1:0'] == 4_096


# -- where the points go -----------------------------------------------------------------------------------------------


def _three_calls(tmp_path: Any, model: str, *, cache: bool) -> FakeBedrock:
    w = world(tmp_path)
    bedrock = FakeBedrock([[use('report_progress', 't1', step='reading')],
                           [use('report_progress', 't2', step='writing')], [use('finish', 't3', summary='fixed')]])
    assert ConverseAdapter(bedrock, model, cache=cache).run(w.session) == 'done'
    return bedrock


def test_a_caching_loop_points_after_the_system_prompt_and_at_the_last_two_user_messages(tmp_path):
    bedrock = _three_calls(tmp_path, SONNET, cache=True)
    first, second, third = (_request_points(request) for request in bedrock.requests)
    # The opening alone: the system's point only (a message write would be read by nothing).
    assert first == (1, [0])
    # Then the last two user messages each end with one (the opening and the first results; the reply none).
    assert second == (1, [1, 0, 1])
    assert third == (1, [0, 0, 1, 0, 1])
    for request in bedrock.requests:
        assert request['system'][-1] == {'cachePoint': {'type': 'default'}}
        assert all(message['content'][-1] == caching.CACHE_POINT for message in request['messages']
                   if _points(message['content']))
        # (at most 4 points a request: Bedrock's limit for these models)
        assert sum(_points(message['content']) for message in request['messages']) + 1 <= 4


def test_the_points_are_on_a_copy_the_conversation_never_keeps_them(tmp_path):
    bedrock = _three_calls(tmp_path, SONNET, cache=True)
    # The opening had a point in the second call and none in the third: each call adds its own to a copy.
    assert _points(bedrock.requests[2]['messages'][0]['content']) == 0
    assert [block for block in bedrock.requests[2]['messages'][0]['content'] if 'text' in block] == [
        block for block in bedrock.requests[0]['messages'][0]['content'] if 'text' in block]


def test_a_model_without_explicit_caching_and_a_loop_without_caching_send_no_point(tmp_path):
    for model, cache in (('model-a', True), (SONNET, False)):
        bedrock = _three_calls(tmp_path / f'{model}-{cache}', model, cache=cache)
        assert all(_request_points(request) == (0, [0] * len(request['messages'])) for request in bedrock.requests)


def test_the_cached_messages_helper_leaves_its_input_alone():
    messages = [{'role': 'user', 'content': [{'text': 'go'}]}, {'role': 'assistant', 'content': [{'text': 'ok'}]},
                {'role': 'user', 'content': [{'text': 'more'}]}]
    cached = caching.cached_messages(messages)
    assert [_points(message['content']) for message in cached] == [1, 0, 1]
    assert [_points(message['content']) for message in messages] == [0, 0, 0]
    assert caching.cached_messages(messages[:1]) == messages[:1]


# -- the counts ----------------------------------------------------------------------------------------------------


def test_the_loop_counts_each_calls_cache_reads_and_writes_beside_its_input(tmp_path):
    w = world(tmp_path)
    bedrock = _Usages([[use('report_progress', 't1', step='reading')], [use('finish', 't2', summary='fixed')]],
                      [{'inputTokens': 3_000, 'outputTokens': 100, 'cacheWriteInputTokens': 2_000},
                       {'inputTokens': 500, 'outputTokens': 50, 'cacheReadInputTokens': 5_000,
                        'cacheWriteInputTokens': 400}])
    assert ConverseAdapter(bedrock, SONNET, cache=True).run(w.session) == 'done'
    assert w.session.context.status.tokens[SONNET] == {
        'in': 3_500, 'out': 150, STANDARD_IN: 3_500, STANDARD_OUT: 150, CACHE_READ: 5_000, CACHE_WRITE: 2_400,
        STANDARD_CACHE_READ: 5_000, STANDARD_CACHE_WRITE: 2_400}


def test_the_input_budget_judges_the_whole_prompt_the_cached_part_too(tmp_path):
    w = world(tmp_path)
    bedrock = _Usages([[use('report_progress', 't1', step='reading')], [use('finish', 't2', summary='fixed')]],
                      [{'inputTokens': 1_000, 'outputTokens': 10, 'cacheReadInputTokens': MAX_INPUT_TOKENS - 1_000}])
    # (a pause, as before 8.00.00 for the same conversation sent uncached)
    assert ConverseAdapter(bedrock, SONNET, cache=True).run(w.session) == 'paused'
    assert len(bedrock.requests) == 1
    assert caching.prompt_tokens({'inputTokens': 1, caching.CACHE_READ_USAGE: 2, caching.CACHE_WRITE_USAGE: 3}) == 6


def test_a_long_context_call_counts_none_of_its_cache_tokens_standard(tmp_path):
    report = StatusReport(str(tmp_path))
    report.add_tokens(HAIKU, 10_000, 10, cache_read=90_000)          # (100,000: standard)
    report.add_tokens(HAIKU, 10_000, 10, cache_read=140_000)         # (150,000: long)
    assert report.tokens[HAIKU] == {'in': 20_000, 'out': 20, STANDARD_IN: 10_000, STANDARD_OUT: 10,
                                    CACHE_READ: 230_000, STANDARD_CACHE_READ: 90_000}


def test_the_runner_keeps_the_cache_counts_and_names_them_as_the_interface_does():
    assert unit_runner.CACHE_COUNTS == interface.CACHE_COUNTS
    report = {'tokens': {'a': {'in': 1, 'out': 1, CACHE_READ: 7, CACHE_WRITE: 3, STANDARD_CACHE_READ: 7},
                         'b': {'in': 1, 'out': 1, CACHE_READ: -1, CACHE_WRITE: 2.5, STANDARD_CACHE_WRITE: True}}}
    assert unit_runner.bounded_status(report)['tokens'] == {
        'a': {'in': 1, 'out': 1, CACHE_READ: 7, CACHE_WRITE: 3, STANDARD_CACHE_READ: 7}, 'b': {'in': 1, 'out': 1}}


def test_a_continuation_adds_its_cache_counts_and_the_session_row_counts_them_as_input():
    earlier = replace(SESSION, tokens={SONNET: {'in': 100, 'out': 10, CACHE_READ: 1_000}})
    continued = replace(earlier, tokens_before=earlier.tokens)
    totals = continued.reported({SONNET: {'in': 50, 'out': 5, CACHE_READ: 500, CACHE_WRITE: 200}})
    assert totals[SONNET] == {'in': 150, 'out': 15, CACHE_READ: 1_500, CACHE_WRITE: 200}
    # (the run's token cap counts what the model read, cached or not)
    assert replace(continued, tokens=totals).input_tokens == 150 + 1_500 + 200


# -- the price -----------------------------------------------------------------------------------------------------


def test_cache_reads_and_writes_are_priced_at_the_price_lists_cache_figures():
    sonnet = PRICE_LIST.prices[SONNET][STANDARD_TIER]
    assert caps.token_usd(PRICES, SONNET, 0, 0, cache_read=1_000_000) == sonnet.cache_read == Decimal('0.10')
    assert caps.token_usd(PRICES, SONNET, 0, 0, cache_write=1_000_000) == sonnet.cache_write == Decimal('2.50')
    # A call of 10,000 uncached, 90,000 read and 1,000 written, 500 out: each part at its own figure.
    assert caps.token_usd(PRICES, SONNET, 10_000, 500, cache_read=90_000, cache_write=1_000) == Decimal('0.0365')


def test_the_long_context_split_covers_the_cache_parts():
    # One Haiku 5.5 call of 50,000 (10,000 in, 40,000 read) within the threshold, one of 150,000 (10,000 in, 140,000
    # read) over it: the first at the standard figures, the second at the long-context ones, whatever the sums.
    exact = caps.token_usd(PRICES, HAIKU, 20_000, 0, cache_read=180_000, standard_in=10_000, standard_cache_read=40_000)
    assert exact == Decimal('0.0014') + Decimal('0.012') == Decimal('0.0134')
    # (said nothing standard: the whole is one sum, its prompt over the threshold, the upper bound)
    assert caps.token_usd(PRICES, HAIKU, 20_000, 0, cache_read=180_000) == Decimal('0.019')
    # (a standard part above its tokens counts as the tokens; a negative one is refused)
    assert caps.token_usd(PRICES, HAIKU, 0, 0, cache_read=10, standard_cache_read=99) == caps.token_usd(
        PRICES, HAIKU, 0, 0, cache_read=10, standard_cache_read=10)


def test_a_price_row_that_names_no_cache_part_prices_the_cache_from_its_input_never_at_nothing():
    # (every row of the price list writes at 1.25 times its input, and reads at no more than it)
    for tiers in PRICE_LIST.prices.values():
        row = tiers.get(STANDARD_TIER)
        if row is None:
            continue
        assert row.cache_write == row.input * caps.CACHE_WRITE_PER_INPUT
        assert row.cache_read <= row.input
    prices = caps.model_prices('{"global.anthropic.claude-sonnet-5-5": {"input": "2.2", "output": "11"}}')
    assert prices.of(SONNET) == caps.TokenPrice(Decimal('2.2'), Decimal(11), Decimal('2.2'), Decimal('2.75'))
    named = caps.model_prices('{"global.anthropic.claude-sonnet-5-5": {"input": "2.2", "output": "11", '
                              '"cacheRead": "0.11", "cacheWrite": "2.75"}}')
    assert named.of(SONNET) == caps.TokenPrice(Decimal('2.2'), Decimal(11), Decimal('0.11'), Decimal('2.75'))


# -- the ledger ----------------------------------------------------------------------------------------------------


def test_token_deltas_carry_the_cache_parts_never_more_than_grew():
    now = {SONNET: {'in': 10, 'out': 2, CACHE_READ: 900, CACHE_WRITE: 100, STANDARD_CACHE_READ: 950,
                    STANDARD_CACHE_WRITE: 40}}
    ledgered = {SONNET: {'in': 5, 'out': 1, CACHE_READ: 400}}
    assert token_deltas(now, ledgered) == {SONNET: Usage(
        tokens_in=5, tokens_out=1, cache_read=500, cache_write=100, standard_cache_read=500, standard_cache_write=40)}


def _priced_store(aws: Any) -> SessionStore:
    """A session store pricing tokens at the defaults (no session time), on a started run of a flow."""
    runs = RunStore(aws[1])
    runs.start(RUN, caps=RunCaps(max_tasks=10), now=0, flow='wf_hunt', repo='example/app')
    return SessionStore(aws[1], runs, caps.SessionPricing(rates=caps.UNPRICED),
                        clock=lambda: datetime(2026, 11, 13, tzinfo=UTC))


def test_a_caching_sessions_ledger_rows_hold_its_cache_tokens_and_their_dollars(aws, tmp_path):
    store = _priced_store(aws)
    report = StatusReport(str(tmp_path))
    report.add_tokens(SONNET, 10_000, 500, cache_read=90_000, cache_write=1_000)
    store.save(replace(store.create(SESSION), tokens={SONNET: dict(report.tokens[SONNET])}))
    (row,) = _ledger(aws[1]).values()
    assert (row['tokens_in'], row['tokens_out'], row[CACHE_READ_ROW], row[CACHE_WRITE_ROW]) == (
        10_000, 500, 90_000, 1_000)
    assert row['usd'] == Decimal('0.0365')
    assert aws[1].get_item(Key=KEY)['Item']['cost_usd'] == Decimal('0.0365')
    assert Usage.of_row(row).view()[CACHE_READ_ROW] == 90_000


def test_a_row_with_no_cache_tokens_keeps_its_write_as_it_was(aws):
    store = _priced_store(aws)
    store.save(replace(store.create(SESSION), tokens={SONNET: {'in': 1_000, 'out': 10}}))
    (row,) = _ledger(aws[1]).values()
    assert CACHE_READ_ROW not in row
    assert CACHE_WRITE_ROW not in row

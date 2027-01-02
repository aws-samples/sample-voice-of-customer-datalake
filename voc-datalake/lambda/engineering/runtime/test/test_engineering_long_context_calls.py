"""(8.00.00) The engineering caps price a long-context tier call by call, never a session write's sum.

The native harness judges each model call against its model's long-context threshold (harness/status.py
``within_standard``, shared/model_prices.py ``past_threshold``'s rule on the call's whole prompt) and reports, beside
a model's ``in`` and ``out``, the tokens of the calls within it (``standard_in``, ``standard_out``). The caps price
those at the standard figures and the rest, the long calls only, by the long-context rule (``caps.token_usd``), so a
write is exact: twenty Haiku 5.5 calls of 10,000 tokens cost the standard figures, not five times them. A harness that
does not say (Kiro's credits, an older harness) leaves every token in the rest, priced as Y6e's upper bound."""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from engineering.runtime import caps, unit_runner
from engineering.runtime.harness import status
from engineering.runtime.harness.converse_loop import ConverseAdapter
from engineering.runtime.harness.status import StatusReport, within_standard
from engineering.runtime.interface import (
    CACHE_READ,
    CACHE_WRITE,
    MICRO_CREDITS,
    STANDARD_CACHE_READ,
    STANDARD_CACHE_WRITE,
    STANDARD_IN,
    STANDARD_OUT,
)
from engineering.runtime.runs import RunCaps, RunStore
from engineering.runtime.sessions import SessionStore
from engineering.runtime.test.conftest import RUN
from engineering.runtime.test.harness_fakes import UsageBedrock, use, world
from engineering.runtime.test.test_engineering_sessions import KEY, SESSION, _ledger
from engineering.spend import Usage, token_deltas
from shared.model_prices import PRICE_LIST, past_threshold

HAIKU = 'global.anthropic.claude-haiku-5-5'
PRICES = caps.TokenPrices()


def _calls(report: StatusReport, calls: list[tuple[int, int]], model: str = HAIKU) -> dict[str, int]:
    for tokens_in, tokens_out in calls:
        report.add_tokens(model, tokens_in, tokens_out)
    return report.tokens[model]


def _usd(counts: dict[str, int], model: str = HAIKU) -> Decimal:
    """A write's price of ``counts``, as the session store prices one (``token_deltas`` then ``token_usd``)."""
    (used,) = token_deltas({model: counts}, {}).values()
    return caps.token_usd(PRICES, model, used.tokens_in, used.tokens_out, standard_in=used.standard_in,
                          standard_out=used.standard_out)


# -- one table, one rule ---------------------------------------------------------------------------------------------


def test_the_harness_judges_by_the_price_lists_thresholds_and_its_rule():
    # (the images ship the harness without shared/'s price list: its table is held equal to it here)
    assert {model: tier.from_tokens for model, tier in PRICE_LIST.long_context.items()
                                        if tier.from_tokens is not None} == status.LONG_CONTEXT_FROM
    for prompt in (1, 99_999, 100_000, 100_001, 10**6):
        assert within_standard(HAIKU, prompt) is not past_threshold(100_000, prompt)
    assert within_standard('model-without-a-tier', 10**7)
    # (the runner ships alone and names the counts itself)
    assert unit_runner.STANDARD_COUNTS == (STANDARD_IN, STANDARD_OUT)


# -- the harness, call by call ---------------------------------------------------------------------------------------


def test_each_call_within_its_threshold_is_reported_standard_and_one_over_it_is_not(tmp_path):
    counts = _calls(StatusReport(str(tmp_path)), [(10_000, 1_000)] * 20 + [(100_000, 10), (100_001, 20)])
    assert counts == {'in': 400_001, 'out': 20_030, STANDARD_IN: 300_000, STANDARD_OUT: 20_010}


def test_a_calls_cache_reads_and_writes_count_to_its_prompt(tmp_path):
    report = StatusReport(str(tmp_path))
    report.add_tokens(HAIKU, 60_000, 10, cache_read=30_000, cache_write=10_000)    # (a prompt of 100,000: standard)
    report.add_tokens(HAIKU, 60_000, 10, cache_read=30_000, cache_write=10_001)    # (100,001: long)
    assert report.tokens[HAIKU] == {'in': 120_000, 'out': 20, STANDARD_IN: 60_000, STANDARD_OUT: 10,
                                    CACHE_READ: 60_000, CACHE_WRITE: 20_001, STANDARD_CACHE_READ: 30_000,
                                    STANDARD_CACHE_WRITE: 10_000}


def test_the_converse_loop_reports_each_calls_tokens_by_its_whole_prompt(tmp_path):
    w = world(tmp_path)
    bedrock = UsageBedrock([[use('report_progress', 't1', step='reading')], [use('finish', 't2', summary='fixed')]],
                      [{'inputTokens': 10_000, 'outputTokens': 500},
                       {'inputTokens': 60_000, 'cacheReadInputTokens': 50_000, 'outputTokens': 100}])
    assert ConverseAdapter(bedrock, HAIKU).run(w.session) == 'done'
    assert w.session.context.status.tokens[HAIKU] == {'in': 70_000, 'out': 600, STANDARD_IN: 10_000,
                                                      STANDARD_OUT: 500, CACHE_READ: 50_000}


def test_the_runner_keeps_the_standard_counts_and_drops_one_off_its_shape():
    report = {'tokens': {'a': {'in': 9, 'out': 2, STANDARD_IN: 9, STANDARD_OUT: 0},
                         'b': {'in': 1, 'out': 1, STANDARD_IN: -1, STANDARD_OUT: True},
                         'c': {'in': 1, 'out': 1, STANDARD_IN: 1.5}, 'd': {'in': 1, 'out': 1}}}
    assert unit_runner.bounded_status(report)['tokens'] == {
        'a': {'in': 9, 'out': 2, STANDARD_IN: 9, STANDARD_OUT: 0}, 'b': {'in': 1, 'out': 1},
        'c': {'in': 1, 'out': 1}, 'd': {'in': 1, 'out': 1}}


@pytest.mark.parametrize('bad', ['many', float('inf'), float('nan'), -5, 2.5, True, None, [1]])
def test_an_in_or_out_count_off_its_shape_reads_as_zero_and_never_fails_the_status(bad):
    """(8.00.00 review, engineering-15) The session writes ``status.json``: an ``in`` or ``out`` that is not a whole
    number >= 0 (a string, JSON's Infinity, a negative, a float, a bool) reads as 0, never a ValueError or an
    OverflowError that would fail the runner's status op and, three in a row, crash the session."""
    report = {'tokens': {'m': {'in': bad, 'out': 7}, 'n': {'in': 3, 'out': bad}}}
    assert unit_runner.bounded_status(report)['tokens'] == {'m': {'in': 0, 'out': 7}, 'n': {'in': 3, 'out': 0}}


# -- the caps --------------------------------------------------------------------------------------------------------


def test_twenty_small_calls_are_priced_at_the_standard_figures(tmp_path):
    counts = _calls(StatusReport(str(tmp_path)), [(10_000, 1_000)] * 20)
    # 200,000 in at $0.10 and 20,000 out at $0.50 a million: what AWS bills, not the long figures' $0.15.
    assert _usd(counts) == Decimal('0.03') == 20 * caps.token_usd(PRICES, HAIKU, 10_000, 1_000)


def test_one_call_over_the_threshold_is_priced_at_the_long_context_figures(tmp_path):
    counts = _calls(StatusReport(str(tmp_path)), [(100_001, 1_000)])
    # 100,001 in at $0.50 and 1,000 out at $2.50 a million.
    assert _usd(counts) == Decimal('0.0525005') == caps.token_usd(PRICES, HAIKU, 100_001, 1_000)


def test_a_mix_is_each_call_at_its_own_figures(tmp_path):
    counts = _calls(StatusReport(str(tmp_path)), [(10_000, 500)] * 19 + [(150_000, 2_000)])
    one_by_one = 19 * caps.token_usd(PRICES, HAIKU, 10_000, 500) + caps.token_usd(PRICES, HAIKU, 150_000, 2_000)
    assert _usd(counts) == one_by_one == Decimal('0.10375')   # 0.02375 standard + 0.08 long


def test_a_harness_that_does_not_say_is_priced_as_one_sum_an_upper_bound():
    exact = caps.token_usd(PRICES, HAIKU, 200_000, 20_000, standard_in=200_000, standard_out=20_000)
    assert _usd({'in': 200_000, 'out': 20_000}) == caps.token_usd(PRICES, HAIKU, 200_000, 20_000) == Decimal('0.15')
    assert Decimal('0.15') == 5 * exact
    # (a sum within the threshold is exact either way)
    assert _usd({'in': 100_000, 'out': 0}) == Decimal('0.01')


def test_a_kiro_sessions_credits_are_priced_per_credit_and_carry_no_split(tmp_path):
    report = StatusReport(str(tmp_path))
    report.add_credits('kiro:claude-haiku-5.5', 2_000_000)
    assert report.tokens == {'kiro:claude-haiku-5.5': {'in': 0, 'out': 0, MICRO_CREDITS: 2_000_000}}
    (used,) = token_deltas(report.tokens, {}).values()
    assert used == Usage(micro_credits=2_000_000)
    assert caps.credit_usd(caps.DEFAULT_KIRO_CREDIT_PRICE, used.micro_credits) == Decimal('0.08')
    # Tokens a Kiro model reported without the split: the rest, as one sum (the upper bound).
    assert caps.token_usd(PRICES, HAIKU, 150_000, 0) == Decimal('0.075')


def test_a_standard_part_never_lowers_a_tier_aws_names_no_threshold_for_and_never_exceeds_its_tokens():
    short = caps.TokenPrice(Decimal(1), Decimal(5))
    long = caps.TokenPrice(Decimal(2), Decimal(10))
    unnamed = caps.TokenPrices({'m': short}, {'m': caps.LongContextPrice(None, long)})
    assert caps.token_usd(unnamed, 'm', 1000, 0, standard_in=1000) == Decimal('0.002')   # (every call long)
    # A part said above its tokens counts as the tokens; a negative one is refused.
    assert caps.token_usd(PRICES, HAIKU, 1000, 10, standard_in=5000, standard_out=99) == caps.token_usd(
        PRICES, HAIKU, 1000, 10, standard_in=1000, standard_out=10)
    with pytest.raises(ValueError, match='never below zero'):
        caps.token_usd(PRICES, HAIKU, 1, 1, standard_in=-1)
    assert token_deltas({'m': {'in': 10, 'out': 2, STANDARD_IN: 50, STANDARD_OUT: 1}}, {}) == {
        'm': Usage(tokens_in=10, tokens_out=2, standard_in=10, standard_out=1)}


# -- the session store -----------------------------------------------------------------------------------------------


def test_a_continuations_standard_counts_add_to_the_earlier_sessions():
    earlier = replace(SESSION, tokens={HAIKU: {'in': 100, 'out': 10, STANDARD_IN: 100, STANDARD_OUT: 10}})
    continued = replace(earlier, tokens_before=earlier.tokens)
    assert continued.reported({HAIKU: {'in': 50, 'out': 5, STANDARD_IN: 0, STANDARD_OUT: 0}})[HAIKU] == {
        'in': 150, 'out': 15, STANDARD_IN: 100, STANDARD_OUT: 10}


def test_a_session_of_small_haiku_calls_spends_the_standard_figures_and_the_ledger_rows_keep_their_shape(aws, tmp_path):
    runs = RunStore(aws[1])
    runs.start(RUN, caps=RunCaps(max_tasks=10), now=0, flow='wf_hunt', repo='example/app')
    store = SessionStore(aws[1], runs, caps.SessionPricing(rates=caps.UNPRICED),
                         clock=lambda: datetime(2026, 11, 13, tzinfo=UTC))
    report = StatusReport(str(tmp_path))
    moved = store.save(replace(store.create(SESSION), tokens={HAIKU: dict(_calls(report, [(10_000, 1_000)] * 10))}))
    store.save(replace(moved, tokens={HAIKU: dict(_calls(report, [(10_000, 1_000)] * 10))}))
    (row,) = _ledger(aws[1]).values()
    assert (row['tokens_in'], row['tokens_out'], row['usd']) == (200_000, 20_000, Decimal('0.03'))
    assert STANDARD_IN not in row
    assert STANDARD_OUT not in row
    assert aws[1].get_item(Key=KEY)['Item']['cost_usd'] == Decimal('0.03')
    assert runs.spend(RUN) == (220_000, 0.03)

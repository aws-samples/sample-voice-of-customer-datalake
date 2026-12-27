"""No fixed task cap: the supervisor's clocks, and the liveness verdicts they give."""
from dataclasses import replace
from decimal import Decimal

import pytest

from engineering.runtime import caps
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.liveness import PAUSED_EXIT_CODE, ended, judge
from engineering.runtime.ports import Lease
from engineering.runtime.sessions import AgentSession
from shared.model_config import ALLOWED_MODEL_IDS

T = caps.Timings()
SESSION = AgentSession(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', role='fixer', task_id='task-1', language='python',
                       egress=(), connection='repo-1', commit='a' * 40, paths=(), harness=('true',), vm_id='vm',
                       endpoint='https://vm.example.org', started_at=0, status='working', exec_id='e1')


def _lease(renewed: int, progress: int) -> Lease:
    return Lease(task_id='task-1', agent_id='fixer-1', renewed_at=renewed, last_progress_at=progress)


def test_the_defaults_are_ten_minutes_of_quiet_and_a_pause_at_seven_and_a_half_hours():
    timings = caps.timings()
    assert (timings.stall_after, timings.pause_after) == (600, 27000)
    assert timings.hard_stop == 8 * 3600 - 600


def test_a_run_may_set_its_own_clocks_within_their_bounds():
    assert caps.timings({'stall_after': 300, 'pause_after': 4 * 3600}) == replace(T, stall_after=300,
                                                                                   pause_after=4 * 3600)


@pytest.mark.parametrize('raw', [{'stall_after': 60}, {'stall_after': 7200}, {'pause_after': 7 * 3600 + 41 * 60},
                                 {'pause_after': 1800}, {'stall_after': '600'}, {'stall_after': True}],
                         ids=['stall-short', 'stall-long', 'pause-late', 'pause-early', 'string', 'bool'])
def test_clocks_outside_their_bounds_are_refused_never_clamped(raw):
    with pytest.raises(RuntimeRefused):
        caps.timings(raw)


def test_a_clock_that_cannot_be_set_is_refused():
    with pytest.raises(RuntimeRefused, match="unknown timing 'hard_stop'"):
        caps.timings({'hard_stop': 9 * 3600})


@pytest.mark.parametrize(('exit_code', 'timed_out', 'outcome'), [
    (0, False, 'done'), (PAUSED_EXIT_CODE, False, 'paused'), (1, False, 'crashed'), (0, True, 'crashed'),
], ids=['done', 'paused', 'failed', 'timed-out'])
def test_how_a_harness_ended_comes_from_its_exit_code(exit_code, timed_out, outcome):
    assert ended(exit_code, timed_out) == outcome


@pytest.mark.parametrize(('session', 'lease', 'now', 'verdict'), [
    (SESSION, _lease(100, 100), 120, 'ok'),
    (SESSION, None, 120, 'crashed'),
    (SESSION, _lease(100, 100), 100 + T.lease_ttl + 1, 'crashed'),
    (SESSION, _lease(T.hard_stop, T.hard_stop), T.hard_stop, 'crashed'),
    (SESSION, _lease(T.pause_after, T.pause_after), T.pause_after, 'pause'),
    (replace(SESSION, status='pause_requested'), _lease(T.pause_after, T.pause_after), T.pause_after, 'ok'),
    (SESSION, _lease(T.stall_after, 0), T.stall_after, 'ask_state'),
    (replace(SESSION, asked_at=700), _lease(800, 750), 800, 'clear_ask'),
    (replace(SESSION, asked_at=700), _lease(800, 0), 700 + T.answer_window - 1, 'ok'),
    (replace(SESSION, asked_at=700), _lease(880, 0), 700 + T.answer_window, 'stalled'),
    (SESSION, replace(_lease(0, 0), waiting=True), 5000, 'ok'),
    (SESSION, replace(_lease(0, 0), waiting=True), T.stall_after + T.lease_ttl + T.answer_window, 'ok'),
    (SESSION, replace(_lease(0, 0), waiting=True), T.hard_stop, 'crashed'),
], ids=['quiet-but-fine', 'no-lease', 'lease-lapsed', 'hard-stop', 'pause', 'already-pausing', 'ask', 'answered',
        'waiting-for-answer', 'no-answer', 'open-wait', 'open-wait-past-the-activity-clocks',
        'open-wait-at-the-hard-stop'])
def test_judge(session, lease, now, verdict):
    assert judge(session, lease, now, T) == verdict


# ── model tokens, priced per model (7.50.00) ─────────────────────────────────────────────────────────────────────
SONNET, HAIKU, OPUS = ('global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-haiku-5-5',
                       'global.anthropic.claude-opus-5-5')


def test_each_allowlisted_model_has_its_list_price():
    prices = caps.model_prices(None)
    assert {SONNET, HAIKU, OPUS} <= set(ALLOWED_MODEL_IDS)
    assert prices.of(SONNET) == caps.TokenPrice(Decimal('2.00'), Decimal('10.00'), Decimal('0.10'), Decimal('2.50'))
    assert prices.of(HAIKU).output == Decimal('0.50')
    assert prices.of(OPUS).input == Decimal('4.00')
    assert caps.model_prices('') == caps.model_prices('{}') == prices == caps.TokenPrices()


def test_tokens_cost_their_models_price_per_million_rounded_up_never_below_what_was_used():
    prices = caps.TokenPrices()
    assert caps.token_usd(prices, SONNET, 1_000_000, 100_000) == Decimal('3.000000000000')
    # (8.00.00) A Haiku 5.5 call of at most 100,000 input tokens at its standard figure, $0.10 a million
    assert caps.token_usd(prices, HAIKU, 1, 0) == Decimal('0.000000100000')
    # One token of a model priced at a fraction of a cent rounds up at the 12th digit, never to 0.
    tiny = caps.TokenPrices({'m': caps.TokenPrice(Decimal('0.000001'), Decimal(0))})
    assert caps.token_usd(tiny, 'm', 1, 0) == Decimal('1E-12')
    assert str(caps.token_usd(prices, SONNET, 0, 0)) == '0'
    with pytest.raises(ValueError, match='below zero'):
        caps.token_usd(prices, SONNET, -1, 0)


#: (8.00.00) What the caps price each model at by default: the AWS Price List API's figures
#: (AmazonBedrockFoundationModels, us-west-2, the global standard tier; input, output, cache read, 5-minute cache write,
#: USD per million tokens), as the read of 2026-12-26 gave them (the first three and Fable also read on 2026-11-16 and
#: 2026-12-17, the same figures).
LISTED = {
    'global.anthropic.claude-haiku-5-5': ('0.10', '0.50', '0.01', '0.125'),
    'global.anthropic.claude-sonnet-5-5': ('2.00', '10.00', '0.10', '2.50'),
    'global.anthropic.claude-opus-5-5': ('4.00', '20.00', '0.20', '5.00'),
    'global.anthropic.claude-fable-5-2': ('8.00', '40.00', '0.20', '10.00'),
    'global.anthropic.claude-opus-5': ('5', '25', '0.50', '6.25'),
    'global.anthropic.claude-opus-4-8': ('5', '25', '0.50', '6.25'),
    'global.anthropic.claude-sonnet-5': ('2', '10', '0.20', '2.50'),
    'global.anthropic.claude-sonnet-4-6': ('3', '15', '0.30', '3.75'),
    'global.anthropic.claude-haiku-4-5-20251001-v1:0': ('1', '5', '0.10', '1.25'),
}
#: The order of each row's figures (``caps.TokenPrice``'s fields).
PARTS = ('input', 'output', 'cache_read', 'cache_write')


@pytest.mark.parametrize(('model', 'figures'), LISTED.items())
def test_every_model_the_price_list_prices_is_priced_exactly_at_its_figures(model, figures):
    assert caps.model_prices(None).of(model) == caps.TokenPrice(*map(Decimal, figures))


def test_the_caps_price_every_model_the_price_list_prices_and_only_those_from_the_one_table():
    from shared.model_prices import PRICE_LIST

    assert set(caps.DEFAULT_TOKEN_PRICES) == set(PRICE_LIST.prices) == set(LISTED)
    for model, tiers in PRICE_LIST.prices.items():
        listed = tiers['default']
        assert caps.DEFAULT_TOKEN_PRICES[model] == caps.TokenPrice(listed.input, listed.output, listed.cache_read,
                                                                   listed.cache_write)
    # (every model the agents' roles are granted is priced, so none is refused for want of a price by default)
    assert set(ALLOWED_MODEL_IDS) <= set(caps.DEFAULT_TOKEN_PRICES)


def test_a_model_without_a_price_is_priced_at_the_dearest_figure_of_each_part_an_upper_bound():
    prices = caps.TokenPrices()
    # (a harness's model by another name, a new id) Each part its own highest among every priced model: Fable 5.2's
    # input, output and cache write, Opus 5's (and Opus 4.8's) cache read, so no listed model costs more on any part.
    dearest = caps.TokenPrice(Decimal('8.00'), Decimal('40.00'), Decimal('0.50'), Decimal('10.00'))
    assert prices.dearest() == dearest
    assert prices.of('anthropic.claude-new') == dearest
    for index, part in enumerate(PARTS):
        assert getattr(dearest, part) == max(Decimal(figures[index]) for figures in LISTED.values())
    assert caps.token_usd(prices, 'microvm-reported', 1_000_000, 1_000_000) == Decimal('48.000000000000')
    # With no price at all, tokens are counted and never priced.
    assert caps.token_usd(caps.NO_TOKEN_PRICES, SONNET, 10**9, 10**9) == 0


def test_the_dearest_takes_each_part_from_whichever_model_has_it_highest():
    mixed = caps.TokenPrices({'a': caps.TokenPrice(Decimal(5), Decimal(1), Decimal('0.1'), Decimal(2)),
                              'b': caps.TokenPrice(Decimal(1), Decimal(9), Decimal('0.2'), Decimal(3)),
                              'c': caps.TokenPrice(Decimal(2), Decimal(3), Decimal('0.7'), Decimal(4)),
                              'd': caps.TokenPrice(Decimal(3), Decimal(4), Decimal('0.3'), Decimal(12))})
    assert mixed.dearest() == caps.TokenPrice(Decimal(5), Decimal(9), Decimal('0.7'), Decimal(12))
    assert mixed.of('unknown') == mixed.dearest()


def test_an_eu_profiles_id_is_priced_at_the_fallback_never_below_its_global_profiles_figure():
    """(8.00.00) An EU deployment's call goes through its ``eu.`` profile, which the price list does not price: the
    caps price it at the dearest of each part, never the global profile's (lower) figure, never at nothing."""
    prices = caps.model_prices(None)
    eu_sonnet = 'eu.anthropic.claude-sonnet-5-5'
    assert eu_sonnet not in prices.prices
    assert prices.of(eu_sonnet) == prices.dearest() == caps.TokenPrice(Decimal(8), Decimal(40), Decimal('0.5'),
                                                                        Decimal(10))
    assert caps.token_usd(prices, eu_sonnet, 1_000_000, 0) == Decimal('8.000000000000')
    assert caps.token_usd(prices, eu_sonnet, 1_000_000, 0) > caps.token_usd(prices, SONNET, 1_000_000, 0)


def test_a_deployment_overrides_a_models_price_and_adds_one():
    prices = caps.model_prices('{"global.anthropic.claude-sonnet-5-5": {"input": "3", "output": 15}, '
                               '"us.example.model-1": {"input": "0.5", "output": "1.25", "cacheRead": "0.05"}}')
    assert prices.of(SONNET) == caps.TokenPrice(Decimal(3), Decimal(15), Decimal(3), Decimal('3.75'))
    # (8.00.00) a cache part left out is priced from the row's input: a read at it, a write at 1.25 times it
    assert prices.of('us.example.model-1') == caps.TokenPrice(Decimal('0.5'), Decimal('1.25'), Decimal('0.05'),
                                                              Decimal('0.625'))
    assert prices.of(HAIKU) == caps.DEFAULT_TOKEN_PRICES[HAIKU]   # (the others keep their defaults)


# ── long context, priced by call (8.00.00) ───────────────────────────────────────────────────────────────────────
#: Haiku 5.5's long-context figures as the Price List read of 2026-12-26 gave them (``*_long_ctx_global_standard``).
HAIKU_LONG = caps.TokenPrice(Decimal('0.5'), Decimal('2.5'), Decimal('0.05'), Decimal('0.625'))
SHORT = caps.TokenPrice(Decimal(1), Decimal(5), Decimal('0.1'), Decimal('1.25'))
LONG = caps.TokenPrice(Decimal(2), Decimal(10), Decimal('0.2'), Decimal('2.5'))


def _tiered(from_tokens: int | None) -> caps.TokenPrices:
    return caps.TokenPrices({'m': SHORT}, {'m': caps.LongContextPrice(from_tokens, LONG)})


def test_a_call_at_or_under_the_threshold_costs_the_standard_figures_and_one_over_it_the_long_context_ones():
    prices = _tiered(1000)
    assert (prices.for_call('m', 999), prices.for_call('m', 1000)) == (SHORT, SHORT)
    assert (prices.for_call('m', 1001), prices.for_call('m', 50_000)) == (LONG, LONG)
    assert caps.token_usd(prices, 'm', 1000, 1000) == Decimal('0.006')        # 1,000 x $1 + 1,000 x $5 a million
    assert caps.token_usd(prices, 'm', 1001, 1000) == Decimal('0.012002')     # 1,001 x $2 + 1,000 x $10 a million
    # (the threshold is the same rule as the cost estimate's)
    from shared.model_prices import past_threshold
    assert [past_threshold(1000, n) for n in (999, 1000, 1001)] == [False, False, True]


#: Haiku 5.5's standard figures (the Price List read of 2026-11-16, again on 2026-12-26).
HAIKU_STANDARD = caps.TokenPrice(Decimal('0.10'), Decimal('0.50'), Decimal('0.01'), Decimal('0.125'))


def test_a_haiku_5_5_call_over_100000_input_tokens_costs_its_long_context_figures():
    # (its Amazon Bedrock model card: prompts of 100,000 tokens or fewer at the standard rates, those over at the
    # long-context row's)
    prices = caps.model_prices(None)
    assert (prices.for_call(HAIKU, 1), prices.for_call(HAIKU, 100_000)) == (HAIKU_STANDARD, HAIKU_STANDARD)
    assert prices.for_call(HAIKU, 100_001) == HAIKU_LONG
    assert caps.token_usd(caps.TokenPrices(), HAIKU, 100_000, 0) == Decimal('0.010000000000')
    assert caps.token_usd(caps.TokenPrices(), HAIKU, 100_001, 0) == Decimal('0.050000500000')
    assert caps.token_usd(caps.TokenPrices(), HAIKU, 1_000_000, 1_000_000) == Decimal('3.000000000000')


def test_a_writes_summed_tokens_are_an_upper_bound_never_below_its_calls_priced_one_by_one():
    """A session's tokens since its last write are a sum: two Haiku 5.5 calls of 60,000 input tokens, each billed at
    the standard figures, together over 100,000, are counted at the long-context ones (overstated, never under)."""
    prices = caps.TokenPrices()
    one_by_one = 2 * caps.token_usd(prices, HAIKU, 60_000, 1_000)
    summed = caps.token_usd(prices, HAIKU, 120_000, 2_000)
    assert one_by_one == Decimal('0.013000000000')                 # 120,000 x $0.10 + 2,000 x $0.50 a million
    assert summed == Decimal('0.065000000000')                     # 120,000 x $0.50 + 2,000 x $2.50 a million
    assert summed >= one_by_one
    # A sum at or under the threshold is exact: every call in it was too.
    assert caps.token_usd(prices, HAIKU, 100_000, 2_000) == 2 * caps.token_usd(prices, HAIKU, 50_000, 1_000)


def test_a_tier_whose_threshold_aws_does_not_name_prices_every_call_long_an_upper_bound():
    assert _tiered(None).for_call('m', 1) == LONG
    assert caps.token_usd(_tiered(None), 'm', 1, 0) == Decimal('0.000002')


def test_the_caps_long_context_tiers_are_the_price_lists_from_the_one_table():
    from shared.model_prices import PRICE_LIST

    assert set(caps.DEFAULT_LONG_CONTEXT) == set(PRICE_LIST.long_context) == {HAIKU}
    for model, tier in PRICE_LIST.long_context.items():
        listed = tier.prices['default']
        assert caps.DEFAULT_LONG_CONTEXT[model] == caps.LongContextPrice(
            tier.from_tokens, caps.TokenPrice(listed.input, listed.output, listed.cache_read, listed.cache_write))
    assert caps.DEFAULT_LONG_CONTEXT[HAIKU] == caps.LongContextPrice(100_000, HAIKU_LONG)


def test_the_dearest_fallback_includes_the_long_context_figures():
    tiered = caps.TokenPrices({'m': SHORT, 'n': caps.TokenPrice(Decimal('1.5'), Decimal(1))},
                              {'m': caps.LongContextPrice(1000, LONG)})
    assert tiered.dearest() == LONG
    assert tiered.of('unknown') == tiered.for_call('unknown', 1) == LONG
    # (a tier of a model the deployment does not price adds nothing: that model is priced at the dearest already)
    assert caps.TokenPrices({'n': SHORT}, {'m': caps.LongContextPrice(None, LONG)}).dearest() == SHORT
    # Today Haiku 5.5's long-context figures are below another model's on every part: the fallback is unchanged.
    assert caps.TokenPrices().dearest() == caps.TokenPrice(Decimal(8), Decimal(40), Decimal('0.5'), Decimal(10))


def test_a_deployments_row_never_makes_a_long_call_cheaper_than_a_short_one():
    raised = caps.model_prices('{"global.anthropic.claude-haiku-5-5": {"input": "0.8", "output": "2"}}')
    # (8.00.00: the row names no cache part, so its cache read is its input and its write 1.25 times it)
    assert raised.of(HAIKU) == raised.for_call(HAIKU, 100_000) == caps.TokenPrice(Decimal('0.8'), Decimal(2),
                                                                                  Decimal('0.8'), Decimal('1.000'))
    assert raised.for_call(HAIKU, 100_001) == caps.TokenPrice(Decimal('0.8'), Decimal('2.5'), Decimal('0.8'),
                                                              Decimal('1.000'))
    # With no price at all, nothing is priced, long context or not.
    assert caps.token_usd(caps.NO_TOKEN_PRICES, HAIKU, 10**6, 10**6) == 0


@pytest.mark.parametrize('raw', [
    'not json', '[]', '{"": {"input": 1, "output": 1}}', '{"m": 1}', '{"m": {"input": 1}}',
    '{"m": {"input": 1, "output": 1, "batch": 1}}', '{"m": {"input": -1, "output": 1}}',
    '{"m": {"input": "NaN", "output": 1}}', '{"m": {"input": 1001, "output": 1}}',
    '{"m": {"input": true, "output": 1}}', '{"m": {"input": "0.0000000000001", "output": 1}}',
    '{"m b": {"input": 1, "output": 1}}',
])
def test_a_price_list_off_its_shape_is_refused_never_half_read(raw):
    with pytest.raises(RuntimeRefused, match='ENGINEERING_MODEL_PRICES'):
        caps.model_prices(raw)

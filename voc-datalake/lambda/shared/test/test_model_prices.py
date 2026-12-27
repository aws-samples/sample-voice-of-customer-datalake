"""shared/model_prices.py: the dated list prices of the cost estimate, and tokens to USD."""
from decimal import Decimal

import pytest

from shared.model_config import ALLOWED_MODELS
from shared.model_prices import (
    LONG_CONTEXT_SOURCE,
    PRICE_LIST,
    STANDARD_TIER,
    LongContext,
    PriceList,
    TokenPrices,
    call_input_tokens,
    estimated_usd,
    past_threshold,
)

UNPRICED = PRICE_LIST.unpriced
FICTIONAL = 'global.example.fictional-model'
LIST = PriceList(
    as_of='2026-01-01', source_url='https://example.com/prices', basis='a fictional basis',
    prices={FICTIONAL: {'default': TokenPrices(input=Decimal('3'), output=Decimal('15'),
                                               cache_read=Decimal('0.3'), cache_write=Decimal('3.75'))}},
)


@pytest.mark.parametrize('model_id', [m['id'] for m in ALLOWED_MODELS])
def test_every_allowed_model_is_priced_or_unpriced_with_a_reason(model_id):
    priced = model_id in PRICE_LIST.prices and PRICE_LIST.prices[model_id]
    reason = UNPRICED.get(model_id, '')
    assert bool(priced) != bool(reason.strip()), 'priced, or unpriced with a reason, never both or neither'


def test_the_list_is_dated_and_sourced():
    # (8.00.00: its newest read, 2026-12-26's; the basis names every read)
    assert PRICE_LIST.as_of == '2026-12-26'
    assert all(day in PRICE_LIST.basis for day in ('2026-11-16', '2026-12-17', '2026-12-26'))
    assert PRICE_LIST.source_url == 'https://aws.amazon.com/bedrock/pricing/'
    assert 'Price List API' in PRICE_LIST.basis
    assert 'global' in PRICE_LIST.basis
    assert 'standard' in PRICE_LIST.basis


#: The models read first from the AWS Price List API: Haiku, Sonnet and Opus 5.5 on 2026-11-16, and (7.614.00)
#: Fable 5.2, the agents' own model, on 2026-12-17 (the 2026-12-26 read gave them the same figures).
FIRST_READ = ('global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-sonnet-5-5',
              'global.anthropic.claude-opus-5-5', 'global.anthropic.claude-fable-5-2')
#: (8.00.00) The rest of the allowlist, read on 2026-12-26 from the same API (us-west-2, the global standard tier):
#: input, output, cache read, cache write (5-minute), USD per million tokens, as the API gave them.
READ_2026_12_26 = {
    'global.anthropic.claude-opus-5': ('5.0000000000', '25.0000000000', '0.5000000000', '6.2500000000'),
    'global.anthropic.claude-opus-4-8': ('5.0000000000', '25.0000000000', '0.5000000000', '6.2500000000'),
    'global.anthropic.claude-sonnet-5': ('2.0000000000', '10.0000000000', '0.2000000000', '2.5000000000'),
    'global.anthropic.claude-sonnet-4-6': ('3.0000000000', '15.0000000000', '0.3000000000', '3.7500000000'),
    'global.anthropic.claude-haiku-4-5-20251001-v1:0': ('1.0000000000', '5.0000000000', '0.1000000000', '1.2500000000'),
}
PRICED = (*FIRST_READ, *READ_2026_12_26)


@pytest.mark.parametrize(('model_id', 'figures'), READ_2026_12_26.items())
def test_the_rest_of_the_allowlist_is_priced_as_read_on_2026_12_26(model_id, figures):
    prices = PRICE_LIST.prices[model_id]['default']
    assert (prices.input, prices.output, prices.cache_read, prices.cache_write) == tuple(map(Decimal, figures))


@pytest.mark.parametrize('model_id', PRICED)
def test_every_read_model_is_priced_on_the_standard_tier_as_the_engineering_caps_are(model_id):
    """(8.00.00) The engineering caps' defaults (engineering/runtime/caps.py DEFAULT_TOKEN_PRICES) are built from this
    list: one figure per model and part, wherever it is used."""
    from engineering.runtime.caps import DEFAULT_TOKEN_PRICES

    caps = DEFAULT_TOKEN_PRICES[model_id]
    prices = PRICE_LIST.prices[model_id][STANDARD_TIER]
    assert (prices.input, prices.output, prices.cache_read, prices.cache_write) == (
        caps.input, caps.output, caps.cache_read, caps.cache_write)
    assert model_id not in UNPRICED


def test_the_engineering_caps_price_every_model_the_cost_estimate_prices():
    """(8.00.00) The caps price every model this list prices, and no other by default (a model they do not list they
    price at the dearest figure of each part among these, an upper bound)."""
    from engineering.runtime.caps import DEFAULT_TOKEN_PRICES

    assert set(DEFAULT_TOKEN_PRICES) == set(PRICE_LIST.prices) == set(PRICED)


def test_every_allowed_model_is_priced_since_the_2026_12_26_read():
    assert {m['id'] for m in ALLOWED_MODELS} <= set(PRICED)
    # (Fable is the agents' own model, never on the allowlist, so never unpriced either)
    assert dict(UNPRICED) == {}


def test_a_priced_models_call_has_a_cost():
    # Sonnet 5.5: 2.00 in, 10.00 out, 0.10 cache read, 2.50 cache write per million tokens.
    tokens = {'input_tokens': 1_000_000, 'output_tokens': 100_000, 'cache_read_tokens': 1_000_000,
              'cache_write_tokens': 0}
    assert estimated_usd('global.anthropic.claude-sonnet-5-5', 'default', tokens) == Decimal('3.10')


def test_every_price_is_a_non_negative_decimal():
    for tiers in PRICE_LIST.prices.values():
        for prices in tiers.values():
            assert all(isinstance(p, Decimal) and p >= 0 for p in prices.per_field().values())


def test_tokens_to_usd_per_million():
    tokens = {'input_tokens': 1_000_000, 'output_tokens': 200_000, 'cache_read_tokens': 500_000,
              'cache_write_tokens': 40_000}
    assert estimated_usd(FICTIONAL, 'default', tokens, LIST) == Decimal('3') + Decimal('3') + Decimal('0.15') + \
        Decimal('0.15')


def test_a_missing_token_field_counts_zero():
    assert estimated_usd(FICTIONAL, 'default', {'output_tokens': 1}, LIST) == Decimal('0.000015')


def test_an_unknown_model_or_tier_has_no_price():
    assert estimated_usd('global.example.unknown', 'default', {'input_tokens': 5}, LIST) is None
    assert estimated_usd(FICTIONAL, 'flex', {'input_tokens': 5}, LIST) is None


def test_an_unpriced_model_has_no_price_on_the_real_list():
    for model_id in UNPRICED:
        assert estimated_usd(model_id, 'default', {'input_tokens': 5}) is None


class TestCustomModelPrices:
    """A -c customModels model (7.65.00) is priced from its registry price, on every tier, never unpriced."""

    @pytest.fixture(autouse=True)
    def _registry(self, monkeypatch):
        from shared.custom_models import CUSTOM_MODELS_ENV
        from shared.test.repo_paths import repo_root
        monkeypatch.setenv(CUSTOM_MODELS_ENV, (repo_root() / 'lib' / 'test-support' / 'custom-models-env.json')
                           .read_text(encoding='utf-8'))

    def test_input_and_cache_at_the_input_price_output_at_the_output_price(self):
        tokens = {'input_tokens': 1_000_000, 'output_tokens': 500_000, 'cache_read_tokens': 100_000,
                  'cache_write_tokens': 100_000}
        # Nova: 0.8 in, 3.2 out per million tokens.
        assert estimated_usd('amazon.nova-pro-v1:0', 'default', tokens) == Decimal('0.8') + Decimal('1.6') + Decimal('0.16')
        assert estimated_usd('amazon.nova-pro-v1:0', 'flex', tokens, LIST) == estimated_usd('amazon.nova-pro-v1:0', 'default', tokens)

    def test_an_imported_model_is_priced_by_its_arn_as_sent(self):
        arn = 'arn:aws:bedrock:us-west-2:111111111111:imported-model/abc123def456'
        assert estimated_usd(arn, 'default', {'input_tokens': 2_000_000, 'output_tokens': 1_000_000}) == Decimal('2.5')

    def test_only_an_imported_model_s_figure_is_an_estimate(self):
        from shared.model_prices import is_estimate
        assert is_estimate('arn:aws:bedrock:us-west-2:111111111111:imported-model/abc123def456') is True
        assert (is_estimate('amazon.nova-pro-v1:0'), is_estimate('amazon.nova-lite-v1:0')) == (False, False)

    def test_a_model_the_registry_does_not_list_stays_unpriced(self):
        assert estimated_usd('amazon.nova-lite-v1:0', 'default', {'input_tokens': 1}) is None


class TestImageAndServicePrices:
    """(8.00.00) An image is priced per image (the line's calls), Comprehend per unit and Translate per character (the
    line's input_tokens, the meter's billed quantity), as read on 2026-12-26, on any tier."""

    @pytest.mark.parametrize(('model_id', 'per_image'), [
        ('stability.stable-image-core-v1:1', '0.0400000000'),
        ('stability.stable-image-ultra-v1:1', '0.1400000000'),
        ('stability.sd3-5-large-v1:0', '0.0800000000'),
    ])
    def test_each_image_model_is_priced_per_image(self, model_id, per_image):
        assert PRICE_LIST.image_prices[model_id] == Decimal(per_image)
        assert estimated_usd(model_id, 'default', {'calls': 3, 'input_tokens': 0}) == 3 * Decimal(per_image)

    def test_the_services_are_priced_per_billed_unit(self):
        assert dict(PRICE_LIST.service_prices) == {'aws.translate': Decimal('0.0000150000'),
                                                   'aws.comprehend': Decimal('0.0001000000')}
        # 6 Comprehend units (one 550-character text, the pricing page's example) and 1,000 characters translated
        assert estimated_usd('aws.comprehend', 'default', {'calls': 1, 'input_tokens': 6}) == Decimal('0.0006')
        assert estimated_usd('aws.translate', 'default', {'calls': 1, 'input_tokens': 1000}) == Decimal('0.015')

    def test_an_image_or_a_service_has_no_tier(self):
        counts = {'calls': 2, 'input_tokens': 10}
        assert estimated_usd('stability.stable-image-core-v1:1', 'flex', counts) == Decimal('0.08')
        assert estimated_usd('aws.translate', 'priority', counts) == Decimal('0.00015')

    def test_a_list_without_them_prices_neither(self):
        counts = {'calls': 1, 'input_tokens': 1}
        assert [estimated_usd(m, 'default', counts, LIST) for m in ('stability.sd3-5-large-v1:0', 'aws.comprehend')] == [
            None, None]


HAIKU_55 = 'global.anthropic.claude-haiku-5-5'
TIERED = 'global.example.tiered-model'


def _tiered_list(from_tokens: int | None) -> PriceList:
    """A fictional model priced $1 / $5 / $0.1 / $1.25 a million, $2 / $10 / $0.2 / $2.5 from ``from_tokens`` input."""
    return PriceList(
        as_of='2026-01-01', source_url='https://example.com/prices', basis='a fictional basis',
        prices={TIERED: {'default': TokenPrices(Decimal(1), Decimal(5), Decimal('0.1'), Decimal('1.25'))}},
        long_context={TIERED: LongContext(from_tokens, {'default': TokenPrices(Decimal(2), Decimal(10), Decimal('0.2'),
                                                                               Decimal('2.5'))})})


class TestLongContext:
    """(8.00.00) A model with a long-context tier is priced by call: at its long figures once a call's input (input,
    cache read and cache write tokens) exceeds the tier's threshold (exactly the threshold is standard); every call
    when AWS names none."""

    def test_haiku_5_5_alone_has_a_long_context_tier_over_100000_tokens_from_its_model_card(self):
        # (the 2026-12-26 answers: of the nine Claude models only Haiku 5.5 has *_long_ctx_* rows, none a context size;
        # its Amazon Bedrock model card names the threshold: prompts that exceed 100,000 tokens)
        assert set(PRICE_LIST.long_context) == {HAIKU_55}
        tier = PRICE_LIST.long_context[HAIKU_55]
        long = tier.prices[STANDARD_TIER]
        assert tier.from_tokens == 100_000
        assert tier.threshold_source == LONG_CONTEXT_SOURCE
        assert LONG_CONTEXT_SOURCE.startswith('https://docs.aws.amazon.com/bedrock/latest/userguide/'
                                              'model-card-anthropic-claude-haiku-5-5.html')
        assert '2026-12-26' in LONG_CONTEXT_SOURCE
        assert 'model card' in PRICE_LIST.basis
        assert (long.input, long.output, long.cache_read, long.cache_write) == tuple(map(Decimal, (
            '0.5000000000', '2.5000000000', '0.0500000000', '0.6250000000')))

    def test_a_haiku_5_5_call_at_or_under_100000_tokens_costs_its_standard_figures_and_over_them_its_long_ones(self):
        assert estimated_usd(HAIKU_55, 'default', {'input_tokens': 1}) == Decimal('0.0000001')
        assert estimated_usd(HAIKU_55, 'default', {'input_tokens': 100_000}) == Decimal('0.01')
        assert estimated_usd(HAIKU_55, 'default', {'input_tokens': 100_001}) == Decimal('0.0500005')
        assert estimated_usd(HAIKU_55, 'default', {'input_tokens': 1_000_000, 'output_tokens': 1_000_000}) == Decimal(3)
        # Its cache tokens count toward the prompt: 50,000 in and 50,001 read, over 100,000, at $0.50 and $0.05.
        assert estimated_usd(HAIKU_55, 'default', {'input_tokens': 50_000, 'cache_read_tokens': 50_001}) == Decimal(
            '0.02750005')
        # The rollup's line read found no call over it: the day's sum, over it, is priced standard (no upper bound).
        assert estimated_usd(HAIKU_55, 'default', {'input_tokens': 200_000}, past={}) == Decimal('0.02')

    def test_a_call_at_or_under_the_threshold_costs_the_standard_figures_and_one_over_it_the_long_ones(self):
        tiered = _tiered_list(1000)
        assert estimated_usd(TIERED, 'default', {'input_tokens': 999}, tiered) == Decimal('0.000999')
        assert estimated_usd(TIERED, 'default', {'input_tokens': 1000}, tiered) == Decimal('0.001')
        assert estimated_usd(TIERED, 'default', {'input_tokens': 1001}, tiered) == Decimal('0.002002')
        assert [past_threshold(1000, n) for n in (999, 1000, 1001)] == [False, False, True]
        assert past_threshold(None, 0) is True

    def test_a_tier_whose_threshold_aws_does_not_name_prices_every_call_long_an_upper_bound(self):
        tiered = _tiered_list(None)
        assert estimated_usd(TIERED, 'default', {'input_tokens': 1}, tiered) == Decimal('0.000002')
        # (no per-line split can make a call "under" a threshold AWS does not name)
        assert estimated_usd(TIERED, 'default', {'input_tokens': 1}, tiered, past={}) == Decimal('0.000002')

    def test_the_cache_tokens_count_toward_a_calls_input(self):
        tiered = _tiered_list(1000)
        at = {'input_tokens': 400, 'cache_read_tokens': 500, 'cache_write_tokens': 100}
        assert call_input_tokens(at) == 1000
        # (exactly the threshold: 400 x $1 + 500 x $0.1 + 100 x $1.25 a million)
        assert estimated_usd(TIERED, 'default', at, tiered) == Decimal('0.000575')
        over = {**at, 'input_tokens': 401}
        assert estimated_usd(TIERED, 'default', over, tiered) == Decimal('0.000802') + Decimal('0.0001') + \
            Decimal('0.00025')

    def test_the_rollups_split_prices_each_part_at_its_own_figures(self):
        tiered = _tiered_list(1000)
        day = {'calls': 3, 'input_tokens': 3000, 'output_tokens': 300}
        past = {'calls': 1, 'input_tokens': 2000, 'output_tokens': 100}
        # under: 1,000 in at $1 and 200 out at $5; past: 2,000 in at $2 and 100 out at $10, a million
        assert estimated_usd(TIERED, 'default', day, tiered, past=past) == Decimal('0.002') + Decimal('0.005')
        assert estimated_usd(TIERED, 'default', day, tiered, past={}) == Decimal('0.0045')
        # Not split (``past`` None), the day's sum is past the threshold: an upper bound, the long figures.
        assert estimated_usd(TIERED, 'default', day, tiered) == Decimal('0.009')
        with pytest.raises(ValueError, match='count more'):
            estimated_usd(TIERED, 'default', past, tiered, past=day)

    def test_a_tier_whose_long_figures_were_not_read_has_no_price(self):
        assert estimated_usd(TIERED, 'flex', {'input_tokens': 1}, _tiered_list(None)) is None
        assert estimated_usd(HAIKU_55, 'flex', {'input_tokens': 1}) is None

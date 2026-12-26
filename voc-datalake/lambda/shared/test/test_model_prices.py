"""shared/model_prices.py: the dated list prices of the cost estimate, and tokens to USD."""
from decimal import Decimal

import pytest

from shared.model_config import ALLOWED_MODELS
from shared.model_prices import PRICE_LIST, PriceList, TokenPrices, estimated_usd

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


#: The models the engineering caps list (engineering/runtime/caps.py), read from the AWS Price List API: Haiku, Sonnet
#: and Opus 5.5 on 2026-11-16, and (7.614.00) Fable 5.2, the agents' own model, on 2026-12-17.
CAPS_PRICED = ('global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-sonnet-5-5',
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
PRICED = (*CAPS_PRICED, *READ_2026_12_26)


@pytest.mark.parametrize(('model_id', 'figures'), READ_2026_12_26.items())
def test_the_rest_of_the_allowlist_is_priced_as_read_on_2026_12_26(model_id, figures):
    prices = PRICE_LIST.prices[model_id]['default']
    assert (prices.input, prices.output, prices.cache_read, prices.cache_write) == tuple(map(Decimal, figures))


@pytest.mark.parametrize('model_id', CAPS_PRICED)
def test_the_read_models_are_priced_on_the_standard_tier_as_the_engineering_caps_are(model_id):
    """LOCKSTEP with engineering/runtime/caps.py DEFAULT_TOKEN_PRICES (the same read, the engineering images ship
    without shared/): one figure per model and part, wherever it is used."""
    from engineering.runtime.caps import DEFAULT_TOKEN_PRICES

    caps = DEFAULT_TOKEN_PRICES[model_id]
    prices = PRICE_LIST.prices[model_id]['default']
    assert (prices.input, prices.output, prices.cache_read, prices.cache_write) == (
        caps.input, caps.output, caps.cache_read, caps.cache_write)
    assert model_id not in UNPRICED


def test_the_engineering_caps_list_their_four_and_the_cost_estimate_prices_the_allowlist_too():
    """(8.00.00) The caps keep their four (a model they do not list they price at the dearest they list, an upper
    bound); the estimate prices every read model, each of the caps' at the caps' figure (above)."""
    from engineering.runtime.caps import DEFAULT_TOKEN_PRICES

    assert set(DEFAULT_TOKEN_PRICES) == set(CAPS_PRICED)
    assert set(PRICE_LIST.prices) == set(PRICED)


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

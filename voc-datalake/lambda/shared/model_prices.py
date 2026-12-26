"""The Bedrock list prices the cost estimate uses, dated (docs/multi-workspace.md, "Cost per workspace").

One ``PriceList``: when it was read (``as_of``), where (``source_url``, the public Amazon Bedrock pricing page whose
figures the AWS Price List API publishes), on what basis (``basis``: how it was read, the inference profile and the
tier), and the prices, keyed by the model id as sent (the ``bedrock_usage`` line's ``model_id``,
shared/usage_meter.py), then by service tier, in USD per million tokens (``Decimal``, never a float). A figure comes
only from that source, read on ``as_of``; never from memory. A model whose figures were not read is in ``unpriced``
with the reason: its tokens are still counted, and its cost is ``None`` (the day it is used in is then incomplete),
never a guess.

Since 7.79.00 the three models whose figures were read on 2026-11-16 from the AWS Price List API are priced on the
standard tier: Haiku 5.5, Sonnet 5.5 and Opus 5.5; since 7.614.00 Fable 5.2 too, the engineering agents' own model
(never on the allowlist), read on 2026-12-17 from the same API. Since 8.00.00 every other allowlisted model is priced
the same way, read on 2026-12-26: Opus 5, Opus 4.8, Sonnet 5, Sonnet 4.6 and Haiku 4.5. ``as_of`` is the newest read
and ``basis`` names each. A deployment that calls a model through another inference profile (an ``eu.`` id as sent
in an EU deployment) has no price for it either: its cost reads unpriced, never the global profile's figure.

(8.00.00) The engineering agents' cost caps price from the same figures: engineering/runtime/caps.py
``DEFAULT_TOKEN_PRICES`` is built from ``PRICE_LIST``'s standard tier (one source of truth; the runtime's Lambdas
ship shared/, its images never import caps), so every model priced here is priced there at its figure. A model the
caps have no price for (an ``eu.`` id, a new id) is priced there at the dearest figure of each part among them, an
upper bound; here it stays unpriced.

Since 8.00.00 three more kinds of usage line are priced (shared/usage_meter.py), from the same API on 2026-12-26:

- an image (``image_prices``, USD per image: the line's ``calls``, one image each): the persona avatars' and the image
  model test's Stability models, ``AmazonBedrockFoundationModels`` models ``SI-Core-V1``, ``SI-Ultra-V1`` and
  ``SD3.5LargeV1`` (the same figure in us-west-2, where the avatars run, and us-east-1);
- a Comprehend or Translate call (``service_prices``, USD per billed unit: the line's ``input_tokens``, which the
  meter counts in the service's own unit): service code ``translate``, ``TranslateText`` per character; service code
  ``comprehend``, ``DetectSentiment``, ``DetectDominantLanguage`` and ``DetectPiiEntities`` per unit (the platform's
  three Comprehend calls, one figure for the three), the first tier's (up to 10 million units a month: a larger
  volume is billed less, so the figure is an upper bound there), us-east-1 and us-west-2 equal. The free tier is not
  counted.

The raw answers and the queries are kept by the maintainers outside the repository; each query was
``aws pricing get-products --region us-east-1 --service-code <code> --filters Type=TERM_MATCH,Field=model,Value=<the
Price List's model name> Type=TERM_MATCH,Field=regionCode,Value=us-west-2`` (``AmazonBedrockFoundationModels``; the
image models without the region filter) and ``--filters Type=TERM_MATCH,Field=regionCode,Value=<region>`` for
``comprehend`` and ``translate`` (publication dates 2026-12-22 for Bedrock, 2026-09-11 for Comprehend and Translate).

The deployment's own models (``-c customModels``, shared/custom_models.py, 7.65.00) carry their price in the registry,
required at synth: ``price.in`` per million input tokens, ``price.out`` per million output tokens, on every tier (the
cache reads and writes at the input price, the registry naming no cache price). A custom model is never unpriced.
An imported one's figure is only an estimate (``is_estimate``, 7.66.00): Custom Model Import bills the Custom Model
Units of each copy for every 5-minute window it is active (and their storage by the month), not the token, so its
registry price is the operator's own conversion and its cost line is ``complete: false``.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from types import MappingProxyType
from typing import Final

from shared.custom_models import custom_model
from shared.model_config import ALLOWED_MODEL_IDS

#: Tokens per priced unit: every price here is per million tokens (a page figure per 1,000 is recorded x 1,000).
TOKENS_PER_UNIT: Final = Decimal(1_000_000)
#: The usage line's token fields, by the price that applies to each.
TOKEN_FIELDS: Final = ('input_tokens', 'output_tokens', 'cache_read_tokens', 'cache_write_tokens')


@dataclass(frozen=True)
class TokenPrices:
    """One model's prices on one tier, in USD per million tokens."""

    input: Decimal
    output: Decimal
    cache_read: Decimal
    cache_write: Decimal

    def per_field(self) -> dict[str, Decimal]:
        """The price of each of the usage line's token fields."""
        return dict(zip(TOKEN_FIELDS, (self.input, self.output, self.cache_read, self.cache_write), strict=True))


@dataclass(frozen=True)
class PriceList:
    """The prices read from ``source_url`` on ``as_of``, on ``basis``; ``unpriced``: model id to why it has none.
    (8.00.00) ``image_prices``: an image model's USD per image (one a call); ``service_prices``: a metered service's USD
    per unit it bills by (shared/usage_meter.py ``billed_quantity``, the line's ``input_tokens``). Neither has tiers."""

    as_of: str
    source_url: str
    basis: str
    prices: Mapping[str, Mapping[str, TokenPrices]] = field(default_factory=dict)
    unpriced: Mapping[str, str] = field(default_factory=dict)
    image_prices: Mapping[str, Decimal] = field(default_factory=dict)
    service_prices: Mapping[str, Decimal] = field(default_factory=dict)


#: Read on 2026-11-16 from the AWS Price List API (pricing:GetProducts, read only; service code
#: AmazonBedrockFoundationModels, regionCode us-west-2, the *_global_standard usage types for input, output, cache read
#: and cache write tokens; published 2026-11-09T22:43:12Z), USD per million tokens. (8.00.00) The engineering caps'
#: defaults are built from these rows (engineering/runtime/caps.py DEFAULT_TOKEN_PRICES). (7.614.00) Fable 5.2's row:
#: read by the Mac VoC on 2026-12-17 from the same API (us-west-2, the global standard tier; the ``us.`` in-region rows
#: are 10% more). The 2026-12-26 read gave these four rows the same figures again.
#: (8.00.00) The last five rows: read on 2026-12-26 from the same API (us-west-2, published 2026-12-22T18:22:39Z):
#: Opus 5, Opus 4.8 and Sonnet 5 from their ``*_global_standard`` usage types, Sonnet 4.6 and Haiku 4.5 from their ``*_Global``
#: ones (``InputTokenCount_Global``, ``OutputTokenCount_Global``, ``CacheReadInputTokenCount_Global``,
#: ``CacheWriteInputTokenCount_Global``); each cache write the 5-minute one, as the rows above (the 1-hour write is not
#: sent). In the engineering caps too, as every row (the module docstring).
_READ_PRICES: Final = {
    'global.anthropic.claude-haiku-5-5': TokenPrices(Decimal('0.10'), Decimal('0.50'), Decimal('0.01'), Decimal('0.125')),
    'global.anthropic.claude-sonnet-5-5': TokenPrices(Decimal('2.00'), Decimal('10.00'), Decimal('0.10'),
                                                      Decimal('2.50')),
    'global.anthropic.claude-opus-5-5': TokenPrices(Decimal('4.00'), Decimal('20.00'), Decimal('0.20'), Decimal('5.00')),
    'global.anthropic.claude-fable-5-2': TokenPrices(Decimal('8.00'), Decimal('40.00'), Decimal('0.20'),
                                                     Decimal('10.00')),
    'global.anthropic.claude-opus-5': TokenPrices(Decimal('5.0000000000'), Decimal('25.0000000000'),
                                                  Decimal('0.5000000000'), Decimal('6.2500000000')),
    'global.anthropic.claude-opus-4-8': TokenPrices(Decimal('5.0000000000'), Decimal('25.0000000000'),
                                                    Decimal('0.5000000000'), Decimal('6.2500000000')),
    'global.anthropic.claude-sonnet-5': TokenPrices(Decimal('2.0000000000'), Decimal('10.0000000000'),
                                                    Decimal('0.2000000000'), Decimal('2.5000000000')),
    'global.anthropic.claude-sonnet-4-6': TokenPrices(Decimal('3.0000000000'), Decimal('15.0000000000'),
                                                      Decimal('0.3000000000'), Decimal('3.7500000000')),
    'global.anthropic.claude-haiku-4-5-20251001-v1:0': TokenPrices(Decimal('1.0000000000'), Decimal('5.0000000000'),
                                                                   Decimal('0.1000000000'), Decimal('1.2500000000')),
}
#: (8.00.00) USD per image, as the API gives it (unit ``image``; read 2026-12-26, published 2026-12-22T18:22:39Z): the
#: ``created_image`` usage type of each model (avatar-generation.json's ``image_model``, image_model_status.py's list).
_IMAGE_PRICES: Final = {
    'stability.stable-image-core-v1:1': Decimal('0.0400000000'),
    'stability.stable-image-ultra-v1:1': Decimal('0.1400000000'),
    'stability.sd3-5-large-v1:0': Decimal('0.0800000000'),
}
#: (8.00.00) USD per billed unit, as the API gives it (read 2026-12-26, published 2026-09-11): Translate's
#: ``TranslateText`` per ``Character``; Comprehend's ``DetectSentiment``, ``DetectDominantLanguage`` and
#: ``DetectPiiEntities`` per ``Unit`` (each 0.0001000000 on its first tier, 0 to 10,000,000 units).
_SERVICE_PRICES: Final = {
    'aws.translate': Decimal('0.0000150000'),
    'aws.comprehend': Decimal('0.0001000000'),
}
#: The service tier the read figures are for (the ``bedrock_usage`` line's ``default``: no flex tier is sent); the
#: engineering caps read their defaults from it (engineering/runtime/caps.py).
STANDARD_TIER: Final = 'default'
_NOT_READ: Final = 'its figures were not read from the AWS Price List API with the others on 2026-12-26'

PRICE_LIST: Final = PriceList(
    as_of='2026-12-26',
    source_url='https://aws.amazon.com/bedrock/pricing/',
    basis=('read from the AWS Price List API: the global (cross-region) inference profiles, standard tier '
           '(regionCode us-west-2, applied to the global profile from any source region), USD per million tokens; '
           'Haiku, Sonnet and Opus 5.5 read on 2026-11-16, Fable 5.2 on 2026-12-17, Opus 5, Opus 4.8, Sonnet 5, '
           'Sonnet 4.6 and Haiku 4.5 on 2026-12-26; the Stability image models per image, Comprehend per unit and '
           'Translate per character on 2026-12-26 (the first tier, no free tier)'),
    prices=MappingProxyType({model_id: MappingProxyType({STANDARD_TIER: prices})
                             for model_id, prices in _READ_PRICES.items()}),
    unpriced=MappingProxyType(dict.fromkeys(sorted(set(ALLOWED_MODEL_IDS) - set(_READ_PRICES)), _NOT_READ)),
    image_prices=MappingProxyType(_IMAGE_PRICES),
    service_prices=MappingProxyType(_SERVICE_PRICES),
)


def custom_prices(model_id: str) -> TokenPrices | None:
    """A custom model's registry price (the same on every tier), None for any other model."""
    custom = custom_model(model_id)
    if custom is None:
        return None
    return TokenPrices(input=custom.price_in, output=custom.price_out, cache_read=custom.price_in,
                       cache_write=custom.price_in)


def is_estimate(model_id: str) -> bool:
    """Whether ``model_id``'s figure is only the registry's estimate: an imported model's (Custom Model Import bills
    by the model's active copies, not the token: the module docstring)."""
    custom = custom_model(model_id)
    return custom is not None and custom.source == 'imported'


def estimated_usd(model_id: str, service_tier: str, tokens: Mapping[str, int],
                  price_list: PriceList = PRICE_LIST) -> Decimal | None:
    """The list-price cost of ``tokens`` (the usage line's token fields and ``calls``; a missing one is 0) of
    ``model_id`` on ``service_tier``, in USD; ``None`` for a model or tier the list has no price for. A custom model is
    priced from the registry (``custom_prices``); (8.00.00) an image model by its calls (``image_prices``) and a
    metered service by its billed units (``service_prices``), on any tier."""
    if (per_image := price_list.image_prices.get(model_id)) is not None:
        return Decimal(tokens.get('calls', 0)) * per_image
    if (per_unit := price_list.service_prices.get(model_id)) is not None:
        return Decimal(tokens.get('input_tokens', 0)) * per_unit
    prices = price_list.prices.get(model_id, {}).get(service_tier) or custom_prices(model_id)
    if prices is None:
        return None
    return sum((Decimal(tokens.get(name, 0)) * price / TOKENS_PER_UNIT for name, price in prices.per_field().items()),
               Decimal(0))

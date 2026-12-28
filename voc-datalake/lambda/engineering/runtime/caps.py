"""The supervisor's timings: no fixed task cap, activity decides (docs/autonomous-engineering.md → Runtime).

An agent runs as long as its task needs and it makes progress. These are the only clocks:

- ``stall_after``: no progress event for this long (10 minutes by default, 2 to 60 configurable) and the
  supervisor asks the agent for its state; no answer within ``answer_window`` and it is stopped and its
  task re-posted from its checkpoint.
- ``lease_ttl``: a task's lease is renewed by the agent's heartbeat; one not renewed for this long is a
  crash (the session is ended and the agent continued from its last checkpoint).
- ``pause_after``: a session's 8-hour life (its AgentCore runtime's ``maxLifetime``) is handled by continuation: at
  7 h 30 by default (or earlier, when the agent announces a step longer than what is left) the agent is asked to
  pause; one that has not acknowledged by ``hard_stop`` (7 h 50) is treated as a crash, so no session reaches its
  limit.
- ``max_crash_continuations``: a crash (a running agent's new session that will not start among them) is continued
  this many times in a row; then the task goes back to the board (or, for the conductor, the run to a person).
- ``wake_grace``: a session woken for a message (``delivery.py``) is not held again for an open wait for
  this long, so its harness reads its inbox and closes the wait first.

Model tokens and cost stay hard caps set by a person, per run; they are read from the run, never here. What a
session costs is counted here (``SessionPricing``): each session's vCPU and memory at the deployment's AgentCore
rates, and (7.50.00) its model tokens at the deployment's price per model (``TokenPrices``, ``token_usd``), so the
run's cost cap and its flow's budget bound model spend, not session time alone; and (7.58.00) a Kiro session's credits
at the deployment's price per credit (``kiro_credit_price``, ``credit_usd``), so they bound a Kiro session's too.
"""
from __future__ import annotations

import json
import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from functools import lru_cache
from types import MappingProxyType
from typing import Any, Final

from engineering.runtime.interface import MICRO_PER_CREDIT, SESSION_LIFE_SECONDS, RuntimeRefused
from shared.model_prices import PRICE_LIST, STANDARD_TIER, past_threshold

_LOG: Final = logging.getLogger(__name__)
MINUTE: Final = 60
#: The idle timeout of every agent runtime (``idleRuntimeSessionTimeout``, lib/stacks/engineering-agentcore.ts): a
#: session with no invocation and a runner that says it is not busy for this long is ended by the service. An agent
#: waiting on the model is busy (its harness runs), so only a held one (an open wait) is ever idle, and the supervisor
#: holds such a wait without a session before then (``wait_suspend_limit``).
IDLE_TIMEOUT_SECONDS: Final = 60 * MINUTE
DEFAULT_STALL_SECONDS: Final = 10 * MINUTE
#: The latest a pause may be asked for: room to finish a step and checkpoint before ``hard_stop``.
MAX_PAUSE_AFTER_SECONDS: Final = 7 * 60 * MINUTE + 40 * MINUTE
HARD_STOP_SECONDS: Final = SESSION_LIFE_SECONDS - 10 * MINUTE


@dataclass(frozen=True)
class Timings:
    stall_after: int = DEFAULT_STALL_SECONDS
    answer_window: int = 3 * MINUTE
    lease_ttl: int = 3 * MINUTE
    pause_after: int = 7 * 60 * MINUTE + 30 * MINUTE
    hard_stop: int = HARD_STOP_SECONDS
    max_crash_continuations: int = 2
    #: A session held for an open wait longer than this is checkpointed and held without a session
    #: (the runtime's idle timeout, ``IDLE_TIMEOUT_SECONDS``, would end a held one at 60 minutes).
    wait_suspend_limit: int = 45 * MINUTE
    #: A checkout and harness start that take longer than this are a crash.
    boot_deadline: int = 30 * MINUTE
    #: Session calls failing this many ticks in a row are a crash (the session is gone or never came up).
    max_runtime_failures: int = 3
    #: A session woken for a message stays awake this long on an open wait (its harness reads the message).
    wake_grace: int = 10 * MINUTE
    #: Continuations in a row the service has no room for before the agent goes to a person (one per tick).
    max_no_room: int = 30

    def __post_init__(self) -> None:
        # No agent outlives its session without a continuation: the pause and the hard stop come before its 8 hours,
        # and a held wait is checkpointed before the idle timeout ends it.
        if not self.pause_after < self.hard_stop < SESSION_LIFE_SECONDS:
            raise RuntimeRefused(f'an agent pauses before its hard stop, and stops before its session\'s '
                                 f'{SESSION_LIFE_SECONDS // 3600} hours: continuation needs both')
        if self.wait_suspend_limit >= IDLE_TIMEOUT_SECONDS:
            raise RuntimeRefused('a held wait is checkpointed before the runtime\'s idle timeout ends its session')


#: The clocks a deployment may set (``ENGINEERING_TIMINGS``), each with its bounds in seconds.
SETTABLE: Final[dict[str, tuple[int, int]]] = {
    'stall_after': (2 * MINUTE, 60 * MINUTE),
    'pause_after': (60 * MINUTE, MAX_PAUSE_AFTER_SECONDS),
}


#: The highest rate a deployment may set, in USD per vCPU-hour or GB-hour (a typo of a few orders of magnitude fails).
MAX_USD_PER_HOUR: Final = Decimal('10')
#: At most this many digits after the point (synth checks the same), so every sum stays exact.
PRICE_DIGITS: Final = 12
USD_STEP: Final = Decimal(1).scaleb(-PRICE_DIGITS)
HOUR: Final = 60 * MINUTE
#: AgentCore Runtime's rates, platform version V2 (checked 2026-11-13 in us-east-1 and us-west-2, USD): consumption
#: per vCPU-hour and GB-hour (billed per second for the CPU actually used and the memory), and the committed baseline
#: a resource configuration reserves (billed while its session lives). The defaults of ``-c engineeringSessionRates``.
DEFAULT_RATES: Final = {'vcpuHour': '0.1276', 'gbHour': '0.0169', 'baselineVcpuHour': '0.0997',
                        'baselineGbHour': '0.0132'}


@dataclass(frozen=True)
class SessionRates:
    """The deployment's AgentCore rates (``ENGINEERING_SESSION_RATES``), in USD per hour."""

    vcpu_hour: Decimal = Decimal(DEFAULT_RATES['vcpuHour'])
    gb_hour: Decimal = Decimal(DEFAULT_RATES['gbHour'])
    baseline_vcpu_hour: Decimal = Decimal(DEFAULT_RATES['baselineVcpuHour'])
    baseline_gb_hour: Decimal = Decimal(DEFAULT_RATES['baselineGbHour'])


#: No rate at all: session time is counted and never priced (the tests' default; a deployment sets every rate to 0).
UNPRICED: Final = SessionRates(Decimal(0), Decimal(0), Decimal(0), Decimal(0))


@dataclass(frozen=True)
class SessionSize:
    """What one session is counted as using while it lives: an upper bound of what AgentCore bills for it.

    ``vcpus`` and ``gb`` at the consumption rates (every vCPU counted as busy while the agent runs, none while it is
    held; the memory while the session lives), and a resource configuration's committed ``baseline_*`` at the
    baseline rates for the session's whole life. The bill is lower: it counts only the CPU actually used.
    """

    vcpus: int
    gb: int
    baseline_vcpus: int = 0
    baseline_gb: int = 0

    @property
    def total_gb(self) -> int:
        return self.gb + self.baseline_gb


#: Every agent's session by default: AgentCore's default consumption size, 2 vCPU and 8 GB (the owner's floor).
STANDARD_SIZE: Final = SessionSize(vcpus=2, gb=8)
#: The resource configurations a deployment may give the agents that build and test the repository
#: (``-c engineeringBuildMemoryMiB``): 8192 MiB commits a baseline of 2 vCPU and 8 GB and bursts to 8 vCPU and 32 GB
#: (with a 32 GB disk), the burst above the baseline counted at the consumption rates. 4096 (a 1 vCPU and 4 GB
#: baseline) is below the 2 vCPU and 8 GB floor, so it is not offered.
BUILD_SIZES: Final = {8192: SessionSize(vcpus=6, gb=24, baseline_vcpus=2, baseline_gb=8)}


@dataclass(frozen=True)
class SessionCost:
    """What a stretch of a session's life is counted as: its dollars and its vCPU- and GB-seconds."""

    usd: Decimal = Decimal(0)
    vcpu_seconds: int = 0
    gb_seconds: int = 0


#: Model tokens are priced per million (7.50.00, so a run's cost cap and its flow's budget bound model spend too).
TOKENS_PER_MILLION: Final = Decimal(1_000_000)
#: The highest price a deployment may set, in USD per million tokens (a typo of a few orders of magnitude fails).
MAX_USD_PER_MILLION_TOKENS: Final = Decimal('1000')
#: A price's parts, as ``-c engineeringModelPrices`` names them; (8.00.00) a cache part left out is priced from the
#: row's input (``override_row``).
TOKEN_PRICE_PARTS: Final = ('input', 'output', 'cacheRead', 'cacheWrite')
#: A model id as ``ENGINEERING_MODEL_PRICES`` names one (Bedrock's ids and inference profiles).
MODEL_ID: Final = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}\Z')


@dataclass(frozen=True)
class TokenPrice:
    """One model's prices in USD per million tokens: input, output, and the prompt cache's reads and writes."""

    input: Decimal = Decimal(0)
    output: Decimal = Decimal(0)
    cache_read: Decimal = Decimal(0)
    cache_write: Decimal = Decimal(0)


#: ``TokenPrice``'s parts, in its order.
TOKEN_FIELDS: Final = ('input', 'output', 'cache_read', 'cache_write')


def _listed_prices() -> Mapping[str, TokenPrice]:
    """(8.00.00) Every model the cost estimate's price list prices (shared/model_prices.py ``PRICE_LIST``), at its
    standard tier's figures: the caps' defaults, built from the one table, never copied."""
    listed: dict[str, TokenPrice] = {}
    for model, tiers in PRICE_LIST.prices.items():
        standard = tiers.get(STANDARD_TIER)
        if standard is not None:
            listed[model] = TokenPrice(standard.input, standard.output, standard.cache_read, standard.cache_write)
    return MappingProxyType(listed)


#: The defaults of ``-c engineeringModelPrices``, which a deployment in another region or tier overrides per model:
#: the global (cross-region) inference profiles, standard tier, never figures from memory. (8.00.00) Built from
#: shared/model_prices.py ``PRICE_LIST`` (``_listed_prices``), the figures read from the AWS Price List API
#: (pricing:GetProducts, read only; service code AmazonBedrockFoundationModels, regionCode us-west-2, USD per million
#: tokens; the dates and usage types are that module's): every allowlisted Claude model (Haiku, Sonnet and Opus 5.5,
#: read 2026-11-16; Opus 5, Opus 4.8, Sonnet 5, Sonnet 4.6 and Haiku 4.5, read 2026-12-26) and Fable 5.2. Before
#: 8.00.00 the caps listed the first three and Fable alone, so a run on any other model was priced at their dearest,
#: whose cache read (0.20) is below Opus 5's (0.50).
#: (7.614.00) Fable 5.2 (an agents-only model, ``shared/model_config.py`` ``AGENT_ONLY_MODELS``): read on 2026-12-17
#: from the same API (the ``us.`` in-region rows are 10% more), so Fable is priced, granted and offered by default.
#: (7.617.00) Fable's row is the floor of the deploy's own Price List read (``ENGINEERING_MODEL_PRICE_READ``,
#: ``model_prices``): a read above it raises it, one below leaves it (the read's resource never knows the default:
#: readiness's ``fable_price`` says what is counted).
DEFAULT_TOKEN_PRICES: Final[Mapping[str, TokenPrice]] = _listed_prices()


@dataclass(frozen=True)
class LongContextPrice:
    """(8.00.00) A model's long-context tier (shared/model_prices.py ``LongContext``): a call whose input exceeds
    ``from_tokens`` (Haiku 5.5's 100,000, from its Amazon Bedrock model card; None: AWS names no threshold, so every
    call) costs ``price``."""

    from_tokens: int | None
    price: TokenPrice


def _listed_long_context() -> Mapping[str, LongContextPrice]:
    """(8.00.00) The price list's long-context tiers on its standard tier, from the same table as the defaults."""
    listed: dict[str, LongContextPrice] = {}
    for model, tier in PRICE_LIST.long_context.items():
        long = tier.prices.get(STANDARD_TIER)
        if long is not None:
            listed[model] = LongContextPrice(tier.from_tokens,
                                             TokenPrice(long.input, long.output, long.cache_read, long.cache_write))
    return MappingProxyType(listed)


#: (8.00.00) The long-context tiers the caps price by call (``TokenPrices.for_call``): today Haiku 5.5's alone, a call
#: of more than 100,000 input tokens at its long-context figures (shared/model_prices.py, "LONG CONTEXT").
DEFAULT_LONG_CONTEXT: Final[Mapping[str, LongContextPrice]] = _listed_long_context()


def _dearer(first: TokenPrice, second: TokenPrice) -> TokenPrice:
    """Each part the higher of the two."""
    return TokenPrice(*(max(getattr(first, part), getattr(second, part))
                        for part in TOKEN_FIELDS))


@dataclass(frozen=True)
class TokenPrices:
    """The deployment's price per model (``ENGINEERING_MODEL_PRICES`` over ``DEFAULT_TOKEN_PRICES``). A model it has no
    price for (one a harness reports by another name, an ``eu.`` profile's id, a new id) is priced at the dearest
    figure of each part among the listed models (``dearest``: input, output, cache read and cache write each its own
    highest, whichever model has it, its long-context figures included): an upper bound, never below any listed
    model's figure, so a run's cost cap and its flow's budget still bound what it spends. With no price at all
    (``NO_TOKEN_PRICES``), tokens are counted and never priced.

    (8.00.00) ``long_context``: a listed model's long-context tier, applied by call (``for_call``)."""

    prices: Mapping[str, TokenPrice] = field(default_factory=lambda: dict(DEFAULT_TOKEN_PRICES))
    long_context: Mapping[str, LongContextPrice] = field(default_factory=lambda: dict(DEFAULT_LONG_CONTEXT))

    def of(self, model: str) -> TokenPrice:
        """``model``'s standard price, else the dearest of each part listed (``dearest``)."""
        return self.prices.get(model) or self.dearest()

    def for_call(self, model: str, tokens_in: int) -> TokenPrice:
        """(8.00.00) The price of a call of ``model`` whose prompt held ``tokens_in`` tokens (its input and its prompt
        cache's reads and writes: the native harness sends cache points, ``harness/caching.py``): past its tier's
        threshold (shared/model_prices.py
        ``past_threshold``, the cost estimate's rule: over the threshold, exactly the threshold standard; always, for a
        tier whose threshold AWS names nowhere) its long-context figures, each at least the model's own (a
        ``-c engineeringModelPrices`` row above them never makes a long call cheaper than a short one), else ``of``.

        A session's tokens are summed totals (the harness's counts per model), so a write prices the tokens since the
        last one as one sum, by the same rule: an upper bound, never below. A sum at or under the threshold means every
        call was, and is exact. A sum over it is priced whole at the long-context figures, which overstates it when it
        holds calls that were each at or under the threshold (several Haiku 5.5 calls of up to 100,000 input tokens
        each, together over it: counted at five times the input and output AWS bills them). (8.00.00) The native
        harness says which of its tokens came from calls within the threshold, call by call (``standard``,
        ``token_usd``'s ``standard_in``), so only the rest is a sum: exact. Kiro's credits, and a harness that does not
        say, keep this upper bound."""
        own = self.prices.get(model)
        tier = self.long_context.get(model)
        if own is None or tier is None or not past_threshold(tier.from_tokens, tokens_in):
            return self.of(model)
        return _dearer(tier.price, own)

    def standard(self, model: str) -> TokenPrice:
        """(8.00.00) The price of a call the harness judged within ``model``'s long-context threshold (harness/status.py
        ``within_standard``): ``for_call`` of a call with no input, so a tier whose threshold AWS names nowhere still
        prices it long (the harness never judges one of those), and any other model at ``of``."""
        return self.for_call(model, 0)

    def dearest(self) -> TokenPrice:
        """Each part's highest price among the listed models, part by part, (8.00.00) their long-context figures
        included (the input of one model and the cache read of another may be the highest; nothing listed: nothing
        priced)."""
        listed = [*self.prices.values(),
                  *(tier.price for model, tier in self.long_context.items() if model in self.prices)]
        return TokenPrice(*(max((getattr(price, part) for price in listed), default=Decimal(0))
                            for part in TOKEN_FIELDS))


#: Tokens counted and never priced (the session store's default, the tests').
NO_TOKEN_PRICES: Final = TokenPrices(prices={}, long_context={})


def _usd(price: TokenPrice, tokens_in: int, tokens_out: int, cache_read: int = 0, cache_write: int = 0) -> Decimal:
    """Input, output and (8.00.00) the prompt cache's reads and writes at ``price``, unrounded (``token_usd`` rounds
    the whole once)."""
    return (Decimal(tokens_in) * price.input + Decimal(tokens_out) * price.output
            + Decimal(cache_read) * price.cache_read + Decimal(cache_write) * price.cache_write) / TOKENS_PER_MILLION


def token_usd(prices: TokenPrices, model: str, tokens_in: int, tokens_out: int, *, standard_in: int = 0,
              standard_out: int = 0, cache_read: int = 0, cache_write: int = 0, standard_cache_read: int = 0,
              standard_cache_write: int = 0) -> Decimal:
    """What ``tokens_in`` input and ``tokens_out`` output tokens of ``model`` cost at ``prices``, in USD, rounded up to
    the 12th digit (a sum DynamoDB stores exactly, never below what was used; a plain 0, never 0E-12). Pure: the
    session store prices each write's tokens with it, and the learning step its own model call.

    (8.00.00) ``standard_in`` / ``standard_out``: of them, the tokens of calls the harness judged within the model's
    long-context threshold call by call (``interface.STANDARD_IN``), at the standard figures (``TokenPrices.standard``);
    the rest by ``TokenPrices.for_call`` as one sum. From the native harness the rest is its long calls only, each over
    the threshold, so the whole is exact (twenty calls of 10,000 Haiku 5.5 tokens cost the standard figures). With none
    said (0: Kiro's credits, an older harness) the rest is every token, priced as one sum: an upper bound that
    overstates a sum over the threshold of calls each under it, never below. A part said above its tokens counts as
    the tokens (never a negative rest).

    (8.00.00) ``cache_read`` / ``cache_write``: the prompt cache's tokens of the same calls (Bedrock's
    ``cacheReadInputTokens`` / ``cacheWriteInputTokens``, which its ``inputTokens`` leaves out), at the cache figures,
    with their standard parts (``standard_cache_read`` / ``standard_cache_write``) split the same way; the rest's
    prompt, which the long-context rule judges, is its input and both cache parts (a call's whole prompt)."""
    parts = (tokens_in, tokens_out, cache_read, cache_write)
    said = (standard_in, standard_out, standard_cache_read, standard_cache_write)
    if min(*parts, *said) < 0:
        raise ValueError('a token count is never below zero')
    standard = tuple(min(part, tokens) for part, tokens in zip(said, parts, strict=True))
    rest_in, rest_out, rest_read, rest_write = (tokens - part for part, tokens in zip(standard, parts, strict=True))
    usd = (_usd(prices.standard(model), *standard)
           + _usd(prices.for_call(model, rest_in + rest_read + rest_write), rest_in, rest_out, rest_read, rest_write))
    return usd.quantize(USD_STEP, rounding=ROUND_CEILING) or Decimal(0)


def _price_part(model: str, part: str, raw: object, env: str = 'ENGINEERING_MODEL_PRICES') -> Decimal:
    where = f'{env}[{model!r}].{part}'
    if isinstance(raw, bool) or not isinstance(raw, str | int | float):
        raise RuntimeRefused(f'{where} is a decimal amount of USD per million tokens')
    try:
        price = Decimal(str(raw).strip())
    except InvalidOperation as error:
        raise RuntimeRefused(f'{where} is a decimal amount of USD per million tokens') from error
    exponent = price.as_tuple().exponent
    if (not price.is_finite() or not isinstance(exponent, int) or exponent < -PRICE_DIGITS
            or not Decimal(0) <= price <= MAX_USD_PER_MILLION_TOKENS):
        raise RuntimeRefused(f'{where} is 0-{MAX_USD_PER_MILLION_TOKENS} USD per million tokens, at most '
                             f'{PRICE_DIGITS} digits after the point')
    return price


#: (7.617.00) What the deploy's Price List read found (lib/stacks/engineering-fable-price.ts, its resource's
#: ``record``): the runtime's environment, and the record the Agents API's readiness reads (by its parameter's name).
MODEL_PRICE_READ_ENV: Final = 'ENGINEERING_MODEL_PRICE_READ'
#: The record's status when this run read the price, and the one other status it has (the read failed, its last
#: good prices kept): custom_resources/fable_price's READ and FAILED.
PRICE_READ_OK: Final = 'read'
PRICE_READ_STATUSES: Final = (PRICE_READ_OK, 'failed')


@dataclass(frozen=True)
class PriceRead:
    """(7.617.00) The deploy's Price List read (``ENGINEERING_MODEL_PRICE_READ``, custom_resources/fable_price): its
    ``status`` (``read``, else ``failed`` with ``why``, and ``lasting`` when a new read gives the same answer until the
    Price List or the release changes), the ``region`` whose rows it read, when they were ``published``, and the parts
    read per model (``TOKEN_PRICE_PARTS``' names; after a failed read the last good read's, or none)."""

    status: str
    why: str = ''
    region: str = ''
    published: str = ''
    prices: Mapping[str, Mapping[str, Decimal]] = field(default_factory=dict)
    lasting: bool = False


def price_read(raw: str | None) -> PriceRead | None:
    """(7.617.00) ``ENGINEERING_MODEL_PRICE_READ``: None when unset or ''; a record off its shape (not JSON, a field
    missing or of another type, a status not one of ``PRICE_READ_STATUSES``, ``lasting`` there and not a boolean, a
    model id or part off its shape, a model's prices without input and output, a figure off ``_price_part``'s rules
    or at 0) raises ``ValueError``, never half read: the shape the resource writes and keeps (its ``_kept``)."""
    if raw is None or raw.strip() == '':
        return None
    try:
        given = json.loads(raw)
    except (ValueError, RecursionError) as error:
        raise ValueError(f'{MODEL_PRICE_READ_ENV} is not JSON') from error
    texts = ('status', 'why', 'region', 'published')
    if (not isinstance(given, dict) or not all(isinstance(given.get(name), str) for name in texts)
            or not isinstance(given.get('prices'), dict) or not isinstance(given.get('lasting', False), bool)):
        raise ValueError(f'{MODEL_PRICE_READ_ENV} names status, why, region, published and prices (and lasting, a '
                         'boolean)')
    if given['status'] not in PRICE_READ_STATUSES:
        raise ValueError(f'{MODEL_PRICE_READ_ENV} has a status of {" or ".join(PRICE_READ_STATUSES)}')
    record: dict[str, Any] = given
    prices: dict[str, Mapping[str, Decimal]] = {}
    for model, parts in dict(record['prices']).items():
        if not MODEL_ID.fullmatch(model) or not isinstance(parts, dict):
            raise ValueError(f'{MODEL_PRICE_READ_ENV} maps a model id to an object of its prices')
        named: dict[str, Any] = parts
        if not {'input', 'output'} <= set(named) <= set(TOKEN_PRICE_PARTS):
            raise ValueError(f'{MODEL_PRICE_READ_ENV}[{model!r}] names input and output, and only '
                             f'{", ".join(TOKEN_PRICE_PARTS)}')
        try:
            read = {part: _price_part(model, part, named[part], MODEL_PRICE_READ_ENV) for part in named}
        except RuntimeRefused as error:
            raise ValueError(str(error)) from error
        if not all(read.values()):
            raise ValueError(f'{MODEL_PRICE_READ_ENV}[{model!r}] prices each part above 0')
        prices[model] = MappingProxyType(read)
    return PriceRead(str(record['status']), str(record['why']), str(record['region']), str(record['published']),
                     MappingProxyType(prices), bool(record.get('lasting', False)))


#: The ``TokenPrice`` field of each of ``TOKEN_PRICE_PARTS``.
_PRICE_FIELDS: Final = dict(zip(TOKEN_PRICE_PARTS, TOKEN_FIELDS, strict=True))


def raised_by(default: TokenPrice, parts: Mapping[str, Decimal]) -> TokenPrice:
    """(7.617.00) ``default`` with each part read (``parts``) that is above it: the default the floor, never lowered."""
    return TokenPrice(*(max(getattr(default, name), parts.get(part, Decimal(0)))
                        for part, name in _PRICE_FIELDS.items()))


@lru_cache(maxsize=4)
def _read_once(read: str | None) -> PriceRead | None:
    """``price_read`` of one value, kept: the runtime prices every usage event from the same environment, so a read
    off its shape is parsed, and warned of, once per process (left out: the defaults stand)."""
    try:
        return price_read(read)
    except ValueError as error:
        _LOG.warning('engineering: the Price List read is off its shape (%s): the defaults stand', error)
        return None


def model_prices(raw: str | None, read: str | None = None) -> TokenPrices:
    """``ENGINEERING_MODEL_PRICES``: a JSON object of model id to its prices (``TOKEN_PRICE_PARTS``, USD per million
    tokens; ``input`` and ``output`` required, (8.00.00) a cache part left out priced from the input, ``override_row``),
    each replacing that model's default; unset
    or ``{}``: ``DEFAULT_TOKEN_PRICES``. Anything else is refused, never half read.

    (7.617.00) ``read``, ``ENGINEERING_MODEL_PRICE_READ`` (``price_read``), first raises each default it has prices for
    part by part (``raised_by``: whatever its status, so a failed read's last good prices stand); a model with no
    default is never priced by it, and a ``-c engineeringModelPrices`` row then replaces the raised default as before
    (the operator's price wins). A read off its shape is left out with a warning, never refused: a price read never
    stops a run."""
    prices = dict(DEFAULT_TOKEN_PRICES)
    found = _read_once(read)
    for model, parts in (found.prices if found is not None else {}).items():
        if model in prices:
            prices[model] = raised_by(prices[model], parts)
    if raw is None or raw.strip() == '':
        return TokenPrices(prices)
    try:
        given = json.loads(raw)
    except ValueError as error:
        raise RuntimeRefused('ENGINEERING_MODEL_PRICES is a JSON object of model prices') from error
    if not isinstance(given, dict):
        raise RuntimeRefused('ENGINEERING_MODEL_PRICES is a JSON object of model prices')
    for model, parts in given.items():
        if not MODEL_ID.fullmatch(model) or not isinstance(parts, dict):
            raise RuntimeRefused('ENGINEERING_MODEL_PRICES maps a model id to an object of its prices')
        if not {'input', 'output'} <= set(parts) <= set(TOKEN_PRICE_PARTS):
            raise RuntimeRefused(f'ENGINEERING_MODEL_PRICES[{model!r}] names input and output, and optionally '
                                 'cacheRead and cacheWrite')
        prices[model] = override_row(model, parts)
    return TokenPrices(prices)


#: (8.00.00) What a ``-c engineeringModelPrices`` row's cache write left out is priced at, per its input: 1.25 times,
#: the ratio every row of the price list has (shared/model_prices.py, the 5-minute write: a test holds it). Since the
#: native harness sends cache points (``harness/caching.py``), a cache part priced at 0 would let the caps count less
#: than AWS bills.
CACHE_WRITE_PER_INPUT: Final = Decimal('1.25')


def override_row(model: str, parts: Mapping[str, object]) -> TokenPrice:
    """(8.00.00) One ``-c engineeringModelPrices`` row (its parts already checked): its input and output, and each cache
    part it names; a cache read left out at its input (no row of the price list reads above its input) and a cache
    write left out at ``CACHE_WRITE_PER_INPUT`` times it, so a row that names neither never prices the cache below
    what it costs. Before 8.00.00 a cache part left out was 0, when the harness sent no cache point."""
    given = {part: _price_part(model, part, parts[part]) for part in TOKEN_PRICE_PARTS if part in parts}
    tokens_in = given['input']
    return TokenPrice(tokens_in, given['output'], given.get('cacheRead', tokens_in),
                      given.get('cacheWrite', tokens_in * CACHE_WRITE_PER_INPUT))


#: (7.58.00) What one Kiro credit costs by default, in USD: Kiro's price for a credit past a plan's own (its add-on
#: credits; kiro.dev/pricing, read 2026-11-20). A plan's included credits are not modelled: the cap counts every credit
#: at this price, an upper bound. The default of ``-c engineeringKiroCreditPrice``.
DEFAULT_KIRO_CREDIT_PRICE: Final = Decimal('0.04')
#: The highest price per credit a deployment may set, in USD (a typo of a few orders of magnitude fails).
MAX_USD_PER_CREDIT: Final = Decimal('10')
KIRO_CREDIT_PRICE_ENV: Final = 'ENGINEERING_KIRO_CREDIT_PRICE'


def kiro_credit_price(raw: str | None) -> Decimal:
    """``ENGINEERING_KIRO_CREDIT_PRICE``: USD per Kiro credit, 0 to ``MAX_USD_PER_CREDIT`` with at most
    ``PRICE_DIGITS`` digits after the point (0: credits counted, never priced); unset: ``DEFAULT_KIRO_CREDIT_PRICE``.
    Anything else is refused."""
    if raw is None or raw.strip() == '':
        return DEFAULT_KIRO_CREDIT_PRICE
    shape = (f'{KIRO_CREDIT_PRICE_ENV} is 0-{MAX_USD_PER_CREDIT} USD per credit, at most {PRICE_DIGITS} digits after '
             'the point')
    try:
        price = Decimal(raw.strip())
    except InvalidOperation as error:
        raise RuntimeRefused(shape) from error
    exponent = price.as_tuple().exponent
    if (not price.is_finite() or not isinstance(exponent, int) or exponent < -PRICE_DIGITS
            or not Decimal(0) <= price <= MAX_USD_PER_CREDIT):
        raise RuntimeRefused(shape)
    return price


def credit_usd(price: Decimal, micro_credits: int) -> Decimal:
    """What ``micro_credits`` millionths of a Kiro credit cost at ``price`` USD per credit, rounded up to the 12th
    digit (a plain 0, never 0E-12), as ``token_usd``."""
    if micro_credits < 0:
        raise ValueError('a credit count is never below zero')
    usd = Decimal(micro_credits) * price / MICRO_PER_CREDIT
    return usd.quantize(USD_STEP, rounding=ROUND_CEILING) or Decimal(0)


@dataclass(frozen=True)
class SessionPricing:
    """Each session's vCPU and memory at the deployment's rates: the size of its role (``build_roles`` get the
    ``build_size`` when the deployment gives them one, every other role ``STANDARD_SIZE``); its model tokens at the
    deployment's price per model (``tokens``, 7.50.00); and a Kiro session's credits at its price per credit
    (``credit_price``, 7.58.00)."""

    rates: SessionRates = field(default_factory=SessionRates)
    build_roles: frozenset[str] = frozenset()
    build_size: SessionSize | None = None
    tokens: TokenPrices = field(default_factory=TokenPrices)
    credit_price: Decimal = DEFAULT_KIRO_CREDIT_PRICE

    def size(self, role: str) -> SessionSize:
        return self.build_size if self.build_size is not None and role in self.build_roles else STANDARD_SIZE

    def cost(self, role: str, *, running: int, held: int) -> SessionCost:
        """``running`` seconds of the agent running and ``held`` seconds of it held (an open wait) in one session.

        Running: every vCPU and the memory; held: the memory and the committed baseline only (a held agent uses no
        CPU). Dollars only when the deployment prices sessions (all rates 0: time is still counted, unpriced)."""
        size = self.size(role)
        lived = running + held
        rates = self.rates
        usd = (Decimal(running * size.vcpus) * rates.vcpu_hour + Decimal(lived * size.gb) * rates.gb_hour
               + Decimal(lived * size.baseline_vcpus) * rates.baseline_vcpu_hour
               + Decimal(lived * size.baseline_gb) * rates.baseline_gb_hour) / HOUR
        # Rounded up to the 12th digit: a sum DynamoDB stores exactly, never below what was used (and a plain 0, never
        # 0E-12, which DynamoDB's number format refuses).
        rounded = usd.quantize(USD_STEP, rounding=ROUND_CEILING)
        return SessionCost(usd=rounded or Decimal(0), vcpu_seconds=running * size.vcpus + lived * size.baseline_vcpus,
                           gb_seconds=lived * size.total_gb)


def _rate(name: str, raw: object) -> Decimal:
    if isinstance(raw, bool) or not isinstance(raw, str | int | float):
        raise RuntimeRefused(f'ENGINEERING_SESSION_RATES.{name} is a decimal amount of USD per hour')
    try:
        rate = Decimal(str(raw).strip())
    except InvalidOperation as error:
        raise RuntimeRefused(f'ENGINEERING_SESSION_RATES.{name} is a decimal amount of USD per hour') from error
    exponent = rate.as_tuple().exponent
    if (not rate.is_finite() or not isinstance(exponent, int) or exponent < -PRICE_DIGITS
            or not Decimal(0) <= rate <= MAX_USD_PER_HOUR):
        raise RuntimeRefused(f'ENGINEERING_SESSION_RATES.{name} is 0-{MAX_USD_PER_HOUR} USD per hour, '
                             f'at most {PRICE_DIGITS} digits after the point')
    return rate


def session_rates(raw: str | None) -> SessionRates:
    """``ENGINEERING_SESSION_RATES``: a JSON object of the four rates (``DEFAULT_RATES``' names, USD per hour); unset:
    AgentCore's published rates. A rate of 0 leaves that part unpriced; an unknown or missing name is refused."""
    if raw is None or raw.strip() == '':
        return SessionRates()
    try:
        given = json.loads(raw)
    except ValueError as error:
        raise RuntimeRefused('ENGINEERING_SESSION_RATES is a JSON object of rates') from error
    if not isinstance(given, dict) or set(given) != set(DEFAULT_RATES):
        raise RuntimeRefused(f'ENGINEERING_SESSION_RATES names exactly {", ".join(sorted(DEFAULT_RATES))}')
    return SessionRates(vcpu_hour=_rate('vcpuHour', given['vcpuHour']), gb_hour=_rate('gbHour', given['gbHour']),
                        baseline_vcpu_hour=_rate('baselineVcpuHour', given['baselineVcpuHour']),
                        baseline_gb_hour=_rate('baselineGbHour', given['baselineGbHour']))


def build_size(raw: str | None) -> SessionSize | None:
    """``ENGINEERING_BUILD_MEMORY_MIB``: the resource configuration of the agents that build and test (``0`` or unset:
    none, they run at the standard size), one of ``BUILD_SIZES``."""
    text = (raw or '0').strip()
    if text == '0':
        return None
    if not text.isdigit() or int(text) not in BUILD_SIZES:
        raise RuntimeRefused(f'ENGINEERING_BUILD_MEMORY_MIB is 0 or one of {sorted(BUILD_SIZES)}')
    return BUILD_SIZES[int(text)]


#: The account's active AgentCore sessions in a region (the service's quota, us-east-1 and us-west-2): the default of
#: ``-c engineeringMaxSessions``, which a deployment lowers to keep room for other work in its account.
DEFAULT_MAX_SESSIONS: Final = 5000
#: The lowest it may be: one run the Agents API starts (its task cap, 100: api/agents_handler.py RUN_TASK_CAP, and
#: its coordinator) must fit, else every start would be refused.
MIN_MAX_SESSIONS: Final = 101


def max_sessions(raw: str | None) -> int:
    """``ENGINEERING_MAX_SESSIONS``: how many agent sessions this deployment runs at once, at most (101 to 5,000)."""
    text = (raw or str(DEFAULT_MAX_SESSIONS)).strip()
    if not text.isdigit() or not MIN_MAX_SESSIONS <= int(text) <= DEFAULT_MAX_SESSIONS:
        raise RuntimeRefused(f'ENGINEERING_MAX_SESSIONS is a whole number from {MIN_MAX_SESSIONS} to '
                             f'{DEFAULT_MAX_SESSIONS}')
    return int(text)


def timings(raw: Mapping[str, Any] | None = None) -> Timings:
    """The defaults, with the settable clocks ``raw`` names, each within its bounds (never clamped)."""
    chosen = dict(raw or {})
    unknown = sorted(set(chosen) - SETTABLE.keys())
    if unknown:
        raise RuntimeRefused(f'unknown timing {unknown[0]!r}: only {", ".join(SETTABLE)} can be set')
    for key, (low, high) in SETTABLE.items():
        value = chosen.get(key, low)
        if type(value) is not int or not low <= value <= high:
            raise RuntimeRefused(f'{key} must be a whole number of seconds from {low} to {high}')
    return Timings(**chosen)

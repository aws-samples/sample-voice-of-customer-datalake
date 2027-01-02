"""
Bedrock Converse API utilities for VoC Lambda functions.
Provides a unified interface for LLM interactions with optional tool use.
"""

import secrets
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final, Literal, NamedTuple, TypedDict, Unpack, overload

from aws_lambda_powertools.metrics import MetricUnit, single_metric
from botocore.exceptions import ClientError, ReadTimeoutError

from shared.aws import get_bedrock_client
from shared.logging import logger, metrics
from shared.model_config import (
    CHARS_PER_TOKEN,
    DEFAULT_SURFACE,
    SERVICE_TIERS,
    apply_model_profile,
    context_window_tokens,
    count_overruled,
    data_path_chain,
    fallback_chain,
    get_active_model_id,
    invocation_model_id,
    omits_temperature,
    requested_model_id,
    resolved_model_id,
    supports_flex,
    surface_service_tier,
    takes_thinking_budget,
)
from shared.model_fallback import error_code as bedrock_error_code
from shared.model_fallback import is_model_unavailable, run_with_fallback
from shared.model_profile import active_profile
from shared.workspace_token_cap import WorkspaceTokenCapReached

# Retry configuration
DEFAULT_MAX_RETRIES = 5
DEFAULT_BASE_DELAY = 1.0  # seconds
DEFAULT_MAX_DELAY = 30.0  # seconds
# converse()'s temperature when the caller passes none (dropped per model, see _build_request).
DEFAULT_TEMPERATURE = 0.1
_JITTER_RNG = secrets.SystemRandom()

# Auto-continuation: when the model stops because it hit the maxTokens ceiling,
# the output is truncated mid-document. We transparently resume the generation up
# to this many times, concatenating the chunks, so callers never persist a
# half-written PRD/PR-FAQ/report (the document-cutoff bug).
#
# Tuning note: keep per-call max_tokens MODEST (≈6-8K) rather than huge. A single
# huge maxTokens (e.g. 24K) makes one Bedrock call run many minutes for slow CJK
# output and can blow the Lambda timeout on its own; many small calls each finish
# in ~1-2 min and resume cleanly. This ceiling must therefore be generous enough
# to assemble a long document from those small chunks (8 x ~8K ≈ 64K tokens).
#
# STRICT-JSON DOCTRINE: auto-continuation is safe for prose but NOT for strict
# JSON output — the resume seam is lossy at token boundaries (live-caught: a
# dropped comma between continued chunks → JSONDecodeError). Callers that parse
# the response as JSON must size max_tokens so the answer fits in ONE call,
# with headroom for adaptive-thinking models (Sonnet 5), whose always-on
# thinking counts against maxTokens. See TestStrictJsonTokenHeadroom for the
# enforced per-site floors.
DEFAULT_MAX_CONTINUATIONS = 8
# Prompt caching (8.00.00): a Converse ``cachePoint`` goes only where a later call is expected to repeat the exact
# prefix within 5 minutes, since a write costs about 1.25x input and only a read (about 0.1x) pays it back. So: after
# the system prompt (the same step's or item's next call repeats it); after a ``cache_prefix`` a caller names
# (content several calls read: the persona panel's artifact, the documents the writing steps of one PR/FAQ share);
# and from the SECOND continuation on, at the end of the replayed answer, sent as one text block per chunk so the next
# continuation reads every earlier chunk and writes only the newest. The first call and the first continuation carry
# no message point of their own: live (the week to 2027-01-01) a chain step's first call continued in about 6 % of
# steps and a first continuation went on in 1 of 32, far under the break-even (about 28 %: 0.25x written for 0.9x
# saved), while the one second continuation went on to a third. Only a built-in Claude model gets a point (another model can
# refuse the block with a ValidationException); a prefix under the model's minimum (about 1,024 tokens) is silently
# not cached.
_CACHE_POINT: Final = {'cachePoint': {'type': 'default'}}
#: (8.00.00) The continuation from which the replayed answer carries a cache point (``continuation_messages``).
ANSWER_POINT_FROM_CONTINUATION: Final = 2
# Output tokens an adaptive-thinking model (Sonnet 5 / 5.5, Haiku 5.5, Opus) may spend
# thinking before its visible answer; they count against maxTokens. A caller that asks
# for a short answer (a JSON object, a one-line prompt) adds this, or a review that makes
# the model think comes back cut off or empty. It costs nothing when not used.
THINKING_HEADROOM_TOKENS = 2048


def with_thinking_headroom(answer_tokens: int, headroom: int = THINKING_HEADROOM_TOKENS) -> int:
    """maxTokens for a short answer of *answer_tokens*: the answer plus *headroom* thinking room."""
    return answer_tokens + headroom
# When an adaptive-thinking model spends the whole maxTokens budget on thinking
# (zero visible text), retry the single-turn request with a doubled ceiling
# instead of continuing (an empty assistant replay is rejected by Converse).
_MAX_EMPTY_BUDGET_RAISES = 2
# Must sit ABOVE the largest caller budget or the retry is inert exactly where it
# is needed most: `build_prototype` asks for 64000 (PROTOTYPE_MAX_TOKENS, 8.00.00) on the 'prototype' surface,
# whose default is Opus 5.5 — adaptive thinking, i.e. the likeliest caller to spend
# everything on thinking. At the previous 16384 that caller got zero retries (and
# before the upward-only clamp, a HALVED budget). 128000 lets 64000 double once:
# non-streaming Converse takes 128000 on Opus, Sonnet and Haiku 5.5 (verified); a
# lower limit only hits the ValidationException degrade path in the raise
# helper; the binding constraint is wall-clock, hence the deadline below.
_EMPTY_RAISE_CEILING = 128000
# A raise doubles the budget, so the retry can run substantially longer than the
# call that just failed. Skip it once the invocation has already spent this long:
# being killed mid-retry returns NOTHING, which is strictly worse than returning
# the empty result and letting the caller decide.
#
# DEFAULT ONLY — calibrated for the long-budget job Lambdas, where this guard can
# actually bind: `DocumentGeneratorJob` runs 15 minutes and is the 64000-token
# caller. Short-timeout callers (API handlers, 1500-4096 tokens) can never reach
# 420s, but their doubled retry is correspondingly cheap, so an inert guard there
# is harmless rather than wrong. Any caller that needs the guard to bind sooner
# passes `empty_raise_deadline_seconds=` — ideally derived from its own
# `context.get_remaining_time_in_millis()`, which converse() does not receive.
# Same guard shape as repo-review's CONTINUATION_DEADLINE_SECONDS.
_EMPTY_RAISE_DEADLINE_SECONDS = 420

# Nudge sent as the user turn when resuming a truncated response. Kept terse and
# explicit so the model picks up exactly where it stopped without re-emitting text.
_CONTINUE_PROMPT = (
    "Continue the document exactly where you left off. "
    "Do not repeat any text you already wrote and do not add a preamble — "
    "resume from the next character."
)

# Retryable error codes
RETRYABLE_ERROR_CODES = frozenset({
    'ThrottlingException',
    'ServiceUnavailableException',
    'ModelStreamErrorException',
})


class BedrockThrottlingError(Exception):
    """Raised when Bedrock is throttled after max retries."""


# Name of the metric emitted when Bedrock refuses the Flex tier and the request
# is re-sent on the default tier. Dimension: Surface.
FLEX_FALLBACK_METRIC = 'FlexFallback'


@dataclass
class ConverseResult:
    """A converse() answer plus the service tier it actually ran on.

    ``requested_tier`` is what the caller (or the surface default) asked for;
    ``resolved_tier`` is what Bedrock reported serving (falling back to what was
    last SENT when the response carries no tier). ``flex_fallback`` is True when
    Flex was refused and the call was re-sent on the default tier — callers that
    record provenance (jobs, memory writes) store it rather than guess.

    ``model_id`` is the model this call actually ran on (the explicit override,
    else what the per-surface picker resolved at the START of the call). Callers
    stamping provenance read it here rather than re-resolving later: the picker
    caches per container, so a later lookup can name a model an admin switched
    to after this call had already been answered.
    """
    text: str
    requested_tier: str | None = None
    resolved_tier: str | None = None
    flex_fallback: bool = False
    model_id: str | None = None
    # The model the caller asked for (explicit override or picker resolution).
    # Differs from ``model_id`` exactly when a capacity fallback served the call.
    requested_model_id: str | None = None
    # Why the model stopped (Bedrock's ``stopReason`` of the last turn, e.g. 'end_turn', 'max_tokens'; '' when no
    # response said). A strict-JSON caller that turns continuation off reads 'max_tokens' as "the answer was cut off".
    stop_reason: str = ''
    # (8.00.00) The tokens Bedrock reported for every turn of the call on the model that answered (its ``usage``;
    # 0 when none said): evidence a caller records (the AI judge's decision, agents/judge.py). Not compared: two
    # answers of the same text and tier are the same answer.
    input_tokens: int = field(default=0, compare=False)
    output_tokens: int = field(default=0, compare=False)

    @property
    def model_fallback(self) -> bool:
        """True when a different model than requested answered this call."""
        return self.requested_model_id is not None and self.model_id != self.requested_model_id


def answering_model(result: ConverseResult | None, surface: str) -> str:
    """The model that answered ``result`` (after a capacity fallback, the fallback), else ``surface``'s model.

    For provenance stamps. The picker is consulted only when the result carries no model (a stand-in
    that reports none; converse_detailed always sets it): re-resolving it after the call is wrong, since
    it caches per container and could name a model an admin switched to after the call was answered.
    """
    if result is not None and result.model_id:
        return result.model_id
    return get_active_model_id(surface)


@dataclass
class _TierState:
    """Mutable tier bookkeeping shared by every Bedrock call of one converse().

    Once Flex has been refused, every later call of the same converse() (empty-
    budget raises, continuations) goes out on the default tier: asking again
    would cost a refused round trip per call for the same answer.
    """
    surface: str
    sending: str | None
    requested: str | None = None
    resolved: str | None = None
    fell_back: bool = False
    # (8.00.00) The tokens of every turn on this model (``usage`` of each response), for ``ConverseResult``.
    input_tokens: int = 0
    output_tokens: int = 0

    def apply(self, kwargs: dict) -> dict:
        """kwargs with the tier that should go on the wire now (or none)."""
        out = dict(kwargs)
        if self.sending:
            out['serviceTier'] = {'type': self.sending}
        return out

    def record_response(self, response: dict) -> None:
        reported = response.get('serviceTier')
        reported_type = reported.get('type') if isinstance(reported, dict) else None
        self.resolved = reported_type if isinstance(reported_type, str) else self.sending
        usage = response.get('usage')
        if isinstance(usage, dict):
            self.input_tokens += _token_count(usage.get('inputTokens'))
            self.output_tokens += _token_count(usage.get('outputTokens'))

    def fall_back(self, error: ClientError) -> None:
        """Switch to the default tier after Bedrock refused Flex. Never silent."""
        self.sending = 'default'
        self.fell_back = True
        message = str(error.response.get('Error', {}).get('Message'))
        logger.warning(
            "[BEDROCK] Flex service tier refused; retrying on the default tier",
            extra={'surface': self.surface, 'reason': message[:200]},
        )
        try:
            with single_metric(
                name=FLEX_FALLBACK_METRIC, unit=MetricUnit.Count, value=1,
                namespace=metrics.namespace or 'VoC',
            ) as metric:
                metric.add_dimension(name='Surface', value=self.surface)
        except Exception as metric_error:  # noqa: BLE001 - a metric must never fail inference
            logger.warning(f"[BEDROCK] Could not emit {FLEX_FALLBACK_METRIC}: {metric_error}")


def _token_count(value: object) -> int:
    """A ``usage`` count as Bedrock reports it, 0 for anything that is not a whole count."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _is_tier_refusal(error: ClientError, tier_state: '_TierState') -> bool:
    """True when Bedrock rejected the request BECAUSE of the Flex tier.

    Only a ValidationException that names the service tier qualifies; any other
    validation failure is the caller's bug and must surface unchanged.
    """
    if tier_state.sending != 'flex':
        return False
    err = error.response.get('Error', {})
    if err.get('Code') != 'ValidationException':
        return False
    message = str(err.get('Message')).lower().replace('_', ' ')
    return 'service tier' in message or 'servicetier' in message or 'flex' in message


def _validated_tier(service_tier: str | None, surface: str) -> str | None:
    """The tier to request: the explicit one, else the surface default."""
    tier = service_tier if service_tier is not None else surface_service_tier(surface)
    if tier is not None and tier not in SERVICE_TIERS:
        raise ValueError(f"service_tier must be one of {SERVICE_TIERS} or None, got {tier!r}")
    return tier


def _wire_tier(requested_tier: str | None, model_id: str) -> str | None:
    """The tier to put on the wire for ``model_id``: Flex only where it runs.

    A model whose Bedrock model card does not list Flex refuses it with a
    ValidationException, so asking anyway buys a failed round trip per call
    for the same 'default' answer. Such a model is sent 'default' up front —
    the tier the refusal fallback would have landed on — which is a planned
    choice, not a fallback: no FlexFallback metric, ``flex_fallback`` stays
    False, and ``requested_tier`` still records that Flex was asked for.
    """
    if requested_tier != 'flex' or supports_flex(model_id):
        return requested_tier
    logger.info(f"[BEDROCK] Model {model_id} does not support the Flex service tier; sending 'default'")
    return 'default'


def _temperature_note(
    sent: bool,
    temperature: float | None,
    model_id: str,
) -> str:
    """Name the REAL reason `temperature` is or is not on the wire.

    Several suppression causes can hold at once — a caller passing None together
    with an explicit budget (reachable today), or a model that both rejects
    temperature and takes an explicit budget (reachable as soon as one is
    allowlisted). Attributing the drop to whichever cause is checked first would
    point an operator at the wrong one, which defeats the purpose of logging the
    reason at all. So the branches mirror the suppression condition in order,
    most caller-proximate first; with the first two causes ruled out, explicit
    thinking is the only one left (`_build_request` drops temperature for exactly
    these three).
    """
    if sent:
        return str(temperature)
    if temperature is None:
        return 'omitted (caller passed None)'
    if omits_temperature(model_id):
        return 'omitted (model rejects it)'
    return 'omitted (explicit thinking)'


def _raised_empty_budget(current_max: int) -> int | None:
    """Next maxTokens to try after a model returned zero visible text.

    Doubles the budget, capped at `_EMPTY_RAISE_CEILING`, and returns None when
    there is no headroom left to retry.

    The clamp is UPWARD ONLY. A bare `min(current * 2, CEILING)` LOWERS the budget
    for a caller already above the ceiling, which makes the empty-text outcome
    strictly MORE likely — the opposite of the retry's purpose. A caller sitting
    exactly at the ceiling would instead get a byte-identical retry: two Bedrock
    calls for one answer. Both cases return None so the caller stops rather than
    spending a call that cannot help.

    `_EMPTY_RAISE_CEILING` is kept above every in-repo caller budget so that
    returning None means "genuinely out of headroom", not "this caller was always
    excluded". See that constant for why 128000.
    """
    raised = min(current_max * 2, _EMPTY_RAISE_CEILING)
    return raised if raised > current_max else None


def _empty_raise_past_deadline(elapsed_seconds: float, deadline_seconds: float) -> bool:
    """Whether too much of the invocation is gone to risk a doubled-budget retry.

    The retry asks for twice the budget, so a slow first call leaves less time to
    do more work. Returning the empty result lets the caller fail cleanly; a
    Lambda timeout mid-retry returns nothing at all.
    """
    return elapsed_seconds > deadline_seconds


def build_blocks_request(
    model_id: str,
    *,
    messages: Sequence[Mapping[str, Any]],
    system_prompt: str,
    max_tokens: int,
    temperature: float | None = None,
) -> dict[str, Any]:
    """The Converse kwargs for ``messages`` (text, image or document turns).

    The shaping every request shares: the scoped invocation id, ``temperature``
    only where the model accepts it, no ``system`` block without a system prompt.
    ``_build_request`` adds the thinking budget for a text turn on
    top; nothing here adds a thinking budget or a service tier.
    """
    inference_config: dict[str, float] = {'maxTokens': max_tokens}
    if temperature is not None and not omits_temperature(model_id):
        inference_config['temperature'] = temperature
    kwargs: dict[str, Any] = {
        'modelId': invocation_model_id(model_id),
        'messages': list(messages),
        'inferenceConfig': inference_config,
    }
    if system_prompt:
        kwargs['system'] = [{'text': system_prompt}]
    return kwargs


def _build_request(
    *,
    prompt: str,
    system_prompt: str,
    max_tokens: int,
    temperature: float | None,
    thinking_budget: int,
    model_id: str,
    cache_prefix: str = '',
) -> tuple[dict, bool]:
    """The Converse kwargs for one single-turn request, and whether EXPLICIT
    extended thinking is on (which also rules out continuation). ``cache_prefix``: :func:`user_content`."""
    messages = [{'role': 'user', 'content': user_content(prompt, cache_prefix, model_id)}]

    # Resolved BEFORE the inference config because enabling thinking also
    # constrains `temperature` (see below). Models with always-on adaptive
    # thinking (Sonnet 5, Opus 4.7+) reject an explicit budget, so the field is
    # skipped for them — their thinking runs automatically.
    explicit_thinking = thinking_budget > 0 and takes_thinking_budget(model_id)

    # `temperature` is dropped in three cases:
    #   - the caller passed None explicitly;
    #   - the model rejects the parameter outright as deprecated
    #     (``build_blocks_request`` checks that one);
    #   - EXPLICIT extended thinking is on: Anthropic permits only
    #     temperature=1 alongside thinking, and sending both is a hard 400.
    #     Omitting is equivalent to 1 and keeps one exit shape here.
    #
    # Keep the third condition even though it looks redundant next to the
    # capability flags: it is a COMBINATION, not a per-model property, so no
    # per-model flag can encode it. It binds exactly the models that accept
    # temperature AND take an explicit budget.
    kwargs = build_blocks_request(
        model_id, messages=messages, system_prompt=system_prompt, max_tokens=max_tokens,
        temperature=None if explicit_thinking else temperature,
    )
    kwargs = _cached_system(kwargs, model_id)

    # Add extended thinking if the resolved model takes an explicit budget
    # (decided above, alongside the temperature it constrains).
    if explicit_thinking:
        kwargs['additionalModelRequestFields'] = {
            'thinking': {
                'type': 'enabled',
                'budget_tokens': thinking_budget
            }
        }

    # What actually goes on the wire, which is NOT the requested params:
    # both temperature and the thinking budget can be dropped per model. The
    # requested-params line alone made a request look like it carried a
    # temperature and a budget that Bedrock never saw, which is exactly the wrong
    # starting point when triaging a ValidationException about those fields. The
    # drop REASON is spelled out so an operator reading only this line knows why
    # it vanished instead of inferring it from the thinking value.
    effective_temperature = _temperature_note(
        sent='temperature' in kwargs['inferenceConfig'],
        temperature=temperature,
        model_id=model_id,
    )
    effective_thinking = thinking_budget if explicit_thinking else 'omitted'
    logger.info(f"[BEDROCK] Effective params: temperature={effective_temperature}, thinking={effective_thinking}")
    return kwargs, explicit_thinking


def supports_prompt_cache(model_id: str) -> bool:
    """True when a request to ``model_id`` may carry ``cachePoint`` blocks: a Claude 4 or later model.

    Never an older Claude or another family's id, which can refuse the block."""
    return 'anthropic.claude' in model_id and 'claude-3' not in model_id


#: (8.00.00) The shortest ``cache_prefix`` that gets its own cache point: Bedrock caches nothing under about 1,024
#: tokens (the strictest of the allowlisted Claude models), so a shorter one is sent joined to the prompt, as before.
MIN_CACHE_PREFIX_CHARS: Final = 1024 * CHARS_PER_TOKEN


def user_content(prompt: str, cache_prefix: str, model_id: str) -> list[dict]:
    """The user turn's content blocks (8.00.00).

    ``cache_prefix``: the large part of the user prompt that the next calls repeat byte for byte (a step's corpus and
    reference documents, the artifact every persona of a panel reads), sent first with a cache point after it, then
    ``prompt``, the part that varies. A retry, a continuation or the next persona then reads it from the cache (about
    a tenth of the input price) and the first call writes it (about 1.25x). For a model without cache points or a
    prefix under :data:`MIN_CACHE_PREFIX_CHARS` the two are one block, ``cache_prefix + prompt``, the same bytes."""
    if not cache_prefix or len(cache_prefix) < MIN_CACHE_PREFIX_CHARS or not supports_prompt_cache(model_id):
        return [{'text': f'{cache_prefix}{prompt}'}]
    return [{'text': cache_prefix}, _CACHE_POINT, *([{'text': prompt}] if prompt else [])]


def _cached_system(kwargs: dict, model_id: str) -> dict:
    """``kwargs`` with a cache point after its system prompt, for a model that takes one (else unchanged)."""
    if 'system' not in kwargs or not supports_prompt_cache(model_id):
        return kwargs
    return {**kwargs, 'system': [*kwargs['system'], _CACHE_POINT]}


def continuation_messages(prompt: str, chunks: Sequence[str], model_id: str, cache_prefix: str = '') -> list[dict]:
    """The messages of a continuation: the prompt (its ``cache_prefix`` first, ``user_content``), the answer so far
    (one text block per chunk) and the resume nudge. From continuation :data:`ANSWER_POINT_FROM_CONTINUATION` on
    (that many chunks so far), a model that takes one gets a cache point after the answer, for the next continuation
    to read; the first continuation has none (``_CACHE_POINT``). At most three points: the system's, the prefix's,
    the answer's."""
    answer: list[dict] = [{'text': chunk} for chunk in chunks]
    if len(chunks) >= ANSWER_POINT_FROM_CONTINUATION and supports_prompt_cache(model_id):
        answer.append(_CACHE_POINT)
    return [
        {'role': 'user', 'content': user_content(prompt, cache_prefix, model_id)},
        {'role': 'assistant', 'content': answer},
        {'role': 'user', 'content': [{'text': _CONTINUE_PROMPT}]},
    ]


def build_single_turn_request(model_id: str, *, prompt: str, max_tokens: int) -> dict:
    """The Converse kwargs converse() would put on the wire FIRST for ``model_id`` (no system prompt, no tier).

    Same per-model shaping (temperature dropped where the model rejects it, the
    scoped invocation id) for a caller that must send exactly one request to
    exactly one model — the Settings model test (shared/model_capacity.py),
    which must never fall back or retry.
    """
    kwargs, _ = _build_request(
        prompt=prompt, system_prompt='', max_tokens=max_tokens,
        temperature=DEFAULT_TEMPERATURE, thinking_budget=0, model_id=model_id,
    )
    return kwargs


def _resolved_model(model_id: str | None, surface: str) -> str:
    """The caller's explicit ``model_id`` or the surface's resolved model; the model profile wins over both."""
    if model_id:
        return apply_model_profile(model_id)
    return get_active_model_id(surface)


def _checked_model(model_id: str | None, surface: str) -> str:
    """The model an off-data-path ``converse_blocks`` call sends, judged by the model check before any model call
    (8.00.00, G178), as a ``converse()`` call's walk judges its own: with no model of the walk passing it raises
    ``NoModelAvailable``, in the check's words (a 503), instead of meeting Bedrock's own refusal.

    Without ``model_id``: the first model of the surface's walk from its resolved model, the walk counting the call's
    fall (``ModelCheckFall``) or refusal (``ModelRefused``) once. With one (a caller that resolved its model itself,
    ``get_active_model_id(..., call=True)``, which counted the fall or the refusal already): that model (a model profile
    applied) while the check lets it run, else the walk's first; the walk counts nothing more."""
    primary = _resolved_model(model_id, surface) if model_id else resolved_model_id(surface)
    usable = fallback_chain(primary, surface, counted=model_id is None)
    return primary if model_id and primary in usable else usable[0]


def converse_blocks(
    client: Any,
    content: Sequence[Mapping[str, Any]],
    *,
    surface: str,
    system_prompt: str,
    max_tokens: int,
    step_name: str,
    model_id: str | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    call_label: str = 'the Bedrock call',
    never_refused: bool = False,
) -> dict[str, Any]:
    """ONE Converse call whose user turn is ``content`` (image, document or text blocks).

    The model is the ``surface``'s (the admin picker's override applies) unless the
    caller already resolved it and passes ``model_id`` (to record it), the request
    is shaped by ``build_blocks_request`` and sent through ``bedrock_call_with_retry``.
    Unlike ``converse()`` there is no continuation, no empty-answer retry and no
    fallback model: the caller gets Bedrock's raw response and reads its own blocks
    (text).
    ``client`` is the caller's Bedrock runtime client (each caller keeps its own seam).
    ``never_refused``: ingestion's call (email intake's attachment summaries), walked in the data path's order
    (``run_on_data_path``: never refused by the check, only re-ordered and counted), one request a model. Every other
    call is judged by the model check first (``_checked_model``): refused with ``NoModelAvailable`` when no model of
    its walk passes, before any model call.
    """
    messages = [{'role': 'user', 'content': list(content)}]

    def send(model: str) -> dict[str, Any]:
        kwargs = build_blocks_request(model, messages=messages, system_prompt=system_prompt, max_tokens=max_tokens)
        return bedrock_call_with_retry(
            lambda: client.converse(**kwargs),
            max_retries=max_retries, step_name=step_name, call_label=call_label,
        )

    if never_refused:
        return run_on_data_path(surface, send, primary=model_id)[1]
    return send(_checked_model(model_id, surface))


def run_on_data_path[Result](surface: str, attempt: Callable[[str], Result], *, primary: str | None = None,
                             unavailable: Callable[[BaseException], bool] = is_model_unavailable,
                             reason: Callable[[BaseException], str] = bedrock_error_code) -> tuple[str, Result]:
    """``attempt(model)`` walked in the data path's order: the data path is never refused by the check, only
    re-ordered and counted (shared/model_config.py ``data_path_chain``: the models the check passes, in its order, then
    every other model of the capacity chain; a refusal or a fall counted there, once). The models the check fails are
    the walk's tail (shared/model_fallback.py ``run_with_fallback``); one of them serving counts
    ``ModelCheckOverruled``, so one call can record both a fall and an overrule. ``primary``: the model asked for (the
    caller's, a model profile applied), else the surface's resolved one. ``unavailable`` and ``reason``: the walk's
    classifiers (shared/model_fallback.py ``run_with_fallback``: Bedrock's ClientErrors by default), for a caller whose
    model errors are not Bedrock's (the web search read's). Returns (the model that served, its result)."""
    asked = apply_model_profile(primary) if primary else resolved_model_id(surface)
    chain, passing = data_path_chain(asked, surface)
    served, result = run_with_fallback(chain, surface, attempt, tail=tuple(m for m in chain if m not in passing),
                                       unavailable=unavailable, reason=reason)
    if served not in passing:  # (a model the check fails served: its verdict is wrong)
        count_overruled(surface, served)
    return served, result


@dataclass
class _Invoker:
    """One converse()'s Bedrock call settings, so each turn (first call, raised
    budget, continuation) differs only in its kwargs and step-name suffix."""
    client: object
    max_retries: int
    raise_on_throttle: bool
    step_name: str
    tier_state: _TierState

    def __call__(self, kwargs: dict, step_suffix: str = '') -> tuple[str, str]:
        return _invoke_with_retry(
            client=self.client,
            kwargs=kwargs,
            max_retries=self.max_retries,
            raise_on_throttle=self.raise_on_throttle,
            step_name=f"{self.step_name}{step_suffix}",
            tier_state=self.tier_state,
        )


def _retry_with_raised_budget(
    invoke: _Invoker,
    kwargs: dict,
    *,
    raises_done: int,
    start_time: float,
    deadline_seconds: float,
    model_id: str,
) -> tuple[dict, str, str] | None:
    """Re-run the single-turn request with a raised maxTokens after a zero-text answer.

    Adaptive-thinking models can burn the entire maxTokens budget on thinking and
    return zero visible text. Replaying an empty assistant turn is rejected by
    Converse ("text content blocks must be non-empty"), so continuation can't
    help — instead, re-run the original request with a raised ceiling so the
    model has headroom for both thinking and output.

    Returns (raised kwargs, text, stop_reason), or None when the caller should
    stop and keep the empty result (raise cap, no headroom, past the deadline,
    or the model rejected the raised budget).
    """
    step_name = invoke.step_name
    if raises_done >= _MAX_EMPTY_BUDGET_RAISES:
        logger.warning(
            f"[BEDROCK] Step '{step_name}' still produced no visible text after "
            f"{raises_done} maxTokens raise(s); giving up on continuation"
        )
        return None
    current_max = kwargs['inferenceConfig']['maxTokens']
    raised = _raised_empty_budget(current_max)
    if raised is None:
        logger.warning(
            f"[BEDROCK] Step '{step_name}' produced no visible text at "
            f"maxTokens={current_max}, which is already at/above the raise "
            f"ceiling ({_EMPTY_RAISE_CEILING}); no headroom to retry"
        )
        return None
    elapsed = time.time() - start_time
    if _empty_raise_past_deadline(elapsed, deadline_seconds):
        # The retry would ask for double the budget with less time to
        # spend it. Returning the empty result lets the caller fail
        # cleanly; a Lambda timeout mid-retry returns nothing at all.
        logger.warning(
            f"[BEDROCK] Step '{step_name}' produced no visible text but "
            f"{elapsed:.0f}s of the invocation is already spent "
            f"(deadline {deadline_seconds}s); "
            f"skipping the maxTokens raise to avoid a timeout"
        )
        return None
    attempt = raises_done + 1
    raised_kwargs = {**kwargs, 'inferenceConfig': {**kwargs['inferenceConfig'], 'maxTokens': raised}}
    logger.warning(
        f"[BEDROCK] Step '{step_name}' hit maxTokens with no visible text "
        f"(budget likely consumed by thinking); retrying with maxTokens={raised} "
        f"({attempt}/{_MAX_EMPTY_BUDGET_RAISES})"
    )
    try:
        text, stop_reason = invoke(raised_kwargs, f"_raise{attempt}")
    except ClientError as e:
        if e.response.get('Error', {}).get('Code') != 'ValidationException':
            raise
        # The raised budget exceeds the RESOLVED model's own
        # max-output limit. `_EMPTY_RAISE_CEILING` is sized against
        # Opus 5 (128K), but this branch is reachable for any model
        # the picker resolves — and for an arbitrary `model_id=`
        # override or a legacy BEDROCK_MODEL_ID outside the
        # allowlist, so no per-model cap table could cover it.
        #
        # Degrade to the pre-retry outcome instead of propagating:
        # this path exists to recover an empty result, and turning
        # that harmless empty into a crash is strictly worse than
        # the failure it was trying to fix.
        logger.warning(
            f"[BEDROCK] Step '{step_name}' rejected maxTokens={raised} "
            f"(model {model_id} caps output below the raise ceiling): {e}; "
            f"returning the empty result instead of raising"
        )
        return None
    return raised_kwargs, text, stop_reason


class ConverseOptions(TypedDict, total=False):
    """Every keyword option of :func:`converse_detailed` (its signature holds the defaults) but
    ``never_refused``, so :func:`converse` takes the same options, fully typed, without restating
    them. ``never_refused`` stays a keyword :func:`converse` names and hands on itself, so the
    model check's gate sees every way onto the data path (shared/test/test_model_check_data_path_callers.py)."""

    system_prompt: str
    max_tokens: int
    temperature: float | None
    thinking_budget: int
    model_id: str | None
    surface: str
    max_retries: int
    raise_on_throttle: bool
    step_name: str
    max_continuations: int
    empty_raise_deadline_seconds: float
    service_tier: str | None
    cache_prefix: str

def converse(prompt: str, *, never_refused: bool = False, **options: Unpack[ConverseOptions]) -> str:
    """Text completion — the text of :func:`converse_detailed` (same arguments).

    Use ``converse_detailed`` when the caller must record which Bedrock service
    tier actually served the request (e.g. the memory extractor on Flex).
    """
    return converse_detailed(prompt=prompt, never_refused=never_refused, **options).text


def converse_detailed(
    prompt: str,
    system_prompt: str = "",
    max_tokens: int = 2048,
    temperature: float | None = DEFAULT_TEMPERATURE,
    thinking_budget: int = 0,
    model_id: str | None = None,
    surface: str = DEFAULT_SURFACE,
    max_retries: int = DEFAULT_MAX_RETRIES,
    raise_on_throttle: bool = True,
    step_name: str = "unknown",
    max_continuations: int = DEFAULT_MAX_CONTINUATIONS,
    empty_raise_deadline_seconds: float = _EMPTY_RAISE_DEADLINE_SECONDS,
    service_tier: str | None = None,
    cache_prefix: str = '',
    *,
    never_refused: bool = False,
) -> ConverseResult:
    """
    Simple text completion using Bedrock Converse API with retry support.

    Args:
        prompt: User message/prompt
        system_prompt: Optional system prompt
        max_tokens: Maximum tokens in response (default: 2048)
        temperature: Model temperature (default: 0.1). Pass None to omit it
            entirely — required for models like Opus 5 that reject/deprecate
            the `temperature` inference parameter.
        thinking_budget: If > 0, enables extended thinking with this token budget
        model_id: Explicit model ID override. When None, the model is resolved
            from the per-surface AI-model picker via ``surface``.
        surface: AI surface whose configured model to use when ``model_id`` is
            None (e.g. "chat", "documents", "prototype", "enrichment",
            "utility"). See shared.model_config for the resolution order and
            defaults. With an explicit ``model_id`` it still names the walk
            (the model check's home line and allowed set) and the model asked
            for (``requested_model_id``): pass the surface the model was
            resolved for.
        max_retries: Maximum retry attempts for throttling (default: 5)
        raise_on_throttle: If True, raise BedrockThrottlingError after max retries
        step_name: Name of the current step for logging
        max_continuations: When the model stops at the maxTokens ceiling, resume
            and concatenate up to this many times so long documents aren't
            silently truncated. Set to 0 to disable. Ignored when extended
            thinking is enabled (multi-turn replay of thinking blocks is
            unsupported here).
        empty_raise_deadline_seconds: Stop retrying an all-thinking (zero visible
            text) response once this much of the invocation is spent. The default
            suits the 15-minute job Lambdas; pass a smaller value on a
            short-timeout function, ideally derived from that handler's own
            `context.get_remaining_time_in_millis()`.
        service_tier: Bedrock service tier to request: 'flex', 'default', or
            None for the surface default (``SURFACE_SERVICE_TIERS``; most
            surfaces send no tier at all, which is Bedrock's Standard). Flex
            goes on the wire only for a model with ``supports_flex`` (see
            shared.model_config); any other model is sent 'default'. When
            Flex is refused with a ValidationException naming the tier, the call
            is re-sent ONCE on 'default' (one WARNING log, no ERROR), a
            ``FlexFallback`` metric (dimension Surface) is emitted, and the
            result says so.
        cache_prefix: (8.00.00) the large part of the user prompt the next calls repeat byte for byte, sent before
            ``prompt`` with a cache point after it (:func:`user_content`); the model reads ``cache_prefix + prompt``.
            Only for a prefix that a later call IS expected to repeat within 5 minutes (the next persona of a panel,
            the next writing step of one document): a cache write costs about 1.25x the input and pays back only
            when read.
        never_refused: the data path's walk (``run_on_data_path``): the check orders it and never cuts it, the
            models it passes first, then the rest of the capacity chain, so Bedrock is the judge; a refusal (none
            passes) or a fall is counted once, by the ordering walk, and a call a model the check fails serves is
            counted ``ModelCheckOverruled``: one call can record both a fall and an overrule. Keyword only; only
            ingestion passes it (pinned: shared/test/test_model_check_data_path_callers.py).

    Returns:
        ConverseResult — the text (concatenated across any continuations) plus
        the requested/resolved tier, whether Flex fell back, the model that
        actually answered (``model_id``) and the one that was asked for
        (``requested_model_id``; they differ after a capacity fallback, or when the model check moved the surface's
        model).

    Model fallback: when the requested model cannot serve right now (granted
    but throttled to zero after the retry budget, unavailable, not enabled —
    see shared.model_fallback.is_model_unavailable), the WHOLE request is re-run
    on the next model of ``fallback_chain`` and that model is skipped in this
    container for a few minutes. Input errors never fall back.

    Raises:
        BedrockThrottlingError: If throttled after max retries on every model
            of the chain and raise_on_throttle=True (the first model's error)
        ClientError: For non-retryable AWS errors
        NoModelAvailable: When the model check passes none of the chain's models
            (shared/model_pick.py, a 503; raised before any model call)
    """
    primary = _resolved_model(model_id, surface)
    # The model asked for, explicit or resolved: the surface's resolved one when the model check moved it to
    # ``primary`` (so ``model_fallback`` says so), and the walk from it the one the AI models page shows. (It reads the
    # settings' cache again: at the cache's turn the two reads may see different rows, and the walk follows the second.)
    requested = requested_model_id(surface, primary)
    requested_tier = _validated_tier(service_tier, surface)
    start_time = time.time()

    def attempt(used_model: str) -> ConverseResult:
        return _converse_on_model(
            used_model,
            prompt=prompt, system_prompt=system_prompt, max_tokens=max_tokens,
            temperature=temperature, thinking_budget=thinking_budget, surface=surface,
            max_retries=max_retries, raise_on_throttle=raise_on_throttle,
            step_name=step_name, max_continuations=max_continuations,
            empty_raise_deadline_seconds=empty_raise_deadline_seconds,
            requested_tier=requested_tier, start_time=start_time, cache_prefix=cache_prefix,
        )

    if never_refused:
        _, result = run_on_data_path(surface, attempt, primary=requested)
    else:
        _, result = run_with_fallback(fallback_chain(requested, surface), surface, attempt)
    result.requested_model_id = requested
    return result


def _converse_on_model(
    used_model: str,
    *,
    prompt: str,
    system_prompt: str,
    max_tokens: int,
    temperature: float | None,
    thinking_budget: int,
    surface: str,
    max_retries: int,
    raise_on_throttle: bool,
    step_name: str,
    max_continuations: int,
    empty_raise_deadline_seconds: float,
    requested_tier: str | None,
    start_time: float,
    cache_prefix: str = '',
) -> ConverseResult:
    """converse_detailed() on ONE model: request build, continuations, raises.

    ``start_time`` is the start of the whole converse_detailed() call, so the
    empty-budget deadline counts time already spent on a model that fell back.
    """
    tier_state = _TierState(
        surface=surface, sending=_wire_tier(requested_tier, used_model), requested=requested_tier,
    )
    logger.info(f"[BEDROCK] Starting converse call for step '{step_name}' with model {used_model} (surface={surface}, service_tier={requested_tier}, model_profile={active_profile() or 'none'})")
    logger.info(f"[BEDROCK] Requested params: max_tokens={max_tokens}, temperature={temperature}, thinking_budget={thinking_budget}")
    logger.info(f"[BEDROCK] Prompt length: {len(prompt)} chars, system_prompt length: {len(system_prompt)} chars")
    if cache_prefix:
        logger.info(f"[BEDROCK] Cached prompt prefix: {len(cache_prefix)} chars")

    try:
        client = get_bedrock_client()
        logger.info("[BEDROCK] Got Bedrock client successfully")
    except Exception:
        logger.exception("[BEDROCK] Failed to get Bedrock client")
        raise

    kwargs, explicit_thinking = _build_request(
        prompt=prompt, system_prompt=system_prompt, max_tokens=max_tokens,
        temperature=temperature, thinking_budget=thinking_budget, model_id=used_model, cache_prefix=cache_prefix,
    )
    logger.info(f"[BEDROCK] Invoking Bedrock converse API for step '{step_name}'...")

    # Continuation is incompatible with EXPLICIT extended thinking: resuming a
    # truncated turn requires replaying the assistant message, and thinking
    # blocks have signing/ordering rules we don't handle here. Models where we
    # skip the explicit budget (always-on adaptive thinking) can still continue.
    # (max_continuations <= 0 needs no check: the loop's own bound stops it.)
    allow_continuation = not explicit_thinking

    invoke = _Invoker(
        client=client, max_retries=max_retries, raise_on_throttle=raise_on_throttle,
        step_name=step_name, tier_state=tier_state,
    )
    try:
        result, stop_reason = invoke(kwargs)
        chunks = [result]

        # Auto-continue while the model is hitting the maxTokens ceiling. Each
        # turn appends the prior (truncated) assistant text plus a resume nudge,
        # so the model picks up exactly where it stopped. Without this, a long
        # PRD/PR-FAQ is saved half-written (the document-cutoff bug).
        continuations = 0
        empty_budget_raises = 0
        while allow_continuation and stop_reason == 'max_tokens' and continuations < max_continuations:
            if not result:
                retried = _retry_with_raised_budget(
                    invoke, kwargs,
                    raises_done=empty_budget_raises,
                    start_time=start_time,
                    deadline_seconds=empty_raise_deadline_seconds,
                    model_id=used_model,
                )
                if retried is None:
                    break
                empty_budget_raises += 1
                kwargs, result, stop_reason = retried
                chunks = [result]
                continue
            # (7.66.00) The model's window: the prompt, the answer
            # so far and the next turn's maxTokens must fit, else the answer so far is kept, truncated, rather than sent
            # past the window (a 400 that loses it all).
            sent_chars = len(system_prompt) + len(cache_prefix) + len(prompt) + len(result) + len(_CONTINUE_PROMPT)
            next_turn = int(kwargs['inferenceConfig']['maxTokens'])
            if sent_chars // CHARS_PER_TOKEN + next_turn > context_window_tokens(used_model):
                logger.warning(f"[BEDROCK] Step '{step_name}' stops continuing: the next turn would not fit "
                               f"{used_model}'s context window ({len(result)} chars kept, truncated)")
                break
            continuations += 1
            # INFO, not WARNING: continuing is the designed path for long chain steps (per-call
            # ceilings stay modest so each call is fast; see DEFAULT_MAX_CONTINUATIONS). Still
            # being truncated once the continuations run out is what warns, below.
            logger.info(
                f"[BEDROCK] Step '{step_name}' hit maxTokens — auto-continuing "
                f"({continuations}/{max_continuations}), {len(result)} chars so far"
            )
            cont_kwargs = {**kwargs, 'messages': continuation_messages(prompt, chunks, used_model, cache_prefix)}
            chunk, stop_reason = invoke(cont_kwargs, f"_cont{continuations}")
            if not chunk:
                logger.warning(f"[BEDROCK] Step '{step_name}' continuation returned no text; stopping")
                break
            chunks.append(chunk)
            result += chunk

        if stop_reason == 'max_tokens':
            logger.warning(
                f"[BEDROCK] Step '{step_name}' still truncated after {continuations} "
                f"continuation(s); output may be incomplete ({len(result)} chars)"
            )

        elapsed = time.time() - start_time
        logger.info(f"[BEDROCK] Step '{step_name}' completed in {elapsed:.2f}s, response length: {len(result)} chars")
        return ConverseResult(
            text=result,
            requested_tier=tier_state.requested,
            resolved_tier=tier_state.resolved,
            flex_fallback=tier_state.fell_back,
            model_id=used_model,
            stop_reason=stop_reason,
            input_tokens=tier_state.input_tokens,
            output_tokens=tier_state.output_tokens,
        )
    except WorkspaceTokenCapReached:
        raise  # an expected refusal, logged once by shared/workspace_token_cap.py, never an ERROR line
    except Exception as e:
        elapsed = time.time() - start_time
        logger.exception(f"[BEDROCK] Step '{step_name}' FAILED after {elapsed:.2f}s: {type(e).__name__}: {e}")
        raise


def _on_client_error(
    error: ClientError,
    *,
    attempt: int,
    max_retries: int,
    raise_on_throttle: bool,
    step_name: str,
    attempt_elapsed: float,
    is_expected_error: Callable[[ClientError], bool],
) -> None:
    """bedrock_call_with_retry's handling of one ClientError attempt.

    Returns normally when the loop should move on (a throttle with attempts
    left, after its backoff sleep; or throttling exhausted with
    raise_on_throttle=False); raises otherwise. An error the caller declared
    expected is re-raised first, unretried and with no ERROR log.
    """
    if is_expected_error(error):
        raise error
    error_code = error.response.get('Error', {}).get('Code', '')
    error_message = error.response.get('Error', {}).get('Message', str(error))

    logger.exception(f"[BEDROCK] ClientError for step '{step_name}' after {attempt_elapsed:.2f}s: {error_code} - {error_message}")  # noqa: LOG004 — only called from an except handler, which supplies the traceback

    if error_code not in RETRYABLE_ERROR_CODES:
        logger.exception(f"[BEDROCK] Non-retryable error for step '{step_name}': {error_code} - {error_message}")  # noqa: LOG004 — only called from an except handler, which supplies the traceback
        raise error
    if attempt < max_retries - 1:
        delay = _calculate_backoff(attempt)
        logger.warning(
            f"[BEDROCK] Retryable error {error_code} for step '{step_name}' "
            f"(attempt {attempt + 1}/{max_retries}), retrying in {delay:.2f}s"
        )
        time.sleep(delay)
        return
    logger.exception(f"[BEDROCK] Step '{step_name}' throttled after {max_retries} attempts")  # noqa: LOG004 — only called from an except handler, which supplies the traceback
    if raise_on_throttle:
        raise BedrockThrottlingError(
            f"Bedrock throttled after {max_retries} retries for step '{step_name}'"
        ) from error


def _no_expected_error(_error: ClientError) -> bool:
    """Default for ``is_expected_error``: every ClientError is the retry loop's."""
    return False


class RetryLabels(TypedDict, total=False):
    """The options of :func:`bedrock_call_with_retry` that do not change its result type (its
    implementation holds the defaults), so its two overloads differ only in what does."""

    step_name: str
    call_label: str
    is_expected_error: Callable[[ClientError], bool]


# The result type is whatever the wrapped Bedrock call returns, so the helper
# does not flatten it to `object`: callers read the response directly
# (`.get('output')`, `['body'].read()`). The overloads encode the total contract
# below — with raise_on_throttle=True (the default) None is impossible, so the
# type says so and callers carry no dead None guards.
@overload  # pragma: no mutate  typing-only stub: the runtime always calls the implementation below
def bedrock_call_with_retry[CallResult](
    call: Callable[[], CallResult], max_retries: int = ..., raise_on_throttle: Literal[True] = ...,
    **labels: Unpack[RetryLabels],
) -> CallResult: ...


@overload  # pragma: no mutate  typing-only stub: the runtime always calls the implementation below
def bedrock_call_with_retry[CallResult](
    call: Callable[[], CallResult], max_retries: int = ..., *, raise_on_throttle: bool,
    **labels: Unpack[RetryLabels],
) -> CallResult | None: ...


def bedrock_call_with_retry[CallResult](
    call: Callable[[], CallResult],
    max_retries: int = DEFAULT_MAX_RETRIES,
    raise_on_throttle: bool = True,
    step_name: str = "unknown",
    call_label: str = "the Bedrock call",
    is_expected_error: Callable[[ClientError], bool] = _no_expected_error,
) -> CallResult | None:
    """Run *call*, retrying only the failures a second attempt can actually fix.

    THE POLICY LIVES HERE because botocore cannot express it: **retry a throttle,
    never retry a read timeout.** A 429 costs a round trip and no generation, so
    retrying it with backoff is nearly free. A read timeout means the generation
    itself outran the client's patience, and an identical request cannot go faster
    with less time left — see BEDROCK_READ_TIMEOUT_SECONDS in shared/aws.py, whose
    retry budget is 1 for exactly this reason. botocore's own retries could not
    tell those two apart, and retried both.

    Exposed (not underscore-private) for the calls outside `converse()`:
    `converse_blocks` (image, document and tool-use turns), manual-import
    classification (an Anthropic-native InvokeModel body) and the other raw
    callers. They previously leaned on botocore's attempts, which is not a
    policy anyone chose — dropping those to 1 would otherwise have left them
    surfacing the first 429 with no backoff anywhere.

    Args:
        call: Zero-argument callable performing ONE Bedrock request. Called again
            per retry, so it must be safe to re-run (build the request outside).
        max_retries: Maximum attempts, including the first. Every caller passes a
            literal or takes the default — nothing derives it from configuration or
            the environment (the research prompt templates carry `max_tokens`, not
            this), so the 0 case below is a programming error rather than something
            a settings row can produce.
        raise_on_throttle: If True, raise BedrockThrottlingError once throttling
            has exhausted the attempts. If False, return None instead.
        step_name: Name of the current step, for logging.
        call_label: What is being called, for logging.
        is_expected_error: Optional predicate naming a ClientError the CALLER
            handles itself (today: a Flex service-tier refusal, which converse()
            re-sends on the default tier). A match is re-raised at once, unretried
            and WITHOUT the ERROR logs below — the caller logs it at the level it
            deserves. An ERROR line for a refusal that is planned for and
            recovered from reads as an outage and buries the real ones.

    Returns:
        Whatever *call* returns. **None ONLY when raise_on_throttle=False** — with
        the default this either returns a result or raises, so callers do not need
        to guard against None. That is a total contract on purpose: three call
        sites each inventing their own None check is how one of them ends up
        without it, and the failure there is a TypeError on the next line instead
        of a diagnosis.

    Raises:
        BedrockThrottlingError: If throttling exhausted the attempts and
            raise_on_throttle=True — including the degenerate max_retries=0, where
            no attempt was made at all. A caller error must fail loudly rather
            than return an empty result that reads like a Bedrock answer.
        ReadTimeoutError: Immediately, on the first read timeout, unretried
        ClientError: For non-retryable AWS errors
    """
    for attempt in range(max_retries):
        logger.info(f"[BEDROCK] Attempt {attempt + 1}/{max_retries} for step '{step_name}'")
        attempt_start = time.time()

        try:
            logger.info(f"[BEDROCK] Calling {call_label} for step '{step_name}'...")
            result = call()
        except ClientError as e:
            _on_client_error(
                e,
                attempt=attempt,
                max_retries=max_retries,
                raise_on_throttle=raise_on_throttle,
                step_name=step_name,
                attempt_elapsed=time.time() - attempt_start,
                is_expected_error=is_expected_error,
            )

        except ReadTimeoutError:
            # NOT retried, deliberately — and this branch is what keeps the
            # one-attempt budget in shared/aws.py from being undone here.
            #
            # `converse` is non-streaming, so a read timeout means the generation
            # needed longer than the client was willing to wait. The identical
            # request will not run faster on a second try, and each retry
            # re-submits the prompt and re-pays for a full abandoned generation
            # while spending time this invocation no longer has. Retrying would
            # simply move the old 3 x 300 = 900 collision up one layer and make it
            # 5 x 840, i.e. the same bug with a bigger multiplier.
            #
            # Raised rather than swallowed so the caller's own failure path runs
            # (shared/jobs.py records the job `failed`), and logged HERE because
            # the read timeout is the one attempt outcome the application would
            # otherwise never name — it is not a ClientError and carries no error
            # code to triage from.
            attempt_elapsed = time.time() - attempt_start
            logger.exception(
                f"[BEDROCK] Read timeout for step '{step_name}' after "
                f"{attempt_elapsed:.2f}s — not retried: a non-streaming generation "
                f"that exceeded the read budget will exceed it again. Reduce "
                f"max_tokens for this step or split it."
            )
            raise

        except WorkspaceTokenCapReached:
            # The workspace's day is used up (shared/workspace_token_cap.py): no model was called, and every retry
            # would be refused the same way, so it goes to the caller at once (a 429 workspace_token_cap).
            raise

        except Exception as e:
            attempt_elapsed = time.time() - attempt_start
            logger.exception(f"[BEDROCK] Unexpected error for step '{step_name}' after {attempt_elapsed:.2f}s: {type(e).__name__}: {e}")

            if attempt < max_retries - 1:
                delay = _calculate_backoff(attempt)
                logger.warning(
                    f"[BEDROCK] Retrying step '{step_name}' in {delay:.2f}s "
                    f"(attempt {attempt + 1}/{max_retries})"
                )
                time.sleep(delay)
            else:
                logger.exception(f"[BEDROCK] Step '{step_name}' failed after {max_retries} attempts: {e}")
                raise

        else:
            attempt_elapsed = time.time() - attempt_start
            logger.info(f"[BEDROCK] Response received for step '{step_name}' in {attempt_elapsed:.2f}s")

            if attempt > 0:
                logger.info(f"[BEDROCK] Bedrock succeeded after {attempt + 1} attempts for step '{step_name}'")

            return result

    # Reached when the attempts ran out without a result: throttling with
    # raise_on_throttle=False, or the degenerate max_retries=0 where the loop never
    # ran. With raise_on_throttle=True it is ONLY the latter: exhausted throttling
    # and a last-attempt failure both raise inside the loop.
    logger.error(f"[BEDROCK] Step '{step_name}' exhausted all retries without success")
    if raise_on_throttle:
        # Returning None here would hand a caller who cannot expect it (see the
        # contract above) something that reads like an empty Bedrock answer.
        raise BedrockThrottlingError(
            f"Bedrock failed after {max_retries} retries for step '{step_name}' (no attempt was made)"
        )
    return None


def _converse_with_retry(
    client,
    kwargs: dict,
    *,
    max_retries: int,
    raise_on_throttle: bool,
    step_name: str,
    is_expected_error: Callable[[ClientError], bool],
) -> dict:
    """
    Invoke Bedrock converse with exponential backoff retry, returning the raw response.

    The retry POLICY is bedrock_call_with_retry's; this adds the response logging
    that only a Converse reply has, and keeps the `{}` empty return the callers
    below are written against.

    Args:
        client: Bedrock runtime client
        kwargs: Arguments for client.converse()
        max_retries: Maximum retry attempts
        raise_on_throttle: If True, raise BedrockThrottlingError after max retries
        step_name: Name of the current step for logging
        is_expected_error: Passed through to bedrock_call_with_retry (a
            ClientError the caller handles, re-raised without ERROR logs).

    Returns:
        Raw Bedrock converse response dict, or {} when retries were exhausted
        with raise_on_throttle=False.

    Raises:
        BedrockThrottlingError: If throttled after max retries and raise_on_throttle=True
        ClientError: For non-retryable AWS errors
    """
    response = bedrock_call_with_retry(
        lambda: client.converse(**kwargs),
        max_retries=max_retries,
        raise_on_throttle=raise_on_throttle,
        step_name=step_name,
        call_label='client.converse()',
        is_expected_error=is_expected_error,
    )
    if not isinstance(response, dict):
        return {}

    usage = response.get('usage', {})
    stop_reason = response.get('stopReason', 'unknown')
    input_tokens = usage.get('inputTokens', 0)
    output_tokens = usage.get('outputTokens', 0)
    logger.info(
        f"[BEDROCK] Usage: input_tokens={input_tokens}, output_tokens={output_tokens}, "
        f"cache_read_tokens={usage.get('cacheReadInputTokens', 0)}, "
        f"cache_write_tokens={usage.get('cacheWriteInputTokens', 0)}, "
        f"stop_reason={stop_reason}"
    )
    return response


def _invoke_with_retry(
    client,
    kwargs: dict,
    *,
    max_retries: int,
    raise_on_throttle: bool,
    step_name: str,
    tier_state: _TierState,
) -> tuple[str, str]:
    """
    Invoke Bedrock converse with exponential backoff retry, returning extracted
    text and the stop reason.

    Takes the same arguments as `_converse_with_retry` and raises the same
    errors; see there. The request carries ``tier_state``'s service tier, a
    Flex refusal is retried ONCE on the default tier (one WARNING log, no ERROR;
    recorded on the state, metric emitted), and the tier Bedrock reports is
    recorded.

    Returns:
        (text, stop_reason). stop_reason is the raw Bedrock value
        (e.g. 'end_turn', 'max_tokens') or '' when no response was returned.
    """
    def _call(tiered_kwargs: dict) -> dict:
        return _converse_with_retry(
            client=client,
            kwargs=tiered_kwargs,
            max_retries=max_retries,
            raise_on_throttle=raise_on_throttle,
            step_name=step_name,
            # A Flex refusal is planned for: fall_back() logs it ONCE at
            # WARNING, so the generic retry loop must not log it at ERROR.
            is_expected_error=lambda error: _is_tier_refusal(error, tier_state),
        )

    try:
        response = _call(tier_state.apply(kwargs))
    except ClientError as e:
        if not _is_tier_refusal(e, tier_state):
            raise
        tier_state.fall_back(e)
        response = _call(tier_state.apply(kwargs))
    tier_state.record_response(response)
    if not response:
        return "", ""
    content = response.get('output', {}).get('message', {}).get('content', [])
    result = _extract_text(content)
    stop_reason = response.get('stopReason', '')
    logger.info(f"[BEDROCK] Extracted {len(result)} chars from response for step '{step_name}' (stop_reason={stop_reason})")
    return result, stop_reason


def _calculate_backoff(attempt: int) -> float:
    """Calculate exponential backoff delay with full-second jitter.

    The jitter comes from the OS CSPRNG (``secrets.SystemRandom``): it needs no
    reproducibility, and using one generator kind everywhere keeps the module
    free of the non-cryptographic ``random`` functions.
    """
    return min(
        DEFAULT_BASE_DELAY * (2 ** attempt) + _JITTER_RNG.uniform(0, 1),
        DEFAULT_MAX_DELAY,
    )


class ChainStepRequest(NamedTuple):
    """What one chain step sends (8.00.00): the cached prefix, the system prompt and the prompt after the prefix."""
    cache_prefix: str
    system_prompt: str
    prompt: str


def chain_step_request(step: Mapping[str, Any], previous: str) -> ChainStepRequest:
    """One chain step's request (8.00.00), ``{previous}`` filled in.

    A step that names a ``cache_prefix`` (the documents several writing steps of one document read, the same bytes;
    shared/document_writer_brief.py names one only when two steps or more share it) sends it first, with a cache
    point after it. A cached prefix is read only when everything before it is the same bytes, and the system prompt
    comes before the messages, so a prefix long enough to cache (``MIN_CACHE_PREFIX_CHARS``) takes the step's own
    system prompt after it, in the same words, ahead of the step's prompt: the next steps read the shared documents
    from the cache (live, DEMO-3: each writing step wrote the same ~2,000 tokens behind its own system prompt and none
    read them). A step that names none sends its prompt whole, with no point of its own: it is one call (live, 12 of
    12 ``customer_thinking`` calls, one per document, each wrote ~73,000 tokens and none was read); its continuations
    are cached from the second on (``continuation_messages``)."""
    user = str(step.get('user') or '').replace('{previous}', previous)
    system = str(step.get('system') or '')
    prefix = step.get('cache_prefix')
    if not isinstance(prefix, str) or not prefix:
        return ChainStepRequest('', system, user)
    if len(prefix) < MIN_CACHE_PREFIX_CHARS or not system:
        return ChainStepRequest(prefix, system, user)
    return ChainStepRequest(prefix, '', f'{system}\n\n{user}')


def converse_chain_detailed(
    steps: list[dict],
    progress_callback: Callable[[int, str], None] | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    surface: str = DEFAULT_SURFACE,
) -> list[ConverseResult]:
    """
    Execute a chain of LLM calls, each building on the previous.

    Each step can have:
        - system: System prompt
        - user: User message (use {previous} to inject previous result)
        - max_tokens: Max output tokens (default 4096)
        - thinking_budget: Extended thinking budget (default 0 = disabled)
        - step_name: Optional name for progress reporting
        - surface: Optional per-step AI surface override (defaults to the
          chain-level `surface`)

    Args:
        steps: List of step configurations
        progress_callback: Optional callback(progress: int, step: str) to report progress
        max_retries: Maximum retry attempts for throttling (default: 5)
        surface: AI surface whose configured model the steps resolve to when
            they don't set their own model (default: the neutral fallback).

    Returns:
        One ConverseResult per step, in step order — each carrying the model
        that step actually ran on (``model_id``), so provenance can name the
        step's own model rather than re-resolve the picker after the chain.
    """
    results: list[ConverseResult] = []
    context = ""
    total_steps = len(steps)

    logger.info(f"[CHAIN] Starting LLM chain with {total_steps} steps")
    chain_start = time.time()

    for i, step in enumerate(steps, 1):
        step_name = step.get('step_name', f'llm_step_{i}')
        logger.info(f"[CHAIN] ========== STEP {i}/{total_steps}: {step_name} ==========")

        # Report progress (distribute 15-75% across LLM steps)
        if progress_callback:
            progress = 15 + int((i - 1) / total_steps * 60)
            logger.info(f"[CHAIN] Reporting progress: {progress}% for step '{step_name}'")
            try:
                progress_callback(progress, step_name)
                logger.info(f"[CHAIN] Progress callback succeeded for step '{step_name}'")
            except Exception:
                # A progress write must never fail the chain (it continues
                # below); the traceback keeps a broken callback diagnosable.
                logger.exception(f"[CHAIN] Progress callback failed for step '{step_name}' (non-fatal)")

        cache_prefix, system, user = chain_step_request(step, context)
        thinking_budget = step.get('thinking_budget', 0)
        max_tokens = step.get('max_tokens', 4096)

        logger.info(f"[CHAIN] Step '{step_name}' config: max_tokens={max_tokens}, thinking_budget={thinking_budget}")
        logger.info(f"[CHAIN] Step '{step_name}' system_prompt length: {len(system)} chars")
        logger.info(f"[CHAIN] Step '{step_name}' user_prompt length: {len(cache_prefix) + len(user)} chars")

        step_start = time.time()
        try:
            result = converse_detailed(
                prompt=user,
                system_prompt=system,
                max_tokens=max_tokens,
                thinking_budget=thinking_budget,
                surface=step.get('surface', surface),
                max_retries=max_retries,
                step_name=step_name,
                cache_prefix=cache_prefix,
            )
            step_elapsed = time.time() - step_start
            logger.info(
                f"[CHAIN] Step '{step_name}' completed in {step_elapsed:.2f}s on {result.model_id}"
                f"{f' (fallback from {result.requested_model_id})' if result.model_fallback else ''}, "
                f"output length: {len(result.text)} chars"
            )
            results.append(result)
            context = result.text
        except Exception as e:
            step_elapsed = time.time() - step_start
            logger.exception(f"[CHAIN] Step '{step_name}' FAILED after {step_elapsed:.2f}s: {type(e).__name__}: {e}")
            raise

    chain_elapsed = time.time() - chain_start
    logger.info(f"[CHAIN] LLM chain completed: {total_steps} steps in {chain_elapsed:.2f}s")
    return results


def _texts_of[**ChainParams](
    chain: Callable[ChainParams, list[ConverseResult]],
) -> Callable[ChainParams, list[str]]:
    """*chain* with the same parameters, answering each step's text only."""
    def texts(*args: ChainParams.args, **kwargs: ChainParams.kwargs) -> list[str]:
        return [result.text for result in chain(*args, **kwargs)]

    return texts


# Execute a chain of LLM calls, returning each step's text: converse_chain_detailed
# (same parameters, same logging/progress/context behaviour) for the callers that
# need only the texts. Derived rather than re-declared so the signature lives once.
converse_chain = _texts_of(converse_chain_detailed)


def _extract_text(content_blocks: list) -> str:
    """Extract text from Converse API content blocks."""
    return ''.join(block['text'] for block in content_blocks if 'text' in block)




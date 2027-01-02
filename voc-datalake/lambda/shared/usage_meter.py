"""One ``bedrock_usage`` log line per successful Converse or InvokeModel call, and the workspace it is counted to.

docs/multi-workspace.md, "Cost per workspace" (decision 9, slice A). shared/model_config.py ``scope_bedrock_client``
registers ``log_usage`` as a botocore ``after-call`` hook on the ``bedrock-runtime`` clients it scopes (shared/aws.py
``get_bedrock_client`` and the capacity probe's, shared/model_capacity.py), and its ``provide-client-params`` hook
calls ``remember_request`` with the model id and the tier as sent. The line has numbers and ids only
(``USAGE_FIELDS``), never a prompt, a response or anything a person typed:

    workspace_id         the workspace the call is counted to, ``DEPLOYMENT`` or ``UNATTRIBUTED``
    model_id             the model id as sent (after the inference scope: ``eu.…`` in an EU deployment)
    operation            Converse or InvokeModel
    service_tier         the tier Bedrock answered with, else the one asked for, else ``default``
    input_tokens, output_tokens, cache_read_tokens, cache_write_tokens

Converse reads the response's ``usage``; InvokeModel the ``x-amzn-bedrock-*-token-count`` headers. A response that
cannot be read logs ``bedrock_usage_unreadable`` with the operation and the reason; logging never raises into the
caller. Not metered here: ConverseStream (a Python stream logs its own usage with ``log_stream_usage``: the product
extract's, shared/product_extract_model.py; the model test's one-call tools probe is not logged; the streaming assistant is the TypeScript stream
Lambda, which writes the same line itself since 7.82.00: lambda/stream/src/lib/usage-meter.ts, held equal to
``USAGE_FIELDS`` by its test); a voice session's stream is logged by ``log_stream_usage`` from the relay's meter.

Since 8.00.00 two more kinds of call write the same line, so the daily rollup counts them to their workspace too:

- an image (``log_image_usage``, from shared/avatar.py and shared/image_model_status.py once Bedrock answered with
  one): ``operation`` InvokeModel and no token, so its line counts the call (one image each), priced per image
  (shared/model_prices.py ``image_prices``);
- a Comprehend or Translate call (``meter_service_client`` on the clients of the processor, the category reprocess
  and shared/pii_redaction.py): ``model_id`` ``aws.comprehend`` or ``aws.translate``, ``operation`` the API's, and
  ``input_tokens`` what the service bills the call by (``billed_quantity``): Translate the characters sent;
  Comprehend its units, 100 characters each with 3 at least per text (a batch's texts each counted so); priced per
  unit (shared/model_prices.py ``service_prices``).

ATTRIBUTION. The call's workspace is this context's ``attribute`` value, set only where a workspace resolves:
shared/workspace.py ``resolve_workspace``, shared/ws_repo.py ``message_scope`` and ``event_scope`` (a job's or a run's
event, 8.00.00) and shared/request_workspace.py ``request_workspace``, and for one ``with`` block (``attributed``) jobs/retention/workspaces.py ``inside``, each step a
deployment-wide erasure or retention run takes inside one workspace (7.84.00), and a design worker's event
(shared/design_references.py ``attributed_event_scope``, the settings worker's refresh and voc-design-capture's
capture; design_capture/logo_job.py ``run_logo_render`` from its parsed request; 7.322.00). Since 8.00.00 (G8) also
each scope's pass of a scheduled fan-out, for that pass only (``attributed``, None the deployment's): the memory
scanner's and memory retention's, the brief dispatch's, the agent heartbeat's (and its registry walk), the trial
expiry's and the plugin tick's start of each workspace's run; and the entry points that find their workspace from a
stored row: a global MCP credential's own (api/mcp_global_handler.py ``_attributed_to_token``), a public form's
lookup row, a room vote's and a review link's routing row, an accepted webhook delivery's. shared/test/
test_usage_meter.py pins those call sites. ``reset`` runs at each invocation
(shared/invocation_cost.py ``measure_invocation_cost``), so a warm container never carries the last request's
workspace into the next one, and shared/concurrency.py runs each task in a copy of its caller's context. A raw thread
pool's tasks never attribute (pinned by the test above), so their calls stay ``UNATTRIBUTED``, never a wrong
workspace.

LOG LINES. The same attribution tags every line of the shared logger, ``workspace_id`` (a filter installed here:
shared/system_log_scope.py ``tag_record``), so Administration → System → Logs can tell the deployment's lines from a
workspace's (TENETS.md D8). The ``reset`` at each invocation's start comes before the handler's first line, and
another after its last (shared/invocation_cost.py).
"""
from __future__ import annotations

import contextlib
import logging
from collections.abc import Generator, Mapping, MutableMapping
from contextvars import ContextVar
from typing import Any, Final

from shared.logging import logger
from shared.system_log_scope import tag_record
from shared.workspace_ids import is_workspace_id

#: A call made on the deployment's own behalf (a request or message that names no workspace).
DEPLOYMENT: Final = 'DEPLOYMENT'
#: A call no handler attributed (the default until each area's handler calls ``attribute``).
UNATTRIBUTED: Final = 'UNATTRIBUTED'
USAGE_LINE: Final = 'bedrock_usage'
UNREADABLE_LINE: Final = 'bedrock_usage_unreadable'
#: The line's fields, in order. The product-document extractor's stdlib mirror is pinned to them
#: (product_doc_extractor/test/test_usage_lockstep.py).
USAGE_FIELDS: Final = (
    'workspace_id', 'model_id', 'operation', 'service_tier',
    'input_tokens', 'output_tokens', 'cache_read_tokens', 'cache_write_tokens',
)
DEFAULT_TIER: Final = 'default'

#: Where ``remember_request`` leaves the request's model id and tier in botocore's per-call request context.
_MODEL_KEY: Final = 'voc_usage_model_id'
_TIER_KEY: Final = 'voc_usage_service_tier'
_CONVERSE: Final = 'Converse'
_INVOKE_MODEL: Final = 'InvokeModel'
_METERED: Final = frozenset({_CONVERSE, _INVOKE_MODEL})
#: Converse's ``usage`` keys, by line field.
_USAGE_KEYS: Final = (('input_tokens', 'inputTokens'), ('output_tokens', 'outputTokens'),
                      ('cache_read_tokens', 'cacheReadInputTokens'),
                      ('cache_write_tokens', 'cacheWriteInputTokens'))
#: InvokeModel's token headers, by line field (botocore keeps header names lower-cased and case-insensitive).
_HEADER_KEYS: Final = (('input_tokens', 'x-amzn-bedrock-input-token-count'),
                       ('output_tokens', 'x-amzn-bedrock-output-token-count'),
                       ('cache_read_tokens', 'x-amzn-bedrock-cache-read-input-token-count'),
                       ('cache_write_tokens', 'x-amzn-bedrock-cache-write-input-token-count'))

_attribution: ContextVar[str] = ContextVar(
    'voc_usage_attribution',  # pragma: no mutate  the name only labels the variable in its repr
    default=UNATTRIBUTED,
)


class UnreadableUsage(ValueError):
    """A response whose usage cannot be read (its reason goes on the unreadable line)."""


def reset() -> None:
    """A new invocation: nothing is attributed yet."""
    _attribution.set(UNATTRIBUTED)


class _AttributionTag(logging.Filter):
    """Tags every record of the shared logger with this context's attribution (shared/system_log_scope.py)."""

    def filter(self, record: logging.LogRecord) -> bool:
        tag_record(_attribution.get(), record)
        return True


logger.addFilter(_AttributionTag())


def _attribution_of(workspace: str | None) -> str:
    """``DEPLOYMENT`` for None, the id for a workspace id, UNATTRIBUTED for anything else (never a guessed workspace)."""
    return DEPLOYMENT if workspace is None else workspace if is_workspace_id(workspace) else UNATTRIBUTED


def attribute(workspace: str | None) -> None:
    """Count this context's Bedrock calls to ``workspace``; ``None`` is the deployment (``DEPLOYMENT``).

    ``UNATTRIBUTED``, or any other value that is not a workspace id, counts as UNATTRIBUTED, never as a guessed
    workspace.
    """
    _attribution.set(_attribution_of(workspace))


@contextlib.contextmanager
def attributed(workspace: str | None) -> Generator[None]:
    """Count this context's calls (and tag its lines) to ``workspace`` inside the ``with`` block only, then to what was
    attributed before it, also when the block raises: a deployment-wide job's step inside one workspace
    (jobs/retention/workspaces.py ``inside``, 7.84.00), and each scope's pass of a scheduled fan-out (8.00.00). None
    is the deployment (``DEPLOYMENT``), as for ``attribute``; any other value that is not a workspace id is
    UNATTRIBUTED."""
    token = _attribution.set(_attribution_of(workspace))
    try:
        yield
    finally:
        _attribution.reset(token)


def current_attribution() -> str:
    """The workspace id, DEPLOYMENT or UNATTRIBUTED this context's calls are counted to now."""
    return _attribution.get()


def remember_request(params: Mapping[str, Any], context: object) -> None:
    """From the ``provide-client-params`` hook: the model id and tier as sent, kept in botocore's request context."""
    if not isinstance(context, MutableMapping):
        return
    model_id = params.get('modelId')
    if isinstance(model_id, str):
        context[_MODEL_KEY] = model_id
    tier = params.get('serviceTier')
    tier = tier.get('type') if isinstance(tier, Mapping) else tier
    if isinstance(tier, str):
        context[_TIER_KEY] = tier


def log_usage(http_response: Any = None, parsed: Any = None, model: Any = None, context: Any = None,
              **_kwargs: object) -> None:
    """botocore ``after-call.bedrock-runtime`` hook: the usage line of a successful metered call. Never raises."""
    operation = str(getattr(model, 'name', ''))
    if operation not in _METERED or not _succeeded(http_response):
        return
    try:
        base = _base_fields(operation, context)
        tier = _tier_of(parsed) if operation == _CONVERSE else _mapping(parsed).get('serviceTier')
        _emit(base, tier, _tokens_of(operation, http_response, parsed))
    except Exception as error:  # noqa: BLE001 - counting a call must never fail the call
        _unreadable(operation, error)


def _succeeded(http_response: object) -> bool:
    status = getattr(http_response, 'status_code', None)
    return isinstance(status, int) and 200 <= status < 300


def call_tokens(operation: str, http_response: Any, parsed: Any) -> int:
    """Every token a successful metered call processed (input, output, cache read and cache write, as its line
    counts them), for the optional daily cap per workspace (shared/workspace_token_cap.py); 0 for a call that failed,
    is not metered or whose usage cannot be read. Never raises."""
    if operation not in _METERED or not _succeeded(http_response):
        return 0
    try:
        return sum(_tokens_of(operation, http_response, parsed).values())
    except Exception:  # noqa: BLE001 - counting a call must never fail the call (its line says it is unreadable)
        return 0


def _tokens_of(operation: str, http_response: Any, parsed: Any) -> dict[str, int]:
    """A metered call's token counts by line field: Converse's ``usage``, InvokeModel's headers."""
    if operation == _CONVERSE:
        return _converse_tokens(_mapping(parsed).get('usage'))
    return _header_tokens(getattr(http_response, 'headers', None))


def _mapping(value: object) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise UnreadableUsage('response is not a mapping')
    return value


def _base_fields(operation: str, context: object) -> dict[str, Any]:
    request = context if isinstance(context, Mapping) else {}
    model_id = request.get(_MODEL_KEY)
    if not isinstance(model_id, str) or not model_id:
        raise UnreadableUsage('no model id was recorded for the call')
    requested = request.get(_TIER_KEY)
    return {'workspace_id': current_attribution(), 'model_id': model_id, 'operation': operation,
            'service_tier': requested if isinstance(requested, str) and requested else DEFAULT_TIER}


def _tier_of(parsed: object) -> object:
    tier = _mapping(parsed).get('serviceTier')
    return tier.get('type') if isinstance(tier, Mapping) else None


def _count(value: object) -> int:
    """A token count: a non-negative int (a header's digits included); anything else is unreadable."""
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    raise UnreadableUsage('a token count is not a non-negative integer')


def _converse_tokens(usage: object) -> dict[str, int]:
    """Converse's ``usage``: input and output required, the cache counts 0 when absent."""
    fields = _mapping(usage)
    if 'inputTokens' not in fields or 'outputTokens' not in fields:
        raise UnreadableUsage('usage has no input or output count')
    return {name: _count(fields.get(key, 0)) for name, key in _USAGE_KEYS}


def _header_tokens(headers: object) -> dict[str, int]:
    """InvokeModel's token headers: the input count required, the others 0 when absent (an embedding has none).

    ``headers`` is urllib3's case-insensitive dict (or botocore's ``HTTPHeaders``, not a ``Mapping``): read by ``get``.
    """
    fields: Any = headers
    if not callable(getattr(fields, 'get', None)) or fields.get(_HEADER_KEYS[0][1]) is None:
        raise UnreadableUsage('no input token count header')
    return {name: _count(fields.get(key, 0)) for name, key in _HEADER_KEYS}


def _emit(base: Mapping[str, Any], answered_tier: object, tokens: Mapping[str, int]) -> None:
    line = {**base, **tokens}
    if isinstance(answered_tier, str) and answered_tier:
        line['service_tier'] = answered_tier
    logger.info(USAGE_LINE, extra={field: line[field] for field in USAGE_FIELDS})


def log_image_usage(model_id: str) -> None:
    """The usage line of one image Bedrock answered with (an image model's InvokeModel answers no token count, so the
    botocore hook cannot read it): the call, counted to this context's attribution, no token. Never raises."""
    try:
        _emit({'workspace_id': current_attribution(), 'model_id': str(model_id), 'operation': _INVOKE_MODEL,
               'service_tier': DEFAULT_TIER}, None, dict.fromkeys(_TOKEN_FIELDS, 0))
    except Exception as error:  # noqa: BLE001 - counting a call must never fail its caller
        _unreadable(_INVOKE_MODEL, error)


#: A metered AWS service's ``model_id`` on the usage line, by its botocore service name.
SERVICE_MODEL_IDS: Final = {'comprehend': 'aws.comprehend', 'translate': 'aws.translate'}
#: Where ``_remember_characters`` leaves the length of each text a request sends.
_CHARACTERS_KEY: Final = 'voc_usage_characters'
#: Comprehend's billing unit and its minimum per request (aws.amazon.com/comprehend/pricing, read 2026-12-26: "units of
#: 100 characters (1 unit = 100 characters), with a 3 unit (300 character) minimum charge per request").
COMPREHEND_UNIT_CHARACTERS: Final = 100
COMPREHEND_MIN_UNITS: Final = 3
_TOKEN_FIELDS: Final = tuple(name for name, _ in _USAGE_KEYS)


def meter_service_client[ClientT](client: ClientT) -> ClientT:
    """Log one usage line per successful call of a Comprehend or Translate client (``SERVICE_MODEL_IDS``): the
    characters it sent, counted to this context's attribution. Idempotent; any other client is returned as it is."""
    meta = getattr(client, 'meta', None)
    events = getattr(meta, 'events', None)
    service = getattr(getattr(meta, 'service_model', None), 'service_name', None)
    if events is not None and service in SERVICE_MODEL_IDS:
        events.register(f'provide-client-params.{service}', _remember_characters, unique_id='voc-service-characters')
        events.register(f'after-call.{service}', _log_service_usage, unique_id='voc-service-usage')
    return client


def _text_lengths(params: Mapping[str, Any]) -> list[int]:
    """The characters of each text a Comprehend or Translate request sends: its ``Text``, or each of a batch's
    ``TextList``."""
    texts = listed if isinstance(listed := params.get('TextList'), list) else [params.get('Text')]
    return [len(text) for text in texts if isinstance(text, str)]


def billed_quantity(service: str, lengths: list[int]) -> int:
    """What ``service`` bills a call sending texts of ``lengths`` characters by: Comprehend's units (each text a
    request: 100 characters a unit, rounded up, ``COMPREHEND_MIN_UNITS`` at least), else (Translate) the characters."""
    if service != 'comprehend':
        return sum(lengths)
    return sum(max(-(-length // COMPREHEND_UNIT_CHARACTERS), COMPREHEND_MIN_UNITS) for length in lengths)


def _remember_characters(params: Mapping[str, Any] | None = None, context: object = None, **_kwargs: object) -> None:
    if isinstance(context, MutableMapping) and isinstance(params, Mapping):
        context[_CHARACTERS_KEY] = _text_lengths(params)


def _log_service_usage(http_response: Any = None, model: Any = None, context: Any = None, **_kwargs: object) -> None:
    """botocore ``after-call`` hook of a metered service: its usage line when the call succeeded. Never raises."""
    operation = str(getattr(model, 'name', ''))
    if not _succeeded(http_response):
        return
    try:
        service = str(getattr(getattr(model, 'service_model', None), 'service_name', ''))
        remembered = context.get(_CHARACTERS_KEY) if isinstance(context, Mapping) else None
        lengths = [_count(length) for length in remembered] if isinstance(remembered, list) else []
        _emit({'workspace_id': current_attribution(), 'model_id': SERVICE_MODEL_IDS[service], 'operation': operation,
               'service_tier': DEFAULT_TIER}, None,
              {**dict.fromkeys(_TOKEN_FIELDS, 0), 'input_tokens': billed_quantity(service, lengths)})
    except Exception as error:  # noqa: BLE001 - counting a call must never fail the call
        _unreadable(operation, error)


def log_stream_usage(model_id: str, operation: str, *, input_tokens: int, output_tokens: int,
                     cache_read_tokens: int = 0, cache_write_tokens: int = 0) -> None:
    """The usage line of a call metered by its caller from the stream's own usage events, not by the botocore hook: a
    voice session's Nova Sonic stream, which the relay holds (shared/voice_transcripts.py logs it when the session's
    transcript is saved), and (8.00.00) the relay's citation calls, whose tokens its meter keeps on the session row
    (shared/voice_citation_usage.py). Counted to this context's attribution, as every line. Never raises."""
    try:
        _emit({'workspace_id': current_attribution(), 'model_id': model_id, 'operation': operation,
               'service_tier': DEFAULT_TIER}, None, {
            'input_tokens': _count(input_tokens), 'output_tokens': _count(output_tokens),
            'cache_read_tokens': _count(cache_read_tokens), 'cache_write_tokens': _count(cache_write_tokens)})
    except Exception as error:  # noqa: BLE001 - counting a call must never fail its caller
        _unreadable(operation, error)


def _unreadable(operation: str, error: BaseException) -> None:
    """The operation and the error's kind only: a parse error's text could quote the response."""
    reason = str(error) if isinstance(error, UnreadableUsage) else type(error).__name__
    with contextlib.suppress(Exception):  # the warning itself must never fail the call it reports on
        logger.warning(UNREADABLE_LINE, extra={'operation': operation, 'reason': reason})

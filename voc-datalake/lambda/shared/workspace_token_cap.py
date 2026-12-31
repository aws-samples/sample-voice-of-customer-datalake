"""An optional daily token cap per workspace (8.00.00, G34; off unless ``-c workspaceDailyTokens=<n>``;
docs/multi-workspace.md, "A daily token cap per workspace").

Off by default, with no fixed cost on: the deployment's Bedrock capacity is shared, and the cap keeps one busy
workspace from using all of it. With the flag the CDK (lib/utils/workspace-token-cap.ts) sets ``CAP_ENV`` (the
tokens a workspace may use a UTC day) and ``TABLE_ENV`` (voc-aggregates) on every Lambda whose role may invoke the
Claude models, and grants those roles GetItem and UpdateItem of one workspace id's ``WS#{ws}#TOKENS`` rows only.
Without them this module reads and writes nothing.

shared/model_config.py ``scope_bedrock_client`` registers two hooks on every scoped ``bedrock-runtime`` client, so
every Python call is held, converse.py's and the raw ``converse`` / ``invoke_model`` callers' alike:

* ``refuse_over_cap`` (``before-parameter-build``): a Converse or InvokeModel call (and, since the 8.00.00 review, a
  ConverseStream or InvokeModelWithResponseStream) counted to a workspace (shared/usage_meter.py
  ``current_attribution``, as shared/ws_repo.py ``attributed_scope`` reads it) reads that workspace's row of the day,
  ``WS#{ws}#TOKENS`` / ``YYYY-MM-DD`` (one GetItem, through the workspace layer); at or over the cap the call is
  refused before Bedrock with ``WorkspaceTokenCapReached``, a 429 ``workspace_token_cap`` (``CAP_MESSAGE``), which
  shared/converse.py never retries;
* ``count_tokens`` (``after-call``): the successful call's tokens, every one it processed (input, output, cache read
  and cache write: shared/usage_meter.py ``call_tokens``), added to the row (one UpdateItem ``ADD``), which expires
  ``TTL_DAYS`` after its day.

The deployment's own calls (``DEPLOYMENT``) and calls no handler attributed are never capped, read or counted. The
check comes before a call, so a call under way when the cap is reached finishes and is counted, and calls of one
workspace made at the same moment may each pass it: a day can end a little over the cap. A read or write that fails
never fails the call (the cap protects shared capacity; IAM and Bedrock are the access control): it is logged
(``UNREADABLE_LINE``) and the call goes on. The stream Lambda holds the same rows and words (lambda/stream/src/lib/
workspace-token-cap.ts, held equal by its test) and the product-document extractor its stdlib mirror
(product_doc_extractor/handler.py).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from shared.dynamo_values import as_count
from shared.exceptions import TooManyRequestsError
from shared.logging import logger
from shared.usage_meter import call_tokens
from shared.ws_repo import WorkspaceScope, attributed_scope, token_day_pk, token_day_view

#: The tokens a workspace may use a UTC day (a positive integer); absent, the cap is off.
CAP_ENV: Final = 'WORKSPACE_DAILY_TOKENS'
#: The table the day rows are in (voc-aggregates).
TABLE_ENV: Final = 'WORKSPACE_TOKENS_TABLE'
#: The refusal's code and words, LOCKSTEP with lambda/stream/src/lib/workspace-token-cap.ts.
CAP_CODE: Final = 'workspace_token_cap'
CAP_MESSAGE: Final = ("This workspace has used today's AI tokens. AI features work again after midnight UTC; "
                      'an administrator of the deployment sets the daily limit.')
#: A day row's attribute, and how long after its day it is kept.
TOKENS_ATTRIBUTE: Final = 'tokens'
TTL_DAYS: Final = 3
TTL_ATTRIBUTE: Final = 'ttl'
#: The calls the cap counts after the call: the metered ones (shared/usage_meter.py).
CAPPED_OPERATIONS: Final = frozenset({'Converse', 'InvokeModel'})
#: (8.00.00 review) The streamed calls, refused at the cap too; a stream's tokens are counted by its caller from the
#: stream's own usage (``count_stream_tokens``: the Product tab's extract, shared/product_extract_model.py).
STREAMED_OPERATIONS: Final = frozenset({'ConverseStream', 'InvokeModelWithResponseStream'})
_REFUSED_OPERATIONS: Final = CAPPED_OPERATIONS | STREAMED_OPERATIONS
REACHED_LINE: Final = 'workspace_token_cap_reached'
UNREADABLE_LINE: Final = 'workspace_token_cap_unreadable'


class WorkspaceTokenCapReached(TooManyRequestsError):
    """The call's workspace has used its tokens for the day: a 429 ``workspace_token_cap``."""

    def __init__(self) -> None:
        super().__init__(CAP_MESSAGE, code=CAP_CODE)


@dataclass(frozen=True)
class CapSettings:
    daily_tokens: int
    table_name: str


def cap_settings() -> CapSettings | None:
    """The cap from the environment, or None (off: no env, or a value that is not a positive integer)."""
    raw = os.environ.get(CAP_ENV, '').strip()
    table = os.environ.get(TABLE_ENV, '').strip()
    if not raw.isdigit() or not table or int(raw) <= 0:
        return None
    return CapSettings(int(raw), table)


def _now() -> datetime:
    return datetime.now(UTC)


def _capped_scope(model: object, operations: frozenset[str] = CAPPED_OPERATIONS
                  ) -> tuple[CapSettings, WorkspaceScope] | None:
    """The cap and the call's workspace, when the call is one of ``operations``; None otherwise (no read, no write)."""
    if str(getattr(model, 'name', '')) not in operations:
        return None
    return _attributed_cap()


def _attributed_cap() -> tuple[CapSettings, WorkspaceScope] | None:
    """The cap and the workspace the context counts calls to; None when the cap is off or no workspace is named."""
    settings = cap_settings()
    scope = attributed_scope() if settings is not None else None
    if settings is None or scope is None:
        return None
    return settings, scope


def day_key(scope: WorkspaceScope, now: datetime) -> dict[str, str]:
    """The workspace's row of ``now``'s UTC day."""
    return {'pk': token_day_pk(scope), 'sk': now.astimezone(UTC).strftime('%Y-%m-%d')}


def _table(settings: CapSettings, scope: WorkspaceScope) -> Any:
    return token_day_view(scope, settings.table_name)


def _unreadable(step: str, scope: WorkspaceScope, error: BaseException) -> None:
    """The step and the error's kind only; never raised into the call."""
    logger.warning(UNREADABLE_LINE, extra={'step': step, 'workspace_id': scope.ws, 'reason': type(error).__name__})


def used_today(settings: CapSettings, scope: WorkspaceScope, now: datetime) -> int:
    """The tokens ``scope`` used on ``now``'s day; 0 when the row cannot be read (logged)."""
    try:
        item = _table(settings, scope).get_item(day_key(scope, now), ProjectionExpression='#tokens',
                                                ExpressionAttributeNames={'#tokens': TOKENS_ATTRIBUTE}).get('Item')
    except Exception as error:  # noqa: BLE001 - reading the cap must never fail the call
        _unreadable('read', scope, error)
        return 0
    return as_count(item.get(TOKENS_ATTRIBUTE)) if isinstance(item, dict) else 0


def refuse_over_cap(model: Any = None, **_kwargs: object) -> None:
    """botocore ``before-parameter-build.bedrock-runtime`` hook (before the request is built or sent):
    ``WorkspaceTokenCapReached`` for a call whose workspace is at or over its day's cap; nothing for any other call."""
    capped = _capped_scope(model, _REFUSED_OPERATIONS)
    if capped is None:
        return
    settings, scope = capped
    used = used_today(settings, scope, _now())
    if used >= settings.daily_tokens:
        logger.info(REACHED_LINE, extra={'workspace_id': scope.ws, 'tokens': used, 'cap': settings.daily_tokens})
        raise WorkspaceTokenCapReached


def add_tokens(settings: CapSettings, scope: WorkspaceScope, tokens: int, now: datetime) -> None:
    """Add ``tokens`` to ``scope``'s row of ``now``'s day (kept ``TTL_DAYS`` after it). Never raises."""
    if tokens <= 0:
        return
    try:
        _table(settings, scope).update_item(
            day_key(scope, now), UpdateExpression='ADD #tokens :tokens SET #ttl = if_not_exists(#ttl, :ttl)',
            ExpressionAttributeNames={'#tokens': TOKENS_ATTRIBUTE, '#ttl': TTL_ATTRIBUTE},
            ExpressionAttributeValues={':tokens': tokens,
                                       ':ttl': int((now + timedelta(days=TTL_DAYS)).timestamp())})
    except Exception as error:  # noqa: BLE001 - counting a call must never fail it
        _unreadable('write', scope, error)


def count_tokens(http_response: Any = None, parsed: Any = None, model: Any = None, **_kwargs: object) -> None:
    """botocore ``after-call.bedrock-runtime`` hook: a successful capped call's tokens added to its workspace's day.
    Never raises."""
    capped = _capped_scope(model)
    if capped is None:
        return
    settings, scope = capped
    add_tokens(settings, scope, call_tokens(str(getattr(model, 'name', '')), http_response, parsed), _now())


def count_stream_tokens(tokens: int) -> None:
    """A streamed call's tokens, read by its caller from the stream's own usage, added to the workspace the context
    counts calls to (``count_tokens``'s write; the cap off or no workspace named: nothing). Never raises."""
    capped = _attributed_cap()
    if capped is not None:
        add_tokens(capped[0], capped[1], tokens, _now())

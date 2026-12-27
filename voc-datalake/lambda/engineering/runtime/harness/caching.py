"""(8.00.00) Prompt caching in the Converse loop: which models take Converse cache points, and where they go.

A model call's request is read as one prefix, tools then system then messages. The loop puts a cache point
(``CACHE_POINT``: Converse's ``cachePoint`` of type ``default``, the 5-minute TTL) in two places:

- after the system prompt (``cached_system``), which caches the tool specs and the system prompt together;
- as the last content block of the conversation's last user message and of the one before it (``cached_messages``),
  so each call reads the conversation up to the previous call's point from the cache and writes only what the last
  turn added. A one-message conversation (a session's opening, a fallback's or a compaction's new one, the
  compaction's own summary call) gets no message point: a cache write is billed at about 1.25 times the input, and
  nothing would read it before the next call puts its own point further on.

The points are added to a copy of the request (never to the loop's messages, which keep their own content for the
transcript and the next turn). A prefix shorter than its model's minimum (``CACHE_POINTS``) is sent as it is and not
cached; Bedrock does not refuse it.

Only the models whose Amazon Bedrock model card says they support explicit prompt caching get points
(``CACHE_POINTS``, by the model id without its inference profile's prefix); any other model's calls go as before.
The Bedrock answer's ``cacheReadInputTokens`` and ``cacheWriteInputTokens`` are counted on the status report
(``status.StatusReport.add_tokens``) and priced at the price list's cache figures (``caps.token_usd``).
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Any, Final

#: The models that take explicit cache points (base model ids), each with its minimum prefix, in tokens, before a
#: point caches anything: Amazon Bedrock's prompt caching guide, "Supported models, Regions, and explicit caching
#: limits" (https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html#prompt-caching-models), and each
#: model's card (Capabilities and Features: "Explicit Prompt Caching — Yes"; Fable 5.2's "Prompt caching — Yes", its
#: own table 512 tokens, 5 minutes or 1 hour, on system, messages and tools), read 2026-12-26. Every model the agents
#: may run here (the Claude allowlist and Fable 5.2, shared/model_config.py) is listed; a test holds the allowlist's
#: ids against this table.
CACHE_POINTS: Final[Mapping[str, int]] = MappingProxyType({
    'anthropic.claude-fable-5-2': 512,
    'anthropic.claude-haiku-5-5': 512,
    'anthropic.claude-sonnet-5-5': 512,
    'anthropic.claude-opus-5-5': 512,
    'anthropic.claude-opus-5': 512,
    'anthropic.claude-opus-4-8': 1_024,
    'anthropic.claude-sonnet-5': 1_024,
    'anthropic.claude-sonnet-4-6': 1_024,
    'anthropic.claude-haiku-4-5-20251001-v1:0': 4_096,
})
#: An inference profile's prefix on a model id (``global.``, ``us.``, ``eu.``, ``apac.`` and the other geographies).
_PROFILE: Final = re.compile(r'^(?:global|us|us-gov|eu|apac|jp|au|ca)\.')
#: The cache point a block list ends with (no ``ttl``: the default 5 minutes, the TTL every listed model supports).
CACHE_POINT: Final = {'cachePoint': {'type': 'default'}}
#: The user messages, from the last, whose content ends with a point: the last and the one before it (2 of the 4
#: points a request may hold, with the system's).
MESSAGE_POINTS: Final = 2
#: A Converse answer's ``usage`` fields for the prompt cache's tokens (Bedrock leaves both out of ``inputTokens``).
CACHE_READ_USAGE: Final = 'cacheReadInputTokens'
CACHE_WRITE_USAGE: Final = 'cacheWriteInputTokens'


def prompt_tokens(usage: Mapping[str, Any]) -> int:
    """A call's whole prompt, in tokens: its uncached input and its cache reads and writes (what the conversation
    held, cached or not: the loop's input budget, ``converse_loop.MAX_INPUT_TOKENS``, judges this)."""
    return sum(int(usage.get(field, 0) or 0) for field in ('inputTokens', CACHE_READ_USAGE, CACHE_WRITE_USAGE))


def base_model(model_id: str) -> str:
    """``model_id`` without its inference profile's prefix (``global.anthropic.claude-sonnet-5-5`` is
    ``anthropic.claude-sonnet-5-5``)."""
    return _PROFILE.sub('', model_id, count=1)


def caches(model_id: str) -> bool:
    """Whether ``model_id``'s calls carry cache points: its model card says it supports explicit prompt caching."""
    return base_model(model_id) in CACHE_POINTS


def cached_system(system: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The system blocks with a cache point after them (the tools before them are cached with them)."""
    return [*(dict(block) for block in system), dict(CACHE_POINT)]


def cached_messages(messages: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """A copy of ``messages`` whose last ``MESSAGE_POINTS`` user messages each end with a cache point; one message
    alone gets none (its write would be read by nothing). The originals are not changed."""
    copied = [dict(message) for message in messages]
    if len(copied) < 2:
        return copied
    users = [index for index, message in enumerate(copied) if message.get('role') == 'user']
    for index in users[-MESSAGE_POINTS:]:
        copied[index]['content'] = [*copied[index].get('content', []), dict(CACHE_POINT)]
    return copied

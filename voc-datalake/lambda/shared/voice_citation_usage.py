"""A voice session's citation calls, counted to the session's workspace (8.00.00, review finding stream-04;
docs/voice-personas.md → Cost).

The relay makes one short text-model call after each persona turn (lambda/stream/src/voice/turn-citations.ts). It
logs that call's own ``bedrock_usage`` line, but no run sets its attribution (``UNATTRIBUTED``), and its log group is
the AgentCore runtime's, which the daily cost rollup does not read (it reads the ``voc-*`` Lambda log groups). So the
relay's meter keeps the answered calls' tokens on the session row, ``citation_usage``: one entry per model
(``CITATION_FIELDS``, LOCKSTEP with lambda/stream/src/voice/meter.ts ``CitationUsage``). When the session's transcript
is saved, the projects assist twin (shared/voice_transcripts.py ``_close``, once per session) logs each entry here as
a ``Converse`` line under the job's attribution, the session's workspace, so the cost rollup counts it, and adds its
tokens to the workspace's day (shared/workspace_token_cap.py ``count_stream_tokens``: the cap off or no workspace
named, nothing), so the optional daily token cap counts it too.

The row is the relay's own write, held by its role to the session row's listed attributes (lib/stacks/voice-relay.ts),
yet read as untrusted: an entry that is not a mapping or names no well-formed model id is skipped, a count that is not
a non-negative number is 0, and at most ``MAX_MODELS`` entries are read. A failed or timed-out call answered no
tokens and is not on the row: an undercount, never a guess (the relay's meter counts its worst case in the session's
cost cap all the same).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from shared import usage_meter, workspace_token_cap
from shared.dynamo_values import as_count

#: The session row's attribute the relay writes.
CITATION_USAGE_ATTRIBUTE: Final = 'citation_usage'
#: The line's operation: a citation call is one Converse call (lambda/stream/src/bedrock/answer-text.ts).
CITATION_OPERATION: Final = 'Converse'
#: An entry's fields, LOCKSTEP with lambda/stream/src/voice/meter.ts ``CitationUsage``.
CITATION_FIELDS: Final = ('model_id', 'calls', 'input_tokens', 'output_tokens', 'cache_read_tokens',
                          'cache_write_tokens')
_TOKEN_FIELDS: Final = CITATION_FIELDS[2:]
#: The entries read at most (a session's citer asks one model; a bound on a row that says otherwise).
MAX_MODELS: Final = 4
#: A model id as the session's input accepts it (lambda/stream/src/voice/session-input.ts ``cite_model_id``).
_MODEL_ID: Final = re.compile(r'\A[A-Za-z0-9][A-Za-z0-9.:_-]{0,199}\Z')


def _tokens(entry: Mapping[str, Any]) -> dict[str, int]:
    return {name: max(0, as_count(entry.get(name))) for name in _TOKEN_FIELDS}


def citation_entries(row: Mapping[str, Any]) -> list[tuple[str, dict[str, int]]]:
    """The row's well-formed entries: each model id with its token counts, in the row's order."""
    stored = row.get(CITATION_USAGE_ATTRIBUTE)
    if not isinstance(stored, list):
        return []
    entries: list[tuple[str, dict[str, int]]] = []
    for entry in stored[:MAX_MODELS]:
        if not isinstance(entry, Mapping):
            continue
        model_id = entry.get('model_id')
        if isinstance(model_id, str) and _MODEL_ID.match(model_id):
            entries.append((model_id, _tokens(entry)))
    return entries


def log_citation_usage(row: Mapping[str, Any]) -> None:
    """Each model's citation tokens as one ``Converse`` usage line, and their sum on the workspace's day, both under
    this context's attribution (the module docstring). A model that spent no token logs nothing. Never raises."""
    for model_id, tokens in citation_entries(row):
        total = sum(tokens.values())
        if total == 0:
            continue
        usage_meter.log_stream_usage(model_id, CITATION_OPERATION, **tokens)
        workspace_token_cap.count_stream_tokens(total)

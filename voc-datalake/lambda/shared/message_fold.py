"""A producer's unknown queue-message fields, folded into ``metadata`` before the source policy runs (8.00.00, G208).

The processing queue's schema (shared/ingest_schemas.py ``IngestMessage``) forbids a field it does not declare: a
message carrying one used to be refused by the processor, so the whole review was lost to one extra field. Since
8.00.00 the source policy (shared/source_policy.py ``quiet_policy``, which every producer calls before it archives or
queues anything) first moves each top-level field the schema does not declare into the message's ``metadata``
(``fold_unknown_fields``), so the policy's redaction covers it like every other metadata value (a ``redact`` or
``summary_only`` source's strings redacted, its author keys dropped), and the processor stores it there. The schema
still forbids an unknown field: a message that reaches the processor with one skipped the policy, a producer's bug.

Bounded, so the message still fits the schema and its item (``MAX_METADATA_BYTES``, the item's own bound):

- at most ``MAX_FOLDED_FIELDS`` fields, of at most ``MAX_FOLDED_BYTES`` in all (UTF-8 JSON), and never past the
  metadata's own ``MAX_METADATA_BYTES``;
- a field's name is 1-``MAX_FOLDED_KEY_LENGTH`` characters, the metadata keys' bound;
- a value is a string, a number, a boolean or null (the metadata's flat rule); a string is cut to
  ``MAX_METADATA_VALUE_LENGTH`` characters;
- a field that would overwrite a metadata key the message already has, or a key the metadata declares
  (``custom_fields``, ``form_answers``, ...: typed by their producer alone), is left out.

A field left out (over a bound, a nested value, a clash) is logged by name and count, never by value: the source's raw
copy, where its policy keeps one, still holds it.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Final

from shared.ingest_schemas import MAX_METADATA_BYTES, MAX_METADATA_VALUE_LENGTH, IngestMessage, MessageMetadata
from shared.logging import logger

__all__ = ['MAX_FOLDED_BYTES', 'MAX_FOLDED_FIELDS', 'MAX_FOLDED_KEY_LENGTH', 'fold_unknown_fields']

#: The most fields one message has folded into its metadata.
MAX_FOLDED_FIELDS: Final = 20
#: The most bytes (UTF-8 JSON, each field's name and value) the folded fields take in all.
MAX_FOLDED_BYTES: Final = 16 * 1024
#: The longest folded field name: the metadata keys' bound (``MessageMetadata``).
MAX_FOLDED_KEY_LENGTH: Final = 64
#: The most names of left-out fields one log line carries (the rest are counted).
_LOGGED_NAMES: Final = 20

#: The top-level fields the queue's schema declares: every other field is folded.
_MESSAGE_FIELDS: Final = frozenset(IngestMessage.model_fields)
#: The metadata keys the schema types itself: a folded field never takes one.
_DECLARED_METADATA: Final = frozenset(MessageMetadata.model_fields)


def _json_bytes(value: object) -> int:
    return len(json.dumps(value, ensure_ascii=False, default=str).encode())


def _flat(value: object) -> bool:
    """A value the metadata keeps as it is: a string, a number, a boolean or null."""
    return value is None or isinstance(value, str | bool | int | float)


def _foldable_name(name: object, metadata: Mapping[str, Any]) -> bool:
    return (isinstance(name, str) and 0 < len(name) <= MAX_FOLDED_KEY_LENGTH and name not in metadata
            and name not in _DECLARED_METADATA)


def fold_unknown_fields(message: Mapping[str, Any]) -> dict[str, Any]:
    """``message`` with every top-level field the queue's schema does not declare moved into its ``metadata``, within
    the module's bounds (the module docstring); a field past them left out and logged by name. A message whose
    ``metadata`` is there but is not a map is returned as it is (the schema refuses it, as before). The input is never
    mutated."""
    unknown = [name for name in message if name not in _MESSAGE_FIELDS]
    metadata = message.get('metadata')
    if not unknown or (metadata is not None and not isinstance(metadata, Mapping)):
        return dict(message)
    out = {name: value for name, value in message.items() if name in _MESSAGE_FIELDS}
    folded: dict[str, Any] = dict(metadata) if isinstance(metadata, Mapping) else {}
    budget = min(MAX_FOLDED_BYTES, MAX_METADATA_BYTES - _json_bytes(folded))
    left_out: list[str] = []
    count = 0
    for name in unknown:
        value = message[name]
        if count >= MAX_FOLDED_FIELDS or not _foldable_name(name, folded) or not _flat(value):
            left_out.append(str(name)[:MAX_FOLDED_KEY_LENGTH])
            continue
        kept = value[:MAX_METADATA_VALUE_LENGTH] if isinstance(value, str) else value
        cost = _json_bytes({name: kept})
        if cost > budget:
            left_out.append(str(name)[:MAX_FOLDED_KEY_LENGTH])
            continue
        folded[str(name)] = kept
        budget -= cost
        count += 1
    if count:
        out['metadata'] = folded
    elif metadata is not None:
        out['metadata'] = metadata
    if left_out:
        logger.warning('Unknown message fields left out of the metadata (over a bound, nested, or a clash)',
                       extra={'fields': left_out[:_LOGGED_NAMES], 'left_out': len(left_out),
                              'source_platform': str(message.get('source_platform') or '')[:256]})
    return out

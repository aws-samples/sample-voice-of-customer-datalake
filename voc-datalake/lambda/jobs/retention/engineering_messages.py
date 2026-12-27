"""voc-retention: an erasure by email takes the person out of an engineering run's conversation (8.00.00, G70;
TENETS.md D5; the owner's decision of 2026-12-08, option C, and the K wave's free-text rule, G90).

A run's conversation is one row per message in its partition, ``WS#<scope>#RUN#<run>`` / ``MSG#<seq:08d>``
(engineering/conversation/store.py), the whole message kept as voc-msg/1 JSON in ``message``
(engineering/bus/schema.py): its sender ``from`` (``{kind, id}``; a person's is ``{kind: human, id: <their Cognito
sub>}``: a steer, an answer, a board action, a skill announcement) and its ``summary``, at most 1 KB of text (a
person's own words, an agent's line).

The erasure's engineering actors walk (engineering_actors.py) reads these rows as one more prefix of a run, after its
board and its reactions, for their keys and ``message`` only. A message **names** the person when its sender is a
person whose id is one of the person's subs, or when its ``summary`` holds the erased address (shared/erasure_redact.py:
the literal, case-insensitive, held to whole values). On a reached run the walk rewrites such a message
(``rewrite``): a sender that is the person gets the erased marker as its id (``erased:person``, the actors walk's: the
message still says a person sent it, never who), the address in its summary becomes ``[removed]`` (the sentence
around it, the rest of the person's own words and every other field stay), the body written back in voc-msg/1's own
form (sorted keys, no spaces) in one UpdateItem conditioned on the body read, so a row changed meanwhile is left as it
is now and a repeat changes nothing. A sender changed counts in ``engineering_actors_cleared``, a summary changed in
``free_text_redacted``. A run under way whose conversation names the person is counted under way
(``engineering_runs_under_way``), never written, as for its other rows.

What stays: the message's ``EVT#<event_id>`` marker beside it keeps the SHA-256 digest of the body as first written
(the router's redelivery check): a digest names nobody and cannot be read back, and an ended run gets no redelivery
the check would read differently (a message the bus delivers again finds its marker and is never written twice).
A body that is not voc-msg/1 JSON (none is written so) is left as it is.
"""
from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared.erasure_redact import LiteralRedactor

__all__ = ['MESSAGE', 'PREFIX', 'READ', 'Rewrite', 'names', 'rewrite']

#: A run's conversation rows (engineering/conversation/store.py ``MSG#<seq>``) and the attribute that keeps a message.
PREFIX: Final = 'MSG#'
MESSAGE: Final = 'message'
#: A person's sender kind on the bus (engineering/bus/schema.py ``FROM_KINDS``).
HUMAN: Final = 'human'
#: The longest summary the bus carries (engineering/bus/schema.py ``MAX_SUMMARY_BYTES``, counted in characters here):
#: an address shorter than the placeholder grows the text, so a rewritten summary is cut to it.
MAX_SUMMARY_CHARS: Final = 1024
#: What the walk reads of a conversation row: its keys and the message.
READ: Final = {'ProjectionExpression': '#pk, #sk, #message',
               'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#message': MESSAGE}}


@dataclass(frozen=True)
class Rewrite:
    """A message's new body, and what changed in it: its sender (the person's id), its summary (the address)."""

    body: str
    sender: bool
    summary: bool


def _message(row: Mapping[str, Any]) -> dict[str, Any] | None:
    """The row's message as voc-msg/1 data, None when it holds none (no body, or one that is not a JSON object)."""
    body = row.get(MESSAGE)
    if not isinstance(body, str):
        return None
    try:
        message = json.loads(body)
    except ValueError:
        return None
    return message if isinstance(message, dict) else None


def _sent_by(message: Mapping[str, Any], people: Collection[str]) -> bool:
    """Whether the message's sender is the person (a ``human`` sender whose id is one of their subs)."""
    sender = message.get('from')
    return isinstance(sender, Mapping) and sender.get('kind') == HUMAN and sender.get('id') in people


def names(row: Mapping[str, Any], people: Collection[str], text: LiteralRedactor) -> bool:
    """Whether the conversation row names the person: sent by them, or its summary holds the erased address."""
    message = _message(row)
    return message is not None and (_sent_by(message, people) or text.holds(message.get('summary')))


def rewrite(row: Mapping[str, Any], people: Collection[str], text: LiteralRedactor, marker: str) -> Rewrite | None:
    """The row's message without the person (the module docstring): its sender's id ``marker`` where it is theirs,
    the address in its summary replaced; None when nothing in it names them."""
    message = _message(row)
    if message is None:
        return None
    sender = _sent_by(message, people)
    summary = message.get('summary')
    redacted = text.redacted(summary, MAX_SUMMARY_CHARS) if isinstance(summary, str) else None
    if not sender and redacted is None:
        return None
    changed = dict(message)
    if sender:
        changed['from'] = {**message['from'], 'id': marker}
    if redacted is not None:
        changed['summary'] = redacted
    return Rewrite(json.dumps(changed, separators=(',', ':'), sort_keys=True), sender, redacted is not None)

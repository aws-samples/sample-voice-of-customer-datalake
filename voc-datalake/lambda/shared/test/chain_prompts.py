"""Test helper: the user prompt a document chain step's model reads, as shared/converse.py sends it."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from shared.converse import chain_step_request


def step_prompt(step: Mapping[str, Any]) -> str:
    """The step's cache prefix (the documents the writing steps share), then its own part, its ``{previous}``
    placeholder left as written (the step before has not answered yet). (8.00.00) A step whose shared prefix is long
    enough to cache carries its system prompt at the start of its own part, after the prefix."""
    request = chain_step_request(step, '{previous}')
    return f'{request.cache_prefix}{request.prompt}'

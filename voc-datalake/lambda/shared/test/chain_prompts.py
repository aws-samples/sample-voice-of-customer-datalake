"""Test helper: the user prompt a document chain step's model reads, as shared/converse.py sends it."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from shared.converse import chain_step_request


def step_prompt(step: Mapping[str, Any]) -> str:
    """The step's cache prefix (the documents every writing step shares), then its own part, its ``{previous}``
    placeholder left as written (the step before has not answered yet)."""
    return ''.join(chain_step_request(step, '{previous}'))

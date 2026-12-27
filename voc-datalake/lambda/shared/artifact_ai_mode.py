"""The way of working an AI-made artifact was asked for in (8.01.00, G179; docs/leadership-view.md).

The leadership view counts the artifacts made **with AI** and splits them by the way of working of the person who
asked (shared/ai_mode.py): Human-driven, AI-assisted or AI-driven. A generated persona, research report, PR/FAQ, PRD,
prototype or merged document, and a version the AI revised, store it as ``ai_mode``:

- the projects API reads it once when it starts the job (``requester_mode``) and stamps it on the job's config
  (``stamp_config``: a client-sent value is dropped, only the server's is kept, as the model profile is);
- the writer copies it from the config onto the artifact (``artifact_fields``); a version an edit or a restore made
  keeps its predecessor's, and a revision by the AI records its own (``revision_fields``), never its predecessor's
  (``without_mode``);
- an autonomous caller (an agent, a plan step, an MCP client) is AI-driven work by definition: the AI acts without a
  person's step, and the AI-writing gate lets it write a PR/FAQ or a PRD only for people working AI-driven
  (shared/ai_writing.py).

An artifact made before 8.01.00, or one whose requester's way of working could not be read, stores none and counts
``unknown`` (``split_of``): recording it never refuses a generation, and nothing is backfilled or guessed.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import ai_mode
from shared.ai_writing import KIND_AUTONOMOUS
from shared.logging import logger
from shared.project_access import is_synthetic_subject

FIELD: Final = 'ai_mode'
#: The split's bucket for an AI-made artifact that records no way of working.
UNKNOWN: Final = 'unknown'
#: The split's buckets, in the dial's order, then ``UNKNOWN``.
SPLIT: Final = (*ai_mode.MODES, UNKNOWN)


def requester_mode(table: Any, subject: str, kind: str) -> str | None:
    """The way of working of the request's caller: AI-driven for an autonomous ``kind``, the person's stored mode
    otherwise, None when there is no person to read (a blank or synthetic subject), no table, or the read fails
    (logged; the artifact then counts ``unknown``)."""
    if kind == KIND_AUTONOMOUS:
        return ai_mode.MODE_AI_DRIVEN
    if table is None or not subject or is_synthetic_subject(subject):
        return None
    try:
        return ai_mode.get_ai_mode(table, subject).mode
    except (ClientError, BotoCoreError):
        logger.warning('Way-of-working read failed; the artifact records none')
        return None


def _known(value: object) -> str | None:
    return value if isinstance(value, str) and value in ai_mode.MODES else None


def stamp_config(config: dict, mode: str | None) -> dict:
    """Set ``config``'s ``ai_mode`` to ``mode`` IN PLACE (removed when unknown), and return it."""
    config.pop(FIELD, None)
    if (known := _known(mode)) is not None:
        config[FIELD] = known
    return config


def artifact_fields(config: object) -> dict[str, str]:
    """``{'ai_mode': mode}`` from a job's config, or ``{}`` when it records none."""
    known = _known(config.get(FIELD)) if isinstance(config, Mapping) else None
    return {} if known is None else {FIELD: known}


def revision_fields(mode: object) -> dict[str, str]:
    """A revision's own ``ai_mode`` for its provenance, or ``{}`` when it records none."""
    known = _known(mode)
    return {} if known is None else {FIELD: known}


def without_mode(row: Mapping[str, Any]) -> dict[str, Any]:
    """``row`` without its ``ai_mode``: the version an AI revision copies, so the revision never inherits the way of
    working its predecessor was asked for (shared/document_history.py)."""
    return {key: value for key, value in row.items() if key != FIELD}


def split_of(row: Mapping[str, Any]) -> str:
    """The split bucket of an AI-made artifact row: its recorded way of working, else ``UNKNOWN``."""
    return _known(row.get(FIELD)) or UNKNOWN

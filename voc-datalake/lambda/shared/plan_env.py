"""The page context an approved plan's writes run in (8.00.00, docs/assistant-plan-mode.md → Runtime).

A plan is approved from the assistant's card, on a page that has a feedback window, a reply language and a date basis
(the SPA's time range, its UI language and its date-basis picker, as every interactive card's job reads them). The
approval sends them as ``env`` (``POST /agents/plans``), the plans store keeps them on the plan's ``META``, and the
conductor passes them to each step (the ``voc-plan-step`` event's ``env``, lambda/stream/src/plan-step/event.ts), so a
plan's persona, research and document jobs read the window, language and basis the person saw. A field the approval
did not send falls back to the runner's default (a 30-day window, the route's language, the imported-date basis), as
before 8.00.00.

``validated_env`` is the API's check (400 on anything else); ``step_env`` reads the stored copy for the step event and
keeps only the values the event's schema accepts, so a malformed stored row never fails a step (it falls back).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from shared.exceptions import ValidationError

ENV_FIELD: Final = 'env'
MAX_DAYS: Final = 9999
DATE_BASES: Final = ('imported', 'review')
#: A BCP 47 tag as the SPA sends it (``en``, ``pt-BR``, ``zh``): at most 16 characters, the event's bound.
_LANGUAGE_RE: Final = re.compile(r'^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})?\Z')
ENV_MESSAGE: Final = ('env must be an object of days (0-9999), response_language (a language tag) and date_basis '
                      f'({" or ".join(DATE_BASES)})')


def _days(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_DAYS:
        return None
    return value


def _language(value: object) -> str | None:
    return value if isinstance(value, str) and _LANGUAGE_RE.fullmatch(value) else None


def _basis(value: object) -> str | None:
    return value if value in DATE_BASES else None


#: Each field the step event accepts, with its check (None: outside its bound).
_READERS: Final = {'days': _days, 'response_language': _language, 'date_basis': _basis}


def _kept(values: Mapping[str, Any]) -> dict[str, Any]:
    """The fields of ``values`` the step event accepts, each checked; nothing else."""
    kept = {key: read(values[key]) for key, read in _READERS.items() if key in values}
    return {key: value for key, value in kept.items() if value is not None}


def validated_env(value: object) -> dict[str, Any] | None:
    """The approval's ``env``: None when absent (null or ``{}`` too), else its fields; 400 for an unknown key or a
    value outside its bound, so a typo never silently runs a plan on the defaults."""
    if value is None:
        return None
    if not isinstance(value, Mapping) or not set(value) <= set(_READERS):
        raise ValidationError(ENV_MESSAGE)
    kept = _kept(value)
    if len(kept) != len(value):
        raise ValidationError(ENV_MESSAGE)
    return kept or None


def step_env(meta: Mapping[str, Any]) -> dict[str, Any] | None:
    """The plan's stored ``env`` as the step event carries it (None when there is none to send)."""
    stored = meta.get(ENV_FIELD)
    if not isinstance(stored, Mapping):
        return None
    return _kept(stored) or None

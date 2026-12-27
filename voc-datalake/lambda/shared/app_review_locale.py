"""An app-review connector's optional review locale (8.00.00, docs/mobile-app-reviews.md).

Google Play filters reviews by language, so an Android app connector may name the one locale it reads: ``lang`` (a
language, ``ko``, or a language and region, ``pt-br``) and ``country`` (a store country, ``kr``). The app form offers
both (the plugin's manifest ``config``), and the apps route stores them only in this shape: trimmed, lower-cased, ``_``
read as ``-``, a blank one dropped (the ingestor's defaults, ``en`` / ``us``, then apply), anything else a 400. An
app-review connector that names neither reads as before.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

__all__ = ['LOCALE_FIELDS', 'with_review_locale']

LANG_PATTERN: Final = re.compile(r'[a-z]{2,3}(-[a-z0-9]{2,4})?')
COUNTRY_PATTERN: Final = re.compile(r'[a-z]{2}')
#: Each field, the shape it takes and how a refusal describes it.
_FIELDS: Final = (
    ('lang', LANG_PATTERN, 'a language code such as ko or pt-br'),
    ('country', COUNTRY_PATTERN, 'a two-letter country code such as kr'),
)
LOCALE_FIELDS: Final = tuple(field for field, _pattern, _what in _FIELDS)


def _clean(field: str, value: object, pattern: re.Pattern[str], what: str) -> str | None:
    """``value`` as stored, None for a blank one; ValueError for one of another shape."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f'{field} must be text: {what}')
    text = value.strip().lower().replace('_', '-')
    if not text:
        return None
    if not pattern.fullmatch(text):
        raise ValueError(f'{field} must be {what}')
    return text


def with_review_locale(app_config: Mapping[str, Any]) -> dict[str, Any]:
    """``app_config`` with its ``lang`` and ``country`` cleaned (kept when set, dropped when blank); ValueError, naming
    the field, for one that is not a locale code."""
    out = {key: value for key, value in app_config.items() if key not in LOCALE_FIELDS}
    for field, pattern, what in _FIELDS:
        cleaned = _clean(field, app_config.get(field), pattern, what)
        if cleaned is not None:
            out[field] = cleaned
    return out

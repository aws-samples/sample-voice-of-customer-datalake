"""A source's name in the source id format: the one key profiles, restrictions and access grants match on (8.00.00).

A source profile's id, a restricted source and an access list's grants are source ids (``SOURCE_ID_RE``). Most items'
``source_platform`` is one too, but a web scraper writes its own NAME (``Shop Reviews``, ``www.example.com``), which
no profile id can spell. ``source_key`` turns such a name into the id it binds to (``shop_reviews``,
``www_example_com``), so a profile, the restricted-source filter and an access list all see one source under one key:
an item is never hidden under one form of its name and shown under the other.

The rule: a name already in the id format is its own key (every id saved before 8.00.00 keeps matching exactly what
it matched). Otherwise the name is decomposed (NFKD), its combining accents (U+0300 to U+036F) dropped, lower-cased,
every run of characters outside ``a-z``, ``0-9``, ``_`` and ``-`` replaced by one ``_``, and ``_`` and ``-`` trimmed
from both ends; no key (None) when that leaves nothing or more than 48 characters. Two names with one key (``Shop
Reviews`` and ``shop_reviews``) are one source to a profile and to the access rules.

ONE rule, pinned by ``schemas/source-key-cases.json`` here, in the assistant's ``lambda/stream/src/tools/source-key.ts``
and in the web app, which imports that one.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Final

__all__ = ['SOURCE_ID_RE', 'source_key', 'source_key_or_name']

# `\Z`, not `$` (see shared.dimension_config.DIMENSION_KEY_RE): a source id, the one rule shared/source_profiles.py and
# shared/retention_defaults.py use (both import it from here).
SOURCE_ID_RE: Final = re.compile(r'^[a-z0-9][a-z0-9_-]{0,47}\Z')
_OUTSIDE_THE_FORMAT: Final = re.compile(r'[^a-z0-9_-]+')
#: The combining accents NFKD splits off a letter (``é`` -> ``e`` + U+0301): dropped, so ``Café`` keys as ``cafe``.
_FIRST_ACCENT: Final = '\u0300'
_LAST_ACCENT: Final = '\u036f'


def source_key(name: object) -> str | None:
    """``name``'s key in the source id format (the module's rule), or None for a non-string or a name that has none."""
    if not isinstance(name, str):
        return None
    if SOURCE_ID_RE.match(name):
        return name
    decomposed = unicodedata.normalize('NFKD', name)
    folded = ''.join(char for char in decomposed if not _FIRST_ACCENT <= char <= _LAST_ACCENT).lower()
    key = _OUTSIDE_THE_FORMAT.sub('_', folded).strip('_-')
    return key if SOURCE_ID_RE.match(key) else None


def source_key_or_name(name: object) -> str:
    """``source_key(name)``, else the name as it is ('' for a non-string): what a rule compares a source by, so a name
    with no key still matches only itself."""
    key = source_key(name)
    if key is not None:
        return key
    return name if isinstance(name, str) else ''

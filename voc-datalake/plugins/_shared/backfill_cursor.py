"""An app's backfill cursor: where a collection its part's time cut short goes on (8.00.00, G212).

Before 8.00.00 an app review collection cut short (``StoppedForTime``) was read again from its newest on its next
run, so an app whose collection never fitted its part never got past the pages the time allowed: its older reviews
never came in. Now the cut collection leaves a cursor, and the app's next collection, in the run's next part or its
next due run, goes on from it instead of starting again: the storefronts it had not started and the page it stopped
at (iOS), the Google Play continuation token and how many reviews are still due (Android). The collection that reads
to the end of the pass clears it, and the run after starts a new pass from the newest.

The cursor is one of the app's watermarks (``<app name>_backfill``), so it is written as every watermark is: through
the ingestor's ``set_watermark``, in the run's own scope (a workspace's in its ``voc-watermarks`` rows, listed in its
directory, ``base_ingestor.py`` ``_list_watermark``), staged until the run's items were sent, never seen by another
workspace or by the deployment. Stored shape, JSON::

    {"at": {...the plugin's place...}, "newest": "<iso>" | null}

``newest`` is the newest review date the pass's first collection sent: the pass that ends moves the app's
``last_published_at`` there, never to a date a later part read. A storefront the pass read days before may have new
reviews dated before what a later part saw, which a later date would pass for good; past the first collection's
newest, they are all read on the next pass. A manual Run now reads from the newest and ignores the cursor; it leaves
one of its own when its time cuts it, and clears the stored one when it reads to the end.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

__all__ = ['BackfillCursor', 'clear_cursor', 'cursor_key', 'load_cursor', 'save_cursor']


@dataclass(frozen=True)
class BackfillCursor:
    """A stored cursor: the plugin's place (``at``, read only by the plugin that wrote it) and the pass's ``newest``."""

    at: Mapping[str, Any]
    newest: str | None


def cursor_key(app_name: str) -> str:
    """The app's cursor watermark."""
    return f'{app_name}_backfill'


def load_cursor(get_watermark: Callable[[str], str | None], app_name: str) -> BackfillCursor | None:
    """The app's stored cursor, or None: none stored, cleared (``''``), or not one (unreadable JSON, a wrong shape),
    which starts a new pass from the newest as an app without a cursor does."""
    stored = get_watermark(cursor_key(app_name))
    if not stored:
        return None
    try:
        value = json.loads(stored)
    except ValueError:
        return None
    at = value.get('at') if isinstance(value, dict) else None
    newest = value.get('newest') if isinstance(value, dict) else None
    if not isinstance(at, dict) or not (newest is None or isinstance(newest, str)):
        return None
    return BackfillCursor(at, newest)


def save_cursor(set_watermark: Callable[[str, str], None], app_name: str, at: Mapping[str, Any],
                newest: str | None) -> None:
    """Store the app's cursor: its next collection goes on from ``at``."""
    set_watermark(cursor_key(app_name), json.dumps({'at': dict(at), 'newest': newest}, sort_keys=True))


def clear_cursor(set_watermark: Callable[[str, str], None], app_name: str) -> None:
    """The pass ended: the app's next collection starts from the newest (an empty watermark, as the webscraper's)."""
    set_watermark(cursor_key(app_name), '')

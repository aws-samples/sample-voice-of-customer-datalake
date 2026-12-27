"""A read window that ends before today: ``until=YYYY-MM-DD`` (8.00.00, G231; docs/categories.md -> A date range).

The ``days`` window of the metrics API ends today. The routes the Categories page reads (``/feedback``,
``/feedback/urgent``, ``/feedback/search``, ``/feedback/entities``, ``/metrics/categories``, ``/metrics/sentiment``,
``ENDING_PATHS``) also take ``until``: the window is then the ``days`` days ENDING on that day, on the import date,
so a link can open a past range (the morning brief's release window, ``from`` to ``to``). Every day walk starts at
it, every counter window ends at it, and every index read past it (a category's, the urgency index, a channel's) is
filtered down to it (``before_end``). The review-date basis cannot take it (a review written in the range may be
imported after it, past the walk's start), nor can any other route: both are a 400, never a window silently ending
today.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Final

from shared.api import MAX_FEEDBACK_WINDOW_DAYS
from shared.exceptions import ValidationError

__all__ = ['ENDING_PATHS', 'Day', 'as_until', 'before_end', 'end_moment', 'parse_until']

#: A calendar day (``datetime.date``), named so a module whose day walks bind ``date`` as a loop variable can type
#: one without shadowing an import.
Day = date

#: The routes that honour ``until`` (the Categories page's reads).
ENDING_PATHS: Final = frozenset({'/feedback', '/feedback/urgent', '/feedback/search', '/feedback/entities',
                                 '/metrics/categories', '/metrics/sentiment'})
#: How far back a window may end: the ``days`` bound's own (shared/api.py ``validate_days``).
MAX_DAYS_BACK: Final = MAX_FEEDBACK_WINDOW_DAYS


def parse_until(value: object, today: date, *, path: str, review_basis: bool) -> date | None:
    """The day ``until`` names (None without one): a real ``YYYY-MM-DD`` from ``MAX_DAYS_BACK`` days ago to today.
    400 for anything else, on a route outside ``ENDING_PATHS`` and on the review-date basis."""
    if value is None or value == '':
        return None
    if path not in ENDING_PATHS:
        raise ValidationError('until is not supported on this route')
    if review_basis:
        raise ValidationError('until applies to the imported date: send it without date_basis=review')
    if not isinstance(value, str) or len(value) != 10:
        raise ValidationError('until must be a YYYY-MM-DD date')
    try:
        day = date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError('until must be a YYYY-MM-DD date') from exc
    if day > today or day < today - timedelta(days=MAX_DAYS_BACK):
        raise ValidationError(f'until must be a day from the last {MAX_DAYS_BACK} days, today at the latest')
    return day


def as_until(value: object) -> date | None:
    """``value`` when it is a day (what ``parse_until`` returned, kept on a request's context), else None."""
    return value if isinstance(value, date) and not isinstance(value, datetime) else None


def end_moment(until: date | None) -> datetime:
    """The moment a window ends at: noon UTC of ``until`` (any time of the day names it), or now without one."""
    if until is None:
        return datetime.now(UTC)
    return datetime.combine(until, time(12), tzinfo=UTC)


def before_end(items: Iterable[Mapping[str, Any]], until: date | None) -> list[Any]:
    """``items`` imported on ``until`` or before (their ``date``), all of them without one. With one, an item with no
    readable ``date`` is left out: it cannot be shown to be in the range."""
    rows = list(items)
    if until is None:
        return rows
    last = until.isoformat()
    return [item for item in rows if isinstance(item.get('date'), str) and item['date'][:10] <= last]

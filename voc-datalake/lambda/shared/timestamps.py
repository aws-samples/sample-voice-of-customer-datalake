"""Timestamp formats, decided once: the ``now`` writer (an aware UTC ISO-8601 string,
``2026-10-25T09:30:00.123456+00:00``), its reader (:func:`parse_iso`) and the stored ``YYYY-MM-DD`` day shape.

Every ``created_at`` / ``updated_at`` / ``started_at`` the platform stores is written through :func:`now_iso`, so
the format is decided once. ``lambda/shared`` ships in every Python bundle (plugins included), so every module
can import it. A test that freezes the time patches the caller's imported name (``patch.object(module,
'now_iso', return_value=...)``) or this module's ``datetime``.
"""
from __future__ import annotations

import re
from datetime import UTC, date, datetime
from typing import Final

#: A UTC time to the second, as ``strftime`` writes it (``2026-12-27T12:00:00Z``).
UTC_SECOND_FORMAT: Final = '%Y-%m-%dT%H:%M:%SZ'
#: A calendar day as every stored ``YYYY-MM-DD`` field spells it (the shape only, not a valid date).
ISO_DAY_RE: Final = re.compile(r'^\d{4}-\d{2}-\d{2}\Z')


def parse_iso(value: object) -> datetime | None:
    """An ISO-8601 timestamp as an aware datetime (a naive one is taken as UTC); None for anything else."""
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def iso_text(value: object) -> str | None:
    """``value`` when it is a string that reads as an ISO 8601 time, else None."""
    return value if isinstance(value, str) and parse_iso(value) is not None else None


def utc_iso(moment: datetime) -> str:
    """``moment`` in UTC, ISO 8601 (``isoformat``)."""
    return moment.astimezone(UTC).isoformat()


def utc_micro_stamp(moment: datetime) -> str:
    """``moment`` in UTC to the microsecond, ``Z``-suffixed (``2026-12-27T12:00:00.000000Z``)."""
    return moment.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%S.%fZ')


def second_stamp(moment: datetime) -> str:
    """``moment`` to the second as ``UTC_SECOND_FORMAT`` spells it (its own clock, not converted)."""
    return moment.strftime(UTC_SECOND_FORMAT)


def now_iso(now: datetime | None = None) -> str:
    """``now`` (default: the current time) as an ISO-8601 string; a naive or local ``now`` is taken as written."""
    return (now or datetime.now(UTC)).isoformat()


def utc_today() -> date:
    """Today's date in UTC. A caller keeps it under its own imported name as its test seam (``patch.object(module,
    '<name>', return_value=...)``)."""
    return datetime.now(UTC).date()


def utc_now() -> datetime:
    """The current time, aware, in UTC (a store's ``now`` seam by default)."""
    return datetime.now(UTC)


def months_between(first: str, last: str) -> list[str]:
    """Every month from ``first`` to ``last`` (``YYYY-MM``, both included), oldest first."""
    year, month = (int(part) for part in first.split('-'))
    end = tuple(int(part) for part in last.split('-'))
    months: list[str] = []
    while (year, month) <= end:
        months.append(f'{year:04d}-{month:02d}')
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months

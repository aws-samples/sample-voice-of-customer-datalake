"""The platform's retention defaults: every source's retention window and its legal basis, in one row (7.133.00).

docs/multi-workspace.md, "The retention windows' platform home" (projects 3h-M0c). Stored in voc-aggregates as
``PLATFORM#retention`` / ``config``::

    {windows: [{id, retention_days, retention_legal_basis}],   # one per source that has a window
     state: 'written' | 'stripped',                            # the upgrade step's progress (below)
     written_at, written_by, stripped_at?, updated_at, updated_by,
     born?, born_release?}                                     # a born deployment's row only (below)

It is the platform's setting, not the deployment's data or any workspace's: every scope's items take their window
from it, the deployment's and every workspace's alike (a workspace's profile holds no window,
shared/source_profiles.py ``_WORKSPACE_EMPTY_FIELDS``). A source with no entry has no window (kept forever). The
migration never moves it or cleans it up.

**Absent is not empty.** An absent row means the upgrade step (scripts/retention/move_windows.py) has not run yet:
every reader refuses by name (``RetentionDefaultsMissing``, a 503 the ingestion paths retry; the retention run fails
with ``RetentionWindowsNotMoved``, jobs/retention/handler.py, under its ``RetentionRunFailed`` alarm), logs it and
prints the ``RetentionDefaultsMissing`` metric. A row with no window is a
platform with no window. A deployment born on workspaces gets one at its first deploy, written ``stripped``
with no window, ``born: true`` and ``born_release`` (the release that wrote it, which a later save keeps; never
the row's last release), by lambda/custom_resources/retention_defaults_born.py (3h-S12a), never inferred from an
absent row.

**The upgrade's order.** Before 7.133.00 the windows lived in the deployment's source profiles (``SETTINGS#sources``).
The step writes this row from them (``state`` ``written``), waits the longest function timeout plus the profiles'
cache (scripts/retention/move_windows.py ``STRIP_WAIT_SECONDS``), so no invocation of the older code that reads windows from the profiles still runs,
and only then strips the two fields from ``SETTINGS#sources`` (``state`` ``stripped``). Until then a save of the
deployment's profiles keeps each stored window in place for that older code (``carried_windows``), and the windows'
own route refuses a change (``WindowsMoving``), so the two copies never disagree.

Until the migration's mark the windows are set by the deployment's admins (``GET``/``PUT
/settings/retention-windows``, api/settings_handler.py); after it, the platform admins (planned with the mark).
"""
from __future__ import annotations

import os
import re
import time
from collections.abc import Collection, Mapping
from decimal import Decimal
from typing import Any, Final

from shared.aws import get_dynamodb_resource
from shared.exceptions import ServiceUnavailableError
from shared.legal_basis import required_legal_basis
from shared.logging import logger, metrics

#: The names production code imports (the tests and scripts/retention/move_windows.py also read the row's key, its
#: states, the wait, ``stored_windows`` and ``holding_windows``).
__all__ = [
    'STATE_STRIPPED',
    'WINDOW_FIELDS',
    'WINDOW_UNKNOWN',
    'RetentionDefaultsMissing',
    'WindowsMoving',
    'cached_state',
    'cached_windows_or_none',
    'carried_windows',
    'clear_retention_defaults_cache',
    'load_windows',
    'read_row',
    'read_windows',
    'refused',
    'retention_days_of',
    'validate_windows',
    'with_platform_window',
]

RETENTION_DEFAULTS_KEY: Final = {'pk': 'PLATFORM#retention', 'sk': 'config'}
#: The two fields a window is made of, on a profile and in the row.
WINDOW_FIELDS: Final = ('retention_days', 'retention_legal_basis')
#: The mark on a merged profile whose window could not be read (its value the reason: ``absent``, ``corrupt``,
#: ``failed``): shared/source_policy.py ``archive_mode`` refuses such a profile where its window decides the mode.
WINDOW_UNKNOWN: Final = 'retention_window_unknown'
STATE_WRITTEN: Final = 'written'
STATE_STRIPPED: Final = 'stripped'
_STATES: Final = (STATE_WRITTEN, STATE_STRIPPED)
#: Radar's profile fields, never part of a workspace's profile (shared/source_profiles.py).
_RADAR_FIELDS: Final = ('radar_brand', 'radar_domains')

# `\Z`, not `$` (see shared.dimension_config.DIMENSION_KEY_RE): a source id, the one rule shared/source_profiles.py uses.
SOURCE_ID_RE: Final = re.compile(r'^[a-z0-9][a-z0-9_-]{0,47}\Z')
MIN_RETENTION_DAYS: Final = 30
MAX_RETENTION_DAYS: Final = 3650
#: At most one window per source profile the deployment may hold (shared/source_profiles.py ``MAX_SOURCE_PROFILES``).
MAX_WINDOWS: Final = 50

_CACHE_TTL_SECONDS: Final = 300
_ERROR_CACHE_TTL_SECONDS: Final = 30
#: The metric every refusal prints (namespace and service from Powertools).
MISSING_METRIC: Final = 'RetentionDefaultsMissing'

#: ``{windows, expires, state}``; ``state`` is ``ok``, ``absent`` (no row), ``corrupt`` or ``failed`` (the read
#: failed); ``windows`` is None unless ``ok``.
_cache: dict[str, Any] = {}


class RetentionDefaultsMissing(ServiceUnavailableError):
    """The platform's retention defaults are not there (the upgrade step has not run) or could not be read: no window
    can be applied, so the reader refuses rather than take "no row" for "no window" (client-safe message)."""

    def __init__(self) -> None:
        super().__init__('The retention windows are not available yet (the 7.133.00 upgrade step has not run); '
                         'please retry shortly')


class WindowsMoving(ServiceUnavailableError):
    """A change of a window while the upgrade step has written the row but not yet stripped the profiles: the older
    code still reads the profiles' copy, so the two would disagree (client-safe message)."""

    def __init__(self) -> None:
        super().__init__('The retention windows are moving to the platform (the 7.133.00 upgrade step); '
                         'they can be changed once it has finished, in about 20 minutes')


def refused(reason: str) -> RetentionDefaultsMissing:
    """The refusal to raise, logged and counted (``MISSING_METRIC``), never quoting a window. ``reason``: ``absent``,
    ``corrupt`` or ``failed``."""
    logger.error('The retention windows are not available', extra={'reason': reason})
    metrics.add_metric(name=MISSING_METRIC, unit='Count', value=1)
    return RetentionDefaultsMissing()


def retention_days_of(raw: object, what: str) -> int | None:
    """None (keep forever) or a whole number of days in range; a DynamoDB Decimal is accepted. ValueError with a
    client-safe message otherwise (a profile's check too, shared/source_profiles.py)."""
    if raw is None:
        return None
    if isinstance(raw, Decimal) and raw == raw.to_integral_value() and MIN_RETENTION_DAYS <= raw <= MAX_RETENTION_DAYS:
        return int(raw)
    if isinstance(raw, int) and not isinstance(raw, bool) and MIN_RETENTION_DAYS <= raw <= MAX_RETENTION_DAYS:
        return raw
    raise ValueError(f'{what} retention_days must be empty (keep forever) or a whole number '
                     f'from {MIN_RETENTION_DAYS} to {MAX_RETENTION_DAYS}')


def _window(entry: object, *, strict: bool) -> dict[str, Any] | None:
    """One normalised window ``{id, retention_days, retention_legal_basis}``, or None for an entry with no days.

    ``strict`` (a save): the basis is required, as a profile's was (shared/legal_basis.py). A stored window from a
    profile saved before 6.00.00 may have none: it keeps running, its audit rows reading "not recorded"."""
    if not isinstance(entry, Mapping):
        raise ValueError('Each retention window must be an object')
    source_id = entry.get('id')
    if not isinstance(source_id, str) or not SOURCE_ID_RE.match(source_id):
        raise ValueError('A retention window names a source id of 1-48 characters of a-z, 0-9, "_" or "-"')
    what = f'Source "{source_id}"'
    days = retention_days_of(entry.get('retention_days'), what)
    if days is None:
        return None
    raw_basis = entry.get('retention_legal_basis')
    if raw_basis is None or (isinstance(raw_basis, str) and not raw_basis.strip()):
        if strict:
            raise ValueError(f'{what} retention_legal_basis is required when retention_days is set')
        basis = None
    else:
        basis = required_legal_basis(raw_basis, f'{what} retention_legal_basis')
    return {'id': source_id, 'retention_days': days, 'retention_legal_basis': basis}


def _windows(value: object, *, strict: bool) -> dict[str, dict[str, Any]]:
    """``{source id: window}``; ValueError (client-safe) for a list that is not one, too long, or names a source
    twice."""
    if not isinstance(value, list):
        raise ValueError('windows must be a list')
    if len(value) > MAX_WINDOWS:
        raise ValueError(f'At most {MAX_WINDOWS} retention windows')
    out: dict[str, dict[str, Any]] = {}
    for entry in value:
        window = _window(entry, strict=strict)
        if window is None:
            continue
        if window['id'] in out:
            raise ValueError('Each source has at most one retention window')
        out[window['id']] = window
    return out


def validate_windows(value: object) -> list[dict[str, Any]]:
    """The windows a save sends, normalised and sorted by source id (an entry with no days dropped), or ValueError with
    a client-safe message: a basis is required with every window."""
    return [window for _id, window in sorted(_windows(value, strict=True).items())]


def read_row(table: Any) -> dict[str, Any] | None:
    """The stored row, strongly consistent, or None when it is absent. A DynamoDB error propagates."""
    item = table.get_item(Key=dict(RETENTION_DEFAULTS_KEY), ConsistentRead=True).get('Item')
    return dict(item) if isinstance(item, Mapping) else None


def stored_windows(row: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """A stored row's windows by source id; ValueError for a corrupt row (never read as "no window")."""
    if row.get('state') not in _STATES:
        raise ValueError('The retention defaults row names no known state')
    return _windows(row.get('windows'), strict=False)


def holding_windows(item: Mapping[str, Any] | None) -> list[str]:
    """The ids of the stored profiles (``item``, the deployment's ``SETTINGS#sources`` row) that still hold a window
    field with a value: the upgrade step's check after the strip (scripts/retention/move_windows.py), and the rule
    by which a born deployment's seed refuses (lambda/custom_resources/retention_defaults_born.py, an inline copy a
    test holds to this one)."""
    sources = (item or {}).get('sources')
    return [str(entry.get('id')) for entry in sources if isinstance(entry, Mapping)
            and any(entry.get(field) not in (None, '') for field in WINDOW_FIELDS)] if isinstance(sources, list) else []


def read_windows(row: Mapping[str, Any] | None) -> tuple[dict[str, dict[str, Any]] | None, str]:
    """``(windows by source id, '')`` of a stored ``row``, or ``(None, reason)`` when it is absent (``absent``) or
    corrupt (``corrupt``): the one rule every reader applies, without logging (``refused`` logs and counts)."""
    if row is None:
        return None, 'absent'
    try:
        return stored_windows(row), ''
    except ValueError:
        return None, 'corrupt'


def load_windows(table: Any, *, state: str | None = None) -> dict[str, dict[str, Any]]:
    """The platform's windows by source id, read uncached and strongly consistent (the retention run's and the
    windows route's reader). Refuses (``RetentionDefaultsMissing``) when the row is absent or corrupt, and, with
    ``state``, when the row is in another state (the retention run asks for ``stripped``: until the upgrade step's
    strip a rolled-back release could have changed the profiles' copy); a DynamoDB error propagates."""
    row = read_row(table)
    windows, reason = read_windows(row)
    if windows is None:
        raise refused(reason)
    if state is not None and (row or {}).get('state') != state:
        raise refused('moving')
    return windows


def clear_retention_defaults_cache() -> None:
    """Reset the container cache (tests, and the settings Lambda after a save)."""
    _cache.clear()


def cached_windows_or_none() -> dict[str, dict[str, Any]] | None:
    """The platform's windows from a per-container cache (``_CACHE_TTL_SECONDS``, a failed read
    ``_ERROR_CACHE_TTL_SECONDS``): the ingestion paths' reader (shared/source_profiles.py
    ``cached_source_profile_strict``, which refuses where the window matters). None when the row is absent, corrupt
    or unreadable (logged once per read for a failed one, not refused); with no ``AGGREGATES_TABLE`` (a local run)
    there is no window."""
    table_name = os.environ.get('AGGREGATES_TABLE', '')
    if not table_name:
        return {}
    now = time.time()
    if not _cache or now >= _cache['expires']:
        ttl = _CACHE_TTL_SECONDS
        try:
            windows, reason = read_windows(read_row(get_dynamodb_resource().Table(table_name)))
        except Exception:
            logger.exception('The retention defaults could not be read')
            windows, reason, ttl = None, 'failed', _ERROR_CACHE_TTL_SECONDS
        _cache.update(windows=windows, expires=now + ttl, state=reason or 'ok')
    return _cache['windows']


def cached_state() -> str:
    """Why the cached read answered no window (``absent``, ``corrupt``, ``failed``), or ``ok``."""
    return str(_cache.get('state', 'ok'))


def window_for(windows: Mapping[str, Mapping[str, Any]], source_id: str) -> dict[str, Any]:
    """``source_id``'s window as a profile's two fields: ``{retention_days: None, retention_legal_basis: None}`` when
    it has none."""
    window = windows.get(source_id) or {}
    return {field: window.get(field) for field in WINDOW_FIELDS}


def with_platform_window(profile: Mapping[str, Any], windows: Mapping[str, Mapping[str, Any]], *,
                         workspace: bool) -> dict[str, Any]:
    """``profile`` as every ingestion path applies it: its window and basis from the platform's row (``windows``),
    never from the profile; a workspace's (``workspace``) without a Radar brand as well. The one merge of
    shared/source_profiles.py ``cached_source_profile_strict`` and the upload's reader (shared/ingest_archive.py
    ``upload_profile``), so ``archive_mode`` keeps a raw copy per item wherever the window deletes item by item."""
    kept = {key: value for key, value in profile.items() if not (workspace and key in _RADAR_FIELDS)}
    return {**kept, **window_for(windows, str(profile['id']))}


def carried_windows(sources: list[dict[str, Any]], stored: Collection[Mapping[str, Any]],
                    row: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """The deployment's profiles as a save writes them: with no window once the upgrade step has stripped them
    (``row`` ``stripped``); before that, each profile with the window its stored profile of the same id holds, so the
    older code, which reads windows from the profiles until the step's wait is over, keeps seeing the same window."""
    if row is not None and row.get('state') == STATE_STRIPPED:
        return [{key: value for key, value in profile.items() if key not in WINDOW_FIELDS} for profile in sources]
    by_id = {str(profile.get('id')): profile for profile in stored}
    return [{**{key: value for key, value in profile.items() if key not in WINDOW_FIELDS},
             **{field: by_id.get(str(profile['id']), {}).get(field) for field in WINDOW_FIELDS}}
            for profile in sources]

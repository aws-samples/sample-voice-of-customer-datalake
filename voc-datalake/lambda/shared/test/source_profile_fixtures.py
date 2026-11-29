"""Seed `shared.source_profiles`' container cache so ingestion tests never read DynamoDB.

Every producer resolves its source's profile through ``cached_source_profile_strict``
(``shared/source_policy.py``). With ``AGGREGATES_TABLE`` set by the conftests that
would be a real ``GetItem``; seeding the cache stands in for the stored row.
"""
import os
from collections.abc import Generator, Iterator, Mapping
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

from shared import retention_defaults, source_profiles


def moved_windows(profiles: list[dict]) -> dict[str, dict]:
    """The platform's windows the upgrade step writes from ``profiles`` (shared/retention_defaults.py's shape)."""
    return {str(p['id']): {'id': str(p['id']), 'retention_days': p['retention_days'],
                           'retention_legal_basis': p.get('retention_legal_basis')}
            for p in profiles if p.get('retention_days') is not None}


def put_moved_windows(table: Any, profiles: list[dict]) -> None:
    """Write the platform's retention defaults row as the upgrade step leaves it (``stripped``) in ``table``, holding
    the windows ``profiles`` set: the stored state of a deployment on 7.133.00 whose profiles had those windows."""
    table.put_item(Item={**retention_defaults.RETENTION_DEFAULTS_KEY,
                         'windows': list(moved_windows(profiles).values()),
                         'state': retention_defaults.STATE_STRIPPED, 'written_at': '2026-11-28T00:00:00+00:00'})


@contextmanager
def seeded_source_profiles(profiles: list[dict] | None = None,
                           workspaces: Mapping[str, list[dict]] | None = None) -> Generator[None, None, None]:
    """Serve ``profiles`` (default: none configured) as the deployment's from the cache for the block, and
    ``workspaces`` (workspace id -> its profiles) as each workspace's; a workspace not named has none (its
    ``WS#{ws}#SETTINGS#sources`` row absent), never the deployment's.

    Nests: the previous cache state comes back on exit, so a test can seed its
    own profiles inside an autouse "no profiles" seeding.

    The platform's retention defaults (shared/retention_defaults.py, 7.133.00) are seeded too, as the upgrade step
    leaves them: each window ``profiles`` sets (``retention_days``, its basis) moved into the platform's row, which
    every scope's source takes. A test of the row itself (absent, empty, a window no profile names) seeds its cache
    or writes its row on its own.
    """
    previous = dict(source_profiles._cache)
    previous_windows = dict(retention_defaults._cache)
    previous_table = os.environ.get('AGGREGATES_TABLE')
    by_workspace = {ws: list(rows) for ws, rows in (workspaces or {}).items()}
    real_load = source_profiles.load_source_profiles
    real_load_settings = source_profiles.load_source_settings

    def load(table: object, scope: object = None) -> list[dict]:
        """A workspace's read answers its seeded profiles; the deployment's reads the table as before."""
        if scope is None:
            return real_load(table)
        return list(by_workspace.get(getattr(scope, 'ws', ''), []))

    def load_settings(table: object, scope: object = None) -> source_profiles.SourceSettings:
        """As ``load``, for the cache's reader: a seeded workspace never saved a default."""
        if scope is None:
            return real_load_settings(table)
        return source_profiles.SourceSettings(load(table, scope), None)

    # The cache is consulted only when a table is configured. The deployment's entry (no workspace).
    os.environ['AGGREGATES_TABLE'] = previous_table or 'test-aggregates'
    source_profiles._cache[None] = {'profiles': list(profiles or []), 'expires': float('inf'), 'failed': False}
    for ws, rows in by_workspace.items():
        source_profiles._cache[ws] = {'profiles': rows, 'expires': float('inf'), 'failed': False}
    retention_defaults._cache.clear()
    retention_defaults._cache.update(windows=moved_windows(profiles or []), expires=float('inf'), state='ok')
    try:
        with (patch.object(source_profiles, 'load_source_profiles', load),
              patch.object(source_profiles, 'load_source_settings', load_settings)):
            yield
    finally:
        source_profiles._cache.clear()
        source_profiles._cache.update(previous)
        retention_defaults._cache.clear()
        retention_defaults._cache.update(previous_windows)
        if previous_table is None:
            os.environ.pop('AGGREGATES_TABLE', None)
        else:
            os.environ['AGGREGATES_TABLE'] = previous_table


@contextmanager
def unreadable_source_profiles() -> Generator[None, None, None]:
    """The cache holds a FAILED read for the block, of the deployment's profiles and of the platform's retention
    windows (7.133.00): lenient readers get defaults, strict ones raise."""
    with seeded_source_profiles():
        source_profiles._cache[None]['failed'] = True
        retention_defaults._cache.update(windows=None, state='failed')
        yield


def unconfigured_upload_profile(_table: object, source_id: object = None, scope: object = None) -> dict:
    """Stand-in for ``shared.ingest_archive.upload_profile`` with no profiles stored (a workspace's: its default)."""
    return source_profiles.profile_for([], source_id if isinstance(source_id, str) and source_id else 'manual_import',
                                       default_pii=None, workspace=scope is not None)


def no_source_profiles() -> Iterator[None]:
    """Fixture body: "no profiles configured" for the whole test.

    Not decorated here, so each test module can register it under its own
    autouse fixture: ``_no_profiles = pytest.fixture(autouse=True)(no_source_profiles)``.
    """
    with seeded_source_profiles():
        yield

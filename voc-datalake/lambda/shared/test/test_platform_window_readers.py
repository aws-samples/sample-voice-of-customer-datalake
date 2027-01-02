"""The ingestion paths take a source's window from the platform's row, every scope's (7.133.00, projects 3h-M0c).

``cached_source_profile_strict`` (the raw copies, the plugins, the form import) and ``upload_profile`` (the manual
import) give the deployment's source and a workspace's the window ``PLATFORM#retention`` names, never one a
profile holds; with the row absent (the upgrade step has not run) the profile's window is marked unknown, a reader
of its PII policy is left alone, and ``archive_mode`` refuses a source that keeps personal data (its mode depends on
the window), the 503 its caller retries; a redact source keeps no raw copy whatever its window. Against moto; made-up
names only.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws

from shared import retention_defaults, source_profiles
from shared.ingest_archive import upload_profile
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED
from shared.source_policy import ARCHIVE_FILE, ARCHIVE_ITEM, ARCHIVE_NONE, archive_mode
from shared.source_profiles import SOURCES_SETTINGS_KEY, SourceProfilesUnavailable, cached_source_profile_strict
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SCOPE = WorkspaceScope(WS)
TABLE = 'reader-aggregates'
WINDOW = {'id': 'webscraper', 'retention_days': 90, 'retention_legal_basis': 'Contract clause 4'}
#: The deployment's profiles still hold an older window of their own (before the strip): no reader takes it.
DEPLOYMENT = [{'id': 'webscraper', 'label': 'Reviews', 'pii': 'allow', 'retention_days': 400,
               'retention_legal_basis': 'Old copy'},
              {'id': 'trail_forum', 'label': 'Forum', 'pii': 'redact'}]


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws(), patch.dict('os.environ', {'AGGREGATES_TABLE': TABLE}):
        source_profiles.clear_source_profiles_cache()
        retention_defaults.clear_retention_defaults_cache()
        aggregates = create_pk_sk_table(TABLE)
        aggregates.put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': DEPLOYMENT})
        aggregates.put_item(Item={**settings_key(WS, 'sources'), 'sources': [
            {'id': 'webscraper', 'label': 'Trail reviews', 'pii': 'allow'}]})
        yield aggregates
        source_profiles.clear_source_profiles_cache()
        retention_defaults.clear_retention_defaults_cache()


def _platform(table: Any, *windows: dict[str, Any]) -> None:
    table.put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': list(windows), 'state': STATE_STRIPPED,
                         'written_at': '2026-11-28T12:00:00+00:00'})


def _window(profile: dict[str, Any]) -> tuple[object, object]:
    return profile['retention_days'], profile['retention_legal_basis']


def test_the_deployments_source_takes_the_platform_window_not_its_profiles(table):
    _platform(table, WINDOW)
    assert _window(cached_source_profile_strict('webscraper')) == (90, 'Contract clause 4')


def test_a_workspaces_source_takes_the_platform_window(table):
    _platform(table, WINDOW)
    assert _window(cached_source_profile_strict('webscraper', SCOPE)) == (90, 'Contract clause 4')


def test_a_source_the_platform_row_names_no_window_for_keeps_its_data(table):
    _platform(table)
    assert archive_mode(cached_source_profile_strict('webscraper')) == ARCHIVE_FILE


@pytest.mark.usefixtures('table')
def test_an_absent_row_refuses_an_allow_source_of_the_deployment():
    """Where the window decides the archive mode (per item or a whole file): refused, the 503 the caller retries."""
    with pytest.raises(SourceProfilesUnavailable):
        archive_mode(cached_source_profile_strict('webscraper'))


@pytest.mark.usefixtures('table')
def test_an_absent_row_refuses_an_allow_source_of_a_workspace():
    with pytest.raises(SourceProfilesUnavailable):
        archive_mode(cached_source_profile_strict('webscraper', SCOPE))


@pytest.mark.usefixtures('table')
def test_an_absent_row_leaves_a_reader_of_the_pii_policy_alone():
    """A caller that reads no window (a form submission, the Data Explorer, a webhook's PII gate) gets the policy."""
    assert cached_source_profile_strict('webscraper')['pii'] == 'allow'


@pytest.mark.usefixtures('table')
def test_an_absent_row_answers_a_redact_source_with_no_window():
    profile = cached_source_profile_strict('trail_forum')
    assert (archive_mode(profile), _window(profile)) == (ARCHIVE_NONE, (None, None))


@pytest.mark.usefixtures('table')
def test_an_absent_row_is_counted_by_name_when_it_refuses():
    profile = cached_source_profile_strict('webscraper')
    with patch.object(retention_defaults.metrics, 'add_metric') as metric, pytest.raises(SourceProfilesUnavailable):
        archive_mode(profile)
    metric.assert_called_once_with(name='RetentionDefaultsMissing', unit='Count', value=1)


def test_an_upload_of_the_deployment_takes_the_platform_window(table):
    _platform(table, WINDOW)
    profile = upload_profile(table, 'webscraper')
    assert (archive_mode(profile), _window(profile)) == (ARCHIVE_ITEM, (90, 'Contract clause 4'))


def test_an_upload_in_a_workspace_takes_the_platform_window(table):
    _platform(table, WINDOW)
    assert _window(upload_profile(table, 'webscraper', SCOPE)) == (90, 'Contract clause 4')


def test_an_upload_with_the_row_absent_is_refused_for_an_allow_source(table):
    with pytest.raises(SourceProfilesUnavailable):
        archive_mode(upload_profile(table, 'webscraper'))


def test_an_upload_with_the_row_absent_goes_ahead_for_a_redact_source(table):
    assert archive_mode(upload_profile(table, 'trail_forum')) == ARCHIVE_NONE


def test_an_upload_with_a_corrupt_row_is_refused_for_an_allow_source(table):
    table.put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': 'not a list', 'state': STATE_STRIPPED})
    with pytest.raises(SourceProfilesUnavailable):
        archive_mode(upload_profile(table, 'webscraper'))

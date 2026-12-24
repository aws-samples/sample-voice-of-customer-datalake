"""The platform's retention defaults (7.133.00, projects 3h-M0c): one row, ``PLATFORM#retention`` / ``config``, every
source's window and its legal basis (shared/retention_defaults.py).

Against moto: an absent row is not an empty one (every reader refuses by name, logs it and counts it); an empty row
is no window; a corrupt row refuses too; a save requires a basis with each window and names a source at most once;
the merge takes the window from the row and never from the profile, and drops a workspace's Radar fields; a save of
the deployment's profiles keeps each stored window on its profile until the upgrade step has stripped them, and none
after. Made-up names only.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws

from shared import retention_defaults
from shared.retention_defaults import (
    RETENTION_DEFAULTS_KEY,
    STATE_STRIPPED,
    STATE_WRITTEN,
    RetentionDefaultsMissing,
    cached_windows_or_none,
    carried_windows,
    load_windows,
    validate_windows,
    with_platform_window,
)
from shared.test.moto_tables import create_pk_sk_table

TABLE = 'platform-aggregates'
TRAIL = {'id': 'trail_forum', 'retention_days': 90, 'retention_legal_basis': 'Forum terms, clause 4'}


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws(), patch.dict('os.environ', {'AGGREGATES_TABLE': TABLE}):
        retention_defaults.clear_retention_defaults_cache()
        yield create_pk_sk_table(TABLE)
        retention_defaults.clear_retention_defaults_cache()


def _row(table: Any, windows: list[dict[str, Any]], state: str = STATE_STRIPPED) -> None:
    table.put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': windows, 'state': state,
                         'written_at': '2026-11-28T12:00:00+00:00'})


def test_an_absent_row_refuses_by_name(table):
    with pytest.raises(RetentionDefaultsMissing):
        load_windows(table)


def test_an_absent_row_is_counted_for_the_alarm(table):
    with patch.object(retention_defaults.metrics, 'add_metric') as metric, pytest.raises(RetentionDefaultsMissing):
        load_windows(table)
    metric.assert_called_once_with(name='RetentionDefaultsMissing', unit='Count', value=1)


def test_an_empty_row_is_no_window(table):
    _row(table, [])
    assert load_windows(table) == {}


def test_a_row_names_each_sources_window(table):
    _row(table, [TRAIL])
    assert load_windows(table) == {'trail_forum': TRAIL}


def test_a_row_written_but_not_yet_stripped_is_read_as_well(table):
    _row(table, [TRAIL], STATE_WRITTEN)
    assert load_windows(table) == {'trail_forum': TRAIL}


def test_a_row_with_no_known_state_refuses(table):
    _row(table, [TRAIL], 'half-done')
    with pytest.raises(RetentionDefaultsMissing):
        load_windows(table)


def test_a_row_with_a_window_out_of_range_refuses(table):
    _row(table, [{**TRAIL, 'retention_days': 5}])
    with pytest.raises(RetentionDefaultsMissing):
        load_windows(table)


def test_a_window_stored_before_6_00_00_keeps_running_without_a_basis(table):
    _row(table, [{**TRAIL, 'retention_legal_basis': None}])
    assert load_windows(table)['trail_forum']['retention_legal_basis'] is None


def test_a_row_in_another_state_than_asked_refuses(table):
    """The retention run asks for ``stripped`` (jobs/retention/handler.py ``_retention_setup``)."""
    _row(table, [TRAIL], STATE_WRITTEN)
    with pytest.raises(RetentionDefaultsMissing):
        load_windows(table, state=STATE_STRIPPED)


@pytest.mark.usefixtures('table')
def test_the_cached_reader_answers_none_for_an_absent_row_without_refusing():
    with patch.object(retention_defaults.metrics, 'add_metric') as metric:
        assert cached_windows_or_none() is None
    metric.assert_not_called()


@pytest.mark.usefixtures('table')
def test_the_cached_reader_names_why_it_answered_none():
    cached_windows_or_none()
    assert retention_defaults.cached_state() == 'absent'


def test_the_cached_reader_names_a_corrupt_row(table):
    _row(table, [TRAIL], 'half-done')
    cached_windows_or_none()
    assert retention_defaults.cached_state() == 'corrupt'


def test_the_cached_reader_reads_the_row_once_within_its_ttl(table):
    _row(table, [TRAIL])
    assert cached_windows_or_none() == {'trail_forum': TRAIL}
    table.delete_item(Key=RETENTION_DEFAULTS_KEY)
    assert cached_windows_or_none() == {'trail_forum': TRAIL}


@pytest.mark.usefixtures('table')
def test_the_cached_reader_takes_a_failed_read_for_no_row():
    with patch.object(retention_defaults, 'read_row', side_effect=RuntimeError('throttled')):
        assert cached_windows_or_none() is None


def test_without_a_table_there_is_no_window():
    retention_defaults.clear_retention_defaults_cache()
    with patch.dict('os.environ', {'AGGREGATES_TABLE': ''}):
        assert cached_windows_or_none() == {}


def test_a_save_requires_a_basis_with_each_window():
    with pytest.raises(ValueError, match='retention_legal_basis is required'):
        validate_windows([{**TRAIL, 'retention_legal_basis': ' '}])


def test_a_save_names_each_source_at_most_once():
    with pytest.raises(ValueError, match='at most one retention window'):
        validate_windows([TRAIL, TRAIL])


def test_a_save_refuses_a_basis_holding_personal_data():
    with pytest.raises(ValueError, match='personal data'):
        validate_windows([{**TRAIL, 'retention_legal_basis': 'asked by someone@example.com'}])


def test_a_save_drops_an_entry_with_no_days_and_sorts_by_source():
    windows = validate_windows([{'id': 'zeta', 'retention_days': 30, 'retention_legal_basis': 'Terms'},
                                {'id': 'alpha', 'retention_days': None}, TRAIL])
    assert [window['id'] for window in windows] == ['trail_forum', 'zeta']


def test_the_merge_takes_the_window_from_the_row_never_from_the_profile():
    profile = {'id': 'trail_forum', 'pii': 'allow', 'retention_days': 400, 'retention_legal_basis': 'Old copy'}
    merged = with_platform_window(profile, {'trail_forum': TRAIL}, workspace=False)
    assert (merged['retention_days'], merged['retention_legal_basis']) == (90, 'Forum terms, clause 4')


def test_the_merge_gives_a_source_with_no_entry_no_window():
    profile = {'id': 'trail_forum', 'pii': 'allow', 'retention_days': 400, 'retention_legal_basis': 'Old copy'}
    merged = with_platform_window(profile, {}, workspace=False)
    assert (merged['retention_days'], merged['retention_legal_basis']) == (None, None)


def test_the_merge_drops_a_workspaces_radar_fields():
    profile = {'id': 'rival', 'pii': 'redact', 'radar_brand': 'Rival', 'radar_domains': ['rival.example']}
    assert 'radar_brand' not in with_platform_window(profile, {}, workspace=True)


def test_the_merge_keeps_the_deployments_radar_fields():
    profile = {'id': 'rival', 'pii': 'redact', 'radar_brand': 'Rival', 'radar_domains': ['rival.example']}
    assert with_platform_window(profile, {}, workspace=False)['radar_brand'] == 'Rival'


def test_a_save_before_the_strip_keeps_each_stored_window_on_its_profile():
    stored = [{'id': 'trail_forum', 'retention_days': 90, 'retention_legal_basis': 'Forum terms, clause 4'}]
    sent = [{'id': 'trail_forum', 'label': 'Forum', 'retention_days': None, 'retention_legal_basis': None}]
    written = carried_windows(sent, stored, {'state': STATE_WRITTEN})
    assert (written[0]['retention_days'], written[0]['retention_legal_basis']) == (90, 'Forum terms, clause 4')


def test_a_save_before_the_row_exists_keeps_each_stored_window_too():
    stored = [{'id': 'trail_forum', 'retention_days': 90, 'retention_legal_basis': 'Forum terms, clause 4'}]
    written = carried_windows([{'id': 'trail_forum', 'label': 'Forum'}], stored, None)
    assert written[0]['retention_days'] == 90


def test_a_save_after_the_strip_writes_no_window():
    stored = [{'id': 'trail_forum', 'retention_days': 90, 'retention_legal_basis': 'Forum terms, clause 4'}]
    written = carried_windows([{'id': 'trail_forum', 'label': 'Forum'}], stored, {'state': STATE_STRIPPED})
    assert written == [{'id': 'trail_forum', 'label': 'Forum'}]


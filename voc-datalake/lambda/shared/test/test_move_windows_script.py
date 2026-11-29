"""``scripts/retention/move_windows.py``: the 7.133.00 upgrade step that moves the retention windows to the platform's
row (projects 3h-M0c).

Against moto: a dry run writes nothing; ``--apply`` writes the row from the profiles' windows, waits the longest
function timeout plus the profiles' cache from the row's write (or the newest function's update), checks again, and
only then strips the two fields from the profiles and marks the row ``stripped``, in one transaction; a second run
answers ``already_moved``; it refuses an older release still live, a malformed row, corrupt profiles, a change during
the wait, and windows back in the profiles after the strip; an interrupted run resumes the wait; an AWS error exits
2 with its code. The script is loaded by path; made-up names only.
"""
from __future__ import annotations

import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import source_profiles
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED, STATE_WRITTEN
from shared.source_profiles import SOURCES_SETTINGS_KEY
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'move_windows.py'
CLOCK = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
DEPLOYED = CLOCK - timedelta(hours=1)
ROLE_SESSION = 'arn:aws:sts::111122223333:assumed-role/Operator/someone@example.com'
WINDOW = {'id': 'webscraper', 'retention_days': 90, 'retention_legal_basis': 'Contract clause 4'}
PROFILES = [{'id': 'webscraper', 'label': 'Reviews', 'pii': 'allow', 'retention_days': 90,
             'retention_legal_basis': 'Contract clause 4'},
            {'id': 'feedback_form', 'label': 'Forms', 'pii': 'allow'}]


@pytest.fixture(scope='module')
def script():
    module = load_module_from_path('move_windows', _SCRIPT)
    try:
        yield module
    finally:
        for name in ('move_windows', 'retention_common', 'scripts.projects.switch_projects', 'backfill_review_registries'):
            sys.modules.pop(name, None)


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        aggregates = create_pk_sk_table('aggregates')
        aggregates.put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': PROFILES, 'updated_at': '2026-11-01T00:00:00Z'})
        yield aggregates


class Clock:
    """The wall clock the step reads, moved on by its own sleep."""

    def __init__(self) -> None:
        self.now = CLOCK
        self.slept: list[float] = []

    def __call__(self) -> datetime:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += timedelta(seconds=seconds)


def _functions(version: str = '7.133.0', status: str = 'Successful', modified: datetime = DEPLOYED):
    return lambda: [{'name': 'voc-settings', 'version': version, 'status': status, 'last_modified': modified},
                    {'name': 'voc-retention', 'version': version, 'status': status, 'last_modified': modified}]


def _run(script, table, *, apply: bool = True, clock: Clock | None = None, **more: Any) -> dict[str, Any]:
    clock = clock or Clock()
    options = {'functions': _functions(), 'identity': lambda: ROLE_SESSION, **more}
    return script.run_move(table, apply=apply, clock=clock, sleep=clock.sleep, **options)


def _row(table) -> dict[str, Any]:
    """The stored row, ``{}`` when absent."""
    return table.get_item(Key=RETENTION_DEFAULTS_KEY, ConsistentRead=True).get('Item') or {}


def _profiles(table) -> list[dict[str, Any]]:
    return table.get_item(Key=SOURCES_SETTINGS_KEY, ConsistentRead=True)['Item']['sources']


def test_a_dry_run_writes_nothing(script, table):
    outcome = _run(script, table, apply=False)
    assert (outcome['status'], _row(table)) == ('planned', {})


def test_a_dry_run_counts_the_windows_it_would_move(script, table):
    assert _run(script, table, apply=False)['windows'] == 1


def test_the_step_moves_the_windows_to_the_platform_row(script, table):
    assert _run(script, table)['status'] == 'moved'
    assert _row(table)['windows'] == [WINDOW]


def test_the_step_strips_the_windows_from_the_profiles(script, table):
    _run(script, table)
    assert [sorted(profile) for profile in _profiles(table)] == [
        ['id', 'label', 'pii'], ['id', 'label', 'pii']]


def test_the_row_ends_stripped(script, table):
    _run(script, table)
    assert _row(table)['state'] == STATE_STRIPPED


def test_the_step_waits_the_longest_timeout_plus_the_cache_before_the_strip(script, table):
    clock = Clock()
    _run(script, table, clock=clock)
    assert clock.slept == [script.STRIP_WAIT_SECONDS]


def test_the_wait_counts_from_a_function_updated_after_the_row(script, table):
    clock = Clock()
    later = CLOCK + timedelta(minutes=5)
    _run(script, table, clock=clock, functions=_functions(modified=later))
    assert clock.slept == [script.STRIP_WAIT_SECONDS + 300]


def test_the_row_records_who_ran_it_without_the_session_name(script, table):
    _run(script, table)
    assert _row(table)['written_by'] == 'arn:aws:iam::111122223333:role/Operator'


def test_a_second_run_answers_already_moved(script, table):
    _run(script, table)
    assert _run(script, table)['status'] == 'already_moved'


def test_an_older_release_still_live_is_refused_before_anything_is_written(script, table):
    outcome = _run(script, table, functions=_functions(version='7.114.0'))
    assert (outcome['status'], outcome['reason'], _row(table)) == ('refused', 'code_not_live', {})


def test_an_update_not_yet_applied_is_refused(script, table):
    assert _run(script, table, functions=_functions(status='InProgress'))['reason'] == 'code_not_live'


def test_no_function_reading_the_table_is_refused(script, table):
    assert _run(script, table, functions=list)['reason'] == 'code_not_live'


def test_a_malformed_row_is_refused(script, table):
    table.put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': 'half-done', 'windows': []})
    assert _run(script, table)['reason'] == 'row_malformed'


def test_a_written_row_without_its_time_is_refused_as_malformed(script, table):
    table.put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': STATE_WRITTEN, 'windows': [WINDOW]})
    assert _run(script, table)['reason'] == 'row_malformed'


def test_corrupt_profiles_are_refused_and_nothing_is_written(script, table):
    table.put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [{'id': 'Not A Source'}]})
    outcome = _run(script, table)
    assert (outcome['reason'], _row(table)) == ('profiles_corrupt', {})


def test_a_deploy_during_the_wait_is_refused_and_nothing_is_stripped(script, table):
    calls = iter([_functions()(), _functions(modified=CLOCK + timedelta(minutes=1))()])
    outcome = _run(script, table, functions=lambda: next(calls))
    assert outcome['reason'] == 'changed_during_move'
    assert _profiles(table)[0]['retention_days'] == 90


def test_a_window_changed_during_the_wait_is_refused_and_nothing_is_stripped(script, table):
    clock = Clock()

    def sleep(seconds: float) -> None:
        clock.sleep(seconds)
        table.put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [{**PROFILES[0], 'retention_days': 120}],
                             'updated_at': '2026-11-28T12:05:00Z'})

    outcome = script.run_move(table, apply=True, clock=clock, sleep=sleep, functions=_functions(),
                              identity=lambda: ROLE_SESSION)
    assert (outcome['reason'], _row(table)['state']) == ('changed_during_move', STATE_WRITTEN)


def test_a_rerun_after_a_changed_window_writes_the_row_again(script, table):
    table.put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': STATE_WRITTEN, 'windows': [{**WINDOW, 'retention_days': 30}],
                         'written_at': CLOCK.isoformat()})
    _run(script, table)
    assert _row(table)['windows'] == [WINDOW]


def test_an_interrupted_run_resumes_the_wait_where_it_stopped(script, table):
    written = CLOCK - timedelta(minutes=12)
    table.put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': STATE_WRITTEN, 'windows': [WINDOW],
                         'written_at': written.isoformat()})
    clock = Clock()
    _run(script, table, clock=clock)
    assert clock.slept == [script.STRIP_WAIT_SECONDS - 12 * 60]


def test_the_wait_is_the_longest_function_timeout_plus_the_profiles_cache(script):
    assert script.STRIP_WAIT_SECONDS == 15 * 60 + 5 * 60


def test_the_waits_cache_term_is_the_profiles_cache_time(script):
    """Review finding: the wait copies the profiles' cache time; raising that one alone would strip too early."""
    assert script.PROFILES_CACHE_SECONDS == source_profiles._CACHE_TTL_SECONDS


def test_a_profile_save_between_the_check_and_the_strip_is_not_overwritten(script, table):
    """The strip's transaction is conditioned on the profiles row as read: a save in between cancels it."""
    real = script._strip

    def strip_after_a_save(aggregates, row, item, now):
        aggregates.update_item(Key=SOURCES_SETTINGS_KEY, UpdateExpression='SET updated_at = :at',
                               ExpressionAttributeValues={':at': '2026-11-28T12:30:00Z'})
        return real(aggregates, row, item, now)

    script._strip = strip_after_a_save
    try:
        outcome = _run(script, table)
    finally:
        script._strip = real
    assert (outcome['reason'], _row(table)['state']) == ('changed_during_move', STATE_WRITTEN)


def test_windows_back_in_the_profiles_after_the_strip_are_named(script, table):
    _run(script, table)
    table.put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': PROFILES})
    outcome = _run(script, table)
    assert (outcome['reason'], outcome['sources']) == ('windows_in_profiles', ['webscraper'])


def test_a_deployment_with_no_profiles_gets_an_empty_row(script, table):
    table.delete_item(Key=SOURCES_SETTINGS_KEY)
    _run(script, table)
    assert (_row(table)['windows'], _row(table)['state']) == ([], STATE_STRIPPED)


def test_an_aws_error_is_reported_with_its_code(script):
    broken = MagicMock()
    broken.get_item.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'GetItem')
    outcome = _run(script, broken)
    assert (outcome['status'], outcome['error_code'], script.exit_code(outcome)) == (
        'error', 'AccessDeniedException', 2)


@pytest.mark.parametrize(('status', 'code'), [('planned', 0), ('moved', 0), ('already_moved', 0), ('refused', 1)])
def test_the_exit_codes(script, status, code):
    assert script.exit_code({'status': status}) == code


class _Lambda:
    """A stand-in Lambda client: ``pages`` of ListFunctions, and each function's configuration by name."""

    def __init__(self, pages: list[list[dict[str, Any]]], configs: dict[str, dict[str, Any]]) -> None:
        self.pages, self.configs, self.markers = pages, configs, []

    def list_functions(self, **kwargs: Any) -> dict[str, Any]:
        self.markers.append(kwargs.get('Marker'))
        index = int(kwargs.get('Marker') or 0)
        more = {'NextMarker': str(index + 1)} if index + 1 < len(self.pages) else {}
        return {'Functions': self.pages[index], **more}

    def get_function_configuration(self, FunctionName: str) -> dict[str, Any]:
        return self.configs[FunctionName]


def _listed(name: str, table: str = 'aggregates') -> dict[str, Any]:
    return {'FunctionName': name, 'Environment': {'Variables': {'AGGREGATES_TABLE': table}}}


def _config(version: str | None) -> dict[str, Any]:
    variables = {'AGGREGATES_TABLE': 'aggregates', **({'APP_VERSION': version} if version else {})}
    return {'Environment': {'Variables': variables}, 'LastUpdateStatus': 'Successful',
            'LastModified': '2026-11-28T10:00:00.000+0000'}


def test_the_readers_are_listed_across_every_page(script):
    client = _Lambda([[_listed('voc-a')], [_listed('voc-b'), _listed('voc-other', 'another-table')]],
                     {'voc-a': _config('7.133.0'), 'voc-b': _config('7.133.0')})
    assert [each['name'] for each in script.aggregates_readers(client, 'aggregates')] == ['voc-a', 'voc-b']


def test_a_reader_with_no_app_version_is_not_live(script):
    client = _Lambda([[_listed('voc-a')]], {'voc-a': _config(None)})
    assert 'names none' in script.not_live(script.aggregates_readers(client, 'aggregates'))


def test_a_readers_last_update_is_read_as_a_time(script):
    client = _Lambda([[_listed('voc-a')]], {'voc-a': _config('7.133.0')})
    [reader] = script.aggregates_readers(client, 'aggregates')
    assert reader['last_modified'] == datetime(2026, 11, 28, 10, 0, tzinfo=UTC)


def test_the_summary_never_prints_a_basis(script, table):
    assert 'Contract clause 4' not in script.summary(_run(script, table))

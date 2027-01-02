"""The daily retention run takes its windows and legal bases from the platform's row (7.133.00, projects 3h-M0c).

``_retention_setup`` reads ``PLATFORM#retention`` (shared/retention_defaults.py), never a source profile's window:
an absent row (the upgrade step has not run) or a corrupt one fails the run by name, ``RetentionWindowsNotMoved``,
before it reads or deletes anything, with what to do on its audit row and the run's alarm metric; an empty row is a
run with no window; a profile's own window, left before the strip, deletes nothing. Against moto.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import handler, registries
from jobs.retention.test.conftest import days_ago
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED, STATE_WRITTEN
from shared.source_profiles import SOURCES_SETTINGS_KEY


def _seed(aws, feedback_id: str, source: str, date: str) -> None:
    aws['feedback'].put_item(Item={'pk': f'SOURCE#{source}', 'sk': f'FEEDBACK#{feedback_id}',
                                   'feedback_id': feedback_id, 'source_id': feedback_id, 'source_platform': source,
                                   'date': date})


def _ids(aws) -> set[str]:
    return {item['feedback_id'] for item in aws['feedback'].scan()['Items']}


def old_and_fresh_run(aws, worker_context, seed: Callable[[Any, str, str, str], object] = _seed) -> dict[str, Any]:
    """A daily retention run over two ``tickets`` items, ``old`` (31 days) and ``fresh`` (29 days), put by ``seed``:
    its answer."""
    seed(aws, 'old', 'tickets', days_ago(31))
    seed(aws, 'fresh', 'tickets', days_ago(29))
    return handler.handle_event({'mode': 'retention'}, worker_context)


def _platform(aws, *windows: dict) -> None:
    aws['aggregates'].put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': list(windows), 'state': STATE_STRIPPED,
                                     'written_at': '2026-11-28T00:00:00+00:00'})


def _audit(aws) -> dict:
    [row] = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#retention'))['Items']
    return row


def test_an_absent_row_fails_the_run_by_name_without_deleting(aws, worker_context):
    _seed(aws, 'old', 'tickets', days_ago(4000))
    assert handler.handle_event({'mode': 'retention'}, worker_context)['status'] == 'failed'
    assert _ids(aws) == {'old'}


def test_an_absent_row_says_what_to_do_on_the_audit_row(aws, worker_context):
    handler.handle_event({'mode': 'retention'}, worker_context)
    assert _audit(aws)['error'].startswith('Run failed (RetentionWindowsNotMoved): the retention windows have not '
                                           'moved to the platform yet, or their move has not finished: run '
                                           'scripts/retention/move_windows.py')


def test_a_row_the_upgrade_step_has_not_finished_fails_the_run_without_deleting(aws, worker_context):
    """Until the strip (``written``) the profiles still hold a copy a rolled-back release may have changed."""
    window = {'id': 'tickets', 'retention_days': 30, 'retention_legal_basis': 'Terms'}
    aws['aggregates'].put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': STATE_WRITTEN, 'windows': [window],
                                     'written_at': '2026-11-28T00:00:00+00:00'})
    _seed(aws, 'old', 'tickets', days_ago(400))
    assert (handler.handle_event({'mode': 'retention'}, worker_context)['status'], _ids(aws)) == ('failed', {'old'})


@pytest.mark.usefixtures('aws')
def test_an_absent_row_prints_the_runs_alarm_metric(worker_context):
    with patch.object(registries, 'emit') as emit:
        handler.handle_event({'mode': 'retention'}, worker_context)
    emit.assert_any_call(registries.FAILED_METRIC, 'RetentionWindowsNotMoved')


def test_the_platform_window_deletes_what_is_older_than_its_cutoff(aws, worker_context):
    _platform(aws, {'id': 'tickets', 'retention_days': 30, 'retention_legal_basis': 'Support terms'})
    result = old_and_fresh_run(aws, worker_context)
    assert (result['status'], _ids(aws)) == ('completed', {'fresh'})


def test_the_run_records_the_platform_windows_basis(aws, worker_context):
    _platform(aws, {'id': 'tickets', 'retention_days': 30, 'retention_legal_basis': 'Support terms'})
    handler.handle_event({'mode': 'retention'}, worker_context)
    assert _audit(aws)['legal_bases'] == {'tickets': 'Support terms'}


def test_a_window_moved_without_a_basis_is_recorded_as_not_recorded(aws, worker_context):
    _platform(aws, {'id': 'tickets', 'retention_days': 30, 'retention_legal_basis': None})
    handler.handle_event({'mode': 'retention'}, worker_context)
    assert _audit(aws)['legal_bases'] == {'tickets': 'not recorded (set before 6.00.00)'}


def test_a_profiles_own_window_deletes_nothing(aws, worker_context):
    _platform(aws)
    aws['aggregates'].put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [
        {'id': 'tickets', 'retention_days': 30, 'retention_legal_basis': 'Old copy'}]})
    _seed(aws, 'old', 'tickets', days_ago(400))
    result = handler.handle_event({'mode': 'retention'}, worker_context)
    assert (result['status'], _ids(aws)) == ('completed', {'old'})

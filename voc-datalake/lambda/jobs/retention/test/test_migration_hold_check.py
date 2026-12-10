"""voc-retention's check at M3's hold's end (7.534.00, jobs/retention/migration_hold.py ``check_hold``): the hold's
one-time schedule invokes the worker in ``migration_hold_check`` mode with the hold it was made for, and the worker
prints ``MigrationHoldPastMax`` once only while M3's freeze row stands with that holder and that end, past it; after
the lift, for another run's or a hold recorded again, or before the end, nothing. A failed read is counted, then
raises. The metric has its own alarm (shared/ops_alerts.py)."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from jobs.retention import handler, migration_hold
from shared import ops_alerts
from shared.migration_freeze import FREEZE_KEY

M3 = 'migration-m3-run555'
NOW = datetime.now(UTC)
UNTIL = (NOW - timedelta(minutes=1)).isoformat()   # the end the schedule was made for, just passed


def _row(aws: dict[str, Any], **changed: str) -> None:
    aws['workspaces'].put_item(Item={**FREEZE_KEY, 'holder': M3, 'frozen_at': (NOW - timedelta(hours=3)).isoformat(),
                                     'held_at': (NOW - timedelta(hours=1, minutes=1)).isoformat(), 'hold_until': UNTIL,
                                     **changed})


def _event(**changed: str) -> dict[str, str]:
    return {'mode': 'migration_hold_check', 'freeze_holder': M3, 'hold_until': UNTIL, **changed}


def _emitted(capsys) -> list[dict[str, Any]]:
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()
            if line.startswith('{') and 'MigrationHoldPastMax' in line]


def test_firing_while_the_hold_stands_past_its_end_emits_once(aws, capsys):
    _row(aws)
    assert migration_hold.check_hold(aws['workspaces'], _event(), NOW) == {'status': 'hold_past_max'}
    [line] = _emitted(capsys)
    assert (line['MigrationHoldPastMax'], line['error_type']) == (1, 'hold_past_max')


def test_firing_after_the_lift_emits_nothing(aws, capsys):
    assert migration_hold.check_hold(aws['workspaces'], _event(), NOW) == {'status': 'nothing_to_do'}
    assert _emitted(capsys) == []


def test_a_freeze_row_of_another_run_emits_nothing(aws, capsys):
    _row(aws, holder='migration-m3-other')
    assert migration_hold.check_hold(aws['workspaces'], _event(), NOW)['status'] == 'nothing_to_do'
    assert _emitted(capsys) == []


def test_a_hold_recorded_again_since_emits_nothing(aws, capsys):
    """The row's hold is another than the schedule's (a hold put again moves the schedule too)."""
    _row(aws, hold_until=(NOW + timedelta(hours=1)).isoformat())
    assert migration_hold.check_hold(aws['workspaces'], _event(), NOW)['status'] == 'nothing_to_do'
    assert _emitted(capsys) == []


def test_before_its_end_it_emits_nothing(aws, capsys):
    ahead = (NOW + timedelta(minutes=5)).isoformat()
    _row(aws, hold_until=ahead)
    assert migration_hold.check_hold(aws['workspaces'], _event(hold_until=ahead), NOW)['status'] == 'nothing_to_do'
    assert _emitted(capsys) == []


def test_an_event_naming_no_hold_emits_nothing(aws, capsys):
    _row(aws)
    assert migration_hold.check_hold(aws['workspaces'], {'mode': 'migration_hold_check'}, NOW)['status'] == (
        'nothing_to_do')
    assert migration_hold.check_hold(None, _event(), NOW)['status'] == 'nothing_to_do'   # no voc-workspaces
    assert _emitted(capsys) == []


def test_an_end_that_cannot_be_read_emits_nothing(aws, capsys):
    _row(aws, hold_until='not-a-time')
    assert migration_hold.check_hold(aws['workspaces'], _event(hold_until='not-a-time'), NOW)['status'] == (
        'nothing_to_do')
    assert _emitted(capsys) == []


def test_an_event_naming_no_hold_reads_nothing():
    table = MagicMock()
    events: list[dict[str, Any]] = [{'mode': 'migration_hold_check'}, {**_event(), 'freeze_holder': None},
                                    {**_event(), 'hold_until': None}]
    for event in events:
        assert migration_hold.check_hold(table, event, NOW)['status'] == 'nothing_to_do'
    table.get_item.assert_not_called()


def test_a_failed_read_is_counted_then_raises(capsys):
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'GetItem')
    with pytest.raises(ClientError):
        migration_hold.check_hold(table, _event(), NOW)
    [line] = _emitted(capsys)
    assert line['error_type'] == 'hold_unread'   # the alarm fails closed: the worker never retries


def test_the_handler_routes_the_schedules_event_to_the_check(aws, capsys):
    _row(aws)
    assert handler.handle_event(_event(), MagicMock()) == {'status': 'hold_past_max'}
    assert len(_emitted(capsys)) == 1


def test_the_metric_has_its_own_alarm_by_the_workers_service():
    targets = ops_alerts.load_targets({'OPS_ALERTS_TOPIC_ARN': 'arn:aws:sns:us-east-1:123456789012:voc-ops-alarms',
                                       'OPS_ALERTS_ALARM_PREFIX': 'voc-alerts',
                                       'OPS_ALERTS_RETENTION_SERVICE': 'voc-retention'})
    assert targets is not None
    [alarm] = [d for d in ops_alerts.alarm_definitions(targets)
               if d['AlarmName'] == 'voc-alerts-migration-hold-past-max']
    assert (alarm['Namespace'], alarm['MetricName'], alarm['Dimensions']) == (
        'VoC', migration_hold.HOLD_PAST_MAX_METRIC, [{'Name': 'service', 'Value': 'voc-retention'}])
    assert (alarm['Threshold'], alarm['TreatMissingData']) == (0, 'notBreaching')
    assert 'resume the cut-over or roll it back' in alarm['AlarmDescription']
    assert ops_alerts.MIGRATION_HOLD_PAST_MAX_METRIC == migration_hold.HOLD_PAST_MAX_METRIC


def test_an_event_whose_end_cannot_be_read_reads_nothing():
    """7.540.00: the event's end is read first; an end no time names no hold, so the row is never read."""
    table = MagicMock()
    assert migration_hold.check_hold(table, _event(hold_until='not-a-time'), NOW)['status'] == 'nothing_to_do'
    table.get_item.assert_not_called()


def test_a_hold_past_its_cap_alarms_even_when_its_recorded_end_is_ahead(aws, capsys):
    """The check reads the end as the take does (capped at held_at plus four hours): past the cap it alarms."""
    far = (NOW + timedelta(hours=20)).isoformat()
    _row(aws, held_at=(NOW - timedelta(hours=5)).isoformat(), hold_until=far)
    assert migration_hold.check_hold(aws['workspaces'], _event(hold_until=far), NOW) == {'status': 'hold_past_max'}
    assert len(_emitted(capsys)) == 1

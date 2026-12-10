"""``scripts/workspaces/migrate_hold_alarm.py`` (7.534.00, the alarm at M3's hold's end): one one-time EventBridge
Scheduler entry per hold, at its end in UTC, deleting itself once run, its target voc-retention's hold check with the
hold it was made for; put again for the same freeze it moves, deleted once gone; found from the deployment's
resources, none for a deployment built before it. Against moto."""
from __future__ import annotations

import json
from collections.abc import Iterator
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

HOLDER = 'migration-m3-run555'
UNTIL = '2026-12-07T21:30:00+00:00'
GROUP = 'voc-migration-holds'
RESOURCES = [
    {'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'RetentionWorkerRetention1A2B3C4D',
     'PhysicalResourceId': 'voc-retention'},
    {'ResourceType': 'AWS::IAM::Role', 'LogicalResourceId': 'RetentionWorkerMigrationHoldSchedulerRole1A2B3C4D',
     'PhysicalResourceId': 'VocProcessing-HoldRole'},
    {'ResourceType': 'AWS::Scheduler::ScheduleGroup', 'LogicalResourceId': 'RetentionWorkerMigrationHoldSchedules',
     'PhysicalResourceId': GROUP},
]


@pytest.fixture(scope='module', name='alarm')
def alarm_script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_hold_alarm', repo_root() / 'scripts' / 'workspaces' / 'migrate_hold_alarm.py',
                             ('migrate_hold_alarm',))


def _aws() -> Any:
    return SimpleNamespace(client=lambda name: boto3.client(name, region_name='us-east-1'))


def _wired(alarm: ModuleType) -> Any:
    boto3.client('scheduler', region_name='us-east-1').create_schedule_group(Name=GROUP)
    wired = alarm.alarm_for(_aws(), RESOURCES)
    assert wired is not None
    return wired


def _schedules(group: str = GROUP) -> list[dict[str, Any]]:
    return boto3.client('scheduler', region_name='us-east-1').list_schedules(GroupName=group)['Schedules']


def test_one_schedule_at_the_holds_end_its_target_the_retention_check(alarm):
    with mock_aws():
        wired = _wired(alarm)
        assert wired.put(HOLDER, UNTIL) is True
        [listed] = _schedules()
        schedule = boto3.client('scheduler', region_name='us-east-1').get_schedule(Name=listed['Name'], GroupName=GROUP)
        assert schedule['Name'] == 'm3-hold-' + HOLDER
        assert (schedule['ScheduleExpression'], schedule['ScheduleExpressionTimezone']) == ('at(2026-12-07T21:30:00)',
                                                                                            'UTC')
        assert schedule['ActionAfterCompletion'] == 'DELETE'   # nothing left once it has run
        target = schedule['Target']
        assert target['Arn'].endswith(':function:voc-retention')
        assert target['RoleArn'].endswith(':role/VocProcessing-HoldRole')
        assert json.loads(target['Input']) == {'mode': 'migration_hold_check', 'freeze_holder': HOLDER,
                                               'hold_until': UNTIL}


def test_a_hold_put_again_for_the_same_freeze_moves_its_one_schedule(alarm):
    with mock_aws():
        wired = _wired(alarm)
        wired.put(HOLDER, UNTIL)
        assert wired.put(HOLDER, '2026-12-07T22:00:00+00:00') is True
        [listed] = _schedules()
        schedule = boto3.client('scheduler', region_name='us-east-1').get_schedule(Name=listed['Name'], GroupName=GROUP)
        assert schedule['ScheduleExpression'] == 'at(2026-12-07T22:00:00)'


def test_a_resume_or_an_unfreeze_deletes_it_and_a_second_delete_is_fine(alarm):
    with mock_aws():
        wired = _wired(alarm)
        wired.put(HOLDER, UNTIL)
        deleted = wired.delete(HOLDER)
        assert deleted is True
        assert _schedules() == []
        deleted = wired.delete(HOLDER)
        assert deleted is True   # already gone (run, or deleted): nothing to do


def test_another_aws_error_on_delete_answers_false_never_raises(alarm):
    scheduler = MagicMock()
    scheduler.delete_schedule.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'DeleteSchedule')
    deleted = alarm.HoldAlarm(scheduler, GROUP, 'arn:fn', 'arn:role').delete(HOLDER)
    assert deleted is False


def test_a_put_the_scheduler_refuses_answers_false(alarm):
    scheduler = MagicMock()
    scheduler.create_schedule.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException'}}, 'CreateSchedule')
    assert alarm.HoldAlarm(scheduler, GROUP, 'arn:fn', 'arn:role').put(HOLDER, UNTIL) is False


def test_a_deployment_without_the_alarms_resources_has_no_alarm(alarm):
    for missing in range(len(RESOURCES)):
        resources = [resource for index, resource in enumerate(RESOURCES) if index != missing]
        assert alarm.alarm_for(MagicMock(), resources) is None


def test_the_end_is_written_in_utc(alarm):
    assert alarm.at_expression('2026-12-07T23:30:00+02:00') == 'at(2026-12-07T21:30:00)'


def test_an_end_within_a_second_is_rounded_up_never_due_before_it(alarm):
    """The check answers nothing before the end: a schedule due a fraction early would stay silent."""
    assert alarm.at_expression('2026-12-07T21:29:59.500000+00:00') == 'at(2026-12-07T21:30:00)'


def test_a_holder_that_makes_no_schedule_name_is_refused(alarm):
    with pytest.raises(ValueError, match='schedule name'):
        alarm.schedule_name('x' * 60)


def test_the_check_mode_is_the_retention_workers(alarm):
    from jobs.retention import migration_hold
    assert alarm.MODE_HOLD_CHECK == migration_hold.MODE_HOLD_CHECK

"""M3's hold alarm (7.534.00; docs/multi-workspace.md "The cut-over mark", step 6): one one-time EventBridge Scheduler
entry per hold, at its end.

``run --hold`` (scripts/workspaces/migrate_opening.py ``_hold``) puts it before it records the hold on the freeze row:
in the deployment's hold group (lib/stacks/retention-hold-alarm.ts), named for the freeze's holder, ``at`` the
hold's end in UTC, deleting itself once run (``ActionAfterCompletion`` DELETE). It invokes voc-retention in
``migration_hold_check`` mode with the hold it was made for (lambda/jobs/retention/migration_hold.py
``check_hold``), which prints ``MigrationHoldPastMax`` (its own alarm) only while that hold still stands past
its end. ``resume`` (once step 7 has opened writes) deletes it (``unfreeze`` has none: it lifts before any
mark). Nothing runs unless a hold outlives
its end: then one invocation.

The operator needs ``scheduler:CreateSchedule``, ``scheduler:UpdateSchedule`` and ``scheduler:DeleteSchedule`` on
the group's schedules and ``iam:PassRole`` on its one role (TENETS.md tenet 6's row). IAM cannot hold a schedule's input to the check's event,
so together they amount to invoking voc-retention with any event: grant them only to a principal that may already
(M3's operator, who also writes the deployment's tables). A deployment without the group or the role (built before
7.534.00) has no alarm: ``alarm_for`` answers None, and a held run stops ``hold_alarm_not_set`` before it records
the hold.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

#: The schedule's name: this prefix and the freeze's holder (``migration-m3-<run>``), at most 64 characters.
SCHEDULE_PREFIX: Final = 'm3-hold-'
#: voc-retention's mode for the alarm's check (lambda/jobs/retention/migration_hold.py ``MODE_HOLD_CHECK``).
MODE_HOLD_CHECK: Final = 'migration_hold_check'
#: The deployment's resources, by their CloudFormation logical id's start (lib/stacks/retention-worker.ts's
#: ``RetentionWorker`` construct, LOCKSTEP with lib/stacks/retention-hold-alarm.test.ts): the worker, the scheduler's
#: role and the hold group. Each is the one resource of its kind whose id starts so (none, or two: no alarm), its
#: physical id the worker's function name, the role's name and the group's name (what CloudFormation's Ref gives).
WORKER_LOGICAL_PREFIX: Final = 'RetentionWorkerRetention'
ROLE_LOGICAL_PREFIX: Final = 'RetentionWorkerMigrationHoldSchedulerRole'
GROUP_LOGICAL_PREFIX: Final = 'RetentionWorkerMigrationHoldSchedules'
#: The schedule's own retries of a failed invocation (the worker itself never retries).
RETRIES: Final = 2


def schedule_name(freeze_holder: str) -> str:
    """The hold's schedule's name: one per freeze (a hold recorded again replaces it)."""
    name = SCHEDULE_PREFIX + freeze_holder
    if len(name) > 64 or not name.replace('-', '').replace('_', '').replace('.', '').isalnum():
        raise ValueError('the freeze holder makes no schedule name')
    return name


def schedule_input(freeze_holder: str, hold_until: str) -> str:
    """The worker's event: the check's mode and the hold it was made for."""
    return json.dumps({'mode': MODE_HOLD_CHECK, 'freeze_holder': freeze_holder, 'hold_until': hold_until},
                      sort_keys=True)


def at_expression(hold_until: str) -> str:
    """``at(…)`` for the hold's end, in UTC, rounded up to the second (``hold_until`` is an ISO time with its offset
    and its microseconds): never due before the end the check compares against."""
    end = datetime.fromisoformat(hold_until).astimezone(UTC)
    if end.microsecond:
        end = end.replace(microsecond=0) + timedelta(seconds=1)
    return f'at({end:%Y-%m-%dT%H:%M:%S})'


@dataclass(frozen=True)
class HoldAlarm:
    """The deployment's hold alarm: the scheduler's client, the group, and the target's and the role's ARNs."""

    scheduler: Any
    group: str
    worker_arn: str
    role_arn: str

    def put(self, freeze_holder: str, hold_until: str) -> bool:
        """The hold's one schedule at its end (put again over its own name: a hold recorded again moves it); False
        on any AWS error (the held run stops before it records the hold). A holder that makes no schedule name raises
        ``ValueError`` (``new_holder``'s never does)."""
        request = {
            'Name': schedule_name(freeze_holder), 'GroupName': self.group,
            'ScheduleExpression': at_expression(hold_until), 'ScheduleExpressionTimezone': 'UTC',
            'FlexibleTimeWindow': {'Mode': 'OFF'}, 'ActionAfterCompletion': 'DELETE', 'State': 'ENABLED',
            'Target': {'Arn': self.worker_arn, 'RoleArn': self.role_arn,
                       'Input': schedule_input(freeze_holder, hold_until),
                       'RetryPolicy': {'MaximumRetryAttempts': RETRIES}},
        }
        try:
            try:
                self.scheduler.create_schedule(**request)
            except ClientError as error:
                if error.response.get('Error', {}).get('Code') != 'ConflictException':
                    raise
                self.scheduler.update_schedule(**request)
        except (ClientError, BotoCoreError):
            return False
        return True

    def delete(self, freeze_holder: str) -> bool:
        """The hold's schedule gone: True when deleted or already gone (run, or never made), False on another AWS
        error (it then fires and finds the hold lifted, printing nothing)."""
        try:
            self.scheduler.delete_schedule(Name=schedule_name(freeze_holder), GroupName=self.group)
        except ClientError as error:
            return error.response.get('Error', {}).get('Code') == 'ResourceNotFoundException'
        except BotoCoreError:
            return False
        return True


def _physical(resources: Sequence[dict[str, Any]], kind: str, logical_prefix: str) -> str | None:
    found = [str(resource.get('PhysicalResourceId') or '') for resource in resources
             if resource.get('ResourceType') == kind and str(resource.get('LogicalResourceId', '')).startswith(
                 logical_prefix)]
    return found[0] if len(found) == 1 and found[0] else None


def alarm_for(aws: Any, resources: Sequence[dict[str, Any]]) -> HoldAlarm | None:
    """The deployment's hold alarm from its stacks' resources (the worker, the role, the group), or None when one is
    missing (a deployment built before 7.534.00). The account comes from the operator's own credentials."""
    worker = _physical(resources, 'AWS::Lambda::Function', WORKER_LOGICAL_PREFIX)
    role = _physical(resources, 'AWS::IAM::Role', ROLE_LOGICAL_PREFIX)
    group = _physical(resources, 'AWS::Scheduler::ScheduleGroup', GROUP_LOGICAL_PREFIX)
    if worker is None or role is None or group is None:
        return None
    scheduler = aws.client('scheduler')
    region = scheduler.meta.region_name
    identity = aws.client('sts').get_caller_identity()   # an AWS error raises: the wiring answers it
    account = str(identity['Account'])
    partition = str(identity['Arn']).split(':')[1]
    return HoldAlarm(scheduler, group, f'arn:{partition}:lambda:{region}:{account}:function:{worker}',
                     f'arn:{partition}:iam::{account}:role/{role}')

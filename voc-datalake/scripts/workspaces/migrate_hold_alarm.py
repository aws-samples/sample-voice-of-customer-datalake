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

(7.603.00, precondition (j)) **The freeze check**, a second one-time schedule in the same group, for a freeze left
standing by a run that died: an applied run puts it just before its freeze row lands (``FREEZE_CHECK_AFTER`` ahead),
and pushes it forward on its renewals (a dead man's switch: migrate_cutover.py ``FreezeCheckWiring``; the timing,
docs/multi-workspace.md (j), and the constants below): after any renewal it is due later than the lock goes stale, so
when it fires a run that stopped renewing has lost the lock. Its check (``migration_freeze_check``,
lambda/jobs/retention/migration_hold.py ``check_freeze``) prints the hold alarm's metric as ``freeze_left_standing``
only while that freeze still stands with no hold recorded and no live holder of the lock. The run deletes it once its
freeze is lifted or its hold recorded (the hold's own alarm then covers it); a freeze kept under a mark with no hold
keeps it, which is the case it is for.

The operator needs ``scheduler:CreateSchedule``, ``scheduler:UpdateSchedule`` and ``scheduler:DeleteSchedule`` on
the group's schedules and ``iam:PassRole`` on its one role (TENETS.md tenet 6's row). IAM cannot hold a schedule's input to the check's event,
so together they amount to invoking voc-retention with any event: grant them only to a principal that may already
(M3's operator, who also writes the deployment's tables). A deployment without the group or the role (built before
7.534.00) has no alarm: ``alarm_for`` answers None, and a held run stops ``hold_alarm_not_set`` before it records
the hold.
"""
from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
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
#: (7.603.00) The freeze check: its name's prefix, the worker's mode, how far ahead a put makes it due, and when a
#: renewal pushes it again (once due within ``FREEZE_CHECK_PUSH_WITHIN``: about twice an hour). The push threshold is
#: past the lock's staleness (an hour after its last renewal, shared/source_erasure.py ``STALE_AFTER``) with a quarter
#: of an hour to spare, so a check does not fire while a dead run's lock still reads live (but for the double fault
#: docs/multi-workspace.md (j) writes down).
FREEZE_SCHEDULE_PREFIX: Final = 'm3-freeze-'
MODE_FREEZE_CHECK: Final = 'migration_freeze_check'
FREEZE_CHECK_AFTER: Final = timedelta(minutes=105)
FREEZE_CHECK_PUSH_WITHIN: Final = timedelta(minutes=75)


def _named(prefix: str, freeze_holder: str) -> str:
    """A schedule's name for a freeze: ``prefix`` and its holder, at most 64 characters of the scheduler's own."""
    name = prefix + freeze_holder
    if len(name) > 64 or not name.replace('-', '').replace('_', '').replace('.', '').isalnum():
        raise ValueError('the freeze holder makes no schedule name')
    return name


def schedule_name(freeze_holder: str) -> str:
    """The hold's schedule's name: one per freeze (a hold recorded again replaces it)."""
    return _named(SCHEDULE_PREFIX, freeze_holder)


def freeze_schedule_name(freeze_holder: str) -> str:
    """(7.603.00) The freeze check's schedule's name: one per freeze (put again over itself on each push)."""
    return _named(FREEZE_SCHEDULE_PREFIX, freeze_holder)


def freeze_check_input(freeze_holder: str) -> str:
    """(7.603.00) The worker's event for the freeze check: its mode and the freeze it was made for."""
    return json.dumps({'mode': MODE_FREEZE_CHECK, 'freeze_holder': freeze_holder}, sort_keys=True)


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
        return self._put(schedule_name(freeze_holder), hold_until, schedule_input(freeze_holder, hold_until))

    def put_freeze_check(self, freeze_holder: str, due: str) -> bool:
        """(7.603.00) The freeze check's one schedule, due at ``due`` (an ISO time with its offset), put again over
        its own name on each push; False on any AWS error."""
        return self._put(freeze_schedule_name(freeze_holder), due, freeze_check_input(freeze_holder))

    def delete_freeze_check(self, freeze_holder: str) -> bool:
        """(7.603.00) The freeze check's schedule gone (as ``delete``): True when deleted or already gone."""
        return self._delete(freeze_schedule_name(freeze_holder))

    def _put(self, name: str, due: str, target_input: str) -> bool:
        request = {
            'Name': name, 'GroupName': self.group,
            'ScheduleExpression': at_expression(due), 'ScheduleExpressionTimezone': 'UTC',
            'FlexibleTimeWindow': {'Mode': 'OFF'}, 'ActionAfterCompletion': 'DELETE', 'State': 'ENABLED',
            'Target': {'Arn': self.worker_arn, 'RoleArn': self.role_arn, 'Input': target_input,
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
        return self._delete(schedule_name(freeze_holder))

    def _delete(self, name: str) -> bool:
        try:
            self.scheduler.delete_schedule(Name=name, GroupName=self.group)
        except ClientError as error:
            return error.response.get('Error', {}).get('Code') == 'ResourceNotFoundException'
        except BotoCoreError:
            return False
        return True


def physical_id(resources: Sequence[Mapping[str, Any]], kind: str, logical_prefix: str) -> str | None:
    """The one resource of ``kind`` whose logical id starts ``logical_prefix``: its physical id, or None (none, or
    two; migration_counters.py finds the aggregator so too)."""
    found = [str(resource.get('PhysicalResourceId') or '') for resource in resources
             if resource.get('ResourceType') == kind and str(resource.get('LogicalResourceId', '')).startswith(
                 logical_prefix)]
    return found[0] if len(found) == 1 and found[0] else None


def alarm_for(aws: Any, resources: Sequence[dict[str, Any]]) -> HoldAlarm | None:
    """The deployment's hold alarm from its stacks' resources (the worker, the role, the group), or None when one is
    missing (a deployment built before 7.534.00). The account comes from the operator's own credentials."""
    worker = physical_id(resources, 'AWS::Lambda::Function', WORKER_LOGICAL_PREFIX)
    role = physical_id(resources, 'AWS::IAM::Role', ROLE_LOGICAL_PREFIX)
    group = physical_id(resources, 'AWS::Scheduler::ScheduleGroup', GROUP_LOGICAL_PREFIX)
    if worker is None or role is None or group is None:
        return None
    scheduler = aws.client('scheduler')
    region = scheduler.meta.region_name
    identity = aws.client('sts').get_caller_identity()   # an AWS error raises: the wiring answers it
    account = str(identity['Account'])
    partition = str(identity['Arn']).split(':')[1]
    return HoldAlarm(scheduler, group, f'arn:{partition}:lambda:{region}:{account}:function:{worker}',
                     f'arn:{partition}:iam::{account}:role/{role}')

"""M1 under M3's own freeze leaves out the schedules M3 made for its own run (7.610.00; the Mac VoC's 18:16 of 12-16:
on b-, every ``run --apply`` refused ``schedules``): the freeze check (``m3-freeze-<holder>``, put just before its freeze
row lands) and the hold's end (``m3-hold-<holder>``), in the hold group (scripts/workspaces/migrate_hold_alarm.py).

Before, M1 read every schedule group of the stacks as one entry, ``<group> (n made at run time)``, which no cleared
name can match, so the run's own freeze check made M1 under its own freeze refuse. Now, under M3's own lock (the lock
this run's, ``own_lock_holder``), the hold group's schedules named for this run's holder, or for the M3 freeze row it
resumed while it holds the lock, are left out and named in the check's detail; any other holder's, and every schedule
of any other group, refuses as before. The group is read as M1 reads it (``readers_for``'s ``schedules``), the run's
schedules put by the real ``HoldAlarm``.
"""
from __future__ import annotations

import importlib
from typing import Any
from unittest.mock import MagicMock

import pytest

from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_default_script import NOW, VERSION, _check, _readers

M3 = 'migration-m3-run1'
FIRST = 'migration-m3-run0'   # an earlier run whose freeze this one resumes
HOLD_GROUP = 'b-voc-migration-holds-111122223333-eu-west-1'
REACTIONS_GROUP = 'b-voc-engineering-reactions-111122223333-eu-west-1'
RESOURCES = [
    {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucketA1B2C3D4', 'PhysicalResourceId': 'raw'},
    {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'S3ImportBucketA1B2C3D4', 'PhysicalResourceId': 'import'},
    {'ResourceType': 'AWS::Scheduler::ScheduleGroup', 'LogicalResourceId': 'RetentionWorkerMigrationHoldSchedulesA1B2C3D4',
     'PhysicalResourceId': HOLD_GROUP},
    {'ResourceType': 'AWS::Scheduler::ScheduleGroup', 'LogicalResourceId': 'EngineeringReactionsGroupA1B2C3D4',
     'PhysicalResourceId': REACTIONS_GROUP},
]
TABLES = {'projects': 'p', 'workspaces': 'w', 'aggregates': 'a'}
FAMILY_TABLES = dict.fromkeys(('voc-aggregates', 'voc-conversations', 'voc-memory', 'voc-jobs', 'voc-agents'), 't')


@pytest.fixture(scope='module', name='script')
def migrate_default_script():
    yield from loaded_script('migrate_default', repo_root() / 'scripts' / 'workspaces' / 'migrate_default.py',
                             ('migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler'))


class Scheduler:
    """EventBridge Scheduler as M3 and M1 call it: schedules kept by group and name."""

    def __init__(self) -> None:
        self.schedules: dict[tuple[str, str], str] = {}

    def create_schedule(self, **request: Any) -> None:
        self.schedules[(request['GroupName'], request['Name'])] = request['State']

    update_schedule = create_schedule

    def delete_schedule(self, *, Name: str, GroupName: str) -> None:
        self.schedules.pop((GroupName, Name), None)

    def list_schedules(self, *, GroupName: str, MaxResults: int, NextToken: str | None = None) -> dict[str, Any]:
        del MaxResults, NextToken
        return {'Schedules': [{'Name': name, 'State': state} for (group, name), state in sorted(self.schedules.items())
                              if group == GroupName]}


def _aws(scheduler: Scheduler) -> MagicMock:
    aws = MagicMock()
    aws.client.side_effect = lambda name: scheduler if name == 'scheduler' else MagicMock()
    return aws


def _alarm(script, scheduler: Scheduler):
    """The run's hold alarm, as migrate_cutover.py builds it (``alarm_for``'s fields; the ARNs are the target's)."""
    del script   # loaded first: its folder is on the path, as for M3's run
    return importlib.import_module('migrate_hold_alarm').HoldAlarm(
        scheduler, HOLD_GROUP, 'arn:aws:lambda:eu-west-1:1:function:w', 'arn:aws:iam::1:role/r')


def _schedules(script, scheduler: Scheduler, *, own: str | None = M3, freeze: str | None = M3, lock: str | None = M3):
    """The schedules check of M1 run by M3 (``own``) under its freeze row (``freeze``'s) and lock (``lock``'s), the
    group read as M1's own wiring reads it: (passed, detail)."""
    wired = script.readers_for(_aws(scheduler), RESOURCES, TABLES, 'b', FAMILY_TABLES, now=lambda: NOW)
    readers = _readers(script, schedules=wired.schedules, freeze_holder=lambda: freeze, lock_holder=lambda: lock)
    report = script.run_dry_run(readers, version=VERSION, clean=True, not_yet=[], now=lambda: NOW, own_lock_holder=own)
    row = _check(report, 'schedules')
    return row['passed'], str(row['detail'])


def test_the_runs_own_freeze_check_and_hold_end_are_left_out_under_its_own_freeze_named(script):
    """(a) and (d): the applied run's order, its freeze check put before its freeze row lands, its hold's end put at
    the hold; then M1 under that freeze and lock reads the group as it does, and passes, naming both."""
    scheduler = Scheduler()
    alarm = _alarm(script, scheduler)
    assert alarm.put_freeze_check(M3, '2026-12-16T19:40:00+00:00') is True
    assert alarm.put(M3, '2026-12-16T20:00:00+00:00') is True

    passed, detail = _schedules(script, scheduler)

    assert (passed, 'm3-freeze-migration-m3-run1' in detail, 'm3-hold-migration-m3-run1' in detail) == (True, True, True)


def test_another_holders_freeze_check_in_the_hold_group_still_refuses(script):
    """(b) A schedule named for no freeze this run holds is not its own: it refuses, counted, never named."""
    scheduler = Scheduler()
    _alarm(script, scheduler).put_freeze_check('migration-m3-other', '2026-12-16T19:40:00+00:00')

    passed, detail = _schedules(script, scheduler)

    assert (passed, 'made at run time' in detail, 'migration-m3-other' in detail) == (False, True, False)


def test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze(script):
    """(c) Only the hold group's schedules can be the run's own: another group's refuses as before, its count named."""
    scheduler = Scheduler()
    _alarm(script, scheduler).put_freeze_check(M3, '2026-12-16T19:40:00+00:00')
    scheduler.create_schedule(GroupName=REACTIONS_GROUP, Name=f'm3-freeze-{M3}', State='ENABLED')

    passed, detail = _schedules(script, scheduler)

    assert (passed, 'EngineeringReactionsGroup (1 made at run time)' in detail) == (False, True)


def test_a_resumed_freezes_check_is_left_out_while_this_run_holds_the_lock_and_refuses_when_it_does_not(script):
    """M3 resuming an earlier run's freeze puts the check for that row's own holder (migrate_cutover.py
    ``_standing_freeze``): under the lock this run holds, it is the run's own; with the lock another's, it refuses."""
    scheduler = Scheduler()
    _alarm(script, scheduler).put_freeze_check(FIRST, '2026-12-16T19:40:00+00:00')

    held = _schedules(script, scheduler, freeze=FIRST, lock=M3)
    not_held = _schedules(script, scheduler, freeze=FIRST, lock='migration-m3-run2')

    assert (held[0], not_held[0]) == (True, False)


def test_before_any_freeze_m1_leaves_out_nothing(script):
    """Run alone (no ``own_lock_holder``), M1 counts the hold group's schedules as any group's, as before."""
    scheduler = Scheduler()
    _alarm(script, scheduler).put_freeze_check(M3, '2026-12-16T19:40:00+00:00')

    passed, _detail = _schedules(script, scheduler, own=None, freeze=None, lock=None)

    assert passed is False

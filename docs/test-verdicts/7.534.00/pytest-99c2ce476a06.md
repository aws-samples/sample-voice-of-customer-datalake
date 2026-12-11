---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_deployment_without_the_alarms_resources_has_no_alarm
digest: d0bfec3b0e5b7be1db1876ca2912e80b22a995a2c671677c9878415477dfa967
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over: the alarm at the hold's end (the design's step 6; decided 2026-12-10). `run --hold` puts one one-time EventBridge Scheduler entry at the hold's end; voc-retention's check raises an alarm only if the hold still stands then. It costs nothing unless a hold outlives its end: then one invocation. The cut-over's `run --apply` and `resume --apply` stay refused.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_deployment_without_the_alarms_resources_has_no_alarm
```

## Break

In `voc-datalake/scripts/workspaces/migrate_hold_alarm.py`, `if worker is None or role is None or group is None:` became `if worker is None:; if role is None or group is None:  # voc-eval3 break; return HoldAlarm(None, '', '', '')`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -119,8 +119,10 @@
     worker = _physical(resources, 'AWS::Lambda::Function', WORKER_LOGICAL_PREFIX)
     role = _physical(resources, 'AWS::IAM::Role', ROLE_LOGICAL_PREFIX)
     group = _physical(resources, 'AWS::Scheduler::ScheduleGroup', GROUP_LOGICAL_PREFIX)
-    if worker is None or role is None or group is None:
+    if worker is None:
         return None
+    if role is None or group is None:  # voc-eval3 break
+        return HoldAlarm(None, '', '', '')
     scheduler = aws.client('scheduler')
     region = scheduler.meta.region_name
     identity = aws.client('sts').get_caller_identity()   # an AWS error raises: the wiring answers it
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_a_deployment_without_the_alarms_resources_has_no_alarm __________
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py:109: in test_a_deployment_without_the_alarms_resources_has_no_alarm
    assert alarm.alarm_for(MagicMock(), resources) is None
E   AssertionError: assert HoldAlarm(scheduler=None, group='', worker_arn='', role_arn='') is None
E    +  where HoldAlarm(scheduler=None, group='', worker_arn='', role_arn='') = <function alarm_for at 0xe2256e245d20>(<MagicMock id='248650386388512'>, [{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'RetentionWorkerRetention1A2B3C4D', 'PhysicalResourceI...duleGroup', 'LogicalResourceId': 'RetentionWorkerMigrationHoldSchedules', 'PhysicalResourceId': 'voc-migration-holds'}])
E    +    where <function alarm_for at 0xe2256e245d20> = <module 'migrate_hold_alarm' from '<scratch>/voc-datalake/scripts/workspaces/migrate_hold_alarm.py'>.alarm_for
E    +    and   <MagicMock id='248650386388512'> = MagicMock()
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_deployment_without_the_alarms_resources_has_no_alarm
============================== 1 failed in 0.31s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]

============================== 1 passed in 0.29s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]

============================== 1 passed in 0.29s ===============================
```

## Reasons

`test_a_deployment_without_the_alarms_resources_has_no_alarm`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

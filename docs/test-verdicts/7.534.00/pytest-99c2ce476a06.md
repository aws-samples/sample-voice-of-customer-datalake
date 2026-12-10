---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_deployment_without_the_alarms_resources_has_no_alarm
digest: 4179bc422b32cb06698eb224b5595bd445af587a278fb73daa2277e2d6cfe074
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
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

The test file run on this break; its section, red at its own assertion:

```
_________ test_a_deployment_without_the_alarms_resources_has_no_alarm __________
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py:109: in test_a_deployment_without_the_alarms_resources_has_no_alarm
    assert alarm.alarm_for(MagicMock(), resources) is None
E   AssertionError: assert HoldAlarm(scheduler=None, group='', worker_arn='', role_arn='') is None
E    +  where HoldAlarm(scheduler=None, group='', worker_arn='', role_arn='') = <function alarm_for at 0xe823c7d0dbc0>(<MagicMock id='255240359797360'>, [{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'RetentionWorkerRetention1A2B3C4D', 'PhysicalResourceI...duleGroup', 'LogicalResourceId': 'RetentionWorkerMigrationHoldSchedules', 'PhysicalResourceId': 'voc-migration-holds'}])
E    +    where <function alarm_for at 0xe823c7d0dbc0> = <module 'migrate_hold_alarm' from '<scratch>/voc-datalake/scripts/workspaces/migrate_hold_alarm.py'>.alarm_for
E    +    and   <MagicMock id='255240359797360'> = MagicMock()

FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_deployment_without_the_alarms_resources_has_no_alarm
========================= 1 failed, 9 passed in 0.67s ==========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]

============================== 1 passed in 0.31s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]

============================== 1 passed in 0.31s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]

============================== 1 passed in 0.31s ===============================
```

## Reasons

`test_a_deployment_without_the_alarms_resources_has_no_alarm`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).

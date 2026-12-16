---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_deployment_without_the_alarms_resources_has_no_alarm
digest: f6027f8caf5a3eb843cdd5b9807abf94c8f95fbb5e2f598152a9faecd9aa7f7d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
@@ -172,8 +172,10 @@
     worker = physical_id(resources, 'AWS::Lambda::Function', WORKER_LOGICAL_PREFIX)
     role = physical_id(resources, 'AWS::IAM::Role', ROLE_LOGICAL_PREFIX)
     group = physical_id(resources, 'AWS::Scheduler::ScheduleGroup', GROUP_LOGICAL_PREFIX)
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py:109: in test_a_deployment_without_the_alarms_resources_has_no_alarm
E   AssertionError: assert HoldAlarm(scheduler=None, group='', worker_arn='', role_arn='') is None
E    +  where HoldAlarm(scheduler=None, group='', worker_arn='', role_arn='') = <function alarm_for at 0xed2765454250>(<MagicMock id='260753455413776'>, [{'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'RetentionWorkerRetention1A2B3C4D', 'PhysicalResourceI...duleGroup', 'LogicalResourceId': 'RetentionWorkerMigrationHoldSchedules', 'PhysicalResourceId': 'voc-migration-holds'}])
E    +    where <function alarm_for at 0xed2765454250> = <module 'migrate_hold_alarm' from 'voc-datalake/scripts/workspaces/migrate_hold_alarm.py'>.alarm_for
E    +    and   <MagicMock id='260753455413776'> = MagicMock()
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_deployment_without_the_alarms_resources_has_no_alarm
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `migrate_hold_alarm.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_deployment_without_the_alarms_resources_has_no_alarm`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change, with only the context that places it once in today's file (the lines around it moved); the Red and Green above are this run's.

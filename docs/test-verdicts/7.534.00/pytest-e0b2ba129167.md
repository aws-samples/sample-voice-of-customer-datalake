---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_put_the_scheduler_refuses_answers_false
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_put_the_scheduler_refuses_answers_false
```

## Break

In `voc-datalake/scripts/workspaces/migrate_hold_alarm.py`, `return False` became `return True  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -139,7 +139,7 @@
                     raise
                 self.scheduler.update_schedule(**request)
         except (ClientError, BotoCoreError):
-            return False
+            return True  # voc-eval3 break
         return True
 
     def delete(self, freeze_holder: str) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py:103: in test_a_put_the_scheduler_refuses_answers_false
E   AssertionError: assert True is False
E    +  where True = put('migration-m3-run555', '2026-12-07T21:30:00+00:00')
E    +    where put = HoldAlarm(scheduler=<MagicMock id='272532985853136'>, group='voc-migration-holds', worker_arn='arn:fn', role_arn='arn:role').put
E    +      where HoldAlarm(scheduler=<MagicMock id='272532985853136'>, group='voc-migration-holds', worker_arn='arn:fn', role_arn='arn:role') = <class 'migrate_hold_alarm.HoldAlarm'>(<MagicMock id='272532985853136'>, 'voc-migration-holds', 'arn:fn', 'arn:role')
E    +        where <class 'migrate_hold_alarm.HoldAlarm'> = <module 'migrate_hold_alarm' from 'voc-datalake/scripts/workspaces/migrate_hold_alarm.py'>.HoldAlarm
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_put_the_scheduler_refuses_answers_false
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `migrate_hold_alarm.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_put_the_scheduler_refuses_answers_false`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

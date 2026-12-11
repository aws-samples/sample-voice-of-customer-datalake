---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_put_the_scheduler_refuses_answers_false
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_put_the_scheduler_refuses_answers_false
```

## Break

In `voc-datalake/scripts/workspaces/migrate_hold_alarm.py`, `return False` became `return True  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -91,7 +91,7 @@
                     raise
                 self.scheduler.update_schedule(**request)
         except (ClientError, BotoCoreError):
-            return False
+            return True  # voc-eval3 break
         return True
 
     def delete(self, freeze_holder: str) -> bool:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________________ test_a_put_the_scheduler_refuses_answers_false ________________
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py:103: in test_a_put_the_scheduler_refuses_answers_false
    assert alarm.HoldAlarm(scheduler, GROUP, 'arn:fn', 'arn:role').put(HOLDER, UNTIL) is False
E   AssertionError: assert True is False
E    +  where True = put('migration-m3-run555', '2026-12-07T21:30:00+00:00')
E    +    where put = HoldAlarm(scheduler=<MagicMock id='269495022776880'>, group='voc-migration-holds', worker_arn='arn:fn', role_arn='arn:role').put
E    +      where HoldAlarm(scheduler=<MagicMock id='269495022776880'>, group='voc-migration-holds', worker_arn='arn:fn', role_arn='arn:role') = <class 'migrate_hold_alarm.HoldAlarm'>(<MagicMock id='269495022776880'>, 'voc-migration-holds', 'arn:fn', 'arn:role')
E    +        where <class 'migrate_hold_alarm.HoldAlarm'> = <module 'migrate_hold_alarm' from '<scratch>/voc-datalake/scripts/workspaces/migrate_hold_alarm.py'>.HoldAlarm
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_a_put_the_scheduler_refuses_answers_false
============================== 1 failed in 0.34s ===============================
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

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]

============================== 1 passed in 0.42s ===============================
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

`test_a_put_the_scheduler_refuses_answers_false`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

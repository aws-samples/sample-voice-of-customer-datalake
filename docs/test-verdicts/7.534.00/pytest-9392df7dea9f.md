---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_the_check_mode_is_the_retention_workers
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_the_check_mode_is_the_retention_workers
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/scripts/workspaces/migrate_hold_alarm.py`, `MODE_HOLD_CHECK: Final = 'migration_hold_check'` became `MODE_HOLD_CHECK: Final = 'migration_hold'  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
--- a/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
+++ b/voc-datalake/scripts/workspaces/migrate_hold_alarm.py
@@ -40,7 +40,7 @@
 #: The schedule's name: this prefix and the freeze's holder (``migration-m3-<run>``), at most 64 characters.
 SCHEDULE_PREFIX: Final = 'm3-hold-'
 #: voc-retention's mode for the alarm's check (lambda/jobs/retention/migration_hold.py ``MODE_HOLD_CHECK``).
-MODE_HOLD_CHECK: Final = 'migration_hold_check'
+MODE_HOLD_CHECK: Final = 'migration_hold'  # voc-eval3 break
 #: The deployment's resources, by their CloudFormation logical id's start (lib/stacks/retention-worker.ts's
 #: ``RetentionWorker`` construct, LOCKSTEP with lib/stacks/retention-hold-alarm.test.ts): the worker, the scheduler's
 #: role and the hold group. Each is the one resource of its kind whose id starts so (none, or two: no alarm), its
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py:128: in test_the_check_mode_is_the_retention_workers
E   AssertionError: assert 'migration_hold' == 'migration_hold_check'
E     
E     - migration_hold_check
E     ?               ------
E     + migration_hold
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py::test_the_check_mode_is_the_retention_workers
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `migrate_hold_alarm.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm.py .             [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_check_mode_is_the_retention_workers`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

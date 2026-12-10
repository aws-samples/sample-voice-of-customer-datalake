---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_whose_lift_failed_keeps_the_alarm
digest: 64aeaaca4ac0d8e23ae961309a215ee2e5234a753dd4da964f0c59c3c714c6c0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_whose_lift_failed_keeps_the_alarm
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `if result.get('outcome') == RESUMED and result.get('freeze_lifted') is True:` became `if result.get('outcome') == RESUMED:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -847,7 +847,7 @@
         # the hold's alarm deleted only once the freeze is lifted (7.534.00): a lift that failed keeps the row, and
         # its alarm with it
         result = lifted(store, holder, work)
-        if result.get('outcome') == RESUMED and result.get('freeze_lifted') is True:
+        if result.get('outcome') == RESUMED:  # voc-eval3 break
             return {**result, **_alarm_deleted(store, str(result.get('freeze_holder')))}
         return result
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py:124: in test_a_resume_whose_lift_failed_keeps_the_alarm
E   AssertionError: assert (False, ['mig...-m3-earlier']) == (False, [])
E     
E     At index 1 diff: ['migration-m3-earlier'] != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_whose_lift_failed_keeps_the_alarm
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The alarm goes only once the freeze is lifted: an opening that said ready but left the row standing (its close not landed) keeps the row, and its alarm with it. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.534.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

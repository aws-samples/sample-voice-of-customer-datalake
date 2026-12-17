---
item: 7.534.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_that_opened_writes_deletes_the_holds_alarm
digest: f47880e843cc9b02ebdf2184772aa4ff96d20ca21629264519220616e1bc251c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_that_opened_writes_deletes_the_holds_alarm
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `if result.get('outcome') == RESUMED and result.get('freeze_lifted') is True:` became `if False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -958,6 +958,6 @@
         # the hold's alarm deleted only once the freeze is lifted (7.534.00): a lift that failed keeps the row, and
         # its alarm with it
         result = lifted(store, holder, work)
-        if result.get('outcome') == RESUMED and result.get('freeze_lifted') is True:
+        if False:  # voc-eval3 break
             return {**result, **_alarm_deleted(store, str(result.get('freeze_holder')))}
         return result
```

## Red

```
___________ test_a_resume_that_opened_writes_deletes_the_holds_alarm ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py:50: in test_a_resume_that_opened_writes_deletes_the_holds_alarm
    assert (report['outcome'], report['freeze_lifted'], deleted) == ('resumed', True, [FREEZE_HOLDER])
E   AssertionError: assert ('resumed', True, []) == ('resumed', T...-m3-earlier'])
E     
E     At index 2 diff: [] != ['migration-m3-earlier']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_that_opened_writes_deletes_the_holds_alarm
============================== 1 failed in 1.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_a_resume_that_opened_writes_deletes_the_holds_alarm
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

## Reasons

`test_a_resume_that_opened_writes_deletes_the_holds_alarm`: as its name says. Real path: the hold's alarm (scripts/workspaces/migrate_hold_alarm.py, migrate_cutover.py's wiring) over moto's EventBridge Scheduler, and voc-retention's check (jobs/retention/migration_hold.py check_hold) through its handler over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the freeze (no pre-judge).
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.534.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.534.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.534.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.534.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.534.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_hold_alarm_runs.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.

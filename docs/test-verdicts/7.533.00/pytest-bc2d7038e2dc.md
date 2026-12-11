---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder
digest: 79dc7a0e4af25f551dbba326c1174cacfe587fa8809109a43401f0fea2567f44
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-5: the hold, the design's step 6 (an operator's script; `run --apply` and `resume --apply` stay refused from the command line until M3-3b's verify and its read-back and M2's counters' rebuild land). The hold is a stopped run: `run --hold` ends after step 5's routes with the freeze and the mark standing, and `resume` takes step 7 in a new run, within `--hold-max`, or M4's rollback takes the way back. A stopped run frees the migration lock, so the erasure and the retention window now read the hold and wait while it stands (TENETS.md D5's row).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `ConditionExpression='#holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},` became `ConditionExpression='attribute_exists(pk) OR #holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -929,7 +929,7 @@
     names = {f'#a{n}': name for n, name in enumerate(values)}
     return update_unless_condition_fails(
         workspaces, Key=dict(FREEZE_KEY), UpdateExpression='SET ' + ', '.join(f'{key} = :v{key[2:]}' for key in names),
-        ConditionExpression='#holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},
+        ConditionExpression='attribute_exists(pk) OR #holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},
         ExpressionAttributeValues={**{f':v{n}': value for n, value in enumerate(values.values())},
                                    ':holder': freeze_holder})
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_report.py:110: in test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder
E   AssertionError: assert True is False
E    +  where True = <function store_for.<locals>.<lambda> at 0xf26a16fb64b0>('migration-m3-other', '2026-12-07T22:00:00+00:00')
E    +    where <function store_for.<locals>.<lambda> at 0xf26a16fb64b0> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xf26a17156a30>, meta=<function store_for.<locals>.<lamb...als>.schedule at 0xf26a17157950>, delete_hold_schedule=<function _hold_alarm_wiring.<locals>.delete at 0xf26a171577f0>).mark_opening_begun
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Through ``store_for``'s own wiring: step 7's start as ``opening_begun_at``, the hold as ``hold_until``, each written only while the row's holder is the one given. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.533.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.533.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.533.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.533.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.533.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

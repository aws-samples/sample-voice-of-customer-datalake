---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold.py::test_the_hold_is_recorded_on_m3s_freeze_row_only_while_its_holder_is_the_runs
digest: 28d9397fe6e08ee32f48811548926a0b2e225943d48755dcf9f8d5a4d73971b2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold.py::test_the_hold_is_recorded_on_m3s_freeze_row_only_while_its_holder_is_the_runs
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `ConditionExpression='#holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},` became `ConditionExpression='attribute_exists(pk) OR #holder = :holder', ExpressionAttributeNames={**names, '#holder': 'holder'},`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1054,7 +1054,7 @@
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
voc-datalake/lambda/shared/test/test_migrate_hold.py F                   [100%]
voc-datalake/lambda/shared/test/test_migrate_hold.py:175: in test_the_hold_is_recorded_on_m3s_freeze_row_only_while_its_holder_is_the_runs
E   AssertionError: assert True is False
E    +  where True = <function set_freeze_attributes at 0xfc78cd45df30>(dynamodb.Table(name='voc-workspaces'), 'migration-m3-other', {'hold_until': '2026-12-07T22:30:00+00:00'})
E    +    where <function set_freeze_attributes at 0xfc78cd45df30> = <module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'>.set_freeze_attributes
FAILED voc-datalake/lambda/shared/test/test_migrate_hold.py::test_the_hold_is_recorded_on_m3s_freeze_row_only_while_its_holder_is_the_runs
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold.py .                   [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

## Reasons

`test_the_hold_is_recorded_on_m3s_freeze_row_only_while_its_holder_is_the_runs`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.533.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.533.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.533.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_hold.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.533.00, on voc-lead's 23:10 ask: its record's judged `deployment_freeze.py` (read from voc-mp-work when it was accepted) matched no commit's content, so it is judged again and accepted while voc-mp-work's file is 724b6aa1f's. The Break is the earlier verdict's own, applied in a scratch tree equal to 724b6aa1f with voc-lead's landing fix copied in (the `tree` above is voc-mp-work's staged tree), every file under test checked equal to voc-mp-work's. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

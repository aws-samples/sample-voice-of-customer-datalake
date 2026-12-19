---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_the_freezes_delete_still_lifts_m3s_own_row_with_no_mark
digest: b1e40dd2d6efebc1fce899438e2279f96bcdbaa2ce55401f20aeeffc6d88583b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_the_freezes_delete_still_lifts_m3s_own_row_with_no_mark
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `'ConditionExpression': 'attribute_not_exists(pk)'}}])` became `'ConditionExpression': 'attribute_exists(pk)'}}])  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1152,7 +1152,7 @@
                         'ExpressionAttributeNames': {'#holder': 'holder'},
                         'ExpressionAttributeValues': {':prefix': holder_prefix}}},
             {'ConditionCheck': {'TableName': workspaces.name, 'Key': dict(MARK_KEY),
-                                'ConditionExpression': 'attribute_not_exists(pk)'}}])
+                                'ConditionExpression': 'attribute_exists(pk)'}}])  # voc-eval3 break
     except ClientError as error:
         if cancelled_by_condition(error):
             return False
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py:39: in test_the_freezes_delete_still_lifts_m3s_own_row_with_no_mark
E   AssertionError: assert False is True
E    +  where False = <function delete_freeze_row at 0xed9568082090>(dynamodb.Table(name='voc-workspaces'), 'migration-m3-')
E    +    where <function delete_freeze_row at 0xed9568082090> = <module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'>.delete_freeze_row
E    +    and   'migration-m3-' = <module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'>.HOLDER_PREFIX
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py::test_the_freezes_delete_still_lifts_m3s_own_row_with_no_mark
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark_lift.py .      [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

## Reasons

`test_the_freezes_delete_still_lifts_m3s_own_row_with_no_mark`: as its name says. Real path: M3's lift and its freeze delete (scripts/workspaces/migrate_cutover.py ``delete_freeze_row``, ``lifted``) on moto's voc-workspaces, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 34 (at 740b2ee67) as 7.476.00, for its own evaluator, as voc-lead's 09:46 split of train 34 gives 7.496.00's re-judged files to voc-eval: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.476.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.476.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_mark_lift.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00, on voc-lead's 23:10 ask: its record's judged `deployment_freeze.py` (read from voc-mp-work when it was accepted) matched no commit's content, so it is judged again and accepted while voc-mp-work's file is 724b6aa1f's. The Break is the earlier verdict's own, applied in a scratch tree equal to 724b6aa1f with voc-lead's landing fix copied in (the `tree` above is voc-mp-work's staged tree), every file under test checked equal to voc-mp-work's. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

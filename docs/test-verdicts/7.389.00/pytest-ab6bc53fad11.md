---
item: 7.389.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
digest: 87a5fb62199971513ec1e9369b28611c5b6b4bcea8b67fd32145ca9315597e8d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

Slice 3h-M2h2 of the migration into default: the feedback items' copy (docs/multi-workspace.md, the row families' "Feedback items and their indexes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The objects a feedback page copies now are noted in a list of the page's own, never in the run's list, so the run's count of objects copied now stays zero.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3096,7 +3096,7 @@
         renewed[:] = [now()]
 
     # Each object copied now is noted in the run's list as it is written, so a page that stops still counts it.
-    noted = inline if inline is not None else []
+    noted = []  # voc-eval break
     transforms = _transforms(store, ws, apply=True, renew=renew, inline=noted)
     _rewrite_page(by_family, transforms, table, ws, at)  # a row its rule refuses stops the page before any write
     guard(by_family)
```

## Red

```
___ test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py:393: in test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
    assert (report['objects_copied'], records[-1]['objects_copied']) == (1, 1)
E   AssertionError: assert (0, Decimal('0')) == (1, 1)
E     
E     At index 0 diff: 0 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feedback.py::test_the_objects_copied_now_are_counted_in_the_report_and_the_run_record
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

## Reasons

- **Tests the item.** The objects copied now are counted in the report and the run record.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py feedback`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the objects a page copies now are noted for the page alone, never in the run's count), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.389.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.389.00: a later carry (voc-mp-c's wave P1 to P5, E1 and voc-mp-d's slices) edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named. The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.389.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.389.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.

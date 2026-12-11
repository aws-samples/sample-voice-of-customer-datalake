---
item: 7.522.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_stops_by_name_on_a_file_archived_again_under_its_name
digest: 99555fc12cf92aa4cef49b487653cb40a64384822e6fb1e0d9e04931ab033cc8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M3: a trigger never imports an archived processed/ file, and M3's delta copies the import bucket's processed/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_stops_by_name_on_a_file_archived_again_under_its_name
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

in the delta a copy unlike its source counts as already instead of stopping by object_differs

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3330,7 +3330,12 @@
             kept[family] += 1  # the S3 import originals stay with the deployment's keys (migration_objects.py)
             continue
         target = _placed(plan, ws, family, entry.key)
-        done = plan.copy(store, bucket, ws, family, entry, renew, target, _rewrite_for(plan, family, entry.key, ws))
+        try:  # voc-eval break
+            done = plan.copy(store, bucket, ws, family, entry, renew, target, _rewrite_for(plan, family, entry.key, ws))  # voc-eval break
+        except objects.ObjectDiffers:  # voc-eval break
+            if not store.delta:  # voc-eval break
+                raise  # voc-eval break
+            done = objects.Copied(objects.ALREADY, '', '')  # voc-eval break
         counts.read += 1
         if done.outcome == objects.COPIED:
             counts.copied += 1
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:412: in test_the_delta_stops_by_name_on_a_file_archived_again_under_its_name
E   AssertionError: assert ('ready', None) == ('refused', 'object_differs')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_stops_by_name_on_a_file_archived_again_under_its_name
========================= 1 failed, 1 warning in 0.99s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.95s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The delta stops by name on a file archived again under its name.
- **Real path.** The real ingestor handler (plugins/s3_import/ingestor/handler.py) driven with the trigger's own event shape, and the real M3 delta (scripts/workspaces/migrate_copy.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (in the delta a copy unlike its source counts as already instead of stopping by object_differs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.522.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.522.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.522.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.522.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

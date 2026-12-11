---
item: 7.522.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_deltas_import_processed_dry_run_counts_the_whole_listing_and_writes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_deltas_import_processed_dry_run_counts_the_whole_listing_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

the delta's dry run takes the apply path and copies (outcome copied, a copy and checkpoint written)

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3132,7 +3132,7 @@
     bucket = plan.bucket(store)
     if bucket is None:  # nothing walked and no checkpoint written: a deploy that adds the bucket is copied by a rerun
         return report(m1.READY, outcome=BUCKET_NOT_DEPLOYED, workspace_id=found)
-    if not apply:  # the dry run refuses what --apply would, before it writes
+    if not apply and not store.delta:  # voc-eval break
         return _dry_run(report, found, lambda: _count_objects(store, plan, bucket, found, max_pages),
                         (objects.ObjectRefused, objects.ObjectChanged), _object_stop)
     return _recorded(store, holder, report,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:425: in test_the_deltas_import_processed_dry_run_counts_the_whole_listing_and_writes_nothing
E   AssertionError: assert ('ready', 'copied') == ('ready', 'would_copy')
E     
E     At index 1 diff: 'copied' != 'would_copy'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_deltas_import_processed_dry_run_counts_the_whole_listing_and_writes_nothing
========================= 1 failed, 1 warning in 1.00s =========================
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
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The deltas import processed dry run counts the whole listing and writes nothing.
- **Real path.** The real ingestor handler (plugins/s3_import/ingestor/handler.py) driven with the trigger's own event shape, and the real M3 delta (scripts/workspaces/migrate_copy.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the delta's dry run takes the apply path and copies (outcome copied, a copy and checkpoint written)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.522.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.522.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.522.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.522.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

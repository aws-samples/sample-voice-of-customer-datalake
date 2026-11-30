---
item: 7.200.00
test: voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_the_fence_is_a_finished_delete_with_its_time
digest: f5f108286a01068bd6042fc796713e5ae88db8633e2e4a9e7d8b421cbe2c3405
verdict: ACCEPT
evaluator: voc-eval/103
author: voc-mp-d/author
sha: cccce378b
tree: bfe275fe48133fd9afabe0da794451e8b265cdc5
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete takes its documents' comment threads with it (TENETS.md D5, the owner's answer): after its review links, each series the project's documents name or the deployment's series registry lists is recorded once (`AUDIT#delete` kind `comment_series`, its ids and `threads_deleted`, no content), its comment partition deleted, then its registry row last. A deployment thread is put only in a transaction that checks the project has no delete begun, so no thread outlives its registry row (a conflict is tried again, up to 3 times). A one-off script sweeps what projects deleted before left: dry run by default, `--apply` in the delete's order, a project with no META fenced first and only with `--include-missing-meta`, every removal recorded once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_the_fence_is_a_finished_delete_with_its_time
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

The fence's META is written with a `deleted_at` that is not its time.

```diff
diff --git a/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py b/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
--- a/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
+++ b/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
@@ -169,7 +169,7 @@
     at = now_iso()
     try:
         table.put_item(Item={**project_meta_key(project_id, workspace=None), 'project_id': project_id,
-                             PROJECT_DELETION_ATTRIBUTE: at, 'deleted_at': at, 'status': PROJECT_DELETED_STATUS,
+                             PROJECT_DELETION_ATTRIBUTE: at, 'deleted_at': 'unknown', 'status': PROJECT_DELETED_STATUS,
                              'swept_reason': SWEEP_REASON},
                        ConditionExpression='attribute_not_exists(pk)')
     except ClientError as error:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py F [100%]
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py:157: in test_the_fence_is_a_finished_delete_with_its_time
E   AssertionError: assert ('deleted', False) == ('deleted', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_the_fence_is_a_finished_delete_with_its_time
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `sweep_deleted_project_reviews.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The fence is a finished delete with its time (`deleted_at` equal to `deletion_started_at`) and its audit row.
- **Real path.** The real sweep script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With a `deleted_at` that is not its time, the comparison fails (line 157).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.

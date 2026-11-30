---
item: 7.200.00
test: voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_series_whose_record_cannot_be_written_keeps_its_threads
digest: b79aca1884967bb4a11b27b7974640a72065a1052abd2a89d0c22779c930ea89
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_series_whose_record_cannot_be_written_keeps_its_threads
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

The series' record is written after its threads went (the partition deleted first).

```diff
diff --git a/voc-datalake/lambda/shared/comment_series_delete.py b/voc-datalake/lambda/shared/comment_series_delete.py
--- a/voc-datalake/lambda/shared/comment_series_delete.py
+++ b/voc-datalake/lambda/shared/comment_series_delete.py
@@ -73,6 +73,9 @@
     keys = [{'pk': row['pk'], 'sk': row['sk']} for row in iter_query(table, {
         'KeyConditionExpression': Key('pk').eq(partition), 'ConsistentRead': True, 'ProjectionExpression': 'pk, sk'})]
     threads = sum(1 for key in keys if str(key['sk']).startswith(COMMENT_SK_PREFIX))
+    with table.batch_writer() as batch:
+        for key in keys:
+            batch.delete_item(Key=key)
     record_delete_once(table, kind=SERIES_DELETE_KIND, record_id=f'{project_id}#{series_id}',
                        target={'project_id': project_id, 'series_id': series_id}, actor=actor, reason=reason,
                        counts={THREADS_DELETED: threads})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py F            [100%]
voc-datalake/lambda/api/test/test_project_delete_threads.py:147: in test_a_series_whose_record_cannot_be_written_keeps_its_threads
E   assert (0, 1) == (2, 1)
E     
E     At index 0 diff: 0 != 2
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_series_whose_record_cannot_be_written_keeps_its_threads
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `comment_series_delete.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A series whose record cannot be written keeps its threads and its registry row (the record comes first).
- **Real path.** The real `delete_project` over the suite's moto projects table (its S3 and voc-jobs sweeps stubbed, proven elsewhere), with threads made through the real review routes, the store edge.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With the threads deleted first, a failed record leaves them gone (line 147).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.

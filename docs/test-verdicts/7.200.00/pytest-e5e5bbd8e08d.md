---
item: 7.200.00
test: voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_put_cancelled_for_another_reason_is_raised_at_once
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_put_cancelled_for_another_reason_is_raised_at_once
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

Every cancellation is tried again, not only a conflict.

```diff
diff --git a/voc-datalake/lambda/shared/document_comments.py b/voc-datalake/lambda/shared/document_comments.py
--- a/voc-datalake/lambda/shared/document_comments.py
+++ b/voc-datalake/lambda/shared/document_comments.py
@@ -286,7 +286,7 @@
             if cancelled_by_condition(error, PROJECT_CHECK_INDEX):
                 raise NotFoundError('Project not found') from error
             # Another write of the project's META at that moment (a rename, a share): nothing written, try again.
-            if attempt == CONFLICT_TRIES or TRANSACTION_CONFLICT not in cancellation_codes(error):
+            if attempt == CONFLICT_TRIES:
                 raise
         else:
             return
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py F            [100%]
voc-datalake/lambda/api/test/test_project_delete_threads.py:193: in test_a_thread_put_cancelled_for_another_reason_is_raised_at_once
E   assert 3 == 1
E    +  where 3 = len([1, 1, 1])
FAILED voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_put_cancelled_for_another_reason_is_raised_at_once
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `document_comments.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A put cancelled for another reason (throttling) is raised at once, after one try.
- **Real path.** The real `put_thread` over the suite's moto projects table; only the transaction call is wrapped where the test says.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With every cancellation retried, three tries are made (line 193).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.

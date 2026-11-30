---
item: 7.200.00
test: voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

The thread's project check also requires the project's META (`attribute_exists(pk) AND …`).

```diff
diff --git a/voc-datalake/lambda/shared/document_comments.py b/voc-datalake/lambda/shared/document_comments.py
--- a/voc-datalake/lambda/shared/document_comments.py
+++ b/voc-datalake/lambda/shared/document_comments.py
@@ -273,7 +273,7 @@
     meta_key = project_meta_key(project_id, workspace=None)  # deployment: a workspace's thread returned above
     entries = [
         {'ConditionCheck': {'TableName': projects_table_name(table), 'Key': meta_key,
-                            'ConditionExpression': NO_DELETE_BEGUN,
+                            'ConditionExpression': 'attribute_exists(pk) AND ' + NO_DELETE_BEGUN,
                             'ExpressionAttributeNames': dict(PROJECT_WRITABLE_ATTRIBUTE_NAMES),
                             'ExpressionAttributeValues': dict(PROJECT_WRITABLE_ATTRIBUTE_VALUES)}},
         {'Put': {'TableName': projects_table_name(table), 'Item': dict(item),
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py F            [100%]
voc-datalake/lambda/api/test/test_project_delete_threads.py:229: in test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
E   AssertionError: assert (NotFoundErro...t found'), []) == ('written', ['C#'])
E     
E     At index 0 diff: NotFoundError('Project not found') != 'written'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `document_comments.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A thread of a live project with no META row is still written (the check is the fence alone).
- **Real path.** The real `put_thread` over the suite's moto projects table; only the transaction call is wrapped where the test says.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With the check also requiring the project's META, the put is refused, and the answer is the NotFoundError, not 'written' (the test's assertion).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/71 after the first round's REJECT (its .reject-1.md: red only by the NotFoundError raised before the assertion): the test now takes the put's answer and asserts it with the rows, and the same break is red at that comparison (Red above), then green 3/3.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.

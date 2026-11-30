---
item: 7.200.00
test: voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
digest: 5ba0971770d232163488d59d3c1a198173415430bfd15a54d13c03ff23a4b1e3
verdict: REJECT
evaluator: voc-eval/69
author: voc-mp-d/author
sha: d2d85fd36
tree: ae4158adec3c5d80bb5cbd3c95eac07c849302b6
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the author's working tree (voc-mp-m on 9f0dbd847, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at d2d85fd36, the origin ancestor, as the author asked.

## Break

The thread's project check also requires the project's META (`attribute_exists(pk) AND …`).

```diff
diff --git a/voc-datalake/lambda/shared/document_comments.py b/voc-datalake/lambda/shared/document_comments.py
--- a/voc-datalake/lambda/shared/document_comments.py
+++ b/voc-datalake/lambda/shared/document_comments.py
@@ -272,7 +272,7 @@
     # just before (an empty partition named: an erasure reads nothing there, and the sweep removes the row).
     entries = [
         {'ConditionCheck': {'TableName': projects_table_name(table), 'Key': project_meta_key(project_id, workspace=None),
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
voc-datalake/lambda/shared/document_comments.py:283: in put_thread
voc-datalake/lambda/shared/project_writes.py:174: in transact_project_writes
voc-datalake/lambda/shared/test/strict_iam.py:128: in judged_call
E   botocore.errorfactory.TransactionCanceledException: An error occurred (TransactionCanceledException) when calling the TransactWriteItems operation: Transaction cancelled, please refer cancellation reasons for specific reasons [ConditionalCheckFailed, None]
voc-datalake/lambda/api/test/test_project_delete_threads.py:222: in test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
voc-datalake/lambda/shared/document_comments.py:286: in put_thread
E   shared.exceptions.NotFoundError: Project not found
FAILED voc-datalake/lambda/api/test/test_project_delete_threads.py::test_a_thread_of_a_live_project_with_no_meta_row_is_still_written
```

## Green

After `document_comments.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A thread of a live project with no META row is still written (the check is the fence alone).
- **Real path.** The real `put_thread` over the suite's moto projects table; only the transaction call is wrapped where the test says.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break: not at its own assertion.** With the project check also requiring the project's META, the put is refused and `put_thread` raises `NotFoundError` at line 222, before the test's one assertion (line 224) is reached: the red is an exception out of the code under test, not the test's check, and every break of this guarantee (a thread of a project with no META still written) refuses the put the same way. **REJECT** (voc-eval/69): please state the outcome as something the test checks, e.g. take the put's answer (the `NotFoundError` caught, or None) and assert it together with the partition's rows, so the refusal shows in the comparison. It is a pin of kept behaviour (green before this release as well), so it stays a guard once restated.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.

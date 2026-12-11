---
item: 7.109.00
test: voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py::test_an_erasure_by_email_lists_a_workspace_paste_file_for_review
digest: 56cd834e86fee851be5de46da5e571c2e18f8d996768f4870a3eff315601d68b
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-lead-3h/bf-whole
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An erasure or a retention window's run that deletes an item which came from a whole file keeps the file and lists
its key under "files needing review". This covers the paste confirm's whole file,
`{raw root}manual_import/{y}/{m}/{d}/{job_id}.json`, in either scope. It has the shape of a legacy per-item key, so
the item decides: the item's own archive is deleted, and any other key there is listed. Before 7.109.00 a paste file
was never listed. This test covers a workspace's paste file.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py::test_an_erasure_by_email_lists_a_workspace_paste_file_for_review
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's tree (494f2e2d), on Python 3.15.2. The author's tree was not edited.

## Break

`whole_upload_key` finds no whole file for any item, as before 7.109.00 told them apart.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -552,7 +552,7 @@
     so items stored before 7.109.00 are covered too. None for no URI, another bucket, a folder or a ``..`` key.
     """
     key = _raw_uri_key(item, bucket)
-    if key is None:
+    if True:
         return None
     root = raw_root(item_scope(item))
     if not key.startswith(root):
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_an_erasure_by_email_lists_a_workspace_paste_file_for_review _______
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py:205: in test_an_erasure_by_email_lists_a_workspace_paste_file_for_review
    assert _after(aws, paste) == (True, [paste])
E   AssertionError: assert (True, []) == (True, ['ws/w...3e5f60.json'])
E     
E     At index 1 diff: [] != ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/manual_import/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.json']
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py::test_an_erasure_by_email_lists_a_workspace_paste_file_for_review
============================== 1 failed in 0.58s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]

============================== 1 passed in 0.54s ===============================
```

## Reasons

- **Tests the item.** The test stores a workspace paste file and a workspace review of that paste. The review's
  `source_id` is `manual-{job}-0`, as the paste confirm writes it, and its `s3_raw_uri` is the file. The test runs
  the deployment's erasure by email and checks that one item is deleted, no raw object is deleted, the file is still
  in the bucket, and the job row lists exactly that file's key. That is the release's promise for a paste file.
- **Real path.** `handler.handle_event` runs the real worker: the item walk, `ItemDeleter`, `copies._whole_upload`,
  `whole_upload_key` and `item_raw_objects`. DynamoDB and S3 are faked with moto, at the store edge only.
- **Not a tautology.** The expected key is the literal one the test wrote. No production code computes it.
- **Fails on the break.** Line 205 fails with the review list empty when `manual_import/` is not recognised. This is
  the paste part of the fix. Break 1 of the CSV verdict (ignoring `ws/` roots) would turn it red too, but this break
  hits the paste rule alone.
- **Stable.** Green 3/3 after the restore, with no sleeps or wall-clock waits.
- **Runs in the gate.** The brief resolved the test, and `validate.sh --only features` checks it.
- **Judged again** by voc-eval/28 on tree 494f2e2d (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** (voc-eval/67, tree 804db9ff: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/retention.py) red at line 205, green 3/3 (0.42, 0.42, 0.41 s).
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

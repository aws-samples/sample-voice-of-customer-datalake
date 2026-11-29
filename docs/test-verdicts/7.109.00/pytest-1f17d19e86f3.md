---
item: 7.109.00
test: voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py::test_an_erasure_by_email_lists_a_workspace_paste_file_for_review
digest: a660dc5580a79a443ad7250b53db196998c34ee8961878b1f04263be4c9da434
verdict: ACCEPT
evaluator: voc-eval/67
author: voc-lead-3h/bf-whole
sha: 521b43e37
tree: 804db9ffa2660b9e906d4d265d2e03e53062077b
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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py:205: in test_an_erasure_by_email_lists_a_workspace_paste_file_for_review
E   AssertionError: assert (True, []) == (True, ['ws/w...3e5f60.json'])
E     
E     At index 1 diff: [] != ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/manual_import/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.json']
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py::test_an_erasure_by_email_lists_a_workspace_paste_file_for_review
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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

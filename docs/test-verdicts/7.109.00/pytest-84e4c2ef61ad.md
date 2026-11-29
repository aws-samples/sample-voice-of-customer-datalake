---
item: 7.109.00
test: voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py::test_an_erasure_by_email_lists_a_workspace_csv_upload_for_review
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
its key under "files needing review" on the job and audit rows. Before 7.109.00 only the deployment's
`raw/csv_upload/` and `raw/json_upload/` were recognised. A workspace's `ws/{ws}/raw/csv_upload/…` and
`json_upload/…` uploads, every paste file (`manual_import/{y}/{m}/{d}/{job_id}.json`) and every form import's
original (`feedback_form/import/…`) were kept without being listed. This test covers the workspace CSV upload.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py::test_an_erasure_by_email_lists_a_workspace_csv_upload_for_review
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
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py:135: in test_an_erasure_by_email_lists_a_workspace_csv_upload_for_review
E   AssertionError: assert (True, []) == (True, ['ws/w...c3e5f60.csv'])
E     
E     At index 1 diff: [] != ['ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv']
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py::test_an_erasure_by_email_lists_a_workspace_csv_upload_for_review
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_whole_file_review.py .      [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The test stores a workspace CSV upload holding two people's rows and runs the deployment's
  erasure by email for one of them. It then checks four things: one item is deleted, no raw object is deleted (the
  file is kept), the job row lists exactly that file's key for review, and so does the audit row. That is what the
  release promises for a workspace upload.
- **Real path.** `handler.handle_event` runs the real worker: the item walk, `ItemDeleter`, `copies._whole_upload`
  and `shared/retention.py`. The only fakes are DynamoDB and S3, through the suite's moto fixture.
- **Not a tautology.** The expected key is the literal one the test wrote to the bucket. No production code computes
  it.
- **Fails on the break.** Line 135 (134 before the 7.133.00 suite change) fails with the review list empty, which is exactly the pre-fix behaviour.
- **Stable.** Green 3/3 after the restore, with no sleeps or wall-clock waits.
- **Runs in the gate.** The brief resolved the test, and `validate.sh --only features` checks it.
- **Judged again** by voc-eval/28 on tree 494f2e2d (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- (voc-eval/32, at M0c's carry) The Fails on the break line number updated to this run's red (135).
- **Judged again** (voc-eval/67, tree 804db9ff: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/retention.py) red at line 135, green 3/3 (0.42, 0.54, 0.42 s).

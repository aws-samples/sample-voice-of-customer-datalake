---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_copy_of_an_upload_is_deleted_once_for_all_its_items
digest: 8648db81f3824e912849d3e77ce20c24e91b5cf4228499839578097787308c73
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_copy_of_an_upload_is_deleted_once_for_all_its_items
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

An upload's copy is deleted again for each of its items, not once a run.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -302,7 +302,7 @@
         if copy is None or copied is None:
             return
         if whole_source and retention.is_deletable_upload(key):
-            if copied not in self._uploads_done:
+            if True:
                 self._run['deleted_objects'] += retention.delete_whole_upload_copy(self._s3, self._bucket, key, copy)
                 self._uploads_done.add(copied)
             return
```

## Red

```
_________ test_the_copy_of_an_upload_is_deleted_once_for_all_its_items _________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:223: in test_the_copy_of_an_upload_is_deleted_once_for_all_its_items
    deleted.assert_called_once_with(aws['s3'], BUCKET, upload, COPY)
E   AssertionError: Expected 'mock' to be called once. Called 3 times.
E   Calls: [call(<botocore.client.S3 object at 0xf2aa3af42900>, 'test-raw-data-bucket', 'raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')),
E    call(<botocore.client.S3 object at 0xf2aa3af42900>, 'test-raw-data-bucket', 'raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')),
E    call(<botocore.client.S3 object at 0xf2aa3af42900>, 'test-raw-data-bucket', 'raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))].
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_copy_of_an_upload_is_deleted_once_for_all_its_items
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_copy_of_an_upload_is_deleted_once_for_all_its_items
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** The copy of an upload is deleted once for all its items.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an upload's copy is deleted again for each of its items, not once a run), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.386.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.

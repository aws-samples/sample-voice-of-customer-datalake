---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_copy_of_an_upload_is_deleted_once_for_all_its_items
digest: e90a2e6bd2e621f0b2c575a3d6586d9e2bc1191379072cc538d90855f36ea3c4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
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
@@ -291,7 +291,7 @@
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_the_copy_of_an_upload_is_deleted_once_for_all_its_items _________
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:223: in test_the_copy_of_an_upload_is_deleted_once_for_all_its_items
    deleted.assert_called_once_with(aws['s3'], BUCKET, upload, COPY)
E   AssertionError: Expected 'mock' to be called once. Called 3 times.
E   Calls: [call(<botocore.client.S3 object at 0xeebd9c1ecd70>, 'test-raw-data-bucket', 'raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')),
E    call(<botocore.client.S3 object at 0xeebd9c1ecd70>, 'test-raw-data-bucket', 'raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')),
E    call(<botocore.client.S3 object at 0xeebd9c1ecd70>, 'test-raw-data-bucket', 'raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))].
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_copy_of_an_upload_is_deleted_once_for_all_its_items
============================== 1 failed in 0.39s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]

============================== 1 passed in 0.36s ===============================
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

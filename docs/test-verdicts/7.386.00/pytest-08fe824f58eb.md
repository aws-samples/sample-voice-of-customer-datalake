---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_by_email_sweeps_the_copies_of_a_board_rows_raw_folder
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_by_email_sweeps_the_copies_of_a_board_rows_raw_folder
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) An erasure's sweep of a board row's raw folder leaves that folder's copy in the migrating default.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
index 1c8c41106..dc2f3acef 100644
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -476,7 +476,7 @@
         # (a workspace's own folder has no migration copy: the copy is of the deployment's raw/, and
         # migration_copy_key answers None for a key outside it)
         copied = retention.migration_copy_key(folder, self._copy) if self._copy is not None else None
-        for each in ([copied] if copied is not None else []) + [folder]:
+        for each in [folder]:
             self._run['deleted_objects'] += _delete_folder(self._s3, self._bucket, each)
 
     def _erase_row(self, row: Mapping[str, Any]) -> bool:
```

## Red

```
____ test_an_erasure_by_email_sweeps_the_copies_of_a_board_rows_raw_folder _____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:478: in test_an_erasure_by_email_sweeps_the_copies_of_a_board_rows_raw_folder
    assert _keys(aws) == {keys['sup_0000000000bb'], copies['sup_0000000000bb']}
E   AssertionError: assert {'raw/feature...0bb/abc.json'} == {'raw/feature...0bb/abc.json'}
E     
E     Extra items in the left set:
E     'ws/ws_01M9ZBJGRV553V572QN6D94W1K/raw/feature_requests/2026/03/04/sup_0000000000aa/abc.json'
E     'ws/ws_01M9ZBJGRV553V572QN6D94W1K/raw/feature_requests/2026/03/04/fr_000000000001/abc.json'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_by_email_sweeps_the_copies_of_a_board_rows_raw_folder
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_an_erasure_by_email_sweeps_the_copies_of_a_board_rows_raw_folder
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **Tests the item.** An erasure by email sweeps the copies of a board rows raw folder.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an erasure's sweep of a board row's raw folder leaves that folder's copy in the migrating default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.

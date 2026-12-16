---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_another_workspaces_link_into_defaults_copies_is_listed_as_it_is
digest: ae7b7bdffce6e61aef8c8b55f0905afa45c7dda5d4f0332171bfebdaed5e0f7c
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

Slice 3h-M2h1 of the migration into default: the erasure's reach to default's copies of the deployment's feedback items, built before the copy that makes them (M2h2), as 7.386.00 did for the objects.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_another_workspaces_link_into_defaults_copies_is_listed_as_it_is
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

Another workspace's item naming one of default's keys is handled as default's copy.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -221,7 +221,7 @@
         ``_copied_upload``); None for any other item or key."""
         copy = self._copy
         scope = retention.item_scope(item)
-        if copy is None or scope is None or scope.ws != copy.ws:
+        if copy is None or scope is None:
             return None
         root = s3_prefix(copy)
         origin = key.removeprefix(root)
```

## Red

```
_____ test_another_workspaces_link_into_defaults_copies_is_listed_as_it_is _____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:235: in test_another_workspaces_link_into_defaults_copies_is_listed_as_it_is
    assert _review(aws) == [linked]
E   AssertionError: assert ['raw/csv_upl...1c3e5f60.csv'] == ['ws/ws_01M9Z...1c3e5f60.csv']
E     
E     At index 0 diff: 'raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv' != 'ws/ws_01M9ZBJGRJQ7AP3PQRBV23DXA5/raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_another_workspaces_link_into_defaults_copies_is_listed_as_it_is
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_another_workspaces_link_into_defaults_copies_is_listed_as_it_is
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **Tests the item.** Another workspaces link into defaults copies is listed as it is.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (another workspace's item naming one of default's keys is handled as default's copy), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.388.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.

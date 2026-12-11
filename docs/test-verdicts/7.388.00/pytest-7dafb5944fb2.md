---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_whole_source_erasure_deletes_a_copied_items_upload_and_its_copy
digest: 7bdb242f34684a11d21466e715505a13b4ae1cab902affed1250ce89b5eb097d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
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

Slice 3h-M2h1 of the migration into default: the erasure's reach to default's copies of the deployment's feedback items, built before the copy that makes them (M2h2), as 7.386.00 did for the objects.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_whole_source_erasure_deletes_a_copied_items_upload_and_its_copy
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A default item's file is never read as the copy of a deployment file: it is handled as default's own.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -214,7 +214,7 @@
         ``_copied_upload``); None for any other item or key."""
         copy = self._copy
         scope = retention.item_scope(item)
-        if copy is None or scope is None or scope.ws != copy.ws:
+        if True:
             return None
         root = s3_prefix(copy)
         origin = key.removeprefix(root)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_whole_source_erasure_deletes_a_copied_items_upload_and_its_copy ____
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:204: in test_a_whole_source_erasure_deletes_a_copied_items_upload_and_its_copy
    assert _gone_none_listed(aws, upload, copy)
E   AssertionError: assert False
E    +  where False = _gone_none_listed({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...}, 'raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv', 'ws/ws_01M9JFJXQXQRZ19FWDV7T7Y952/raw/csv_upload/2026/01/01/0b6f6c1e-9d55-4a1e-8f4b-2a7d1c3e5f60.csv')
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,304+0000","service":"test-voc","workspace_id":"ws_01M9JFJXQXQRZ19FWDV7T7Y952"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_whole_source_erasure_deletes_a_copied_items_upload_and_its_copy
============================== 1 failed in 0.50s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

- **Tests the item.** A whole source erasure deletes a copied items upload and its copy.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a default item's file is never read as the copy of a deployment file: it is handled as default's own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.388.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_copied_items_own_objects_go_with_it
digest: 34ffa300e29ac9d5249c61ced29ef27eadd4abd06c497a6deb95a59eb6fbd4a1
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

Slice 3h-M2h1 of the migration into default: the erasure's reach to default's copies of the deployment's feedback items, built before the copy that makes them (M2h2), as 7.386.00 did for the objects.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_copied_items_own_objects_go_with_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The walk never hands the migrating default to the filter.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -626,7 +626,7 @@
         raise RuntimeError(f'a run that replays owed lineage only scanned {store}')
     copy = _migration_copy(walk)
     # The copy only when one migrates: a filter built for one store alone (no copy to reach) is called as it was.
-    condition = walk.filters(store) if copy is None else walk.filters(store, copy=copy)
+    condition = walk.filters(store)
     table, run = walk.tables[store], walk.run
     deleter = ItemDeleter(run, walk.s3, RAW_DATA_BUCKET, walk.tables, copy)
     retention_run = run['mode'] == MODE_RETENTION
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__________________ test_a_copied_items_own_objects_go_with_it __________________
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:141: in test_a_copied_items_own_objects_go_with_it
    assert {own, silver} & _keys(aws) == set()
E   AssertionError: assert {'ws/ws_01M9D...a0b0c0d.json'} == set()
E     
E     Extra items in the left set:
E     'ws/ws_01M9DASFQKHDS8E4B5BV80Q0QQ/raw/web/2026/01/01/f1/0123456789abcdef.json'
E     'ws/ws_01M9DASFQKHDS8E4B5BV80Q0QQ/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,290+0000","service":"test-voc","workspace_id":"ws_01M9DASFQKHDS8E4B5BV80Q0QQ"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_copied_items_own_objects_go_with_it
============================== 1 failed in 0.44s ===============================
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

============================== 1 passed in 0.45s ===============================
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

============================== 1 passed in 0.47s ===============================
```

## Reasons

- **Tests the item.** A copied items own objects go with it.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the walk never hands the migrating default to the filter), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.388.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.

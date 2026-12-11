---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_failed_read_of_the_migrating_default_raises[ResourceNotFoundException]
digest: cfacd992dc094723c0fb923d21eaa073c352a6e3322ffcd341976bfee50996e5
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

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_failed_read_of_the_migrating_default_raises[ResourceNotFoundException]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) A missing voc-workspaces table is read as no default migrating, not raised.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
index 5b2907fad..682d9a895 100644
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -213,7 +213,12 @@ def guard_default(table: Any) -> str | None:
 
 def _status(table: Any, ws: str) -> object:
     """Workspace ``ws``'s ``META`` status (None when there is no ``META``): one strongly consistent GetItem."""
-    return (consistent_item(table, {'pk': ws_key(ws), 'sk': 'META'}, tuple(STATUS_READ_ATTRIBUTES)) or {}).get('status')
+    try:  # voc-eval3 break
+        return (consistent_item(table, {'pk': ws_key(ws), 'sk': 'META'}, tuple(STATUS_READ_ATTRIBUTES)) or {}).get('status')
+    except ClientError as exc:
+        if exc.response.get('Error', {}).get('Code') != 'ResourceNotFoundException':
+            raise
+        return None
 
 
 def migrating_default(table: Any) -> str | None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_failed_read_of_the_migrating_default_raises[ResourceNotFoundException] _
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:616: in test_a_failed_read_of_the_migrating_default_raises
    assert listing.read == ['SLUG#default', f'WS#{WS}']  # the guard found a default; its META read failed
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ['SLUG#defaul...ATION#freeze'] == ['SLUG#defaul...X2Y4A5B6C7D8']
E     
E     Left contains one more item: 'MIGRATION#freeze'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_failed_read_of_the_migrating_default_raises[ResourceNotFoundException]
============================== 1 failed in 0.15s ===============================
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

============================== 1 passed in 0.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]

============================== 1 passed in 0.12s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]

============================== 1 passed in 0.12s ===============================
```

## Reasons

- **Tests the item.** A failed read of the migrating default raises.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a missing voc-workspaces table is read as no default migrating, not raised), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.

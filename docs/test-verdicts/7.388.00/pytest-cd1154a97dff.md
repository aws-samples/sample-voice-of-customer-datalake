---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_job_that_names_a_workspace_never_reaches_default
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_job_that_names_a_workspace_never_reaches_default
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

(Refitted to the code as it is now, the same rule: since 7.96.00 and 7.388.00 a job that names a workspace is held four times: it gets no migration copy, its filter never reads one, it reads its workspace's index instead of a Scan, and it checks each Scan page against its workspace; all four taken off.) Four walls taken down together: a job that names a workspace is given the migrating default, its filter reaches default's copied items, it scans the table instead of walking its own workspace's index partitions, and its pages are no longer held to its workspace.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index 54594d549..cb9339bf9 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -859,7 +859,7 @@
 
     # 7.96.00: a job that names a workspace reads that workspace's index partitions, filtered there, keys only, each
     # hit re-read (item_walk.py); it Scans only when handed over with a Scan cursor or its workspace names no creation time.
-    indexed = _workspace_index_walk(walk, cursor) if named and store == STORE_FEEDBACK else None
+    indexed = None  # voc-eval3 break
     if indexed is not None:
         def walk_page(at: dict | None) -> dict:
             page = indexed.page(at)
@@ -880,8 +880,6 @@
 
     def scan(at: dict | None) -> dict:
         page = _scan_page(table, condition, at)
-        if named:
-            _only_in_workspace(str(named), page)
         return _without_unscoped_rows(run, page) if retention_run else page
 
     return _erase_pages(walk, phase, cursor, scan, tombstones, erase)
@@ -913,7 +913,7 @@
     invocation: a deployment run holds the migration lock from its first step to its last, so default cannot be
     created meanwhile."""
     listing = walk.tables.get(members.STORE_MEMBERS)
-    if walk.run.get('workspace_id') or listing is None:
+    if listing is None:  # voc-eval3 break
         return None
     if walk.run.get(AS_DEPLOYMENT_OF):   # 7.469.00: default's own job run as the deployment's scope past the mark
         return scope_from_message({WORKSPACE_FIELD: walk.run[AS_DEPLOYMENT_OF]})
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
index 5f7a06dfc..c64a12e86 100644
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -431,6 +431,8 @@
         match = Attr(field).eq(value)
     if scope is not None:
         items = _workspace_items(scope, field, store)
+        if copy is not None:  # voc-eval3 break
+            items = items | (Attr('sk').begins_with(FEEDBACK_SK_PREFIX) & Attr('pk').begins_with(copy.prefix))
     else:
         reached = reaches_workspaces(field)
         items = _store_items(store, workspaces=reached)
```

## Red

```
___________ test_a_job_that_names_a_workspace_never_reaches_default ____________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:130: in test_a_job_that_names_a_workspace_never_reaches_default
    assert (copied['pk'], copied['sk']) in _left(aws)
E   AssertionError: assert ('WS#ws_01M9ZBJGRMQ72XP45AEEVZYGAF#SOURCE#web', 'FEEDBACK#f1') in set()
E    +  where set() = _left({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_job_that_names_a_workspace_never_reaches_default
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_job_that_names_a_workspace_never_reaches_default
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **Tests the item.** A job that names a workspace never reaches default.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (four walls taken down together: a job that names a workspace is given the migrating default, its filter reaches default's copied items, it scans the table instead of walking its own workspace's index partitions, and its pages are no longer held to its workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.388.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now (the earlier hunks still apply as they were; only their line numbers moved). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.

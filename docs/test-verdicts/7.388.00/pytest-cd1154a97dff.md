---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_job_that_names_a_workspace_never_reaches_default
digest: e58d5b6adad248d1e4e58849e03d3abe365bff21faaf4455f96727e997878ea4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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

Four walls taken down together: a job that names a workspace is given the migrating default, its filter reaches default's copied items, it scans the table instead of walking its own workspace's index partitions, and its pages are no longer held to its workspace.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -642,7 +642,7 @@
 
     # 7.96.00: a job that names a workspace reads that workspace's index partitions, filtered there, keys only, each
     # hit re-read (item_walk.py); it Scans only when handed over with a Scan cursor or its workspace names no creation time.
-    indexed = _workspace_index_walk(walk, cursor) if named and store == STORE_FEEDBACK else None
+    indexed = None
     if indexed is not None:
         def walk_page(at: dict | None) -> dict:
             page = indexed.page(at)
@@ -663,8 +663,6 @@
 
     def scan(at: dict | None) -> dict:
         page = _scan_page(table, condition, at)
-        if named:
-            _only_in_workspace(str(named), page)
         return _without_unscoped_rows(run, page) if retention_run else page
 
     return _erase_pages(walk, phase, cursor, scan, tombstones, erase)
@@ -696,7 +694,7 @@
     invocation: a deployment run holds the migration lock from its first step to its last, so default cannot be
     created meanwhile."""
     listing = walk.tables.get(members.STORE_MEMBERS)
-    if walk.run.get('workspace_id') or listing is None:
+    if listing is None:
         return None
     ws = migrating_default(listing)
     return None if ws is None else scope_from_message({WORKSPACE_FIELD: ws})
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -377,6 +377,8 @@
         match = Attr(field).eq(value)
     if scope is not None:
         items = _workspace_items(scope, field, store)
+        if copy is not None:
+            items = items | Attr('pk').begins_with(copy.prefix)
     else:
         reached = reaches_workspaces(field)
         items = _store_items(store, workspaces=reached)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:130: in test_a_job_that_names_a_workspace_never_reaches_default
E   AssertionError: assert ('WS#ws_01M9ARCT5XBA4WJTAY3AZNYB63#SOURCE#web', 'FEEDBACK#f1') in set()
E    +  where set() = _left({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_job_that_names_a_workspace_never_reaches_default
========================= 1 failed, 1 warning in 2.63s =========================
```

## Green

After `handler.py` and `retention.py` were copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 2.20s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 2.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]
========================= 1 passed, 1 warning in 2.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A job that names a workspace never reaches default.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py` and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (four walls taken down together: a job that names a workspace is given the migrating default, its filter reaches default's copied items, it scans the table instead of walking its own workspace's index partitions, and its pages are no longer held to its workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.388.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.388.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now (the earlier hunks still apply as they were; only their line numbers moved). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

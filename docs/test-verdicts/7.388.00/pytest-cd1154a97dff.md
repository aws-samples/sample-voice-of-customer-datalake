---
item: 7.388.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_job_that_names_a_workspace_never_reaches_default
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
@@ -827,7 +827,7 @@ def _walk_store(walk: Walk, phase: str, cursor: dict | None) -> dict | None:
 
     # 7.96.00: a job that names a workspace reads that workspace's index partitions, filtered there, keys only, each
     # hit re-read (item_walk.py); it Scans only when handed over with a Scan cursor or its workspace names no creation time.
-    indexed = _workspace_index_walk(walk, cursor) if named and store == STORE_FEEDBACK else None
+    indexed = None  # voc-eval3 break
     if indexed is not None:
         def walk_page(at: dict | None) -> dict:
             page = indexed.page(at)
@@ -848,8 +848,6 @@ def _walk_store(walk: Walk, phase: str, cursor: dict | None) -> dict | None:
 
     def scan(at: dict | None) -> dict:
         page = _scan_page(table, condition, at)
-        if named:
-            _only_in_workspace(str(named), page)
         return _without_unscoped_rows(run, page) if retention_run else page
 
     return _erase_pages(walk, phase, cursor, scan, tombstones, erase)
@@ -883,7 +881,7 @@ def _migration_copy(walk: Walk) -> WorkspaceScope | None:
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
@@ -405,6 +405,8 @@ def erase_filter(field: str, value: str, source: str | None, store: str = STORE_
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

The recorded break replayed on this tree; the test red at its own assertion:

```
___________ test_a_job_that_names_a_workspace_never_reaches_default ____________
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:130: in test_a_job_that_names_a_workspace_never_reaches_default
    assert (copied['pk'], copied['sk']) in _left(aws)
E   AssertionError: assert ('WS#ws_01M9JFJXR3XT2B93MERQF0VBR6#SOURCE#web', 'FEEDBACK#f1') in set()
E    +  where set() = _left({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,314+0000","service":"test-voc","workspace_id":"ws_01M9JFJXR3XT2B93MERQF0VBR6"}
{"level":"ERROR","location":"_run:1558","message":"Retention run failed","timestamp":"2026-12-11 12:00:00,393+0000","service":"test-voc","mode":"erase","error_type":"ValueError","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9"}
{"_aws": {"Timestamp": 1796990400393, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "ValueError", "RetentionRunFailed": 1}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
ERROR    test-voc:handler.py:1558 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_a_job_that_names_a_workspace_never_reaches_default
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

============================== 1 passed in 0.43s ===============================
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

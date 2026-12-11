---
item: 7.445.00
test: voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_the_route_writes_no_plugin_row
digest: 288e4a82648a074ce89113ae03c7a14fde2f582fb75eef6d4849fcb1fe5b1293
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 688a5a0a4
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

3h-M3-4, the routes, R1: the deployment's API tokens and MCP grants are routed to default after M3's mark.
- `migration_routes.route_tokens`: each `MCPGTOKEN` / `TOKEN#{id}` row whose `workspace` is absent or null gets
  default's id by a conditional write (the row exists, its `workspace` still absent or null); one of another workspace,
  or holding a value that names none, is left as it is (`elsewhere`). Only the routing fields are read, never a
  secret's hash. A dry run writes nothing; a rerun routes nothing twice.
- The serving record: one page (a fixed count of rows) a record in `WS#{d}` / `MIGRATION#serving#tokens#{page}`, the
  migration key's HMAC of each serving row's routing fields only, and a closing `#end` record (its pages, `done`).
- It stops by name: the run's guard before each page (no write before it), a row changed between its read and its
  write, more pages than the cap; what a stopped page routed is recorded, the closing record left not done.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_the_route_writes_no_plugin_row
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A plugin with no row of default's is passed over. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -549,2 +549,2 @@
-        if row is None:
-            raise RouteStopped(PLUGIN_NOT_ENABLED)
+        if row is None:
+            continue
```

## Red

```
_____________________ test_the_route_writes_no_plugin_row ______________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py:71: in test_the_route_writes_no_plugin_row
    assert (report.get('status'), report.get('reason')) == ('stopped', 'plugin_not_enabled'), report
E   AssertionError: {'route': 'plugins', 'status': 'ready', 'outcome': 'routed', 'read': 1, ...}
E   assert ('ready', None) == ('stopped', '..._not_enabled')
E     
E     At index 0 diff: 'ready' != 'stopped'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_the_route_writes_no_plugin_row
============================== 1 failed in 0.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_the_route_writes_no_plugin_row
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **tests_item**: a plugin with no row stops the route (`plugin_not_enabled`) and no row is made for it.
- **real_path**: the route's own `route_plugins` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-workspaces, holding default's (and another workspace's) plugin rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

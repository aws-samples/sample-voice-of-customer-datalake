---
item: 7.445.00
test: voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_each_plugin_m2_enabled_is_recorded_as_serving_default
digest: 109981310431197c1e4b0aef7f4893b011ca64ac958defa0c3c2e98690a75e1e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_each_plugin_m2_enabled_is_recorded_as_serving_default
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A plugin row read is left out of the record. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -510,3 +510,2 @@
-        counts['read'] += 1
-        counts['already'] += 1
-        serving.append(row)
+        counts['read'] += 1
+        counts['already'] += 1
```

## Red

```
__________ test_each_plugin_m2_enabled_is_recorded_as_serving_default __________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py:62: in test_each_plugin_m2_enabled_is_recorded_as_serving_default
    assert routes.unpacked_digests(records[f'MIGRATION#serving#{ROUTE}#000000']) == expected
E   AssertionError: assert [] == ['065f2b522b9...52d225b75b8d']
E     
E     Right contains 2 more items, first extra item: '065f2b522b924afa090e93ed640cfdaf8efa458a3507397c00a19c929d65cbcf'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_each_plugin_m2_enabled_is_recorded_as_serving_default
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_each_plugin_m2_enabled_is_recorded_as_serving_default
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: each plugin M2 enabled for default is recorded by its routing fields, the record closed; another workspace's row of the same plugin is not read.
- **real_path**: the route's own `route_plugins` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-workspaces, holding default's (and another workspace's) plugin rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

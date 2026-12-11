---
item: 7.445.00
test: voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_no_plugin_named_is_a_ready_route_with_nothing_recorded_but_its_close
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_no_plugin_named_is_a_ready_route_with_nothing_recorded_but_its_close
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

An empty page writes no page record. (Refitted at train 47's (A), 688a5a0a4: A walk whose last page served nothing never writes its done close; the route's closing record stays the opening one (done False).) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -320,2 +320,2 @@
-            if apply:
-                store.put_record(closing_record(ws, route.name, pages=page + 1, done=True))
+            if apply and serving:
+                store.put_record(closing_record(ws, route.name, pages=page + 1, done=True))
```

## Red

```
__ test_no_plugin_named_is_a_ready_route_with_nothing_recorded_but_its_close ___
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py:81: in test_no_plugin_named_is_a_ready_route_with_nothing_recorded_but_its_close
    assert records[f'MIGRATION#serving#{ROUTE}#end'].get('done') is True
E   AssertionError: assert False is True
E    +  where False = <built-in method get of dict object at 0xe10adbc64d00>('done')
E    +    where <built-in method get of dict object at 0xe10adbc64d00> = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MIGRATION#serving#plugins#end', 'route': 'plugins', 'pages': Decimal('0'), ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_no_plugin_named_is_a_ready_route_with_nothing_recorded_but_its_close
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_no_plugin_named_is_a_ready_route_with_nothing_recorded_but_its_close
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

## Reasons

- **tests_item**: with no plugin named the route is ready, reads 0, and still records its one empty page and its done close.
- **real_path**: the route's own `route_plugins` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-workspaces, holding default's (and another workspace's) plugin rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

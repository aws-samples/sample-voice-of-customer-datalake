---
item: 7.463.00
test: voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_a_lock_lost_between_pages_stops_it_and_keeps_the_rest
digest: fd96f7f384a71655c68b2747267395e6aeed66c882b4606f7d8e6ea72bf55a0c
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_a_lock_lost_between_pages_stops_it_and_keeps_the_rest
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The guard is asked before the first page only.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_routes.py b/voc-datalake/scripts/workspaces/migration_routes.py
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -675,7 +675,8 @@
     """Default's saved link rows page by page; RouteStopped past ``max_pages`` (what it did not reach is kept)."""
     cursor: Cursor = None
     for _page in range(max_pages):
-        guard()
+        if not _page:
+            guard()
         rows, cursor = store.query_control(f'WS#{ws}', SAVED_LINK_SK_PREFIX, ('pk', 'sk'), cursor)
         for row in rows:
             counts['read'] += 1
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py F    [100%]
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py:113: in test_a_lock_lost_between_pages_stops_it_and_keeps_the_rest
E   AssertionError: {'route': 'drop-saved-links', 'status': 'ready', 'outcome': 'dropped', 'read': 3, ...}
E   assert ('ready', None, 3) == ('stopped', 'lock_lost', 1)
E     
E     At index 0 diff: 'ready' != 'stopped'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_a_lock_lost_between_pages_stops_it_and_keeps_the_rest
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migration_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py .    [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py .    [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py .    [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a lock lost after the first page stops the drop by name, one row deleted, the rest kept.
- **real_path**: the route module's own `drop_saved_links` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-workspaces, holding default's and another workspace's saved link rows beside other control rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.463.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

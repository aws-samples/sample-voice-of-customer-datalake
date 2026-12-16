---
item: 7.463.00
test: voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_a_dry_run_counts_the_saved_rows_and_deletes_nothing
digest: a097fecf840a5379dd5b1e5fb5bd1bf611d1255bdd4607b71ed960cb6a906ec5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_a_dry_run_counts_the_saved_rows_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A dry run deletes the rows too. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_routes.py b/voc-datalake/scripts/workspaces/migration_routes.py
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -808,7 +808,7 @@
         rows, cursor = store.query_control(f'WS#{ws}', SAVED_LINK_SK_PREFIX, ('pk', 'sk'), cursor)
         for row in rows:
             counts['read'] += 1
-            if apply and store.delete_control({'pk': str(row['pk']), 'sk': str(row['sk'])}, SAVED_LINK_ATTRIBUTE):
+            if store.delete_control({'pk': str(row['pk']), 'sk': str(row['sk'])}, SAVED_LINK_ATTRIBUTE):
                 counts['dropped'] += 1
         if cursor is None:
             return
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py F    [100%]
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py:47: in test_a_dry_run_counts_the_saved_rows_and_deletes_nothing
E   AssertionError: {'route': 'drop-saved-links', 'status': 'ready', 'outcome': 'would_drop', 'read': 3, ...}
E   assert ('ready', 'would_drop', 3, 3) == ('ready', 'would_drop', 3, 0)
E     
E     At index 3 diff: 3 != 0
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_a_dry_run_counts_the_saved_rows_and_deletes_nothing
========================= 1 failed, 1 warning in 0.78s =========================
```

## Green

After `migration_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py .    [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py .    [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py .    [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a dry run counts default's 3 saved link rows and deletes nothing.
- **real_path**: the route module's own `drop_saved_links` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-workspaces, holding default's and another workspace's saved link rows beside other control rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

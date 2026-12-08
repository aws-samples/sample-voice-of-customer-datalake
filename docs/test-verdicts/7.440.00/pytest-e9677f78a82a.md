---
item: 7.440.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_walk_resumes_from_the_passs_own_checkpoints
digest: 992d36b67e7f0756dd055441e8add9905d11bf1dbc22e5a9c01a048d18e5e67d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_walk_resumes_from_the_passs_own_checkpoints
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A resumed walk keeps its cursor but drops the count it had read, so the step's read total is short.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2718,7 +2718,7 @@
             continue
         row = store.checkpoint(_gone_checkpoint(ws, table, store.delta)) or {}
         found = {str(family): int(count) for family, count in (row.get('gone') or {}).items()}
-        cursor, done, read_here = row.get('cursor'), bool(row.get('done')), int(row.get('read', 0))
+        cursor, done, read_here = row.get('cursor'), bool(row.get('done')), 0  # voc-eval break
         while not done:
             if pages >= max_pages:
                 return report(m1.READY, outcome=MORE_PAGES, workspace_id=ws, pages=pages, **lock.shown())
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:125: in test_the_walk_resumes_from_the_passs_own_checkpoints
E   AssertionError: assert ('delta_sourc...dback': 2}, 0) == ('delta_sourc...dback': 2}, 4)
E     
E     At index 2 diff: 0 != 4
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_walk_resumes_from_the_passs_own_checkpoints
========================= 1 failed, 1 warning in 1.18s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.21s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.24s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: one page a run, the walk resumes from the pass's own checkpoint until it ends: both gone items counted, 4 read, the checkpoint done.
- **real_path**: the migration copy's own `delta-gone` step (`scripts/workspaces/migrate_copy.py` `delta_gone_step`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies and their sources.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.440.00, for its own evaluator (voc-eval2, whose session has finished: voc-lead's ask): a later carry edited this test's file or its chain, which moved its digest. The earlier break (each run walking from the first page) now ends in a KeyError on the test's own assert line, so this Break is a new one that keeps the report's shape. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

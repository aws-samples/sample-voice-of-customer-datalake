---
item: 7.440.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_walk_resumes_from_the_passs_own_checkpoints
digest: ccbf1182b633b4995f0e8e0b8e12a2d3997f3cba96421a5b210ccdfb62d5cae4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_walk_resumes_from_the_passs_own_checkpoints
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Each run of the step walks every table from its first page. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2682,1 +2682,1 @@
-        row = store.checkpoint(_gone_checkpoint(ws, table, store.delta)) or {}
+        row = {}
```

## Red

```
_____________ test_the_walk_resumes_from_the_passs_own_checkpoints _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:125: in test_the_walk_resumes_from_the_passs_own_checkpoints
    assert (last.get('reason'), last.get('gone'), last['read']) == ('delta_source_gone', {'feedback': 2}, 4)
                                                  ^^^^^^^^^^^^
E   KeyError: 'read'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_walk_resumes_from_the_passs_own_checkpoints
============================== 1 failed in 2.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_the_walk_resumes_from_the_passs_own_checkpoints
============================== 1 passed in 2.47s ===============================
```

```
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.98s ===============================
```

## Reasons

- **tests_item**: one page a run, the walk resumes from the pass's own checkpoint until it ends: both gone items counted, 4 read, the checkpoint done.
- **real_path**: the migration copy's own `delta-gone` step (`scripts/workspaces/migrate_copy.py` `delta_gone_step`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies and their sources.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

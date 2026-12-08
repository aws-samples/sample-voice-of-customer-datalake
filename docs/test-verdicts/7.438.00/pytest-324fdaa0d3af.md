---
item: 7.438.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py::test_a_later_freezes_delta_walks_the_objects_again
digest: 3703d61d3ab91eda6f3f90bfbe2059df62f0de0b603a6dff9de9a00814feafbb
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py::test_a_later_freezes_delta_walks_the_objects_again
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Every freeze's delta is keyed on one pass. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -616,1 +616,1 @@
-    return f'{step}{DELTA_MARK}{delta}'
+    return f'{step}{DELTA_MARK}first'
```

## Red

```
______________ test_a_later_freezes_delta_walks_the_objects_again ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py:103: in test_a_later_freezes_delta_walks_the_objects_again
    assert report['families']['silver']['copied'] == 1
E   assert 0 == 1
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py::test_a_later_freezes_delta_walks_the_objects_again
============================== 1 failed in 1.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py::test_a_later_freezes_delta_walks_the_objects_again
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

```
============================== 1 passed in 1.36s ===============================
```

## Reasons

- **tests_item**: a later freeze's delta walks the objects again and copies what was written since.
- **real_path**: the migration copy's own object walks and row-object copy (`migrate_copy.py`, `migration_objects.py`, `migration_row_objects.py`) on moto's raw bucket, an S3 stand-in where the test reads each put's condition, as M3's delta pass runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

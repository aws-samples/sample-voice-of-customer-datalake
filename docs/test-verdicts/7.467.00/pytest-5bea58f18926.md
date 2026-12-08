---
item: 7.467.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_listing_row_the_migration_did_not_write_is_never_dropped
digest: 390cf2f36a0e23d06d73c1d4d56c51f286820402906603234869ad3dc18d3c18
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_listing_row_the_migration_did_not_write_is_never_dropped
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A listing row default wrote itself is dropped like the migration's (two walls, broken together: the marks check and the delete's condition). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2919,1 +2919,1 @@
-    if there is not None and copier.MIGRATED_AT in there and not store.delete_copy(listed_in, there):
+    if there is not None and not store.delete_copy(listed_in, there):
@@ -3371,1 +3371,4 @@
-    return _delete_if(table, {name: copy[name] for name in keys}, '#at = :at AND #from = :from',
+    if copier.MIGRATED_AT not in copy:
+        table.delete_item(Key={name: copy[name] for name in keys})
+        return True
+    return _delete_if(table, {name: copy[name] for name in keys}, '#at = :at AND #from = :from',
```

## Red

```
_______ test_a_listing_row_the_migration_did_not_write_is_never_dropped ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:594: in test_a_listing_row_the_migration_did_not_write_is_never_dropped
    assert (listing['pk'], listing['sk']) in rows_by_key(deployment.tables['voc-conversations'])
E   AssertionError: assert ('WS#ws_01M9ARCSEJM08R491GV26XD4CA#CONVERSANTS', 'u1') in {}
E    +  where {} = rows_by_key(dynamodb.Table(name='voc-conversations'))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_listing_row_the_migration_did_not_write_is_never_dropped
============================== 1 failed in 1.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_listing_row_the_migration_did_not_write_is_never_dropped
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 1.31s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **tests_item**: a conversant row with no migration marks stays, the gone copy deleted.
- **real_path**: the migration copy's own `delta-gone` step and its apply (`scripts/workspaces/migrate_copy.py`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies, their listings and voc-workspaces' tombstones.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

---
item: 7.461.00
test: voc-datalake/lambda/shared/test/test_migration_mark_moved.py::test_no_mark_is_not_moved_and_reads_no_freeze_row
digest: 18a65951bd5eafdb52a8a9cc923fa7bd6a134d8e893e7e38d21d02cbd5911c68
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_moved.py::test_no_mark_is_not_moved_and_reads_no_freeze_row
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The freeze row is read before the mark. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/migration_mark.py
+++ b/voc-datalake/lambda/shared/migration_mark.py
@@ -111,1 +111,1 @@
-    return consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) is not None and not deployment_frozen(workspaces)
+    return not deployment_frozen(workspaces) and consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) is not None
```

## Red

```
______________ test_no_mark_is_not_moved_and_reads_no_freeze_row _______________
<scratch>/voc-datalake/lambda/shared/test/test_migration_mark_moved.py:27: in test_no_mark_is_not_moved_and_reads_no_freeze_row
    assert [call.kwargs['Key'] for call in table.get_item.call_args_list] == [MARK_KEY]
E   AssertionError: assert [{'pk': 'MIGR...'sk': 'mark'}] == [{'pk': 'MIGR...'sk': 'mark'}]
E     
E     At index 0 diff: {'pk': 'MIGRATION#freeze', 'sk': 'freeze'} != {'pk': 'MIGRATION#mark', 'sk': 'mark'}
E     Left contains one more item: {'pk': 'MIGRATION#mark', 'sk': 'mark'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark_moved.py::test_no_mark_is_not_moved_and_reads_no_freeze_row
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark_moved.py::test_no_mark_is_not_moved_and_reads_no_freeze_row
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

## Reasons

- **tests_item**: with no mark the deployment has not moved, and the freeze row is not read.
- **real_path**: the shared `deployment_moved` itself (`lambda/shared/migration_mark.py`), over moto's voc-workspaces or a stand-in.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

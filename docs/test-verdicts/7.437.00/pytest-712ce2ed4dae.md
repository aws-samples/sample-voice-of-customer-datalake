---
item: 7.437.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_the_delta_copies_an_item_added_since_m2
digest: a4ae8c2e341640f2d1af8fe57f2b3286451248e5704139c6c7881b9b0a92ac78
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_the_delta_copies_an_item_added_since_m2
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The delta pass is keyed on M2's done checkpoint.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -636,7 +636,7 @@
         return step
     if not _PASS_NAME.fullmatch(delta):
         raise ValueError("a delta pass's name is one plain token")
-    return f'{step}{DELTA_MARK}{delta}'
+    return step
 
 
 def checkpoint_row(ws: str, table: str, step: str, families: Mapping[str, Counts], cursor: Mapping[str, Any] | None,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py:135: in test_the_delta_copies_an_item_added_since_m2
E   AssertionError: assert {'read': 2, '...nged': 0, ...} == {'read': 3, '...nged': 0, ...}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'recopied': 0} != {'recopied': 1}
E     {'already': 0} != {'already': 1}
E     {'copied': 2} != {'copied': 1}
E     {'read': 2} != {'read': 3}
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_the_delta_copies_an_item_added_since_m2
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py .       [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py .       [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py .       [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a source added since M2 is copied by the delta (`copied` 1), the changed one put again (`recopied` 1).
- **real_path**: the migration copy's own settings step (`scripts/workspaces/migrate_copy.py`, run through the script's own wiring, its store `store_for` on moto) with `Store.delta` set to the freeze's pass, as M3's runner will.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.437.00, for its own evaluator, whose session has finished (voc-lead's ask): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

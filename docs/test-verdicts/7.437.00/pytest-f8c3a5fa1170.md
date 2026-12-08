---
item: 7.437.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_m2_walking_again_counts_the_change_and_never_puts_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_m2_walking_again_counts_the_change_and_never_puts_it
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

M2 puts a changed source again over its copy too.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2136,7 +2136,7 @@
         copier.copy_page(rows, table, name, ws, at, key, families[name],
                          put_new=lambda item: store.put_copy(table, item),
                          existing=lambda item: store.read_copy(table, item),
-                         replace=partial(store.replace_copy, table) if store.delta else None,
+                         replace=partial(store.replace_copy, table),
                          **({'transform': transforms[name]} if name in transforms else {}))
     if copied_now:
         renew()  # and still this run's before the checkpoint
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py:74: in test_m2_walking_again_counts_the_change_and_never_puts_it
E   AssertionError: assert {'read': 2, '... 'changed': 0} == {'read': 2, '... 'changed': 1}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'changed': 0} != {'changed': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_m2_walking_again_counts_the_change_and_never_puts_it
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py .       [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py .       [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py .       [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: M2 walking again counts the changed brand `changed` and leaves its copy as it was.
- **real_path**: the migration copy's own settings step (`scripts/workspaces/migrate_copy.py`, run through the script's own wiring, its store `store_for` on moto) with `Store.delta` set to the freeze's pass, as M3's runner will.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.437.00, for its own evaluator, whose session has finished (voc-lead's ask): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

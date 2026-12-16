---
item: 7.437.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_m2_run_again_after_its_walk_is_done_walks_nothing_and_leaves_the_change
digest: 3a7a0e2f92b24440b3f912d9ae282657c1ce862a50392ec0f4736f288129ddd4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_m2_run_again_after_its_walk_is_done_walks_nothing_and_leaves_the_change
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

M2 walks a done step again (two walls, broken together: the step's done short cut and the page's check of its checkpoint). In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2995,7 +2995,7 @@
     state = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, table, copier.walk_step(step, store.delta))),
                            names, objects=ROW_OBJECT_STEPS.get(step, frozenset()), delta=bool(store.delta))
     families, cursor, pages = state.families, state.cursor, state.pages
-    if state.done:
+    if state.done and False:
         return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages)
     lock = LockState()
     inline: list[str] = []  # the feedback step's objects copied now (``_object_ready``): this run's, stops included
@@ -3079,7 +3079,7 @@
     walked = copier.walk_step(step, store.delta)  # M2's step, or M3's delta pass of it
     standing = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, table, walked)), names,
                               objects=ROW_OBJECT_STEPS.get(step, frozenset()))
-    if (standing.pages, standing.cursor, standing.done) != (page - 1, dict(cursor) if cursor else None, False):
+    if (standing.pages, standing.cursor, False) != (page - 1, dict(cursor) if cursor else None, False):
         raise CheckpointMoved
     items, after = store.scan_page(table, cursor)
     at = now().isoformat()
```

## Red

```
_ test_m2_run_again_after_its_walk_is_done_walks_nothing_and_leaves_the_change _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py:65: in test_m2_run_again_after_its_walk_is_done_walks_nothing_and_leaves_the_change
    assert report['families'][STEP] == {'read': 2, 'copied': 2, 'already': 0, 'changed': 0}
E   AssertionError: assert {'read': 4, '... 'changed': 1} == {'read': 2, '... 'changed': 0}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'changed': 1} != {'changed': 0}
E     {'already': 1} != {'already': 0}
E     {'read': 4} != {'read': 2}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_m2_run_again_after_its_walk_is_done_walks_nothing_and_leaves_the_change
============================== 1 failed in 1.32s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_m2_run_again_after_its_walk_is_done_walks_nothing_and_leaves_the_change
============================== 1 passed in 1.46s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

## Reasons

- **tests_item**: M2 run again after its walk is done reports its checkpoint's counts and leaves the renamed brand unseen.
- **real_path**: the migration copy's own settings step (`scripts/workspaces/migrate_copy.py`, run through the script's own wiring, its store `store_for` on moto) with `Store.delta` set to the freeze's pass, as M3's runner will.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.437.00, for its own evaluator: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, each of its hunks applied in turn to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.

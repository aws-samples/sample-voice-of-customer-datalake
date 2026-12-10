---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rerun_after_the_unmark_finishes_the_tail_alone
digest: bc142030b7cdf76ef6dcafd73e0c29fd7603ed131484591584af3b3ab46cb328
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: 37139a4a8
tree: 0531b4c53ac919973ba925cff6e893fb645e8f95
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M4's rollback (7.566.00, landed as 7.537.00): `migrate_rollback.py rollback` rolls back an M3 mark whose step 7 has not
begun (a held run, past its hold's end too, or a run stopped after its mark; a begun step 7 is refused forward only),
under its own hold of the lock: the comparison, the routes undone (`migration_unroute.py`: tokens and voice sessions
lose their workspace, form lookups deleted, review links written back from the saved rows, each write conditional on
the row still naming default and checked against its route's record first; no erased address is written back), one
transaction that deletes the mark and puts default's `META` back to `migrating`, the saved links dropped, the freeze's
wait, the freeze lifted, the hold's alarm deleted; a rerun after the unmark finishes the tail.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rerun_after_the_unmark_finishes_the_tail_alone
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 40 tree (37139a4a8), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A rerun that finishes the tail lifts the freeze without dropping the saved links. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -206,2 +206,2 @@
-    dropped = routes.drop_saved_links(steps.unroute_store.routes, default, apply=True, guard=_guard(store, holder),
-                                      max_pages=steps.max_pages)
+    dropped = {'status': 'ready', 'dropped': 0} if shown.get(TAIL) else routes.drop_saved_links(
+        steps.unroute_store.routes, default, apply=True, guard=_guard(store, holder), max_pages=steps.max_pages)
```

## Red

```
____________ test_a_rerun_after_the_unmark_finishes_the_tail_alone _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:220: in test_a_rerun_after_the_unmark_finishes_the_tail_alone
    assert world.log == ['drop-saved-links', f'alarm:{FREEZE_HOLDER}']
E   AssertionError: assert ['alarm:migration-m3-earlier'] == ['drop-saved-...n-m3-earlier']
E     
E     At index 0 diff: 'alarm:migration-m3-earlier' != 'drop-saved-links'
E     Right contains one more item: 'alarm:migration-m3-earlier'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rerun_after_the_unmark_finishes_the_tail_alone
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rerun_after_the_unmark_finishes_the_tail_alone
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 1.28s ===============================
```

## Reasons

- **tests_item**: No mark, M3's freeze, default migrating: ready/rolled_back with tail, the log only the drop and the alarm.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

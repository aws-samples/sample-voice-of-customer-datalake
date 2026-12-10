---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_comparison_that_is_not_ready_undoes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_comparison_that_is_not_ready_undoes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 40 tree (37139a4a8), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A comparison that is not ready still lets step 5's routes be undone before it refuses. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -184,1 +184,4 @@
-    compared = steps.compare(held, holder)
+    compared = steps.compare(held, holder)
+    if compared.get('status') != m1.READY:
+        unrouting.unroute(steps.unroute_store, default, steps.key(default), apply=True,
+                          guard=_guard(store, holder), max_pages=steps.max_pages)
```

## Red

```
______________ test_a_comparison_that_is_not_ready_undoes_nothing ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:177: in test_a_comparison_that_is_not_ready_undoes_nothing
    report = _stopped(world, 'compare_refused', [f'compare:{HOLDER}'])
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:170: in _stopped
    assert world.log == log
E   AssertionError: assert ['compare:mig...nroute:apply'] == ['compare:mig...on-m3-abc123']
E     
E     Left contains one more item: 'unroute:apply'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_comparison_that_is_not_ready_undoes_nothing
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_comparison_that_is_not_ready_undoes_nothing
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: A comparison answering refused/default_differs stops compare_refused with only the comparison run, its reason kept, the freeze kept.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

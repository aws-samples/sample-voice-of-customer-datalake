---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_comparison_that_is_not_ready_undoes_nothing
digest: 707c4249fe56697a8a85454ba0e3b1c211fcc1110ec461247208bbe31313bfe2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -195,1 +195,4 @@
-    compared = steps.compare(held, holder)
+    compared = steps.compare(held, holder)
+    if compared.get('status') != m1.READY:
+        unrouting.unroute(steps.unroute_store, default, steps.key(default), apply=True,
+                          guard=_guard(store, holder), max_pages=steps.max_pages)
```

## Red

```
______________ test_a_comparison_that_is_not_ready_undoes_nothing ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:179: in test_a_comparison_that_is_not_ready_undoes_nothing
    report = _stopped(world, 'compare_refused', [f'compare:{HOLDER}'])
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:170: in _stopped
    report = world.run()
             ^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:85: in run
    return self.script.rollback_step(store, _m2_store(self.script.cutover, []), apply=apply, holder=HOLDER,
<scratch>/voc-datalake/scripts/workspaces/migrate_rollback.py:170: in rollback_step
    return m2.under_lock(store, holder, report, lambda: _rolled_back(store, m2_store, holder, steps, report))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:526: in under_lock
    return _under_lock(store, holder, report, work)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:515: in _under_lock
    result = _recorded(store, holder, report, work)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:535: in _recorded
    result = {**work(), 'operator': operator}
                ^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_rollback.py:170: in <lambda>
    return m2.under_lock(store, holder, report, lambda: _rolled_back(store, m2_store, holder, steps, report))
                                                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_rollback.py:184: in _rolled_back
    stopped = _before_the_unmark(store, held, holder, steps, again, undone)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_rollback.py:197: in _before_the_unmark
    unrouting.unroute(steps.unroute_store, default, steps.key(default), apply=True,
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:58: in _unroute
    assert now is not None
E   assert None is not None
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_comparison_that_is_not_ready_undoes_nothing
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_comparison_that_is_not_ready_undoes_nothing
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: A comparison answering refused/default_differs stops compare_refused with only the comparison run, its reason kept, the freeze kept.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

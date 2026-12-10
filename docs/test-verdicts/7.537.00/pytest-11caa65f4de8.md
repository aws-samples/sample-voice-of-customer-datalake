---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 40 tree (37139a4a8), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The unmark's transaction clears the mark but leaves default's META active (its move dropped from the transaction). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -255,2 +255,3 @@
-        items = unmark_items(default, mark_holder, workspaces_table=workspaces_table,
-                             aggregates_table=aggregates_table, freeze_holder=freeze_holder, holder=holder, now=now())
+        items = [item for item in unmark_items(default, mark_holder, workspaces_table=workspaces_table,
+                                               aggregates_table=aggregates_table, freeze_holder=freeze_holder,
+                                               holder=holder, now=now()) if 'Update' not in item]
```

## Red

```
_ test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:268: in test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
    assert _state(control) == (False, 'migrating')
E   AssertionError: assert (False, 'active') == (False, 'migrating')
E     
E     At index 1 diff: 'active' != 'migrating'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
============================== 1 failed in 3.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
============================== 1 passed in 3.47s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **tests_item**: The unmark answers None, the mark is gone and default's META is migrating, the freeze row stands.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

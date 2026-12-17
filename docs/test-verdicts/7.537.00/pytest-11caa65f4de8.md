---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
digest: 654a557176b489fa2059160032f498060310ad72bf56a1837198e7ee93c4075e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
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

The unmark's transaction clears the mark but leaves default's META active (its move dropped from the transaction). In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -424,7 +424,8 @@
     """``RollbackSteps.unmark`` over the resource client's ``transact_write_items``: the transaction sent with the
     run's holder as its token (the mark's writer's ``send``)."""
     def unmark(default: str, mark_holder: str, freeze_holder: str, holder: str) -> str | None:
-        items = unmark_items(default, mark_holder, workspaces_table=workspaces_table,
-                             aggregates_table=aggregates_table, freeze_holder=freeze_holder, holder=holder, now=now())
+        items = [item for item in unmark_items(default, mark_holder, workspaces_table=workspaces_table,
+                                               aggregates_table=aggregates_table, freeze_holder=freeze_holder,
+                                               holder=holder, now=now()) if 'Update' not in item]
         return mark_writer.send(transact, items, holder, UNMARK_REASONS, UNMARK_CANCELLED)
     return unmark
```

## Red

```
_ test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:375: in test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
    assert _state(control) == (False, 'migrating')
E   AssertionError: assert (False, 'active') == (False, 'migrating')
E     
E     At index 1 diff: 'active' != 'migrating'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
============================== 1 failed in 2.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_unmark_deletes_the_mark_and_puts_default_back_to_migrating_in_one_transaction
============================== 1 passed in 2.13s ===============================
```

```
============================== 1 passed in 2.22s ===============================
```

```
============================== 1 passed in 2.19s ===============================
```

## Reasons

- **tests_item**: The unmark answers None, the mark is gone and default's META is migrating, the freeze row stands.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.537.00, for its own evaluator, voc-eval2: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_rollback.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).

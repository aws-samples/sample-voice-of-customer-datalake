---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went
digest: ef5ad8acaed7ab2cc7d0b6f272933ac6702d655038ac773e73df1e0dba54aef3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 40 tree (37139a4a8), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A route's pages' records count only when its closing record says done, so a route a cut-over stopped inside has nothing recorded. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -158,2 +158,3 @@
-        rows, cursor = store.query_control(f'WS#{ws}', prefix, ('pk', 'sk', 'digests'), cursor)
-        digests.update(digest for row in rows if 'digests' in row for digest in routes.unpacked_digests(row))
+        rows, cursor = store.query_control(f'WS#{ws}', prefix, ('pk', 'sk', 'digests', 'done'), cursor)
+        if any(row.get('done') is True for row in rows):
+            digests.update(digest for row in rows if 'digests' in row for digest in routes.unpacked_digests(row))
```

## Red

```
_____ test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went _____
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py:160: in test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went
    assert answer['status'] == 'ready', answer
E   AssertionError: {'status': 'stopped', 'reason': 'serving_row_not_recorded', 'stopped_at': 'forms', 'checked': True, ...}
E   assert 'stopped' == 'ready'
E     
E     - ready
E     + stopped
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went
============================== 1 failed in 0.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

## Reasons

- **tests_item**: With forms' closing record not done and review-links never routed, the undo is ready, forms 1 and review-links 0 unrouted, the deployment as before.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

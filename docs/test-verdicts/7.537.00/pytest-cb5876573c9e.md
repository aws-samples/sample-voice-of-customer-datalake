---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went
digest: 2c0547abebc21dc2627b79394135d42ee24b1ae91a372077dad34a1308016a5e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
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

Recorded_digests counts a route's page digests only when a done closing record is among the rows read, so a route the cut-over stopped inside is not undone.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_unroute.py b/voc-datalake/scripts/workspaces/migration_unroute.py
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -172,8 +172,9 @@
     digests: set[str] = set()
     cursor: routes.Cursor = None
     for _page in range(max_pages):
-        rows, cursor = store.query_control(f'WS#{ws}', prefix, ('pk', 'sk', 'digests'), cursor)
+        rows, cursor = store.query_control(f'WS#{ws}', prefix, ('pk', 'sk', 'digests', 'done'), cursor)  # voc-eval break
         digests.update(digest for row in rows if 'digests' in row and not str(row['sk']).startswith(carries)
+                       and any(other.get('done') is True for other in rows)  # voc-eval break
                        for digest in routes.unpacked_digests(row))
         if cursor is None:
             return frozenset(digests)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py:173: in test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went
E   AssertionError: {'status': 'stopped', 'reason': 'serving_row_not_recorded', 'stopped_at': 'forms', 'checked': True, ...}
E   assert 'stopped' == 'ready'
E     
E     - ready
E     + stopped
FAILED voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went
========================= 1 failed, 1 warning in 0.75s =========================
```

## Green

After `migration_unroute.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: With forms' closing record not done and review-links never routed, the undo is ready, forms 1 and review-links 0 unrouted, the deployment as before.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own rule, refitted to today's code (its line moved or was rewritten); the Red and Green above are this run's.

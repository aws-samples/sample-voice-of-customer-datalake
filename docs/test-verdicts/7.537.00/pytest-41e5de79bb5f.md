---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_an_erasure_meanwhile_refuses_the_put_back_and_writes_no_address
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_an_erasure_meanwhile_refuses_the_put_back_and_writes_no_address
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 40 tree (37139a4a8), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A link whose copy an erasure de-identified goes back as the saved row, its erased address included (the copy's fields only checked, not carried). In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_unroute.py b/voc-datalake/scripts/workspaces/migration_unroute.py
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -378,7 +378,7 @@
     if not walk.store.deidentified(ref):
         raise routes.RouteStopped(LINK_COPY_CHANGED)
     back = {name: value for name, value in link.items() if name not in ERASED_LINK_FIELDS}
-    back.update(held)
+    back = dict(link)
     return {'link': back, 'scrubbed': True, 'copy_fields': held}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py:240: in test_an_erasure_meanwhile_refuses_the_put_back_and_writes_no_address
E   assert 'reviewer@example.com' not in "{'pk': 'DOC...798761600')}"
E     
E     'reviewer@example.com' is contained here:
E       mails': ['reviewer@example.com']}, 'created_by_name': 'Ada', 'ttl': Decimal('1798761600')}
E     ?           ++++++++++++++++++++
FAILED voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_an_erasure_meanwhile_refuses_the_put_back_and_writes_no_address
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `migration_unroute.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: An erasure between the read and the put refuses link_changed with the link still routed; the rerun keeps the erased address out (erased_kept_out 1, no address in the link).
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

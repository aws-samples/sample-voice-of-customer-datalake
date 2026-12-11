---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_dry_run_checks_every_route_and_writes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_dry_run_checks_every_route_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 40 tree (37139a4a8), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A dry run also runs the write pass. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -358,1 +358,1 @@
-    for applying in ((False, True) if apply else (False,)):
+    for applying in (False, True):
```

## Red

```
_____________ test_a_dry_run_checks_every_route_and_writes_nothing _____________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py:123: in test_a_dry_run_checks_every_route_and_writes_nothing
    assert (rows_by_key(world['projects']), rows_by_key(world['workspaces'])) == routed
E   AssertionError: assert ({('DOCSHARE#...), ...}, ...}) == ({('DOCSHARE#...), ...}, ...})
E     
E     At index 0 diff: {('DOCSHARE#shr_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'META'): {'pk': 'DOCSHARE#shr_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'sk': 'META', 'share_id': 'shr_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'project_id': 'p1', 'secret_hash': 'h-link', 'audience': {'mode': 'list', 'emails': ['reviewer@example.com']}, 'created_by_name': 'Ada', 'ttl': Decimal('1798761600')}, ('MCPGTOKEN', 'TOKEN#mcpg_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'): {'pk': 'MCPGTOKEN', 'sk': 'TOKEN#mcpg_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'secret_hash': 'h1', 'created_by': 'sub-ada', 'scope': 'read'}, ('MCPGTOKE...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_dry_run_checks_every_route_and_writes_nothing
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_dry_run_checks_every_route_and_writes_nothing
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **tests_item**: The dry run answers ready/would_unroute and both tables are as the routes left them.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

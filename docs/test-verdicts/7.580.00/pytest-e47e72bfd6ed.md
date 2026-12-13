---
item: 7.580.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestTheEngineeringMarksLast::test_a_workspaces_lineage_not_due_is_passed_too
digest: 7b98a8e341cc181d72793952664a27eafc0451b0d5087a890dc37e5c5a914ed3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2b: an erasure by email reaches the engineering copies M2 makes before M3's step 7, and M1 stops declaring `family_forms` (docs/multi-workspace.md, 3g3-c; TENETS.md D5). Outside a migration nothing changes. While a default migrates, the new `-c migrationDefault` (an operator's flag for the migration's window) gives the erasure its reach; without it an erasure that would reach the engineering data fails closed, and M2's two engineering steps (an operator's script) refuse.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestTheEngineeringMarksLast::test_a_workspaces_lineage_not_due_is_passed_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

The flag is set only when the workspaces' lineage was due and walked.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1378,7 +1378,7 @@
             handed_over = _PHASE_RUNNERS[phase](walk, at)
             if handed_over is not None:
                 return handed_over
-        if phase == PHASE_WORKSPACE_LINEAGE:
+        if phase == PHASE_WORKSPACE_LINEAGE and due:  # voc-eval break
             # Walked to its end, or not due: a later hand-over at the engineering marks knows (_with_workspace_lineage).
             walk.run[WORKSPACE_LINEAGE_PASSED] = True
     return None
```

## Red

```
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py:323: in test_a_workspaces_lineage_not_due_is_passed_too
E   AssertionError: assert None is True
E    +  where None = <built-in method get of dict object at 0xf6369345a180>('workspace_lineage_passed')
E    +    where <built-in method get of dict object at 0xf6369345a180> = {'mode': 'retention'}.get
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestTheEngineeringMarksLast::test_a_workspaces_lineage_not_due_is_passed_too
============================== 1 failed in 0.20s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestTheEngineeringMarksLast::test_a_workspaces_lineage_not_due_is_passed_too
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.16s ===============================
```

```
============================== 1 passed in 0.16s ===============================
```

## Reasons

- **Tests the item.** A workspaces lineage not due is passed too.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the flag is set only when the workspaces' lineage was due and walked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.580.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.

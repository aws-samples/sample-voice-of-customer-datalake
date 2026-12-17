---
item: 7.580.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_with_every_precondition_checked_and_passing_it_is_ready
digest: 64fdabdac47f86a655c68cf12e1109b4b9cc2e7fdcffca3e65c003f1db15e9a0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_with_every_precondition_checked_and_passing_it_is_ready
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

NOT_BUILT names a part of M1 as unbuilt: precondition 2 refuses as not checked.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -160,7 +160,7 @@
 DECLARED: Final = cast('tuple[tuple[int, str, str], ...]', ())  # its shape kept (a type checker narrows a bare ())
 #: The parts of M1 not built yet, by precondition (0: M1's own counts), each refusing as not checked: none since
 #: M1b-3 built the last six (kept, so a later part of M1 can name itself here first).
-NOT_BUILT: tuple[tuple[int, str], ...] = ()  # not Final: a Final () would type its entries as never
+NOT_BUILT: tuple[tuple[int, str], ...] = ((2, 'engineering_erasure_reach'),)  # voc-eval break
 #: ``--wait``: at most an hour, sampled every half minute (the design's bounded wait for running work to end).
 MAX_WAIT: Final = 3600
 WAIT_INTERVAL: Final = 30
```

## Red

```
_________ test_with_every_precondition_checked_and_passing_it_is_ready _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:473: in test_with_every_precondition_checked_and_passing_it_is_ready
    assert (report['status'], script.exit_code(report)) == ('ready', 0)
E   AssertionError: assert ('refused', 1) == ('ready', 0)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_with_every_precondition_checked_and_passing_it_is_ready
============================== 1 failed in 2.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_with_every_precondition_checked_and_passing_it_is_ready
============================== 1 passed in 2.03s ===============================
```

```
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 2.07s ===============================
```

## Reasons

- **Tests the item.** With every precondition checked and passing it is ready.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (nOT_BUILT names a part of M1 as unbuilt: precondition 2 refuses as not checked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.

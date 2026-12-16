---
item: 7.580.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestWhileADefaultMigratesWithoutTheFlag::test_a_malformed_setting_fails_an_erasure_named_while_a_default_migrates
digest: cf054a6e3961da8e174e304b2a48675f959e0725d2e755bd8fbe44400bfe3ed2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestWhileADefaultMigratesWithoutTheFlag::test_a_malformed_setting_fails_an_erasure_named_while_a_default_migrates
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

The up-front erasure check looks only at the next phase (remaining[:1]), which is never an engineering one, so the erasure is never checked before it deletes.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1350,7 +1350,7 @@
     # that phase, or one at the engineering marks from the build before) makes those marks first, so its check waits
     # for the engineering marks, as a window's does.
     marks_first = remaining[:1] == [PHASE_WORKSPACE_LINEAGE]
-    if not marks_first and _erasure_reaches_engineering(walk.run, remaining):
+    if not marks_first and _erasure_reaches_engineering(walk.run, remaining[:1]):  # voc-eval break
         # 3g3-c slice 2b (TENETS.md D5): an erasure checks, before it changes anything, that it walks the copies M2
         # makes under a migrating default (-c migrationDefault), or fails, named.
         _require_engineering_copies_reached(walk)
```

## Red

```
_ TestWhileADefaultMigratesWithoutTheFlag.test_a_malformed_setting_fails_an_erasure_named_while_a_default_migrates _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py:226: in test_a_malformed_setting_fails_an_erasure_named_while_a_default_migrates
    _failed_before_deleting_anything(aws, result)
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py:140: in _failed_before_deleting_anything
    assert (result['status'], result['deleted_items'], aws['feedback'].scan()['Count']) == ('failed', 0, 2)
E   AssertionError: assert ('completed', 1, 1) == ('failed', 0, 2)
E     
E     At index 0 diff: 'completed' != 'failed'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestWhileADefaultMigratesWithoutTheFlag::test_a_malformed_setting_fails_an_erasure_named_while_a_default_migrates
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestWhileADefaultMigratesWithoutTheFlag::test_a_malformed_setting_fails_an_erasure_named_while_a_default_migrates
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** A malformed setting fails an erasure named while a default migrates.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the up-front erasure check looks only at the next phase (remaining[:1]), which is never an engineering one, so the erasure is never checked before it deletes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.580.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

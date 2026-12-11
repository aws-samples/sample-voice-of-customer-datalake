---
item: 7.509.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_the_phases_of_defaults_whole_source_job_with_the_scope_set
digest: e450e685b62bb5fa167e76c37906bd319cd6af460a9fe351326d18d4e504d13c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 4: the engineering scope's workspace (default's) is deleted, exported and erased with its engineering data.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_the_phases_of_defaults_whole_source_job_with_the_scope_set
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 36's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec9a1890a.

## Break

Default's whole-source job (raw_phase set) also gets the agents' memory phase, which is an erasure by email's alone.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1259,7 +1259,7 @@
         raw_phase = [PHASE_RAW] if walk.run.get('field') == SOURCE_FIELD else []
         # 3g3-c part 4: the engineering scope's own workspace's erasure (default's, once ENGINEERING_WORKSPACE names
         # it) also walks the agents' memory and the engineering marks, in the deployment's order; never another's.
-        memory_phase = [PHASE_AGENT_MEMORY] if agent_memory.applies(walk.run, walk.tables, bool(USER_POOL_ID)) else []
+        memory_phase = [PHASE_AGENT_MEMORY] if (agent_memory.applies(walk.run, walk.tables, bool(USER_POOL_ID)) or raw_phase) else []  # voc-eval break
         engineering_phase = [PHASE_ENGINEERING_LINEAGE] if (
             engineering_lineage.applies(walk.tables) and engineering_lineage.engineering_job(walk.run)) else []
         return [*phases, *radar_phase, *boards_phase, *projects_phase, *memory_phase, *ballots_phase, *raw_phase,
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:387: in test_the_phases_of_defaults_whole_source_job_with_the_scope_set
E   AssertionError: assert 'agent_memory' not in ['items', 'form_tests', 'radar', 'agent_memory', 'raw', 'exports', ...]
E    +  where 'agent_memory' = handler.PHASE_AGENT_MEMORY
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_the_phases_of_defaults_whole_source_job_with_the_scope_set
========================= 1 failed, 1 warning in 0.63s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py . [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The phases of defaults whole source job with the scope set.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (default's whole-source job (raw_phase set) also gets the agents' memory phase, which is an erasure by email's alone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.509.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.509.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

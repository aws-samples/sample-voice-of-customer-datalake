---
item: 7.509.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_defaults_erasure_says_nothing_of_the_deployments_directory_or_memory
digest: 811f4017fe218246d3afbb82aedd1cbc5b0ef71cc02efae12bfe350c10d40187
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_defaults_erasure_says_nothing_of_the_deployments_directory_or_memory
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 36's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec9a1890a.

## Break

The memory erased/refused counter is written on every job, default's own included (the job_scope gate dropped).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/agent_memory.py b/voc-datalake/lambda/jobs/retention/agent_memory.py
--- a/voc-datalake/lambda/jobs/retention/agent_memory.py
+++ b/voc-datalake/lambda/jobs/retention/agent_memory.py
@@ -162,7 +162,7 @@
             done = erase_person_rows(self._client, self._table, scope, sub, actor=erasure_actor(self._run),
                                      legal_basis=str(self._run.get('legal_basis') or ''), now=self._clock())
             deleted += done.deleted
-        if job_scope(self._run) is None:   # (the job's own row, as in ``_resolve``)
+        if True:  # voc-eval break
             workspaces.count(self._run, AGENT_MEMORY_COUNTER if deleted else AGENT_MEMORY_REFUSED_COUNTER)
         self._saved.take_off(sub)
 
```

## Red

```
_ TestDefaultsOwnErasure.test_defaults_erasure_says_nothing_of_the_deployments_directory_or_memory _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py:529: in test_defaults_erasure_says_nothing_of_the_deployments_directory_or_memory
    assert [name for name in (AGENT_MEMORY_COUNTER, AGENT_MEMORY_REFUSED_COUNTER, AGENT_MEMORY_NOT_ERASED_COUNTER)
E   AssertionError: assert ['agent_memory_people_erased'] == []
E     
E     Left contains one more item: 'agent_memory_people_erased'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_defaults_erasure_says_nothing_of_the_deployments_directory_or_memory
============================== 1 failed in 1.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestDefaultsOwnErasure::test_defaults_erasure_says_nothing_of_the_deployments_directory_or_memory
============================== 1 passed in 1.42s ===============================
```

```
============================== 1 passed in 1.43s ===============================
```

```
============================== 1 passed in 1.43s ===============================
```

## Reasons

- **Tests the item.** Defaults erasure says nothing of the deployments directory or memory.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the memory erased/refused counter is written on every job, default's own included (the job_scope gate dropped)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.509.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.509.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.509.00, taken for voc-eval/248 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval2/1 at bfc3132ef as 7.509.00, taken for voc-eval/248 (voc-lead's 01:23 (12-14), which gave voc-eval2 the moved verdicts in the files 7.593.00 touches): a later carry or train 59's 7.593.00 edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

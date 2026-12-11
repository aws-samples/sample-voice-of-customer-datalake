---
item: 7.220.00
test: voc-datalake/lambda/shared/test/test_grounding_workspace.py::test_a_workspaces_grounding_holds_its_own_company_context_only
digest: f75c6c13b3d625250d146632085aa501f9c257d20ea19d89a30b23eee1028ae6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

Pursue and the document generator take the workspace (3h S8-4): a workspace's PRD, PR/FAQ and product report start their job in the request's scope and run there, on the direct path and every Step Functions step: the project's partition, its feedback window and labels, its product context, the document's listing and save and the job row are the workspace's; the grounding is that workspace's own company context (none when it has none) with no memory recalled; the feedback boards' requests are refused in a workspace (the route answers 400, the generator skips them); the deployment's documents are grounded as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_grounding_workspace.py::test_a_workspaces_grounding_holds_its_own_company_context_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1a008d39b, the carry's base.

## Break

A workspace's grounding holds the deployment's company context.

```diff
diff --git a/voc-datalake/lambda/shared/grounding.py b/voc-datalake/lambda/shared/grounding.py
--- a/voc-datalake/lambda/shared/grounding.py
+++ b/voc-datalake/lambda/shared/grounding.py
@@ -155,7 +155,7 @@
         raise ValueError(f'Unknown grounding policy: {policy!r}')
     personal_sub = caller_sub if policy == POLICY_PRIVATE else None
     hidden = _hidden_for(scope, aggregates_table, workspace=workspace)
-    context = company_context_block(aggregates_table, personal_sub, hidden, workspace=workspace)
+    context = company_context_block(aggregates_table, personal_sub, hidden, workspace=None)
     recalled = [] if workspace is not None else _recall(
         memory_table, query, policy=policy, caller_sub=personal_sub, scope=scope, hidden=hidden, kinds=kinds, k=k)
     memories = memory_block(recalled)
```

## Red

```
________ test_a_workspaces_grounding_holds_its_own_company_context_only ________
<scratch>/voc-datalake/lambda/shared/test/test_grounding_workspace.py:67: in test_a_workspaces_grounding_holds_its_own_company_context_only
    assert _visions(result.text) == ['Alderbrook']
E   AssertionError: assert ['Deployment'] == ['Alderbrook']
E     
E     At index 0 diff: 'Deployment' != 'Alderbrook'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_grounding_workspace.py::test_a_workspaces_grounding_holds_its_own_company_context_only
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_grounding_workspace.py::test_a_workspaces_grounding_holds_its_own_company_context_only
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

## Reasons

- **Tests the item.** A workspace's grounding holds its own company context only.
- **Real path.** The real `build_grounding` over moto's aggregates table, the memory recall a recorded stub.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a workspace's grounding holds the deployment's company context), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/131 on voc-lead's carry of voc-mp-c's c99f939c7 as 7.224.00 (tree cd4962a6, at 1a008d39b): its file or one it imports changed (S1c-b's calls name `workspace`), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/131 after voc-lead's two landing fixes on 7.224.00 (tree bfb0f5c0, at 1a008d39b: a shared store stub in memory_fixtures.py, and agents_store's write_last_run_status with the guard's counts moved), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.220.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.

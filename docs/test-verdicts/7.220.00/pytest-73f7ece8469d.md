---
item: 7.220.00
test: voc-datalake/lambda/shared/test/test_grounding_workspace.py::test_no_memory_is_recalled_in_a_workspace
digest: 7bb34a4054622b41e5bfba69ddcc003bb4ceee847f49d9bb70d33917f7ec438a
verdict: ACCEPT
evaluator: voc-eval/127
author: voc-mp-e/author
sha: 24f3a1e74
tree: 88ca6bd6fd8b90ed3bd4ccc25ff4fc5c67532477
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_grounding_workspace.py::test_no_memory_is_recalled_in_a_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.

## Break

Memories are recalled in a workspace too (the deployment's, into its document).

```diff
diff --git a/voc-datalake/lambda/shared/grounding.py b/voc-datalake/lambda/shared/grounding.py
--- a/voc-datalake/lambda/shared/grounding.py
+++ b/voc-datalake/lambda/shared/grounding.py
@@ -155,7 +155,7 @@
     personal_sub = caller_sub if policy == POLICY_PRIVATE else None
     hidden = _hidden_for(scope, aggregates_table, workspace=workspace)
     context = company_context_block(aggregates_table, personal_sub, hidden, workspace=workspace)
-    recalled = [] if workspace is not None else _recall(
+    recalled = _recall(
         memory_table, query, policy=policy, caller_sub=personal_sub, scope=scope, hidden=hidden, kinds=kinds, k=k)
     memories = memory_block(recalled)
     company_ids = [r['memory_id'] for r in recalled
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_grounding_workspace.py F            [100%]
voc-datalake/lambda/shared/test/test_grounding_workspace.py:74: in test_no_memory_is_recalled_in_a_workspace
E   AssertionError: Expected 'retrieve' to not have been called. Called 1 times.
E   Calls: [call(dynamodb.Table(name='test-memory'), 'how fast are refunds', caller_sub=None, include_personal=False, k=8, scope=None, kinds=None, hidden=None)].
FAILED voc-datalake/lambda/shared/test/test_grounding_workspace.py::test_no_memory_is_recalled_in_a_workspace
========================= 1 failed, 1 warning in 0.75s =========================
```

## Green

After `grounding.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_grounding_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_grounding_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_grounding_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** No memory is recalled in a workspace.
- **Real path.** The real `build_grounding` over moto's aggregates table, the memory recall a recorded stub.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (memories are recalled in a workspace too (the deployment's, into its document)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.

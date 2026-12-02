---
item: 7.220.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_pursue_of_a_decision_only_in_another_scope_is_not_found_in_the_workspace
digest: d0d7d3386cb389b1bbfc61e59cfe34fb2f8d718d5fbce49536e71d243db70555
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_pursue_of_a_decision_only_in_another_scope_is_not_found_in_the_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.

## Break

A missing decision is not refused (the stored read's type check off).

```diff
diff --git a/voc-datalake/lambda/shared/decision_records.py b/voc-datalake/lambda/shared/decision_records.py
--- a/voc-datalake/lambda/shared/decision_records.py
+++ b/voc-datalake/lambda/shared/decision_records.py
@@ -231,8 +231,6 @@
         raise NotFoundError('Decision not found')
     item = get_scoped_item(table, {'pk': project_pk(project_id, workspace=workspace), 'sk': f'DOC#{document_id}'},
                            workspace, ConsistentRead=True)
-    if item.get('document_type') != DECISION_DOCUMENT_TYPE:
-        raise NotFoundError('Decision not found')
     return item
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_generator_routes_workspace.py:173: in test_pursue_of_a_decision_only_in_another_scope_is_not_found_in_the_workspace
E   AssertionError: assert (400, 'Only a...eds a PR/FAQ') == (404, 'Decision not found')
E     
E     At index 0 diff: 400 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_pursue_of_a_decision_only_in_another_scope_is_not_found_in_the_workspace
========================= 1 failed, 1 warning in 1.07s =========================
```

## Green

After `decision_records.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Pursue of a decision the workspace does not hold answers 404 and starts nothing.
- **Real path.** The real Projects API handler over the suite's moto world, its signed-in callers and request scopes.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a missing decision is not refused (the stored read's type check off)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.

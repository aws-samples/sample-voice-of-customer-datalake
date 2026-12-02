---
item: 7.220.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_product_reports_work_reads_and_saves_in_its_workspace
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_product_reports_work_reads_and_saves_in_its_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.

## Break

The product report's prompt takes the deployment's project's product context and sources.

```diff
diff --git a/voc-datalake/lambda/api/product_context.py b/voc-datalake/lambda/api/product_context.py
--- a/voc-datalake/lambda/api/product_context.py
+++ b/voc-datalake/lambda/api/product_context.py
@@ -794,7 +794,7 @@
             'Add at least one product context field or upload an internal document before generating a report.'
         )
 
-    context_block = build_product_context_block(project_id, docs=docs, workspace=workspace)
+    context_block = build_product_context_block(project_id, docs=docs, workspace=None)
 
     from shared.prompts import get_response_language_instruction
     language_instruction = get_response_language_instruction(response_language)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_generator_routes_workspace.py:254: in test_the_product_reports_work_reads_and_saves_in_its_workspace
E   AssertionError: assert [] == ['alderbrook']
E     
E     Right contains one more item: 'alderbrook'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_product_reports_work_reads_and_saves_in_its_workspace
========================= 1 failed, 1 warning in 1.09s =========================
```

## Green

After `product_context.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.07s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The product report's work reads and saves in its workspace only.
- **Real path.** The real Projects API handler over the suite's moto world, its signed-in callers and request scopes.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the product report is saved in the deployment's project), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.

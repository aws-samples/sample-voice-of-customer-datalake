---
item: 7.220.00
test: voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_document_never_reads_the_boards_even_when_asked
digest: fb27c5756c8524e917663d6dd9415f789fbe8adf63542f2f723e357de0e46344
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 0e0dec2a1
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_document_never_reads_the_boards_even_when_asked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A workspace's document carries the boards' requests its config asks for into its prompts and derivation.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -336,7 +336,7 @@
         return document_context(doc_config)
     if document_wants_feature_requests(doc_config):
         logger.warning('[DOCUMENT] Feedback board requests are not read in a workspace; generating without them')
-    return NO_FEATURE_REQUESTS
+    return FeatureRequestContext(section='\n\nFR: the config asked for them', ids=('fr_1',))  # voc-eval break
 
 
 def _final_methodology(doc_config: dict, gathered: GatheredContext) -> dict:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py F [100%]
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py:297: in test_a_workspaces_document_never_reads_the_boards_even_when_asked
E   AssertionError: assert 'FR:' not in 'You are a p...in Markdown.'
E     
E     'FR:' is contained here:
E       EDBACK:
E       
E       
E       FR: the config asked for them
E     ? +++...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py::test_a_workspaces_document_never_reads_the_boards_even_when_asked
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/document_generator/test/test_document_jobs_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

## Reasons

- **Tests the item.** A workspace's document never reads the feedback boards' requests, even when its config asks.
- **Real path.** The real document generator (`handle_job`, its gather, run and save steps) over moto's tables, with real company contexts and the real shared grounding; only the model and the memory recall are recorded stubs.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a workspace's document reads the boards' requests when its config asks), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b): its file moved its helpers into the shared test modules (api/test/workspace_route_cases.py, jobs/test/workspace_stores.py) or the guard's ratchet moved, which moved its digest; this test's own body is unchanged (or calls the moved helper by its new name). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 21 (at b57e61415) as 7.220.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.220.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier Break (the boards read) now stops at the test's own read guard inside the product call, before its asserts, so the Break is the same rule's other half, the requests reaching the prompts.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

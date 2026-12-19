---
item: 7.220.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts[prd]
digest: 67b01f7d2ac209a563bec0c85c2a59381b9a6bd9a09b173556fa1992a4b19144
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts[prd]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

A workspace's document asking for the boards' requests is not refused.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1449,7 +1449,7 @@
     options = feature_request_context.document_options(body)
     # The feedback boards' requests live in the deployment's one table (no workspace path yet): a workspace's
     # document cannot read them, so asking is a 400 before any job (the generator skips them there too).
-    if _request_scope().workspace is not None and \
+    if False and \
             options['data_sources'][feature_request_context.DATA_SOURCE_KEY] is True:
         raise ValidationError(feature_request_context.NOT_IN_WORKSPACE_MESSAGE)
     # Feedback ON unless the body says false (M1): a headless POST that names no
```

## Red

```
_ test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts[prd] _
<scratch>/voc-datalake/lambda/api/test/test_generator_routes_workspace.py:313: in test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts
    with nothing_changes(world):
         ^^^^^^^^^^^^^^^^^^^^^^
<python>/lib/python3.15/contextlib.py:210: in __exit__
    next(self.gen)
<scratch>/voc-datalake/lambda/api/test/workspace_route_cases.py:46: in nothing_changes
    assert world.all_rows() == before
           ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError
FAILED <scratch>/voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts[prd]
============================== 1 failed in 2.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts[prd]
============================== 1 passed in 2.54s ===============================
```

```
============================== 1 passed in 2.53s ===============================
```

```
============================== 1 passed in 2.47s ===============================
```

## Reasons

- **Tests the item.** A workspace's document asking for the boards' requests is refused with 400, and nothing starts.
- **Real path.** The real Projects API handler over the suite's moto world, its signed-in callers and request scopes.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a workspace's document asking for the boards' requests is not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b): its file moved its helpers into the shared test modules (api/test/workspace_route_cases.py, jobs/test/workspace_stores.py) or the guard's ratchet moved, which moved its digest; this test's own body is unchanged (or calls the moved helper by its new name). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.220.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

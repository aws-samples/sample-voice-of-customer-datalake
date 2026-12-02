---
item: 7.220.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts[prd]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts[prd]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.

## Break

A workspace's document asking for the boards' requests is not refused.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1331,7 +1331,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_generator_routes_workspace.py:202: in test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/contextlib.py:210: in __exit__
voc-datalake/lambda/api/test/test_generator_routes_workspace.py:89: in _nothing_changes
E   AssertionError: assert ([{'pk': 'PRO.....}, ...], []) == ([{'pk': 'PRO.....}, ...], [])
E     
E     At index 0 diff: [{'pk': 'PROJECT#proj_20261128090000_dddd3333', 'sk': 'JOB#job_1', 'job_id': 'job_1', 'job_type': 'generate_prd', 'status': 'completed', 'current_step': 'deployment step', 'created_at': '2026-11-28T09:00'}, {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PROJECT#proj_20261128090000_aaaa0000', 'sk': 'JOB#job_1', 'job_id': 'job_1', 'job_type': 'generate_prd', 'status': 'completed', '
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_workspace_document_asking_for_board_requests_is_refused_and_nothing_starts[prd]
========================= 1 failed, 1 warning in 1.08s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspace's document asking for the boards' requests is refused with 400, and nothing starts.
- **Real path.** The real Projects API handler over the suite's moto world, its signed-in callers and request scopes.
- **Not a tautology.** The expected scopes, visions, rows and answers are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a workspace's document asking for the boards' requests is not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74), the first record of this test: the Break, Red and Green above are this run's.

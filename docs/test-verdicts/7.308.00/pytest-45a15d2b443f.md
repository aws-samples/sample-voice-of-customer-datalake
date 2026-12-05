---
item: 7.308.00
test: voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread
digest: b4978a2a9691274d0256d45fc3057091d229c27f117511e3abf566159ce1c0b5
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-e/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S12a-2a, a deployment born on workspaces, its server half: with the projects' switch on, a project request that names no workspace is refused (409 `workspace_required`) before anything is read; the switch is recorded per deployment prefix in cdk.context.json, and a `-c` that contradicts the record fails the synth, naming the key to edit (a turn-off warning that it strands the workspaces' projects).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

With the switch on, a request that names no workspace is served the deployment's rows (no 409).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -547,7 +547,7 @@
     # A write resolves the membership from the table, never the warm cache; so does the picker (it answers addresses).
     fresh = (method not in ('GET', 'HEAD') and key not in _POSTED_READS) or key in _FRESH_READS
     scope = project_request_scope.project_scope(raw_event, fresh=fresh)
-    if scope.workspace is None and project_request_scope.RESOLVE:
+    if False:
         raise ConflictError(project_request_scope.WORKSPACE_REQUIRED,
                             code=project_request_scope.WORKSPACE_REQUIRED_CODE)
     if scope.workspace is not None and key not in THREADED_ROUTES:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_comment_routes_workspace.py:307: in test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread
E   AssertionError: list
E   assert (200, None) == (409, 'workspace_required')
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_comment_routes_workspace.py::test_with_the_seam_on_a_request_naming_no_workspace_reaches_no_deployment_thread
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_comment_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** With the seam on a request naming no workspace reaches no deployment thread.
- **Real path.** The real handler or route (`projects_handler`, `workspaces_handler`, the born row's custom resource) over the suites' moto worlds and stubbed clients; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, rows and outcomes are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (with the switch on, a request that names no workspace is served the deployment's rows (no 409)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/227 on voc-lead's carry of voc-mp-e's S12a-2a, S12a-2b and M0c (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.

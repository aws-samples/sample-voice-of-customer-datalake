---
item: 7.240.00
test: voc-datalake/lambda/api/test/test_workspaces_handler.py::test_the_current_workspace_says_whether_it_still_shows_the_deployments_data[other-before-the-flip]
digest: 87428d6c358db6f47c6e06de11c6f121e284b439c64b46949feddc6b36bbf260
verdict: ACCEPT
evaluator: voc-eval/148
author: voc-mp-c/author
sha: f1e2cd199
tree: ba4b891cfeb66df324f077d60885c31a4793f425
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Before the flip, a workspace other than default says it still shows and writes the deployment's data (`GET /me/workspaces/current` `deployment_shared`), the pages that do show a note naming the workspace, and the writes that would land in the deployment's shared rows (a project's create, a Promote, a new list, adding or linking people) are refused there first with a 400 that says why (`shared_until_switched_on`).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_workspaces_handler.py::test_the_current_workspace_says_whether_it_still_shows_the_deployments_data[other-before-the-flip]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f1e2cd199, the carry's base.

## Break

The flag reads as after the flip: shared only once RESOLVE is on.

```diff
diff --git a/voc-datalake/lambda/api/workspaces_handler.py b/voc-datalake/lambda/api/workspaces_handler.py
--- a/voc-datalake/lambda/api/workspaces_handler.py
+++ b/voc-datalake/lambda/api/workspaces_handler.py
@@ -326,7 +326,7 @@
     before it was reserved (7.110.00, shared/workspace_ids.py) reads as default and shows no note: only a missing
     warning, never a read or a write elsewhere (where data lands is project_request_scope's), until default has a
     known id to compare."""
-    return not project_request_scope.RESOLVE and slug != DEFAULT_WORKSPACE_SLUG
+    return project_request_scope.RESOLVE and slug != DEFAULT_WORKSPACE_SLUG
 
 
 @app.put('/me/workspaces/current')
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_handler.py F                [100%]
voc-datalake/lambda/api/test/test_workspaces_handler.py:92: in test_the_current_workspace_says_whether_it_still_shows_the_deployments_data
E   assert (200, False) == (200, True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_workspaces_handler.py::test_the_current_workspace_says_whether_it_still_shows_the_deployments_data[other-before-the-flip]
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `workspaces_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_handler.py .                [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_handler.py .                [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_handler.py .                [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The current workspace says whether it still shows the deployments data.
- **Real path.** The real handlers (workspaces_handler, projects_handler, the engagement routes) over the moto world of their workspace suites, with the real request scope; nothing of the refusal or the flag mocked.
- **Not a tautology.** The expected status, code, message and flag are the test's literals, not values computed by the handlers.
- **Fails on the break.** With the break (the flag reads as after the flip: shared only once RESOLVE is on), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/148 on voc-lead's carry of voc-mp-c's 1caeac024 and e50618172 as 7.240.00 (tree ba4b891c, at f1e2cd199), the first record of this test: the Break, Red and Green above are this run's.

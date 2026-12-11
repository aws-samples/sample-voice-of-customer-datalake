---
item: 7.294.00
test: voc-datalake/lambda/api/test/test_workspaces_handler.py::test_the_current_workspace_says_whether_it_still_shows_the_deployments_data[other-switch-on]
digest: 556607fcaf41fd9d55092658869a791c433bdb6d39e995469a15af3511690d77
verdict: ACCEPT
evaluator: voc-eval/248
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

3h-S12a-1, the projects' switch: `-c workspacesNative=true` sets `PROJECTS_RESOLVE=true` on every Lambda, which `project_request_scope.RESOLVE` reads once at start (exactly `true`; anything else, absent included, is off); with it on a project route not per workspace yet answers a 409 `not_per_workspace_yet` naming its slice (only `/projects/library` and below, and the reviewer routes, resolve their own scope); the other shared stores (people, a Promote, the automations) stay refused in any workspace, default too, until they are split; `projects_shared` tells the web app whether a workspace still shares the projects; the stream reads the same switch.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_workspaces_handler.py::test_the_current_workspace_says_whether_it_still_shows_the_deployments_data[other-switch-on]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 2c21dbb4c, the carry's base.

## Break

`projects_shared` ignores the projects' switch (a workspace other than default still shares its projects with it on).

```diff
diff --git a/voc-datalake/lambda/api/workspaces_handler.py b/voc-datalake/lambda/api/workspaces_handler.py
--- a/voc-datalake/lambda/api/workspaces_handler.py
+++ b/voc-datalake/lambda/api/workspaces_handler.py
@@ -336,7 +336,7 @@
     """Whether a workspace still shows and writes the deployment's projects: every one but default while the projects'
     switch is off (shared/project_request_scope.py ``RESOLVE``, 3h-S12a-1), none once it is on. The web app's project
     create and visibility read it (frontend/src/workspace/sharedUntilSwitched.ts ``useProjectsShared``)."""
-    return not project_request_scope.RESOLVE and slug != DEFAULT_WORKSPACE_SLUG
+    return slug != DEFAULT_WORKSPACE_SLUG
 
 
 def deployment_shared(slug: str) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_handler.py F                [100%]
voc-datalake/lambda/api/test/test_workspaces_handler.py:98: in test_the_current_workspace_says_whether_it_still_shows_the_deployments_data
E   assert (200, True, True) == (200, True, False)
E     
E     At index 2 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_workspaces_handler.py::test_the_current_workspace_says_whether_it_still_shows_the_deployments_data[other-switch-on]
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `workspaces_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_handler.py .                [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_handler.py .                [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_handler.py .                [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The current workspace says whether it still shows the deployments data.
- **Real path.** The real projects and workspaces handlers (`lambda_handler` and the suites' `call`), the request scope (`shared/project_request_scope.py`) and the stream's rule file as the repository holds it, over the suites' moto worlds; nothing of the rule under test mocked (the switch itself patched as the suites do).
- **Not a tautology.** The expected statuses, codes, sentences and flags are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (`projects_shared` ignores the projects' switch (a workspace other than default still shares its projects with it on)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.294.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

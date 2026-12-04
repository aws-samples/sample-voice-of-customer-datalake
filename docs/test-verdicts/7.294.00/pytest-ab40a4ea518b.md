---
item: 7.294.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_switch_is_on_only_for_the_deployments_exact_value[true]
digest: 078cdc0a89e65a0543d9adb03e4390973f3e036574f9f38f6793a89d8839c3fb
verdict: ACCEPT
evaluator: voc-eval/221
author: voc-mp-e/author
sha: 2c21dbb4c
tree: 70fee7cb4fa23d12dc33750fe590d17aa5af61b4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_switch_is_on_only_for_the_deployments_exact_value[true]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 2c21dbb4c, the carry's base.

## Break

The projects' switch is never on, whatever the deployment's value.

```diff
diff --git a/voc-datalake/lambda/shared/project_request_scope.py b/voc-datalake/lambda/shared/project_request_scope.py
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -60,7 +60,7 @@
 
 def resolve_switch(env: Mapping[str, str]) -> bool:
     """Whether ``env`` turns the projects seam on: ``PROJECTS_RESOLVE`` exactly ``true``; anything else is off."""
-    return env.get(RESOLVE_ENV) == RESOLVE_ON
+    return False
 
 
 #: Whether the projects API resolves ``X-Workspace-Id`` at all: the deployment's switch, read once at start (off in
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_project_routes_workspace.py:437: in test_the_switch_is_on_only_for_the_deployments_exact_value
E   AssertionError: assert False is True
E    +  where False = <function resolve_switch at 0xf313e82ea980>({'PROJECTS_RESOLVE': 'true'})
E    +    where <function resolve_switch at 0xf313e82ea980> = <module 'shared.project_request_scope' from '<scratch>/voc-datalake/lambda/shared/project_request_scope.py'>.resolve_switch
FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_switch_is_on_only_for_the_deployments_exact_value[true]
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `project_request_scope.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The switch is on only for the deployments exact value.
- **Real path.** The real projects and workspaces handlers (`lambda_handler` and the suites' `call`), the request scope (`shared/project_request_scope.py`) and the stream's rule file as the repository holds it, over the suites' moto worlds; nothing of the rule under test mocked (the switch itself patched as the suites do).
- **Not a tautology.** The expected statuses, codes, sentences and flags are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (the projects' switch is never on, whatever the deployment's value), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c), the first record of this test: the Break, Red and Green above are this run's.

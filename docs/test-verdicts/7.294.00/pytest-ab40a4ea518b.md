---
item: 7.294.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_switch_is_on_only_for_the_deployments_exact_value[true]
digest: 73a6dbcba252e757674e372faf7c01c8b703a4f8737567c090e70710dc498f33
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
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
_______ test_the_switch_is_on_only_for_the_deployments_exact_value[true] _______
<scratch>/voc-datalake/lambda/api/test/test_project_routes_workspace.py:461: in test_the_switch_is_on_only_for_the_deployments_exact_value
    assert project_request_scope.resolve_switch(env) is on
E   AssertionError: assert False is True
E    +  where False = <function resolve_switch at 0xfa58974522a0>({'PROJECTS_RESOLVE': 'true'})
E    +    where <function resolve_switch at 0xfa58974522a0> = <module 'shared.project_request_scope' from '<scratch>/voc-datalake/lambda/shared/project_request_scope.py'>.resolve_switch
FAILED <scratch>/voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_switch_is_on_only_for_the_deployments_exact_value[true]
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_the_switch_is_on_only_for_the_deployments_exact_value[true]
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **Tests the item.** The switch is on only for the deployments exact value.
- **Real path.** The real projects and workspaces handlers (`lambda_handler` and the suites' `call`), the request scope (`shared/project_request_scope.py`) and the stream's rule file as the repository holds it, over the suites' moto worlds; nothing of the rule under test mocked (the switch itself patched as the suites do).
- **Not a tautology.** The expected statuses, codes, sentences and flags are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (the projects' switch is never on, whatever the deployment's value), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
